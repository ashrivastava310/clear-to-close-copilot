<#
  One-time setup for Clear-to-Close Copilot on Windows.
  Safe to run again: every step checks what is already done.
  Output is also written to setup.log in the repository root.
#>
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
Start-Transcript -Path (Join-Path $Root "setup.log") -Force | Out-Null

function Step($text) { Write-Host ""; Write-Host "==> $text" -ForegroundColor Cyan }
function Ok($text)   { Write-Host "    OK  $text" -ForegroundColor Green }
function Warn($text) { Write-Host "    !!  $text" -ForegroundColor Yellow }
function Fail($text) { Write-Host "    XX  $text" -ForegroundColor Red; Stop-Transcript | Out-Null; exit 1 }
function Has($cmd)   { return [bool](Get-Command $cmd -ErrorAction SilentlyContinue) }
function Refresh-Path {
  $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" +
              [Environment]::GetEnvironmentVariable("Path", "User")
}
function Offer-Install($name, $wingetId) {
  if (-not (Has "winget")) { Fail "$name is missing and winget is not available. Install $name manually, then run setup again." }
  $answer = Read-Host "    $name is missing. Install it now with winget? (Y/N)"
  if ($answer -notmatch "^[Yy]") { Fail "$name is required. Install it, then run setup again." }
  winget install --exact --id $wingetId --accept-package-agreements --accept-source-agreements
  Refresh-Path
}
function Run($description, [scriptblock]$block) {
  # Show and log everything the command prints, including errors (stderr).
  $previous = $ErrorActionPreference
  $ErrorActionPreference = "Continue"
  & $block 2>&1 | ForEach-Object { Write-Host "$_" }
  $code = $LASTEXITCODE
  $ErrorActionPreference = $previous
  if ($code -ne 0) { Fail "$description failed (exit code $code). See setup.log." }
}

# ------------------------------------------------------------------ prerequisites
Step "Checking Python 3.11+"
$PyExe = $null; $PyArgs = @()
$candidates = @(@("py", "-3.12"), @("py", "-3.11"), @("py", "-3.13"), @("python"))
foreach ($c in $candidates) {
  if (-not (Has $c[0])) { continue }
  $cArgs = @($c | Select-Object -Skip 1)
  try {
    $version = & $c[0] @cArgs -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
    if ($LASTEXITCODE -eq 0 -and $version -and [version]$version -ge [version]"3.11") {
      $PyExe = $c[0]; $PyArgs = $cArgs; break
    }
  } catch { }
}
if (-not $PyExe) {
  Offer-Install "Python 3.12" "Python.Python.3.12"
  $PyExe = "py"; $PyArgs = @("-3.12")
}
Ok ("Python: " + $PyExe + " " + ($PyArgs -join " "))

Step "Checking Node.js 20+"
if (-not (Has "node")) { Offer-Install "Node.js LTS" "OpenJS.NodeJS.LTS" }
$nodeMajor = [int]((node --version).TrimStart("v").Split(".")[0])
if ($nodeMajor -lt 20) { Fail "Node.js $nodeMajor found; version 20 or newer is required." }
Ok ("Node.js " + (node --version))

Step "Checking Git"
if (-not (Has "git")) { Offer-Install "Git" "Git.Git" }
Ok (git --version)

# ------------------------------------------------------------------ .env
Step "Creating .env"
$envFile = Join-Path $Root ".env"
if (Test-Path $envFile) {
  Ok ".env already exists - left unchanged"
} else {
  $bytes = New-Object byte[] 32
  [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
  $key = [Convert]::ToBase64String($bytes).TrimEnd("=").Replace("+", "-").Replace("/", "_")
  (Get-Content (Join-Path $Root ".env.example")) `
    -replace "^CTC_API_KEY=.*", "CTC_API_KEY=$key" `
    -replace "^VITE_API_KEY=.*", "VITE_API_KEY=$key" |
    Set-Content -Path $envFile -Encoding ascii
  Ok ".env created with a new random API key"
}

# ------------------------------------------------------------------ backend
Step "Backend: virtual environment"
$backend = Join-Path $Root "backend"
$venvPython = Join-Path $backend ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
  Run "Creating the virtual environment" { & $PyExe @PyArgs -m venv (Join-Path $backend ".venv") }
}
Ok "backend\.venv"

Step "Backend: installing packages (takes a few minutes the first time)"
Push-Location $backend
Run "Upgrading pip" { & $venvPython -m pip install --quiet --upgrade pip }
Run "Installing backend packages" { & $venvPython -m pip install --quiet -e ".[dev,sqlserver]" }
Ok "packages installed"

Step "Backend: creating the database"
Run "Database creation (SQL Server only)" { & $venvPython -m clear_to_close.cli.create_database }
Run "Database migration" { & $venvPython -m alembic upgrade head }
Ok "data\ctc.db is at the latest schema"

Step "Backend: generating synthetic data (5,000 closed + 50 open orders)"
Run "Data generation" { & $venvPython -m clear_to_close.cli.generate_data --reset }
Ok "synthetic data generated"

Step "Training the risk models and scoring open orders"
Run "Model training" { & $venvPython -m clear_to_close.cli.train_models }
Ok "models trained; open orders scored"

Step "Backend: running tests"
Run "Backend tests" { & $venvPython -m pytest -q --no-cov }
Ok "backend tests passed"
Pop-Location

# ------------------------------------------------------------------ frontend
Step "Frontend: installing packages"
Push-Location (Join-Path $Root "frontend")
npm install --no-audit --no-fund
if ($LASTEXITCODE -ne 0) {
  Fail "npm install failed (exit code $LASTEXITCODE). If the app is running, close the CTC backend and CTC frontend windows (or VS Code terminals running npm), then run setup again."
}
Run "Frontend tests" { npm test --silent }
Ok "frontend packages installed and tests passed"
Pop-Location

# ------------------------------------------------------------------ editor
Step "VS Code settings, tasks and pre-commit hooks"
$vscodeDir = Join-Path $Root ".vscode"
New-Item -ItemType Directory -Force -Path $vscodeDir | Out-Null
Copy-Item -Path (Join-Path $Root "config\vscode\*.json") -Destination $vscodeDir -Force
Copy-Item -Path (Join-Path $Root "config\pre-commit-config.yaml") -Destination (Join-Path $Root ".pre-commit-config.yaml") -Force
Ok "copied from config\ (the app starts automatically when the folder opens in VS Code)"

# ------------------------------------------------------------------ git
Step "Git repository"
if (-not (Test-Path (Join-Path $Root ".git"))) {
  Run "git init" { git init --initial-branch=main --quiet }
  Ok "repository created"
}
$gitName = git config user.name
$gitEmail = git config user.email
if (-not $gitName)  { git config user.name  (Read-Host "    Your name for Git commits") }
if (-not $gitEmail) { git config user.email (Read-Host "    Your work email for Git commits") }
git add -A
git diff --cached --quiet
if ($LASTEXITCODE -ne 0) {
  Run "First commit" { git commit --quiet -m "chore: project foundation (architecture, standards, structure)" }
  Ok "changes committed"
} else {
  Ok "nothing new to commit"
}

Write-Host ""
Write-Host "Setup complete. Double-click scripts\start-dev.cmd to run the app." -ForegroundColor Green
Stop-Transcript | Out-Null
