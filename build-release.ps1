param(
    [string]$BuildPython = 'python'
)

$ErrorActionPreference = "Stop"

$dist = Join-Path $PSScriptRoot 'dist'
$cache = Join-Path $dist 'installer-deps'
$staging = Join-Path $dist ('installer-' + [Guid]::NewGuid().ToString('N'))
$payload = Join-Path $staging 'app'
[void][System.IO.Directory]::CreateDirectory($cache)
[void][System.IO.Directory]::CreateDirectory($staging)

function Get-DistributionFile {
    param([string]$Name, [string]$Url, [string]$Sha256, [string]$Publisher)

    $destination = Join-Path $cache $Name
    $exists = Test-Path -LiteralPath $destination -PathType Leaf
    if (!$exists -or ($Sha256 -and (Get-FileHash -LiteralPath $destination).Hash -ne $Sha256)) {
        $download = Join-Path $staging $Name
        & curl.exe --fail --silent --show-error --location --retry 2 --proto '=https' --output $download $Url
        if ($LASTEXITCODE -ne 0) { throw "Falha no download de $Name." }
        if ($Sha256 -and (Get-FileHash -LiteralPath $download).Hash -ne $Sha256) { throw "Hash inválido para $Name." }
        Move-Item -LiteralPath $download -Destination $destination -Force
    }
    if ($Publisher) {
        $signature = Get-AuthenticodeSignature -LiteralPath $destination
        if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.GetNameInfo('SimpleName', $false) -ne $Publisher) {
            throw "Assinatura inválida para $Name."
        }
    }
    return $destination
}

$files = @(
    'LICENSE', 'README.md', 'README.en.md', 'SECURITY.md',
    'cinenauta.py', 'catalog_metadata.py', 'm3u.py', 'player.py', 'testar_xtream.py',
    'tmdb_catalog.py', 'video_overlay.py', 'watch_history.py', 'windows_update.py', 'xtream.py', 'xtream_profile.py',
    'interface/app.js', 'interface/index.html', 'interface/style.css', 'interface/video-overlay.js', 'interface/locales.js',
    'interface/cinenauta.ico', 'interface/cinenauta-mark.png', 'interface/home.jpg',
    'interface/tmdb-logo.png', 'interface/icons/LICENSE',
    'assets/github-cinenauta.png', 'assets/github-primeiro-acesso.png',
    'installer/THIRD-PARTY.md'
)
$icons = Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'interface/icons') -File -Filter '*.svg'
$files += @($icons | ForEach-Object { 'interface/icons/' + $_.Name })

try {
    $versionMatch = Select-String -LiteralPath (Join-Path $PSScriptRoot 'cinenauta.py') -Pattern '^VERSION = "([0-9]+\.[0-9]+\.[0-9]+)"$'
    if (!$versionMatch) { throw 'A versão do Cinenauta não foi encontrada.' }
    $version = $versionMatch.Matches[0].Groups[1].Value
    & $BuildPython -c "import struct, sys; sys.exit(sys.version_info[:2] != (3, 14) or struct.calcsize('P') != 8)"
    if ($LASTEXITCODE -ne 0) { throw 'A compilação exige Python 3.14 x64.' }

    foreach ($file in $files) {
        $destination = Join-Path $payload $file
        [void][System.IO.Directory]::CreateDirectory((Split-Path -Parent $destination))
        Copy-Item -LiteralPath (Join-Path $PSScriptRoot $file) -Destination $destination
    }

    $pythonZip = Get-DistributionFile -Name 'python-3.14.11-embed-amd64.zip' `
        -Url 'https://www.python.org/ftp/python/3.14.11/python-3.14.11-embed-amd64.zip' `
        -Sha256 '52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964'
    $vlcZip = Get-DistributionFile -Name 'vlc-3.0.24-win64.zip' `
        -Url 'https://download.videolan.org/videolan/vlc/3.0.24/win64/vlc-3.0.24-win64.zip' `
        -Sha256 'fcf30850371ad10c9373cc4f0f4501e7dee49e3e9ae9f20c72fb2661a1ca6323'
    $vlcSource = Get-DistributionFile -Name 'vlc-3.0.24.tar.xz' `
        -Url 'https://download.videolan.org/videolan/vlc/3.0.24/vlc-3.0.24.tar.xz' `
        -Sha256 'e7cab503d1d7d5849b89d2cf0e1ee60d0ef6d012407791b644b9cfc0cc225fdf'
    $webView = Get-DistributionFile -Name 'MicrosoftEdgeWebview2Setup.exe' `
        -Url 'https://go.microsoft.com/fwlink/p/?LinkId=2124703' -Publisher 'Microsoft Corporation'

    $pythonRuntime = Join-Path $payload 'runtime/python'
    Expand-Archive -LiteralPath $pythonZip -DestinationPath $pythonRuntime
    @('python314.zip', '.', '..\..', 'import site') |
        Set-Content -LiteralPath (Join-Path $pythonRuntime 'python314._pth') -Encoding Ascii
    $lock = Join-Path $PSScriptRoot 'installer/requirements-windows.lock'
    $pipCache = Join-Path $cache 'pip'
    $tempDirectory = Join-Path $staging 'tmp'
    [void][System.IO.Directory]::CreateDirectory($tempDirectory)
    $previousTemp, $previousTmp = $env:TEMP, $env:TMP
    try {
        $env:TEMP = $env:TMP = $tempDirectory
        & $BuildPython -m pip --disable-pip-version-check --cache-dir $pipCache install --require-hashes --no-compile --target $pythonRuntime -r $lock
        if ($LASTEXITCODE -ne 0) { throw 'Não foi possível instalar os pacotes Python do Cinenauta.' }
    }
    finally {
        $env:TEMP, $env:TMP = $previousTemp, $previousTmp
    }

    $vlcExtract = Join-Path $staging 'vlc'
    Expand-Archive -LiteralPath $vlcZip -DestinationPath $vlcExtract
    Move-Item -LiteralPath (Join-Path $vlcExtract 'vlc-3.0.24') -Destination (Join-Path $payload 'runtime/vlc')
    & (Join-Path $pythonRuntime 'python.exe') -B -c "import cinenauta; from PIL import Image; import clr_loader"
    if ($LASTEXITCODE -ne 0) { throw 'O ambiente Python empacotado não conseguiu carregar o Cinenauta.' }

    & (Join-Path $PSScriptRoot 'build-launcher.ps1') -OutputPath (Join-Path $payload 'Cinenauta.exe')
    $compilerFolder = Join-Path $cache 'inno'
    $compiler = Join-Path $compilerFolder 'ISCC.exe'
    if (!(Test-Path -LiteralPath $compiler)) {
        $compilerSetup = Get-DistributionFile -Name 'innosetup-6.7.3.exe' `
            -Url 'https://github.com/jrsoftware/issrc/releases/download/is-6_7_3/innosetup-6.7.3.exe' `
            -Sha256 '9c73c3bae7ed48d44112a0f48e66742c00090bdb5bef71d9d3c056c66e97b732'
        $arguments = @('/PORTABLE=1', '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', ('/DIR="' + $compilerFolder + '"'))
        $setup = Start-Process -FilePath $compilerSetup -ArgumentList $arguments -PassThru -Wait -WindowStyle Hidden
        if ($setup.ExitCode -ne 0 -or !(Test-Path -LiteralPath $compiler)) { throw 'Não foi possível preparar o compilador do instalador.' }
    }
    & $compiler '/Qp' "/DAppVersion=$version" "/DOutputDirectory=$staging" "/DPayload=$payload" `
        "/DWebViewBootstrapper=$webView" (Join-Path $PSScriptRoot 'installer/windows.iss')
    if ($LASTEXITCODE -ne 0) { throw 'Não foi possível gerar o instalador.' }

    $setupName = "Cinenauta-v$version-Windows-Setup.exe"
    Copy-Item -LiteralPath $vlcSource -Destination (Join-Path $dist 'vlc-3.0.24.tar.xz') -Force
    Move-Item -LiteralPath (Join-Path $staging $setupName) -Destination (Join-Path $dist $setupName) -Force
    Write-Output (Join-Path $dist $setupName)
}
finally {
    $resolvedDist = (Resolve-Path -LiteralPath $dist).Path
    $resolvedStaging = (Resolve-Path -LiteralPath $staging).Path
    if ((Split-Path -Parent $resolvedStaging) -eq $resolvedDist) {
        Remove-Item -LiteralPath $resolvedStaging -Recurse -Force
    }
}
