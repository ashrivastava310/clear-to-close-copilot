# Shared editor configuration

These files are the project's VS Code settings, debug configurations, tasks and pre-commit hooks.
`scripts\setup.cmd` copies them into place:

| Source (edit here) | Copied to |
| --- | --- |
| `config/vscode/*.json` | `.vscode/` |
| `config/pre-commit-config.yaml` | `.pre-commit-config.yaml` |

They are kept here because remote tools may not write to `.vscode` directly. Change the files in
this folder, then run setup again; edits made directly in `.vscode` are overwritten by setup.
