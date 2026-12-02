<#
.SYNOPSIS
  Localiza o aprovisiona automaticamente Python 3.12 embebido en `runtime\python\`
  para que Open OCReader funcione en cualquier Windows 10/11 sin requerir Python previo.
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$ProjectRoot,
    [switch]$InstallDeps,
    [switch]$ForceEmbed
)

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$ProjectRoot = (Resolve-Path $ProjectRoot).Path
$RuntimePyDir = Join-Path $ProjectRoot "runtime\python"
$EmbedPyExe = Join-Path $RuntimePyDir "python.exe"
$OfflineRepo = Join-Path $ProjectRoot "datos\offline_repo"
$OfflinePyDir = Join-Path $OfflineRepo "python_embed"
$OfflineWheels = Join-Path $OfflineRepo "wheels"
$ReqFile = Join-Path $ProjectRoot "requirements.txt"

$PythonVersion = "3.12.10"
$EmbedZipName = "python-$PythonVersion-embed-amd64.zip"
$EmbedZipUrl = "https://www.python.org/ftp/python/$PythonVersion/$EmbedZipName"
$GetPipUrl = "https://bootstrap.pypa.io/get-pip.py"

function Test-ValidPython {
    param([string]$ExePath)
    if (-not $ExePath) { return $false }
    if ($ExePath -like "*\Microsoft\WindowsApps\*") { return $false }
    if (-not (Test-Path $ExePath)) { return $false }
    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        $verOut = & $ExePath -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>$null
        if ($LASTEXITCODE -ne 0 -or -not $verOut) { return $false }
        $parts = $verOut.Trim().Split('.')
        $maj = [int]$parts[0]
        $min = [int]$parts[1]
        return ($maj -eq 3 -and $min -ge 10 -and $min -le 12)
    } catch {
        return $false
    } finally {
        $ErrorActionPreference = $prevEap
    }
}

function Find-SystemPython {
    $candidates = @()
    $venvPy = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
    if (Test-Path $venvPy) { $candidates += $venvPy }

    foreach ($cmdName in @("python", "python3")) {
        $found = Get-Command $cmdName -ErrorAction SilentlyContinue
        if ($found -and $found.Source) { $candidates += $found.Source }
    }

    $pyLauncher = Get-Command "py" -ErrorAction SilentlyContinue
    if ($pyLauncher) {
        foreach ($v in @("-3.12", "-3.11", "-3.10")) {
            try {
                $p = & py $v -c "import sys; print(sys.executable)" 2>$null
                if ($LASTEXITCODE -eq 0 -and $p) { $candidates += $p.Trim() }
            } catch {}
        }
    }

    if (Test-Path "D:\anaconda\python.exe") { $candidates += "D:\anaconda\python.exe" }

    foreach ($cand in $candidates) {
        if (Test-ValidPython $cand) {
            return $cand
        }
    }
    return $null
}

function Ensure-EmbeddedPip {
    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    & $EmbedPyExe -m pip --version >$null 2>&1
    $hasPip = ($LASTEXITCODE -eq 0)
    $ErrorActionPreference = $prevEap

    if (-not $hasPip) {
        $getPipLocal = Join-Path $OfflinePyDir "get-pip.py"
        $getPipTemp = Join-Path $RuntimePyDir "get-pip.py"
        if (Test-Path $getPipLocal) {
            Copy-Item $getPipLocal $getPipTemp -Force
        } else {
            Write-Host "[Python] Descargando get-pip.py..." -ForegroundColor Yellow
            Invoke-WebRequest -Uri $GetPipUrl -OutFile $getPipTemp -UseBasicParsing
        }

        if ((Test-Path $OfflineWheels) -and (Get-ChildItem $OfflineWheels -Filter "*.whl" -ErrorAction SilentlyContinue)) {
            Write-Host "[Python] Instalando pip desde offline_repo\wheels..." -ForegroundColor Cyan
            & $EmbedPyExe $getPipTemp --no-index --find-links="$OfflineWheels" --no-warn-script-location
        } else {
            Write-Host "[Python] Instalando pip..." -ForegroundColor Cyan
            & $EmbedPyExe $getPipTemp --no-warn-script-location
        }
        Remove-Item $getPipTemp -Force -ErrorAction SilentlyContinue
    }
}

function Install-EmbeddedPython {
    Write-Host "[Python] Preparando Python $PythonVersion embebido (aislado en runtime\python)..." -ForegroundColor Cyan
    New-Item -ItemType Directory -Force -Path $RuntimePyDir | Out-Null

    $zipPath = $null
    if (Test-Path $OfflinePyDir) {
        $localZip = Get-ChildItem -Path $OfflinePyDir -Filter "python-*-embed-amd64.zip" -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($localZip) {
            $zipPath = $localZip.FullName
            Write-Host "[Python] Usando paquete embebido offline: $($localZip.Name)" -ForegroundColor Green
        }
    }

    if (-not $zipPath) {
        $zipPath = Join-Path $RuntimePyDir $EmbedZipName
        if (-not (Test-Path $zipPath)) {
            Write-Host "[Python] Descargando Python $PythonVersion embebido oficial desde python.org..." -ForegroundColor Yellow
            Invoke-WebRequest -Uri $EmbedZipUrl -OutFile $zipPath -UseBasicParsing
        }
    }

    Expand-Archive -Path $zipPath -DestinationPath $RuntimePyDir -Force
    if ($zipPath -like "$RuntimePyDir*") {
        Remove-Item $zipPath -Force -ErrorAction SilentlyContinue
    }

    # Configurar python312._pth para habilitar site-packages y src/
    $pthFile = Get-ChildItem -Path $RuntimePyDir -Filter "python*._pth" | Select-Object -First 1
    if ($pthFile) {
        $lines = Get-Content $pthFile.FullName
        $newLines = @()
        $hasSrc = $false
        $hasSite = $false
        foreach ($line in $lines) {
            if ($line -match '^\s*#\s*import\s+site') {
                $newLines += "import site"
                $hasSite = $true
            } elseif ($line -match '^\s*import\s+site') {
                $newLines += $line
                $hasSite = $true
            } else {
                if ($line -eq "..\..\src") { $hasSrc = $true }
                $newLines += $line
            }
        }
        if (-not $hasSrc) { $newLines += "..\..\src" }
        if (-not $hasSite) { $newLines += "import site" }
        Set-Content -Path $pthFile.FullName -Value $newLines -Encoding ASCII
    }

    Ensure-EmbeddedPip

    if (-not (Test-ValidPython $EmbedPyExe)) {
        throw "No se pudo inicializar Python embebido en $EmbedPyExe"
    }
    return $EmbedPyExe
}

$SelectedPy = $null
if (Test-ValidPython $EmbedPyExe) {
    $SelectedPy = $EmbedPyExe
    Ensure-EmbeddedPip
} elseif (-not $ForceEmbed) {
    $SelectedPy = Find-SystemPython
}

if (-not $SelectedPy) {
    $SelectedPy = Install-EmbeddedPython
}

if ($InstallDeps) {
    if (-not (Test-Path $ReqFile)) {
        throw "No se encontro requirements.txt en $ProjectRoot"
    }
    if ((Test-Path $OfflineWheels) -and (Get-ChildItem $OfflineWheels -Filter "*.whl" -ErrorAction SilentlyContinue)) {
        Write-Host "[Dependencias] Instalando paquetes 100% offline desde offline_repo\wheels..." -ForegroundColor Cyan
        & $SelectedPy -m pip install --no-index --find-links="$OfflineWheels" -r $ReqFile --no-warn-script-location
    } else {
        Write-Host "[Dependencias] Instalando paquetes desde PyPI (requirements.txt)..." -ForegroundColor Cyan
        & $SelectedPy -m pip install --upgrade pip --no-warn-script-location
        & $SelectedPy -m pip install -r $ReqFile --no-warn-script-location
    }
    if ($LASTEXITCODE -ne 0) {
        throw "Fallo la instalacion de dependencias Python."
    }
}

Write-Output "PYTHON_EXE=$SelectedPy"
