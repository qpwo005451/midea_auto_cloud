[CmdletBinding()]
param(
    [switch]$RecreateVenv,
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$PytestArgs
)

$ErrorActionPreference = "Stop"
if ($PSVersionTable.PSEdition -ne "Core" -or $PSVersionTable.PSVersion -lt [version]"7.4") {
    throw "PowerShell 7.4+ is required"
}

$Root = Split-Path -Parent $PSScriptRoot
$Venv = Join-Path $Root ".venv"
$ExpectedVenv = Join-Path ([System.IO.Path]::GetFullPath($Root).TrimEnd("\")) ".venv"
$ResolvedVenv = [System.IO.Path]::GetFullPath($Venv).TrimEnd("\")
if ($ResolvedVenv -ne $ExpectedVenv -or -not $ResolvedVenv.StartsWith(([System.IO.Path]::GetFullPath($Root).TrimEnd("\") + "\"))) {
    throw "Refusing unsafe venv path: $ResolvedVenv"
}

if ($RecreateVenv -and (Test-Path $Venv)) {
    Remove-Item -LiteralPath $Venv -Recurse -Force
}
if (-not (Test-Path (Join-Path $Venv "Scripts\python.exe"))) {
    & py -3.12 -m venv $Venv
    if ($LASTEXITCODE -ne 0) { throw "Python 3.12 venv creation failed" }
}

$Python = Join-Path $Venv "Scripts\python.exe"
& $Python -c "import platform, struct, sys; assert sys.version_info[:2] == (3, 12); assert platform.python_implementation() == 'CPython'; assert struct.calcsize('P') * 8 == 64; assert sys.prefix != sys.base_prefix"
if ($LASTEXITCODE -ne 0) { throw "Unexpected Python runtime" }

$env:PYTHONPATH = ""
$env:PYTHONNOUSERSITE = "1"
& $Python -m pip install --disable-pip-version-check pip==24.3.1
if ($LASTEXITCODE -ne 0) { throw "pip bootstrap failed" }
& $Python -m pip install --disable-pip-version-check --require-hashes --only-binary=:all: -r (Join-Path $Root "requirements_test.txt")
if ($LASTEXITCODE -ne 0) { throw "locked dependency install failed" }
& $Python -m pip check
if ($LASTEXITCODE -ne 0) { throw "pip check failed" }

if (-not $PytestArgs) { $PytestArgs = @("tests") }
& $Python -m pytest -o asyncio_default_fixture_loop_scope=function @PytestArgs
if ($LASTEXITCODE -ne 0) { throw "pytest failed" }
