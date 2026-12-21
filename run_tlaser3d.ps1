param(
    [ValidateRange(1, 65535)][int]$Port = 8501,
    [switch]$SkipUpdate,
    [switch]$Update,
    [switch]$CheckOnly,
    [switch]$UpdateOnly
)
& (Join-Path $PSScriptRoot 'run_tlaser.ps1') -App TLaser3D @PSBoundParameters
exit $LASTEXITCODE
