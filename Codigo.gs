/**
 * EYES WIDE (painel Termômetro) — leitura ao vivo da planilha "Finanças – Termômetro".
 * A PLANILHA É SÓ LIDA: este script só usa getValues() nela. Não escreve, não apaga, não formata nada.
 * A única gravação é a preferência de tema (claro/escuro), nas propriedades da SUA conta Google
 * (PropertiesService.getUserProperties), porque o iPhone apaga o armazenamento do navegador ao fechar o app.
 *
 * Meta de economia (opcional): crie uma aba "Configuracoes" com as colunas Parâmetro | Valor e as linhas
 *   Meta de economia (%)      | 20
 *   Faixa ideal máxima (%)    | 30
 * Sem essa aba, o painel usa o padrão do método: 20% e faixa 20–30%.
 *
 * Apelidos de cartão (opcional): na aba "Cartoes", uma coluna "Apelidos" com os outros nomes do cartão,
 * separados por vírgula (ex.: Caixa → "caixa economica, cef"). Compra com nome que não bate com nenhum
 * cartão nem apelido aparece no painel como "Cartão não reconhecido".
 *
 * Instalação (uma vez):
 *  1. Na planilha: Extensões → Apps Script.
 *  2. Cole este arquivo em Código.gs (substitua o conteúdo).
 *  3. Arquivo → + → HTML, nome: painel  → cole o conteúdo de painel-termometro.html.
 *  4. Implantar → Nova implantação → tipo "App da Web"
 *       Executar como: Eu   ·   Quem pode acessar: Somente eu
 *  5. Autorize, abra o link no Safari do iPhone (logado na mesma conta Google)
 *     e use Compartilhar → Adicionar à Tela de Início.
 *
 * @OnlyCurrentDoc
 */

const ABAS = { fixos: 'Fixos', lancamentos: 'Lancamentos', cartoes: 'Cartoes', conciliacoes: 'Conciliacoes', config: 'Configuracoes' };
const PREFS = { tema: ['light', 'dark'] };   // únicas preferências que o painel pode gravar

// cabeçalho da planilha (sem acento, minúsculo) → campo do bloco DADOS
const MAPA = {
  'id': 'id', 'data': 'data', 'descricao': 'descricao', 'valor': 'valor', 'sinal': 'sinal',
  'categoria': 'categoria', 'subcategoria': 'subcategoria', 'natureza': 'natureza', 'cartao': 'cartao',
  'parcela': 'parcela', 'total parcelas': 'totalParcelas', 'vencimento fatura': 'vencimentoFatura',
  'registrado em': 'registradoEm', 'origem': 'origem', 'observacao': 'observacao', 'valor assinado': 'valorAssinado',
  'tags': 'tags',
  'valor variavel': 'valorVariavel', 'tolerancia %': 'tolerancia', 'tolerancia': 'tolerancia',
  'dia da cobranca': 'diaCobranca', 'inicio': 'inicio', 'fim': 'fim', 'ativo': 'ativo',
  'nome': 'nome', 'fechamento': 'fechamento', 'fechamento fevereiro': 'fechamentoFevereiro', 'vencimento': 'vencimento',
  'apelidos': 'apelidos', 'apelido': 'apelidos',
  'tipo': 'tipo', 'referencia': 'referencia', 'valor calculado': 'valorCalculado', 'valor real': 'valorReal', 'diferenca': 'diferenca'
};

const INI = '/* ===== DADOS-TERMOMETRO-INICIO ===== */';
const FIM = '/* ===== DADOS-TERMOMETRO-FIM ===== */';

function doGet() {
  // getRawContent devolve o arquivo cru. createHtmlOutputFromFile().getContent() remove
  // comentários /* */, e com eles os marcadores do bloco DADOS.
  const html = HtmlService.createTemplateFromFile('painel').getRawContent();
  const json = JSON.stringify(getDados()).replace(/</g, '\\u003c').replace(/[\u2028\u2029]/g, ' ');
  return HtmlService.createHtmlOutput(injetaDados_(html, json))
    .setTitle('EYES WIDE')
    .addMetaTag('viewport', 'width=device-width, initial-scale=1, viewport-fit=cover');
}

/** Troca o bloco de dados do arquivo pelos dados lidos agora da planilha. */
function injetaDados_(html, json) {
  const novo = '\nconst DADOS = ' + json + ';\n';
  const a = html.indexOf(INI), b = html.indexOf(FIM);
  if (a >= 0 && b > a) return html.slice(0, a + INI.length) + novo + html.slice(b);
  // plano B, sem depender de comentários: de "const DADOS" até o fim do primeiro <script>
  const c = html.indexOf('const DADOS');
  const d = c >= 0 ? html.indexOf('</script>', c) : -1;
  if (c < 0 || d < 0) throw new Error('Bloco "const DADOS" não encontrado no arquivo painel.html');
  return html.slice(0, c) + novo + html.slice(d);
}

/** Chamado pelo botão "Atualizar" do painel (google.script.run.getDados). */
function getDados() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const tz = ss.getSpreadsheetTimeZone();
  const agora = new Date();
  const fixos = ler_(ss, ABAS.fixos, tz).map(function (f) {
    // "Tolerância %" formatada como porcentagem chega como 0,02 → vira 2
    if (typeof f.tolerancia === 'number' && f.tolerancia > 0 && f.tolerancia < 1) f.tolerancia = f.tolerancia * 100;
    return f;
  });
  return {
    meta: {
      planilha: ss.getName(),
      geradoEm: Utilities.formatDate(agora, tz, "dd/MM/yyyy 'às' HH:mm"),
      dataReferencia: Utilities.formatDate(agora, tz, 'dd/MM/yyyy'),
      origem: 'apps-script',
      prefs: { tema: PropertiesService.getUserProperties().getProperty('termometro.tema') }
    },
    config: lerConfig_(ss),
    cartoes: ler_(ss, ABAS.cartoes, tz),
    fixos: fixos,
    lancamentos: ler_(ss, ABAS.lancamentos, tz),
    conciliacoes: ler_(ss, ABAS.conciliacoes, tz)
  };
}

/** Chamado pelo painel ao trocar claro/escuro. Grava só na conta do usuário, nunca na planilha. */
function salvarPreferencia(chave, valor) {
  if (!PREFS[chave] || PREFS[chave].indexOf(valor) < 0) throw new Error('Preferência inválida');
  PropertiesService.getUserProperties().setProperty('termometro.' + chave, valor);
  return true;
}

/** Aba opcional "Configuracoes" (Parâmetro | Valor). Sem a aba, devolve {} e o painel usa o padrão. */
function lerConfig_(ss) {
  const sh = ss.getSheetByName(ABAS.config);
  if (!sh) return {};
  const chaves = { 'meta de economia (%)': 'metaEconomia', 'meta de economia': 'metaEconomia',
                   'faixa ideal maxima (%)': 'faixaMaxima', 'faixa ideal maxima': 'faixaMaxima' };
  const out = {};
  sh.getDataRange().getValues().slice(1).forEach(function (r) {
    const k = chaves[norm_(r[0])];
    if (k && r[1] !== '' && r[1] !== null) out[k] = r[1];
  });
  return out;
}

function ler_(ss, nome, tz) {
  const sh = ss.getSheetByName(nome);
  if (!sh) throw new Error('Aba não encontrada: "' + nome + '"');
  const v = sh.getDataRange().getValues();
  if (v.length < 2) return [];
  const cab = v[0].map(function (h) { return MAPA[norm_(h)] || null; });
  return v.slice(1)
    .filter(function (r) { return r.some(function (c) { return c !== '' && c !== null; }); })
    .map(function (r) {
      const o = {};
      cab.forEach(function (k, i) {
        if (!k) return;
        let c = r[i];
        if (c instanceof Date) c = Utilities.formatDate(c, tz, 'dd/MM/yyyy');
        o[k] = c;
      });
      return o;
    });
}

function norm_(s) {
  return String(s).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/\s+/g, ' ').trim();
}
