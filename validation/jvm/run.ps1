param([Parameter(Mandatory=$true, Position=0)][string]$Repo, [string]$OutFile)
$ErrorActionPreference = 'Stop'
$runArgs = @('--repo', $Repo, '--check')
if ($OutFile) { $runArgs += @('--out', $OutFile) }
if ($env:PYTHON) {
    $exe = $env:PYTHON
    $opts = @('-I', '-B')
} elseif (Get-Command py -ErrorAction SilentlyContinue) {
    $exe = 'py'
    $opts = @('-3', '-I', '-B')
} else {
    $exe = 'python'
    $opts = @('-I', '-B')
}
& $exe @opts (Join-Path $PSScriptRoot 'selftest.py')
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $exe @opts (Join-Path $PSScriptRoot 'run.py') @runArgs
exit $LASTEXITCODE
