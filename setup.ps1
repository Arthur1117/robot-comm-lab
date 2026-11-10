$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:UV_CACHE_DIR = Join-Path $PSScriptRoot '.uv-cache'
$env:UV_PYTHON_INSTALL_DIR = Join-Path $PSScriptRoot '.python'
$env:PYTHONUTF8 = '1'
uv python install 3.11
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
# Non-editable installation avoids Python 3.11 .pth locale decoding on Chinese paths.
uv sync --locked --python 3.11 --extra ui --extra dev --no-editable --reinstall-package robot-comm-lab
exit $LASTEXITCODE
