# Instalador do SOTN Online Nightmare para Windows (chamado por instalar.bat).
# Confere o SHA256 do pacote com o SHA256SUMS.txt ao lado ANTES de executar qualquer coisa dele,
# extrai só o Python do pacote para uma pasta temporária e roda o instalador com ele.
# (Arquivo em UTF-8 com BOM, para o Windows PowerShell 5 ler os acentos.)
param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Resto)
$ErrorActionPreference = 'Stop'

function Falha([string]$Mensagem) {
    Write-Host "ERRO: $Mensagem" -ForegroundColor Red
    exit 2
}

$aqui = Split-Path -Parent $MyInvocation.MyCommand.Path
$pacotes = @(Get-ChildItem -LiteralPath $aqui -Filter 'SOTN-Nightmare-*-windows.zip' -File)
if ($pacotes.Count -eq 0) { Falha "não encontrei o pacote SOTN-Nightmare-<versão>-windows.zip em $aqui." }
if ($pacotes.Count -gt 1) { Falha "há $($pacotes.Count) pacotes nesta pasta: deixe só o da versão que quer instalar." }
$pacote = $pacotes[0]

$somas = Join-Path $aqui 'SHA256SUMS.txt'
if (-not (Test-Path -LiteralPath $somas)) { Falha 'falta o SHA256SUMS.txt ao lado do pacote.' }
$esperado = $null
foreach ($linha in Get-Content -LiteralPath $somas) {
    if ($linha.Trim() -match '^([0-9a-fA-F]{64})\s+\*?(.+?)\s*$' -and $Matches[2] -eq $pacote.Name) {
        $esperado = $Matches[1].ToLower()
    }
}
if (-not $esperado) { Falha "o SHA256SUMS.txt não lista $($pacote.Name)." }

Write-Host "Conferindo $($pacote.Name)..."
$real = (Get-FileHash -Algorithm SHA256 -LiteralPath $pacote.FullName).Hash.ToLower()
if ($real -ne $esperado) { Falha "o pacote $($pacote.Name) está corrompido ou incompleto (o SHA256 não confere). Baixe-o de novo. Nada foi instalado." }

$tmp = Join-Path ([IO.Path]::GetTempPath()) ('sotn-nightmare-' + [guid]::NewGuid().ToString('N'))
$tmpFull = [IO.Path]::GetFullPath($tmp) + [IO.Path]::DirectorySeparatorChar
$instalador = 'app/installer/nightmare/nightmare_install.py'
$codigo = 1
try {
    New-Item -ItemType Directory -Path $tmp | Out-Null
    Add-Type -AssemblyName System.IO.Compression
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $zip = [IO.Compression.ZipFile]::OpenRead($pacote.FullName)
    try {
        foreach ($e in $zip.Entries) {
            $nome = $e.FullName
            if ($nome.EndsWith('/')) { continue }
            if (-not ($nome.StartsWith('python/') -or $nome -eq $instalador)) { continue }
            $alvo = [IO.Path]::GetFullPath((Join-Path $tmp $nome))
            if (-not $alvo.StartsWith($tmpFull, [StringComparison]::OrdinalIgnoreCase)) { Falha "caminho inválido no pacote: $nome" }
            New-Item -ItemType Directory -Force -Path (Split-Path -Parent $alvo) | Out-Null
            [IO.Compression.ZipFileExtensions]::ExtractToFile($e, $alvo, $true)
        }
    } finally {
        $zip.Dispose()
    }
    $python = Join-Path $tmp 'python\python.exe'
    if (-not (Test-Path -LiteralPath $python)) { Falha 'o pacote não traz o Python para Windows (python\python.exe).' }
    & $python -I (Join-Path $tmp ($instalador -replace '/', '\')) instalar --pacote $pacote.FullName @Resto
    $codigo = $LASTEXITCODE
} finally {
    Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue
}
exit $codigo
