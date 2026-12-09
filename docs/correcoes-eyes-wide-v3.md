# EYES WIDE — Documento de correções v3

**Base:** HTML final da reformulação UI v2 (`eyes-wide-app-v2-mais.html`, MD5 `e9f1970f7411321afd889f54fb3c0624`)
**Origem:** teste do onboarding e do uso pelo dono do projeto em 22/10/2026 + verificação técnica (suíte v11)
**Status:** consolidado em 22/10/2026. Itens novos podem entrar nas próximas semanas; quando o dono do projeto der o "pode executar", a implementação roda de uma vez, com a suíte sem regressões, prints de conferência e as cascas regeneradas uma única vez, com o hash do HTML embutido conferido. **Nota de casca (revisão): a próxima build Android precisa de versionCode 7 ou maior — o aparelho do dono do projeto já está com o 6.**

---

## C-01 · Contraste no Horizonte (tema claro)
- **Problema:** um texto da visão Horizonte (tela Saldos) no tema claro está com contraste de **2,82:1**, abaixo do piso de 3:1. No tema escuro está OK. (Achado da verificação técnica, suíte v11.)
- **Correção:** escurecer esse texto no tema claro até atingir ≥ 3:1. Não muda layout nem o tema escuro.

## C-02 · Campos de valor sem a máscara de centavos
- **Problema:** os campos de dinheiro do onboarding aceitam número "cru" e exigem vírgula manual, fora do padrão definido para o app (o da folha de Lançar: digitar os dígitos como centavos — 8 → 0,08; 0 → 0,80; sem vírgula nem ponto; backspace apaga o último dígito). Confirmado em **todas** as etapas com valor: renda ("5000"), saldo ("150"), contas fixas ("1234,56"), gasto de dia a dia, última fatura do cartão ("1890,40"), meta ("7867" lido como R$ 7.867,00 = 207% da renda, quando o pretendido era R$ 78,67) e fixos de cartão na implantação ("74,90").
- **Correção:** aplicar a máscara de centavos única em **todos os campos monetários do modo app** — onboarding (renda, saldo, fixos, dia a dia, última fatura, meta), implantação (fixos de cartão e demais valores) e telas de edição do Mais, que usam o mesmo tipo de campo.
- **Ressalvas da revisão (Claude):** (1) a meta tem modo **%** além do modo R$ — no modo %, a máscara NÃO pode valer (digitar "10" tem que ser 10%, não 0,10%); (2) o saldo pode ser negativo (existe a chave "Estou no negativo") — a máscara precisa conviver com ela; (3) os preenchimentos automáticos de teste que hoje digitam valores formatados ("6.200", "2.350,40") precisam virar sequências de dígitos, senão viram outro número — é adaptação ao comportamento novo, não regressão.

## C-03 · Guia de calibração pós-onboarding *(proposta — aguarda aprovação)*
- **Problema:** o onboarding cadastra só o esqueleto (renda fixa, saldo, fixos, última fatura). Ao terminar, o usuário cai no Resumo com números construídos de estimativa e reconstrução, sem o app dizer que aquilo é um rascunho inicial. As ferramentas de calibração existem (Editar, Implantação, Lançar com data, chave de estimativas), mas nada guia até elas. Os dias anteriores ao app aparecem com o mesmo peso visual do saldo real de hoje, e a camada "estimado" é invisível como conceito.
- **Correção proposta:** (1) ao fim do onboarding, uma tela de "sua estimativa inicial" com os 3 atalhos que calibram: Editar o básico, Implantar a fatura atual, Lançar o que é variável; (2) dias pré-app rotulados como reconstruídos/estimados na lista — **refinado na revisão: esse rótulo já existe, mas fraco (número do dia apagado + nota de rodapé); o trabalho é fortalecê-lo, não criá-lo**; (3) a chave de estimativas apresentada como ferramenta de confiança ("ver só o lançado").

## C-04 · Implantação reconciliada da fatura em aberto *(proposta do dono do projeto)*
- **Problema (provado na conta dele):** a implantação pergunta os itens estruturados (fixos e parcelas), mas nunca pergunta os avulsos já feitos no ciclo nem o total da fatura em aberto. Resultado: a tela Cartão mostrava "fatura em aberto R$ 1.200,00" quando a fatura real era **R$ 1.850,00** — **R$ 650,00 de avulsos invisíveis** (valores ilustrativos).
- **Correção proposta (fluxo dele):** no fim da implantação de cada cartão —
  1. Pergunta de captura: *"Você fez alguma compra parcelada ou assumiu um gasto fixo no cartão recentemente que ainda não foi lançado?"* Se sim, o usuário escolhe **compra parcelada** ou **gasto fixo do cartão** e o card abre para lançar (repete até acabar). A parcela lançada pede total de parcelas e quantas já vieram.
  2. Depois, o app pergunta **o valor da fatura em aberto** e deriva os avulsos já feitos por diferença: `avulsos derivados = fatura em aberto − (parcelas + fixos + avulsos já lançados no app neste ciclo)`. **(Fórmula corrigida na revisão do Claude: sem subtrair os já lançados, quem já usou o app por alguns dias teria os avulsos contados duas vezes e a previsão inflada. No caso do dono do projeto funcionou sem esse termo porque a implantação foi feita no mesmo dia.)**
  - Cuidados: diferença negativa → mostrar o conflito e deixar corrigir (nunca zerar calado); avulsos derivados rotulados "até hoje" (a fatura se move; lançamentos novos somam por cima); manter a saída "não sei o total" → comportamento atual (estimar pela última fatura), para não travar o onboarding.

## C-05 · Lançar: data fora de centro na caixa
- **Problema:** na folha de Lançar, com "Outra data", o texto da data ("22 de out. de 2026") aparece encostado à esquerda dentro da caixa larga, fora do padrão centralizado da folha (valor e seletor de parcelas são centralizados). É só visual: o calendário abre, escolhe e grava normalmente. Causa provável: o input de data nativo (iOS/WKWebView) ignora a centralização via CSS.
- **Correção:** exibir a data formatada centralizada na caixa (ex.: rótulo centralizado sobre o input), mantendo o seletor nativo funcionando.

## C-06 · Ícones legados nos seletores + Lançar sem animação
- **Problema:** os seletores de tipo e método ainda usam a iconografia das versões antigas do app:
  - **Lançar:** badges de letra (D rosa, E lima hexagonal) e seta nos tipos Gasto/Recebi/Guardei.
  - **Simulação:** setas em círculos coloridos (Gastar laranja ↗, Receber verde ↙), badge "D" rosa em Débito/Pix e cartão roxo em Cartão.
  - E a troca Gasto/Recebi/Guardei no **Lançar** é seca, sem animação — a **Simulação** tem a animação de seleção (indicador deslizante) e é a referência.
- **Correção:** (a) varredura completa: substituir os ícones legados nos seletores de **Lançar e Simulação** pela **família de ícones das linhas de componentes do mês** (ver C-07): "+" Entradas, "−" Saídas, "C" Cartões, "D" Diários; o **Guardei** (Lançar) usa o **ícone de economia dos cálculos do mês** — **correção da revisão: NÃO é um porquinho (não existe porquinho no app; o erro foi da descrição original)**. O ícone da linha "Economizado" é "%" e a categoria Economia usa "E" na Previsão — **DECIDIDO pelo dono do projeto (23/10/2026): o Guardei usa o "E" de Economia**; (b) animar a troca de tipo no Lançar igual à Simulação.
- **Conflito de sentido a decidir (levantado pelo Claude):** com o C-07, "−" passa a identificar Saídas fixas em Totais. Se o "Gasto" do Lançar também usar "−", o símbolo fica ambíguo (a maioria dos gastos é diário/cartão, não saída fixa). Recomendação do Claude: "−"/"+" como direção genérica **só na Simulação**; no Lançar, tipo + método já comunicam a categoria. **DECIDIDO pelo dono do projeto (23/10/2026): seguir o Claude — no Lançar, o Gasto NÃO usa "−".**

## C-07 · Totais (mês): ícone das Saídas fixas de "F" para "−"
- **Problema:** nas linhas de componentes do mês, os ícones estão fora de padrão entre si: Entradas usa o símbolo "+", enquanto Saídas fixas usa "F", Cartões "C" e Diários "D" (iniciais).
- **Correção (decisão dele):** trocar o "F" das Saídas fixas por **"−"**, formando o par simbólico + / −. Cartões "C" e Diários "D" ficam como estão. **Escopo ampliado na revisão:** o "F" também aparece na folha de detalhe da Previsão e no chip "Contas fixas" da tela Editar — a troca vale em **todos** os lugares onde o ícone de Saídas fixas aparece, senão o app fica com dois ícones pra mesma coisa.

## C-08 · Simulação: card de aviso do topo cortado
- **Problema:** o card roxo "Simulação: nada aqui vira lançamento..." no topo da tela está cortado — o topo fica sob a barra de status e não é possível rolar até ele ficar 100% visível (confirmado em dois prints). Causa provável: o contêiner de rolagem não respeita o inset superior (safe-area).
- **Correção:** aplicar o padding/inset superior correto na tela de Simulação e **conferir as demais telas do modo app pelo mesmo defeito**.

## C-09 · Lançar: opção de Parcelas aparece de supetão ao trocar pra cartão
- **Problema:** com Débito/Pix selecionado, a opção de parcelas não existe (correto — parcela é só de crédito). Ao selecionar um cartão de crédito, a linha de **Parcelas surge bruscamente**: a folha aumenta de tamanho de uma vez e a opção aparece de supetão.
- **Correção:** animar a transição nos dois sentidos — a folha cresce/recolhe com animação de altura e a linha de Parcelas entra/sai com fade + deslize suave.

---

## Observações registradas (não são correções)

- **O-01 · Saldo do dia 1 reconstruído (R$ 2.040,40, ilustrativo):** os dias anteriores ao app são reconstruídos de trás para frente a partir do saldo informado (R$ 150,00 em 22/10), desfazendo os eventos registrados do mês (ex.: a fatura de R$ 1.890,40 no dia 8). Comportamento do motor por desenho; não afeta a previsão para frente. Relacionado ao C-03 (rotular como reconstruído).
- **O-02 · "Deve faltar" de outubro (−R$ 131,46) sem contas restantes:** é a camada estimada da performance do mês (média diária/avulsos aplicados aos dias sem lançamento), com as estimativas ligadas — não é uma conta a pagar. Conferível em Totais › mês › Diários (lançado × estimado).
- **O-03 · Teste do diário zerado:** onboarding feito com o gasto de dia a dia em R$ 0,00 de propósito. Confirmado no uso: sem semente e sem lançamentos reais, **nenhuma** estimativa de diária aparece (a camada estimada de novembro, R$ 273, foi só de avulsos de cartão). O app não inventa estimativa do nada — comportamento correto.
- **Padrão das estimativas nesta build:** nascem **ligadas** por padrão (só ficam desligadas se o usuário desligar em Mais › Estimativas; a escolha fica salva).
