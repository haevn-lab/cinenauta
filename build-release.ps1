$ErrorActionPreference = "Stop"

$dist = Join-Path $PSScriptRoot 'dist'
$archive = Join-Path $dist 'Cinenauta-Windows-preview.zip'
$staging = Join-Path $dist ('package-' + [Guid]::NewGuid().ToString('N'))
[void][System.IO.Directory]::CreateDirectory($staging)

$files = @(
    'Abrir IPTV.cmd', 'LICENSE', 'README.md', 'README.en.md', 'SECURITY.md', 'requirements.txt',
    'cinenauta.py', 'catalog_metadata.py', 'm3u.py', 'player.py', 'testar_xtream.py',
    'tmdb_catalog.py', 'video_overlay.py', 'watch_history.py', 'xtream.py', 'xtream_profile.py',
    'interface/app.js', 'interface/index.html', 'interface/style.css', 'interface/video-overlay.js', 'interface/locales.js',
    'interface/cinenauta.ico', 'interface/cinenauta-mark.png', 'interface/home.jpg',
    'interface/tmdb-logo.png', 'interface/icons/LICENSE',
    'assets/github-cinenauta.png', 'assets/github-primeiro-acesso.png'
)
$icons = Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'interface/icons') -File -Filter '*.svg'
$files += @($icons | ForEach-Object { 'interface/icons/' + $_.Name })

try {
    foreach ($file in $files) {
        $destination = Join-Path $staging $file
        [void][System.IO.Directory]::CreateDirectory((Split-Path -Parent $destination))
        Copy-Item -LiteralPath (Join-Path $PSScriptRoot $file) -Destination $destination
    }

    & (Join-Path $PSScriptRoot 'build-launcher.ps1') -OutputPath (Join-Path $staging 'Cinenauta.exe')
    Compress-Archive -Path (Join-Path $staging '*') -DestinationPath $archive -Force
    Write-Output $archive
}
finally {
    $resolvedDist = (Resolve-Path -LiteralPath $dist).Path
    $resolvedStaging = (Resolve-Path -LiteralPath $staging).Path
    if ((Split-Path -Parent $resolvedStaging) -eq $resolvedDist) {
        Remove-Item -LiteralPath $resolvedStaging -Recurse -Force
    }
}
