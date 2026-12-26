# EYES WIDE no PC: abre o app em http://localhost:8000 (sem o aviso de "aberto como arquivo").
# Usa só o que já vem no Windows. Deixe esta janela aberta enquanto usa o app; para sair, feche a janela.
$porta = 8000
$pasta = Split-Path -Parent $MyInvocation.MyCommand.Path
# o app pode estar nesta pasta (cópia solta) ou no lugar dele no projeto (build\app)
$projeto = Join-Path (Split-Path -Parent $pasta) (Join-Path 'build' 'app')
$pagina = Get-ChildItem -LiteralPath $pasta -Filter '*.html' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $pagina) { $pagina = Get-Item -LiteralPath (Join-Path $projeto 'eyes-wide-app.html') -ErrorAction SilentlyContinue }
if (-not $pagina) { Write-Host 'Não encontrei o arquivo .html do EYES WIDE nesta pasta nem em build\app.' -ForegroundColor Red; Read-Host 'Enter para fechar'; exit 1 }
$pasta = $pagina.DirectoryName
$tipos = @{ '.html' = 'text/html; charset=utf-8'; '.js' = 'text/javascript'; '.css' = 'text/css'; '.json' = 'application/json'; '.png' = 'image/png'; '.svg' = 'image/svg+xml'; '.ico' = 'image/x-icon' }
$l = New-Object System.Net.HttpListener
$l.Prefixes.Add("http://localhost:$porta/")
try { $l.Start() } catch {
  Write-Host "A porta $porta já está em uso: o EYES WIDE provavelmente já está aberto em outra janela." -ForegroundColor Yellow
  Start-Process "http://localhost:$porta/"
  Read-Host 'Enter para fechar'; exit 0
}
Write-Host ''
Write-Host '  EYES WIDE rodando em http://localhost:8000' -ForegroundColor Green
Write-Host '  Deixe esta janela aberta enquanto usa o app. Para sair, feche a janela.'
Write-Host ''
Start-Process "http://localhost:$porta/"
while ($l.IsListening) {
  try { $c = $l.GetContext() } catch { break }
  try {
    $rel = [Uri]::UnescapeDataString($c.Request.Url.AbsolutePath).TrimStart('/')
    if ($rel -eq '') { $arq = $pagina.FullName } else { $arq = Join-Path $pasta $rel }
    $cheio = [IO.Path]::GetFullPath($arq)
    if ($cheio.StartsWith($pasta, [StringComparison]::OrdinalIgnoreCase) -and (Test-Path -LiteralPath $cheio -PathType Leaf)) {
      $b = [IO.File]::ReadAllBytes($cheio); $ext = [IO.Path]::GetExtension($cheio).ToLower()
      if ($tipos.ContainsKey($ext)) { $c.Response.ContentType = $tipos[$ext] } else { $c.Response.ContentType = 'application/octet-stream' }
      $c.Response.Headers.Add('Cache-Control', 'no-cache')
      $c.Response.ContentLength64 = $b.Length; $c.Response.OutputStream.Write($b, 0, $b.Length)
    } else { $c.Response.StatusCode = 404 }
  } catch { } finally { $c.Response.Close() }
}
