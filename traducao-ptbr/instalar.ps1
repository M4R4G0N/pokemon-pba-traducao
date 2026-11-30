# Instalador Windows da tradução PT-BR — não precisa instalar nada.
param([string]$Jogo)
$ErrorActionPreference = 'Stop'
$aqui = $PSScriptRoot
$env:PYTHONIOENCODING = 'utf-8'
[Console]::OutputEncoding = [Text.Encoding]::UTF8

function Achar-Jogo {
    # pasta do mod dentro/ao lado da pasta do jogo?
    foreach ($p in @((Split-Path $aqui -Parent), $aqui)) {
        if (Get-ChildItem -LiteralPath $p -Filter *.pck -ErrorAction SilentlyContinue) { return $p }
    }
    Add-Type -AssemblyName System.Windows.Forms
    $d = New-Object System.Windows.Forms.FolderBrowserDialog
    $d.Description = 'Escolha a pasta do jogo ORIGINAL (onde estão PokemonBattleAdvanced.exe e o .pck)'
    if ($d.ShowDialog() -eq 'OK') { return $d.SelectedPath }
    return (Read-Host 'Cole o caminho da pasta do jogo').Trim('"')
}

function Achar-Python {
    $local = Join-Path $aqui 'python\python.exe'
    if (Test-Path $local) { return ,@($local) }
    foreach ($c in @(@('py', '-3'), @('python'))) {
        try {
            & $c[0] @($c[1..9] | Where-Object { $_ }) -c 'import compression.zstd' 2>$null
            if ($LASTEXITCODE -eq 0) { return ,$c }
        } catch {}
    }
    # baixa o Python portátil oficial (só para esta pasta)
    $url = 'https://www.python.org/ftp/python/3.14.0/python-3.14.0-embed-amd64.zip'
    $hash = '8D4D3590C10449D78AA4375F534E6D5F3027D67FDC362DD1A882279DB6F90FDF'
    $zip = Join-Path $aqui 'python.zip'
    Write-Host 'Baixando o Python portátil (cerca de 10 MB)...'
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    Invoke-WebRequest -Uri $url -OutFile $zip -UseBasicParsing
    if ((Get-FileHash $zip -Algorithm SHA256).Hash -ne $hash) { Remove-Item $zip; throw 'O download do Python veio corrompido. Tente de novo.' }
    Expand-Archive -LiteralPath $zip -DestinationPath (Join-Path $aqui 'python') -Force
    Remove-Item $zip
    return ,@($local)
}

try {
    if (-not $Jogo) { $Jogo = Achar-Jogo }
    if (-not $Jogo) { throw 'Nenhuma pasta escolhida.' }
    $py = Achar-Python
    $extra = @($py | Select-Object -Skip 1)
    & $py[0] @extra (Join-Path $aqui 'aplicar.py') $Jogo
    if ($LASTEXITCODE -ne 0) { throw 'A tradução não foi aplicada (veja a mensagem acima).' }
    Write-Host ''
    Write-Host 'Abra o PokemonBattleAdvanced.exe que está na pasta nova "-PTBR".' -ForegroundColor Green
} catch {
    Write-Host ''
    Write-Host ('ERRO: ' + $_.Exception.Message) -ForegroundColor Red
}
Read-Host 'Aperte Enter para fechar'
