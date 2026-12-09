<#
  Moves Clear-to-Close Copilot onto SQL Server LocalDB, in two phases.

  PHASE 1 - read-only checks. Nothing is changed. Stops on the first problem.
  PHASE 2 - after you confirm: creates OUR database only, points .env at it,
            applies migrations and loads synthetic data.

  It never drops, alters or reads data in any other database.
  Output is also written to sqlserver-setup.log in the repository root.
#>
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
Start-Transcript -Path (Join-Path $Root "sqlserver-setup.log") -Force | Out-Null

$Instance = "(localdb)\MSSQLLocalDB"
$DbName   = "ClearToCloseCopilot"

function Step($t) { Write-Host ""; Write-Host "==> $t" -ForegroundColor Cyan }
function Ok($t)   { Write-Host "    OK  $t" -ForegroundColor Green }
function Info($t) { Write-Host "        $t" }
function Fail($t) { Write-Host "    XX  $t" -ForegroundColor Red; Write-Host ""; Write-Host "Nothing was changed." -ForegroundColor Yellow; Stop-Transcript | Out-Null; exit 1 }

function Query-Master([string]$sql) {
  $cs = "Server=$Instance;Database=master;Integrated Security=true;Connect Timeout=60"
  $conn = New-Object System.Data.SqlClient.SqlConnection $cs
  $conn.Open()
  try {
    $cmd = $conn.CreateCommand(); $cmd.CommandText = $sql; $cmd.CommandTimeout = 60
    $table = New-Object System.Data.DataTable
    $table.Load($cmd.ExecuteReader())
    return ,$table
  } finally { $conn.Close() }
}

# =================================================================== PHASE 1
Write-Host ""
Write-Host "PHASE 1 - read-only checks" -ForegroundColor White

Step "LocalDB instance"
if (-not (Get-Command SqlLocalDB -ErrorAction SilentlyContinue)) { Fail "SqlLocalDB.exe not found. Install SQL Server Express LocalDB." }
$info = (SqlLocalDB info MSSQLLocalDB) -join "`n"
if ($LASTEXITCODE -ne 0) { Fail "Instance MSSQLLocalDB not found:`n$info" }
($info -split "`n") | Where-Object { $_ -match "^(Name|Version|Owner|State):" } | ForEach-Object { Info $_.Trim() }
Ok "MSSQLLocalDB exists"

Step "Connecting with Windows authentication (starts LocalDB if it is stopped)"
try {
  $srv = Query-Master @"
SELECT CAST(SERVERPROPERTY('ProductVersion') AS nvarchar(50)) AS ProductVersion,
       CAST(SERVERPROPERTY('ProductMajorVersion') AS int)    AS Major,
       CAST(SERVERPROPERTY('Edition') AS nvarchar(100))      AS Edition,
       SUSER_SNAME()                                         AS LoginName,
       IS_SRVROLEMEMBER('sysadmin')                          AS IsSysadmin,
       IS_SRVROLEMEMBER('dbcreator')                         AS IsDbCreator,
       DB_ID(N'$DbName')                                     AS OurDbId
"@
} catch { Fail "Could not connect to $Instance : $($_.Exception.Message)" }
$r = $srv.Rows[0]
Info "Version : $($r.ProductVersion) ($($r.Edition))"
Info "Login   : $($r.LoginName)"
Ok "connected"

Step "Compatibility"
if ([int]$r.Major -lt 13) { Fail "SQL Server $($r.Major) is too old; version 13 (2016) or newer is required." }
Ok "SQL Server major version $($r.Major) is supported"
if (([int]$r.IsSysadmin -ne 1) -and ([int]$r.IsDbCreator -ne 1)) { Fail "Your login cannot create databases (needs dbcreator)." }
Ok "your login can create databases"

Step "Existing databases (listed, not touched)"
$dbs = Query-Master "SELECT name FROM sys.databases WHERE database_id > 4 ORDER BY name"
if ($dbs.Rows.Count -eq 0) { Info "(no user databases)" } else { $dbs.Rows | ForEach-Object { Info $_.name } }

Step "Project database name '$DbName'"
$reuse = $false
if ($r.OurDbId -is [System.DBNull]) {
  Ok "name is free - a new database will be created"
} else {
  $ours = Query-Master "SELECT CASE WHEN OBJECT_ID(N'[$DbName].dbo.alembic_version') IS NULL THEN 0 ELSE 1 END AS IsOurs"
  if ([int]$ours.Rows[0].IsOurs -ne 1) { Fail "A database named $DbName already exists and was not created by this project. Leaving it alone." }
  $reuse = $true
  Ok "exists and belongs to this project - it will be upgraded, not recreated"
}

Step "ODBC driver for SQL Server (used by Python)"
$drivers = Get-OdbcDriver -Platform "64-bit" -ErrorAction SilentlyContinue |
  Where-Object { $_.Name -match "^ODBC Driver (\d+) for SQL Server$" } |
  Sort-Object { [int]($_.Name -replace "\D", "") } -Descending
if (-not $drivers) {
  Fail "No 'ODBC Driver 17/18 for SQL Server' installed. Install the free Microsoft ODBC Driver 18 for SQL Server (x64), then run this again."
}
$Driver = $drivers[0].Name
Ok $Driver

Step "Project files"
$venvPython = Join-Path $Root "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) { Fail "backend\.venv not found. Run scripts\setup.cmd first." }
if (-not (Test-Path (Join-Path $Root ".env"))) { Fail ".env not found. Run scripts\setup.cmd first." }
Ok "virtual environment and .env present"

Write-Host ""
Write-Host "All checks passed." -ForegroundColor Green
Write-Host "Phase 2 will:" -ForegroundColor White
if ($reuse) { Info "1. Keep the existing $DbName database (no data in other databases is touched)" } else { Info "1. Create a NEW database $DbName on $Instance (no other database is touched)" }
Info "2. Point .env at it (Windows authentication, no password stored); backup in .env.sqlite.bak"
Info "3. Install the Python SQL Server driver (pyodbc)"
Info "4. Create all tables, relationships, indexes and constraints (Alembic migrations)"
Info "5. Load the synthetic data (5,000 closed + 50 open orders)"
$answer = Read-Host "Continue with phase 2? (Y/N)"
if ($answer -notmatch "^[Yy]") { Write-Host "Stopped. Nothing was changed." -ForegroundColor Yellow; Stop-Transcript | Out-Null; exit 0 }

# =================================================================== PHASE 2
Write-Host ""
Write-Host "PHASE 2 - setup" -ForegroundColor White

function Run($description, [scriptblock]$block) {
  # Show and log everything the command prints, including errors (stderr).
  $previous = $ErrorActionPreference
  $ErrorActionPreference = "Continue"
  & $block 2>&1 | ForEach-Object { Write-Host "$_" }
  $code = $LASTEXITCODE
  $ErrorActionPreference = $previous
  if ($code -ne 0) {
    Write-Host "    XX  $description failed (exit code $code). See sqlserver-setup.log." -ForegroundColor Red
    Stop-Transcript | Out-Null; exit 1
  }
}

Step "Configuring .env"
$envFile = Join-Path $Root ".env"
$backup  = Join-Path $Root ".env.sqlite.bak"
if (-not (Test-Path $backup)) { Copy-Item $envFile $backup; Ok "backup saved as .env.sqlite.bak" }
$settings = [ordered]@{
  "CTC_DATABASE_BACKEND"   = "sqlserver"
  "CTC_SQLSERVER_HOST"     = $Instance
  "CTC_SQLSERVER_DATABASE" = $DbName
  "CTC_SQLSERVER_DRIVER"   = $Driver
}
$lines = Get-Content $envFile | ForEach-Object {
  if ($_ -match "^\s*CTC_DATABASE_URL\s*=") { "# $_  (disabled: using SQL Server settings below)" }
  elseif ($_ -match "^\s*(CTC_DATABASE_BACKEND|CTC_SQLSERVER_HOST|CTC_SQLSERVER_DATABASE|CTC_SQLSERVER_DRIVER)\s*=") { }
  else { $_ }
}
$lines += ""
$lines += "# Database: SQL Server LocalDB, Windows authentication (no password stored)"
foreach ($k in $settings.Keys) { $lines += "$k=$($settings[$k])" }
Set-Content -Path $envFile -Value $lines -Encoding ascii
Ok ".env now points at $Instance / $DbName"

Push-Location (Join-Path $Root "backend")
Step "Installing the SQL Server driver for Python"
Run "pip install" { & $venvPython -m pip install --quiet -e ".[dev,sqlserver]" }
Ok "pyodbc installed"

Step "Creating the project database"
Run "Database creation" { & $venvPython -m clear_to_close.cli.create_database }
Ok "$DbName is ready"

Step "Creating tables, relationships, indexes and constraints"
Run "Migrations" { & $venvPython -m alembic upgrade head }
Ok "schema is at the latest version"

Step "Loading synthetic data"
Run "Data generation" { & $venvPython -m clear_to_close.cli.generate_data --reset }
Ok "data loaded"

Step "Training the risk models and scoring open orders"
Run "Model training" { & $venvPython -m clear_to_close.cli.train_models }
Ok "models trained; open orders scored"
Pop-Location

Step "Verifying"
$check = Query-Master "SELECT (SELECT COUNT(*) FROM [$DbName].dbo.orders) AS Orders, (SELECT COUNT(*) FROM [$DbName].sys.tables) AS Tables, (SELECT version_num FROM [$DbName].dbo.alembic_version) AS Revision"
$c = $check.Rows[0]
Ok "$($c.Tables) tables, $($c.Orders) orders, schema revision $($c.Revision)"

Write-Host ""
Write-Host "Done. To see it in SSMS: connect to $Instance with Windows Authentication," -ForegroundColor Green
Write-Host "then expand Databases > $DbName > Tables." -ForegroundColor Green
Write-Host "To go back to SQLite: copy .env.sqlite.bak over .env." -ForegroundColor Green
Stop-Transcript | Out-Null
