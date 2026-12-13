param([string]$OutputPath = (Join-Path $PSScriptRoot "Cinenauta.exe"))

$compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if (!(Test-Path -LiteralPath $compiler)) {
    throw 'O compilador do .NET Framework para Windows 64 bits não foi encontrado.'
}

$icon = Join-Path $PSScriptRoot 'interface\cinenauta.ico'
$source = Join-Path $PSScriptRoot 'launcher.cs'
$launcher = [System.IO.Path]::GetFullPath($OutputPath)
& $compiler /nologo /target:winexe /reference:System.Windows.Forms.dll "/win32icon:$icon" "/out:$launcher" $source
if ($LASTEXITCODE -ne 0) {
    throw 'Não foi possível gerar o Cinenauta.exe.'
}
