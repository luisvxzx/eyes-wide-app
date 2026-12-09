/**
 * DEMONSTRAÇÃO do painel de finanças.
 * Este projeto NÃO lê planilha nenhuma, não grava nada e não fala com o Muse.
 * Os dados são os fictícios que já vêm dentro do arquivo "painel".
 *
 * Instalação (uma vez), num projeto SEPARADO do da planilha real:
 *  1. script.google.com → Novo projeto → nomeie "Painel – Demonstração".
 *  2. Cole este arquivo em Código.gs (substitua o conteúdo).
 *  3. Arquivo → + → HTML, nome: painel → cole o conteúdo de painel-demo.html.
 *  4. Implantar → Nova implantação → tipo "App da Web"
 *       Executar como: Eu   ·   Quem pode acessar: Qualquer pessoa
 *  5. Mande o link. Quem abrir não precisa de conta Google e não vê nada seu.
 *
 * @OnlyCurrentDoc
 */

function doGet() {
  return HtmlService.createHtmlOutput(HtmlService.createTemplateFromFile('painel').getRawContent())
    .setTitle('EYES WIDE – Demonstração')
    .addMetaTag('viewport', 'width=device-width, initial-scale=1, viewport-fit=cover');
}

/** Botão "Atualizar": devolve os mesmos dados fictícios que estão no arquivo. */
function getDados() {
  const html = HtmlService.createTemplateFromFile('painel').getRawContent();
  const a = html.indexOf('const DADOS = '), b = html.indexOf('/* ===== DADOS-TERMOMETRO-FIM ===== */');
  if (a < 0 || b < a) throw new Error('Dados de demonstração não encontrados no arquivo painel');
  return JSON.parse(html.slice(a + 'const DADOS = '.length, b).trim().replace(/;$/, ''));
}

/** Na demonstração o tema não é gravado em conta nenhuma: fica só no navegador de quem abriu. */
function salvarPreferencia() { return true; }
