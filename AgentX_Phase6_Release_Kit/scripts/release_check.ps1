$ErrorActionPreference = 'Stop'

Write-Host "`n=== AgentX Phase 6 Release Check ===" -ForegroundColor Cyan

if (-not (Test-Path ".\app.py")) {
    throw "app.py was not found. Run this script from the AgentX project root."
}
if (-not (Test-Path ".\.venv\Scripts\python.exe")) {
    throw "Project virtual environment not found at .venv. Activate or create the project environment first."
}

$python = Resolve-Path ".\.venv\Scripts\python.exe"
$sourceFiles = @("app.py")
if (Test-Path ".\services") {
    $sourceFiles += Get-ChildItem ".\services" -Filter "*.py" -Recurse | ForEach-Object { $_.FullName }
}
if (Test-Path ".\tools") {
    $sourceFiles += Get-ChildItem ".\tools" -Filter "*.py" -Recurse | ForEach-Object { $_.FullName }
}

Write-Host "`n[1/2] Compiling Python source files..." -ForegroundColor Yellow
& $python -m py_compile $sourceFiles
if ($LASTEXITCODE -ne 0) { throw "Python compilation failed." }
Write-Host "Compilation passed." -ForegroundColor Green

Write-Host "`n[2/2] Running complete pytest suite..." -ForegroundColor Yellow
& $python -m pytest -v
if ($LASTEXITCODE -ne 0) { throw "Pytest failed. Review the first failure above before releasing." }

Write-Host "`nRelease check passed. Now complete the manual checklist in README_Phase6_Final_Release.txt." -ForegroundColor Green
