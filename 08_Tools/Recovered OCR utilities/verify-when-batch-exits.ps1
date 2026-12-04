param([int]$ExtractionPid)
$ErrorActionPreference = 'Stop'
$running = Get-Process -Id $ExtractionPid -ErrorAction SilentlyContinue
if ($running) {
    $running.WaitForExit()
}
& work/venv/Scripts/python.exe outputs/ocr/verify_batch.py
exit $LASTEXITCODE
