# Especificação de implementação — UI v2 do EYES WIDE (v1, 22/10/2026)
<!-- Pro Claude (código): aplicar o design do protótipo v2 (Claude Design) sobre o app real. Tokens medidos do protótipo pelo Muse; decisões do dono do projeto marcadas como [DECISÃO]. -->

## 1. Missão e regras invioláveis

Aplicar a linguagem visual do protótipo v2 ao `eyes-wide-app.html` real. O protótipo é a verdade visual; esta especificação é a verdade de tokens e comportamento.

1. **Só apresentação muda.** Motor de cálculo, estrutura de dados, chaves de localStorage (`eyeswide.dados.v1`) e IDs usados pelos testes ficam intactos. A suíte oficial (179 testes) roda após CADA tela e precisa estar verde antes de seguir para a próxima.
2. **Uma tela por vez, nesta ordem:** Resumo (normal + virada) → Previsão → Saldos → Cartão → Movimentações → Lançar → Mais e secundárias. Nada de reescrita em bloco.
3. **100% offline**, arquivo único, sem fontes/CDN novos.
4. **A Dock NÃO muda** — nem estrutura, nem rótulos, nem visual. (No protótipo, a tela interna se chama “Previsão”, mas o rótulo na Dock continua **“Totais”**. Não renomear o rótulo da Dock.)
5. Textos de regra de negócio (avisos, “como é calculado”, estados) permanecem os do app atual; o que muda é a apresentação deles conforme a seção 5.
6. **Protótipo manda no estado parado; o app atual manda no comportamento.** O protótipo é um board estático: ele define layout, escala, cores e hierarquia — NÃO define movimento. Todas as animações, transições, gestos e fluxos que existem HOJE no app devem ser preservados exatamente como estão (tempos, curvas e gatilhos), salvo mudança explícita nesta especificação. Onde o protótipo for silencioso sobre comportamento, vale o app atual — nunca o contrário. Em especial na tela de Cartões (ver seção 5).

## 2. Decisões fechadas do dono do projeto [DECISÃO]

- **D1 · Tagline nova:** trocar “SEE BEYOND THE NUMBERS.” por **“VEJA ALÉM DOS NÚMEROS.”** em todos os lugares (cabeçalho, Sobre). Nome EYES WIDE não muda.
- **D2 · Novembro co-herói na home**, com as **duas sobras nomeadas**: “com o que já está lançado” e “com as estimativas”.
- **D3 · Sobras da home SEM centavos** (arredondadas para reais: R$ 2.218 / R$ 955). Na aba Previsão e no modo virada, os valores aparecem **com centavos**, como hoje.
- **D4 · Termômetro em duas camadas:** trecho sólido = comprometido com o já lançado; trecho hachurado = até o comprometido com estimativas; **marcações de 80% e 100% com rótulos**; legenda com os dois percentuais nomeados.
- **D5 · Faixa de horizonte na home SEM barras:** apenas mês + valor da sobra (mini-termômetro foi avaliado e **reprovado** — não implementar).
- **D6 · Virada automática:** a partir do **dia 25** do mês de referência, a home entra no modo virada (previsão do próximo mês vira herói; mês atual vira linha de apoio com “faltam X dias”). Antes do dia 25, home normal.
- **D7 · Ações da home:** apenas **Lançar** e **Extrato** (pílulas). Previsão e Faturas NÃO ganham atalho circular/pílula (duplicam a Dock).
- **D8 · Botão de configurações:** **engrenagem** no canto superior direito do Resumo, abrindo a aba **Mais** existente. O menu hambúrguer atual some. Nada de 6º item na Dock.
- **D9 · Rodapé de documento fora:** “Fonte: … · DEMONSTRAÇÃO …” e “Dados de DD/MM/AAAA” saem das telas principais; proveniência/datas vivem só na tela Mais/Sobre.

## 3. Design system (medido do protótipo v2)

### Cores
| Token | Valor | Uso |
|---|---|---|
| Fundo | `#0C0D10` | base de todas as telas |
| Texto principal | `#F2F3F5` | títulos, nomes, valores neutros |
| Texto secundário | `#9A9DA6` / `#8A8E99` | metadados, legendas |
| Texto terciário | `#7C808A` | rótulos de seção discretos |
| Lima (marca/dinheiro positivo) | `#B8E62E` | heróis, sobra lançada, ação Lançar |
| Vermelho semântico | `#E5484D` | alertas/negativo crítico |
| Verde-menta | `#3ECFA0` / `#3ECF6E` | positivo secundário, categorias |
| Categorias (Previsão) | laranja `#F28C28` · roxo `#A07BF0` · rosa `#E0479E` · amarelo `#F2B33D` | barra de composição e ícones |

### Tipografia (escala fechada — nada fora dela)
| Papel | Tamanho/peso |
|---|---|
| Herói da home | **44px / 800** (centavos menores, ~55% do tamanho) |
| Título de tela (Previsão, Saldos…) | **30px / 800** |
| Sobras de novembro na home | **30px / 700–800** |
| Herói da Previsão | **40px / 800** |
| Nome e valor de linha | **16px** (valor semibold) |
| Corpo | **15–16px** |
| Metadado/legenda | **13px** |
| Mínimo absoluto | **12px** — nada menor, em nenhuma tela |

### Formas e toque
- Raios: card-herói 24–28px · chips de ícone 12px · pílulas 22–24px · Dock como está.
- Listas: divisórias de 1px em tom sutil, itens na largura toda (sem caixas por linha).
- **Todo elemento tocável ≥ 44px de altura de toque.**

## 4. Componentes (receita)

1. **Herói:** rótulo curto acima (contexto de 1 linha), número na escala do herói, **uma** linha de status abaixo. Sem parágrafos.
2. **BlocoPrevisao (home):** título “NOVEMBRO · PREVISÃO” (mês dinâmico), as duas sobras lado a lado (lançada em lima; estimativa em `#F2F3F5`), termômetro D4 abaixo, toque → aba Previsão.
3. **Termometro:** barra fina sobre trilho escuro; sólido até o % lançado; hachura até o % com estimativas; marcadores verticais em 80% e 100% com rótulos sob a barra; legenda: “64,2% lançado · 84,6% com estimativas” (valores dinâmicos).
4. **FaixaHorizonte:** 3 próximos meses, mês abreviado + sobra (sem centavos, sem barras — D5); toque num mês → aba Saldos; atalho “Ver horizonte” no título da seção.
5. **ListaDivisorias:** ícone em chip colorido 12px de raio, nome 16px, **1 metadado** 13px, valor 16px semibold à direita, chevron quando navegável.
6. **BarraComposicao (Previsão):** segmentos proporcionais nas cores de categoria, sob o herói.
7. **FolhaLancamento:** bottom sheet como no app atual (teclado do SISTEMA, `inputmode="decimal"` — **não** construir teclado próprio; o do protótipo é só representação visual).
8. **AcoesPilula:** duas pílulas (Lançar em lima; Extrato neutra) acima da Dock, só na home.

## 5. Mapa por tela (do app atual para a v2)

- **Resumo:** cabeçalho com marca + tagline D1 + engrenagem D8 · card-herói do mês atual · BlocoPrevisao D2–D4 · FaixaHorizonte D5 · AcoesPilula D7 · Dock intacta. **Modo virada (D6):** a partir do dia 25 — selo “<PRÓXIMO MÊS> EM X DIAS”, herói passa a ser a sobra lançada do próximo mês (com centavos), linha “com as estimativas” + mini-termômetro D4, mês atual rebaixado a linha única (“<Mês> deve sobrar R$ X · faltam Y dias”), faixa de horizonte mantida.
- **Totais → tela “Previsão”:** título interno “Previsão”, seletor de mês em pílula, herói = saldo previsto do mês (com centavos), linha única “Entra X · sai Y”, BarraComposicao, ListaDivisorias das categorias (a composição certo/estimado de cada linha aparece na folha de detalhe, não na linha).
- **Cartão:** pilha física como no protótipo (= conceito atual refinado), total em aberto no cabeçalho, lista “Próximas · <cartão da frente>” com as próximas faturas/parcelas; sem rodapé (D9). **Interações atuais preservadas integralmente (o protótipo não as mostra porque é estático):** (a) o brilho que varre os cartões; (b) ao tocar num cartão, ele é selecionado e **os demais descem e saem da tela com a animação atual**; (c) ao tocar em fechar, **os cartões retornam à pilha com a animação atual**; (d) a fatura exibida passa a ser a do cartão selecionado, acompanhada da lista “Próximas” daquele cartão. Não simplificar, encurtar nem remover nenhuma dessas animações.
- **Saldos:** título, herói = sobra acumulada até o fim do horizonte, status de 1 linha (“<mês> é o mês mais apertado”), meses em ListaDivisorias com % comprometido + barra fina individual (aqui a barra por mês EXISTE — é a tela de Saldos; a proibição de barras é só na faixa da home, D5).
- **Movimentações:** cabeçalho “Na conta hoje R$ X”, chips de filtro (Tudo/Saídas/Entradas/Cartão), lista agrupada por dia com ListaDivisorias.
- **Lançar:** FolhaLancamento (item 7) sobre a tela atual escurecida.
- **Mais/Sobre:** destino da engrenagem; aplicar a mesma escala tipográfica e divisórias; conteúdo atual preservado (backup, tema, cartão principal, dados de, sobre/versão).

## 6. Telas sem desenho próprio no protótipo

Detalhe de lançamento, detalhe/conciliação de fatura, folha “como é calculado”, categorias, estados vazios e modo sem meta: **seguir o sistema da seção 3–4** (escala, divisórias, 1 metadado por linha, toques ≥ 44px), sem inventar componentes novos. Se alguma ficar ambígua, parar e sinalizar — não improvisar um padrão novo.

## 7. Aceite (verificação do Muse, a cada tela)

1. Suíte oficial verde (179/179, ressalvado o artefato conhecido do harness).
2. Screenshot da tela implementada × tela do protótipo lado a lado: escala tipográfica, hierarquia e componentes conferem.
3. Nenhum texto abaixo de 12px; nenhum tocável abaixo de 44px (medição automática).
4. localStorage e IDs inalterados (diff estrutural limpo fora de apresentação).
5. Comportamento preservado: animações e fluxos do app atual funcionando como antes — em especial as interações dos cartões (brilho, seleção com descida dos demais, retorno ao fechar), a folha de lançamento e as transições de navegação.
