param([Parameter(Mandatory=$true, Position=0)][string]$Repo)
$ErrorActionPreference = 'Stop'
$out = Join-Path $PSScriptRoot ("result-" + [guid]::NewGuid().ToString("N") + ".json")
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
& $exe @opts (Join-Path $PSScriptRoot 'run.py') --repo $Repo --out $out
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $exe @opts (Join-Path $PSScriptRoot 'check.py') $out
exit $LASTEXITCODE
