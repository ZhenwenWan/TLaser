param(
    [ValidateRange(1, 65535)][int]$Port = 8502,
    [switch]$SkipUpdate,
    [switch]$Update,
    [switch]$CheckOnly,
    [switch]$UpdateOnly
)
& (Join-Path $PSScriptRoot 'run_tlaser.ps1') -App TLaser1D @PSBoundParameters
exit $LASTEXITCODE
