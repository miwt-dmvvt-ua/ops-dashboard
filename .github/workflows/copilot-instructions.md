# Terminal & Shell Rules
- CRITICAL: `powershell.exe` and `pwsh.exe` are completely broken and blocked on this machine (error 0xc0000142).
- NEVER invoke `powershell.exe`, `pwsh`, or PowerShell syntax (like `$env:...`, `& "..."`, `Write-Output`).
- ALWAYS use Windows Command Prompt (`cmd.exe`) syntax ONLY for all terminal commands and checks.
