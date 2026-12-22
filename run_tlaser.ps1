# Update this checkout safely, prepare the viewer, and launch the local app.
param(
    [ValidateSet('TLaser3D', 'TLaser1D')][string]$App = 'TLaser3D',
    [ValidateRange(0, 65535)][int]$Port = 0,
    [switch]$SkipUpdate,
    [switch]$Update,
    [switch]$CheckOnly,
    [switch]$UpdateOnly
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if ($Port -eq 0) { $Port = if ($App -eq 'TLaser1D') { 8502 } else { 8501 } }
$entryPoint = if ($App -eq 'TLaser1D') { 'app_tlaser1d.py' } else { 'app_tlaser3d.py' }

if (-not $SkipUpdate -and ($Update -or $UpdateOnly)) {
    if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
        Write-Warning 'Git is unavailable; using the local revision.'
    } else {
        $origin = & git remote get-url origin 2>$null
        $branch = & git branch --show-current 2>$null
        $dirty = & git status --porcelain --untracked-files=no
        if ($origin -notmatch '^(https://github\.com/|git@github\.com:)ZhenwenWan/TLaser(?:\.git)?/?$') {
            Write-Warning 'Automatic update requires origin to be the ZhenwenWan/TLaser GitHub repository. Using the local revision.'
        } elseif ($branch -ne 'main' -or $dirty) {
            Write-Warning 'Automatic update skipped: main must be checked out with no changes to tracked files. Local work is preserved.'
        } else {
            Write-Host 'Checking GitHub for TLaser updates...'
            $taskFetchInfo = New-Object System.Diagnostics.ProcessStartInfo
            $taskFetchInfo.FileName = 'git'
            $taskFetchInfo.Arguments = '-c credential.interactive=never fetch origin main'
            $taskFetchInfo.UseShellExecute = $false
            $taskFetchInfo.CreateNoWindow = $true
            $taskFetchInfo.RedirectStandardOutput = $true
            $taskFetchInfo.RedirectStandardError = $true
            $taskFetchInfo.EnvironmentVariables['GIT_TERMINAL_PROMPT'] = '0'
            $taskFetchInfo.EnvironmentVariables['GCM_INTERACTIVE'] = 'Never'
            $taskFetch = [System.Diagnostics.Process]::Start($taskFetchInfo)
            $taskFetchOutput = $taskFetch.StandardOutput.ReadToEndAsync()
            $taskFetchError = $taskFetch.StandardError.ReadToEndAsync()
            if (-not $taskFetch.WaitForExit(15000)) {
                $taskFetch.Kill()
                Write-Warning 'Update timed out after 15 seconds; using the local revision.'
                $taskFetchExitCode = 1
            } else {
                $taskFetchExitCode = $taskFetch.ExitCode
            }
            # Keep process results separate from PowerShell's native-command status.
            # Assigning LASTEXITCODE here shadows later Python results in Windows PowerShell.
            if ($taskFetchExitCode -ne 0) {
                Write-Warning 'GitHub could not be reached; using the local revision.'
            } else {
                $before = & git rev-parse HEAD
                & git merge --ff-only origin/main
                if ($LASTEXITCODE -ne 0) {
                    throw 'Automatic update stopped. Resolve the branch divergence before launching, or use -SkipUpdate for the local revision. No reset was performed.'
                }
                $after = & git rev-parse HEAD
                if ($after -ne $before) {
                    # Start the newly downloaded launcher rather than continuing old code in memory.
                    $shellPath = (Get-Process -Id $PID).Path
                    $nextArgs = @('-NoProfile', '-File', $PSCommandPath, '-App', $App, '-Port', $Port, '-SkipUpdate')
                    if ($CheckOnly) { $nextArgs += '-CheckOnly' }
                    if ($UpdateOnly) { $nextArgs += '-UpdateOnly' }
                    & $shellPath @nextArgs
                    exit $LASTEXITCODE
                }
            }
        }
    }
}
Write-Host "$App folder: $PSScriptRoot"
if (Get-Command git -ErrorAction SilentlyContinue) {
    $revision = & git rev-parse --short HEAD 2>$null
    Write-Host "TLaser revision: $revision"
}
if ($UpdateOnly) { exit 0 }

function Start-TLaser([string]$Python, [switch]$Bundled) {
    Write-Host "Checking $App dependencies (no model loading)..."
    & $Python -c "import importlib.util,sys; names=('numpy','scipy','streamlit','pandas','altair','plotly'); missing=[n for n in names if importlib.util.find_spec(n) is None]; print('Missing: '+', '.join(missing) if missing else 'Dependencies found'); sys.exit(bool(missing))"
    if ($LASTEXITCODE -ne 0) { throw 'Required dependencies are missing. Install requirements.txt in a working Python environment.' }
    if ($CheckOnly -and $App -eq 'TLaser3D') {
        & $Python -c "from device_geometry import geometry_3d; from device_model import default_config; f=geometry_3d(default_config()); assert len(f.data) == 30; print('TLaser3D ready: Lasers 15-part geometry')"
    } elseif ($CheckOnly) {
        & $Python -c "from tlaser1d.config import default_config,validate; from tlaser1d.physics import optical_mode; c=validate(default_config()); m=optical_mode(c); print('TLaser1D ready: five layers, TE0 confinement =',round(m['confinement'],4))"
    }
    if ($LASTEXITCODE -ne 0) { throw "$App validation failed. Check this checkout and its dependencies." }
    if ($CheckOnly) { exit 0 }
    $listener = Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue
    if ($listener) {
        throw "Port $Port is already running another app. Stop its PowerShell session with Ctrl+C, then retry. Or run .\run_tlaser.ps1 -Port $($Port + 1)."
    }
    if (-not $env:OMP_NUM_THREADS) { $env:OMP_NUM_THREADS = '1' }
    if (-not $env:MKL_NUM_THREADS) { $env:MKL_NUM_THREADS = '1' }
    if (-not $env:OPENBLAS_NUM_THREADS) { $env:OPENBLAS_NUM_THREADS = '1' }
    Write-Host "Starting $App. Open http://127.0.0.1:$Port and keep this window running."
    & $Python -m streamlit run $entryPoint --server.port $Port --server.address 127.0.0.1 --server.headless true --browser.gatherUsageStats false
    exit $LASTEXITCODE
}

$projectPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$venvConfig = Join-Path $PSScriptRoot '.venv\pyvenv.cfg'
$storeLauncher = (Test-Path -LiteralPath $venvConfig) -and ((Get-Content -LiteralPath $venvConfig -Raw) -match 'WindowsApps')
if ((Test-Path -LiteralPath $projectPython) -and -not $storeLauncher) {
    & $projectPython -c "import importlib.util,sys; sys.exit(importlib.util.find_spec('streamlit') is None)" 2>$null
    if ($LASTEXITCODE -eq 0) {
        Start-TLaser $projectPython
    }
}
$bundledPython = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$installedPackages = Join-Path $PSScriptRoot '.venv\Lib\site-packages'
if ((Test-Path -LiteralPath $bundledPython) -and (Test-Path -LiteralPath $installedPackages)) {
    $env:PYTHONPATH = $installedPackages
    Start-TLaser $bundledPython -Bundled
}
if (Get-Command python -ErrorAction SilentlyContinue) {
    & python -c "import importlib.util,sys; sys.exit(importlib.util.find_spec('streamlit') is None)" 2>$null
    if ($LASTEXITCODE -eq 0) { Start-TLaser 'python' }
}
throw "Create a working .venv, install requirements.txt, then run python -m streamlit run $entryPoint."
