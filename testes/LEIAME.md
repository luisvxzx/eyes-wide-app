# Testes do Painel Termômetro

Rode depois de **qualquer** alteração no painel, a partir da raiz do projeto:

    python3 testes/rodar.py painel-termometro.html

Saída esperada: `203/203 testes passaram`. Capturas de cada aba ficam em `saida/` para você conferir o visual.
O teste procura o `Codigo.gs` na mesma pasta do painel.

Mexeu só no cálculo (`build/motor.js`)? `node testes/motor.js` confere as regras principais em menos de um segundo, sem navegador. A suíte completa continua valendo antes de publicar.

## O que os testes travam
- **Cálculos**: números conferidos à mão (performance, fatura, corte do cartão, alerta 80%, saldo) e o `golden.json`, que guarda todos os números do motor. Mudou 1 centavo, falha.
- **Contrato do arquivo**: um bloco DADOS só, nada de rede.
- **Funcionamento**: abas, filtros, saldos, simulação (adicionar, persistir, remover, não tocar nos dados), atualização pelo Apps Script.
- **Celular**: sem rolagem lateral em 440px (16 Pro Max) e 375px (SE), toques ≥ 44px, campos ≥ 16px.

## O que você pode mudar à vontade
Cores, fontes, tamanhos, espaçamentos, ícones, textos, ordem dos cards, animações.

## O que a interface NÃO pode perder (os testes usam)
| Elemento | Para quê |
|---|---|
| `nav.tabs button[data-tab=saldos|totais|simulacao|cartao|mais]` | barra de abas |
| `section#tab-<nome>` com classe `on` na aba ativa | troca de aba |
| `[data-go=performance|economias|mov|sobre|mais]` | menu Mais e voltar |
| `[data-tm]`, `[data-mc]`, `[data-sv]`, `[data-sm]`, `[data-fc]`, `[data-mm]` | seletores de mês e filtros |
| `.dia`, `.dia.hoje`, `.hz .col`, `.cel[data-i][data-d]` | saldos |
| `#sim-form`, `[data-g]` + `[data-v]`, `[data-st]`, `#sf-desc`, `#sf-valor`, `#sf-add`, `#sf-prev`, `#sim-out`, `.sim-it`, `[data-rm]`, `.obs li` | simulação |
| `#alerta` com classe `warn`/`crit`, `#th-pct`, `#hd-sub`, `#btn-ref`, `#cc`, `#f-q` | cabeçalho, alerta, cartão, busca |
| `[data-ewentenda]`, `#ew-entenda`, `[data-ewt]`, `#ew-ent-res` | app: "Entenda este número" |
| `#ew-cd-ban`, `#ew-cd`, `[data-ewcd]`, `[data-ewcdi]`, `#ew-cd-pe` | app: "Colocar em dia" |
| `.ew-catl`, `#ew-cfolha`, `[data-ewcat]`, `#ew-cbusca`, `#ew-cnova`, `#tab-categorias [data-ewcg]`, `#tab-gastoscat [data-ewgc]`/`[data-ewgp]` | app: categorias |

Se uma mudança de UI precisar renomear algum desses, atualize o teste junto, de propósito.

## Quando um cálculo mudar DE PROPÓSITO
    python3 testes/rodar.py painel-termometro.html --golden
Regrava o golden. Só faça isso depois de conferir que o número novo está certo. Fora isso, golden falhando = bug.

## Rodar só alguns testes (para depurar)
    python3 testes/rodar.py painel-termometro.html "--so=Colocar em dia|categorias"
Roda só os testes cujo nome contém um dos trechos (separados por `|`). A entrega roda sempre a suíte inteira.

## Em partes, ao mesmo tempo
    python3 testes/rodar.py painel-termometro.html --parte=1/5
Roda uma de 5 partes; as 5 juntas cobrem a suíte inteira. O GitHub faz isso sozinho a cada mudança (`.github/workflows/testes.yml`), confere se os arquivos gerados estão em dia, compila o Android e o iPhone e abre o app num emulador (`testes/android.py`).

## Requisitos
    pip install playwright
    python3 -m playwright install chromium

No Windows, use `python` ou `py` no lugar de `python3` em todos os comandos.

## Vários cartões
`multicartao.py` gera, a partir de `dados_teste.json`, uma variante com 3 cartões (Caixa, Raiô fecha 3/vence 12, Platinum fecha 20/vence 28). Os testes da seção "Vários cartões, meta configurável, tema e título" usam essa variante; o golden continua sendo só o de um cartão.
