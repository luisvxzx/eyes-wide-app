# Especificação unificada de adaptação do Painel Termômetro (multi-cartão + estimativas) — v7

Junção de TRÊS revisões do painel demo (Claude, autor do código · Muse, com testes dinâmicos e conferência numérica independente · ChatGPT, revisão de código) + a revisão cruzada do Claude sobre a v2, conferida item a item pelo Muse em 21/10/2026. Numeração única **U1…** para aprovar por número. Itens marcados com **[DECISÃO]** precisam da escolha do dono do projeto antes de implementar.

**Princípio (ChatGPT, endossado):** cada indicador financeiro (saldo em conta, performance, custo de vida, fatura, horizonte) tem UMA definição escrita; todas as telas consomem a mesma definição, e quando duas telas mostram números diferentes, a diferença é de cenário (estimativas ligadas/desligadas) — nunca de fórmula. Não aplicar tudo de uma vez: primeiro correções e integridade, depois decisões de produto, com critério de aceitação por item.

**v7:** nome do app definido — **EYES WIDE** (U22 resolvido).

**Correção da v6 (dono do projeto):** U15 é **só no painel** — cor e cartão principal são configurações do app (salvas como o tema, na conta Google), **sem nenhuma alteração na planilha**.

**Decisões do dono do projeto registradas nesta v5 (21/10/2026):** U1.1 estimativas começam LIGADAS · U1.2 chave desligada desativa também a estimativa de avulsos das faturas · U1.3 barra "só lançados" + frase com as duas sobras nomeadas · U6 opção (b) · U13 mês da previsão · U17 amarelo com 10 dias · U15 IMPLEMENTAR (colunas Cor/Principal) · U19 IMPLEMENTAR (coluna Limite) · U22 renomear o app (nome a escolher) · U25 regra do estorno parcelado aprovada. Detalhes na seção final.

**O que a v3 muda em relação à v2 (revisão do Claude, verificada):**
- **U28 NOVO e é a prioridade nº 1** — compra de cartão com "Vencimento da fatura" vazio SOME do painel (verificado pelo Muse: não entra em fatura, saldo, Movimentações nem avisos).
- **U29 RETIRADO** — estava errado (ver "Analisado e NÃO adotado"): compra e estorno do tênis caem na mesma fatura e se anulam; a média já está certa.
- **U1/U3 reconciliados** — a barra do Resumo fica "só lançados", mas a FRASE de sobra mostra os dois valores com nome (senão o U3 não se resolve).
- **U16 corrigido** — é só lançado por definição; removida a frase contraditória sobre estimativas.
- **U13: recomendação invertida** — manter o mês da previsão (tocar num valor e ver outro é pior que a inconsistência atual).
- **U6 respondido** — os Ajustes de fatura são Cartão/Subcategoria "Outros"/Origem "Ajuste"; proposta: fora da média de avulsos, dentro da fatura.
- **U28: corrigida a ordem** — o U28 MUDA números (na direção certa: a compra que sumia entra na fatura); quem não muda é o U5.
- **U4 corrigido** — a segunda metade da v2 estava errada (o `restantes` já é por cartão); fica só a tolerância.
- **U6 com trava anti-dupla-contagem** + coordenação com os lançamentos de Ajuste que já existem na planilha.
- **U24 marcado como JÁ FEITO** e **U25 reescrito** (a suíte oficial já existe: testes-termometro, 115 testes — o que falta são os cenários novos).
- Travas de implementação incorporadas: U7 (manter o padrão por dentro), U9 (agrupar só na tela), U16 (só entrada FIXA conta no prazo), U26 (selo em "Mais", nunca faixa no topo).

## Bloco 1 — Chave única de estimativas (a raiz dos itens 1, 2 e 3)

**U1. Uma chave global "Estimativas" no cabeçalho**, valendo para todas as abas e salva como o tema.
Hoje há 5 comportamentos: Resumo sempre sem estimativas · previsão do próximo mês sempre com · Totais (mês aberto) sempre com diário estimado · Saldos com chave própria começando desligada · Simular com seletor próprio começando ligado.
- A chave governa: Saldos (projeção e Horizonte), Simular, Resumo e previsão.
- A legenda certo/aprox./estim. continua visível em cada número.
- **[DECISÃO]** Começar ligada ou desligada? Recomendação (Claude + eu): **ligada** — desligada, os saldos parecem melhores do que vão ser.
- **[DECISÃO]** Com a chave desligada, as faturas futuras da aba Cartão perdem a estimativa de avulsos — muda a regra antiga ("previsão de fatura sempre inclui estimativa"). Aceita?
- **[DECISÃO]** O termômetro "próximo mês — só lançados" foi uma escolha de design sua (20/10). A chave global substitui essa dualidade ou o termômetro continua com os dois números (só lançados como título + com estimativas como apoio)?

## Bloco 2 — Números que enganam

**U28. [PRIORIDADE 1] Compra de cartão com "Vencimento da fatura" vazio some do painel.** Sem essa data, o lançamento não entra em nenhuma fatura, não aparece no saldo nem em Movimentações e não gera aviso — a fatura simplesmente fica menor (verificado: compra de R$ 24 no Caixa, fatura inalterada em R$ 1.606,30). Basta um lançamento manual na planilha (ou um esquecimento de quem lança) para o dinheiro sumir de todas as projeções. Correção: campo vazio → o painel calcula o vencimento pela regra do cartão (mesma função do U5) e gera aviso "Conferir na planilha". Resolve junto com o U5, sem depender de decisão.


**U2. Saldo no fim dos próximos meses (Saldos/Horizonte e faixa no Resumo)**: hoje calculado só com o lançado → fev/27 aparece ≈ R$ 14,5 mil que não vai existir (supõe 4 meses sem diário nem avulso). Com a chave global (U1), esse card passa a segui-la; sem chave, no mínimo rótulo explícito "se você não gastar nada além do lançado". *(Verificado por mim: a faixa do Resumo já se rotula "só com o que já está lançado ou é fixo" — o número continua otimista demais para saldo em conta.)*

**U3. Resumo com três "sobras" de regras diferentes na mesma tela** — "Deve sobrar R$ 2.342,05" (outubro, com diário estimado dos dias restantes), "Sobra prevista R$ 2.218,00" (novembro, só lançados) e "Saldo R$ 955,10" na previsão (com estimativas). *(Verificado por mim na fixture.)* Resolve com U1; enquanto ela não vem, rotular o "Deve sobrar" como "inclui diário estimado".

**U4. Conferência de tolerância de fixo variável de cartão usa o mês da fatura do 1º cartão.** Usar a fatura aberta do cartão daquele fixo (a estrutura `porCartao` já existe). *(Correção do Claude à v2, aceita: o campo `restantes` dos parcelamentos JÁ é calculado por cartão — cada cartão usa a própria visão — e não é exibido em lugar nenhum; a preocupação com ele foi retirada. Se um dia for exibido, ele já nasce certo.)*

**U5. Painel confia cegamente na data "Vencimento da fatura" gravada na planilha.** Se a data for gravada no mês errado, a compra cai na fatura errada sem aviso. O painel já tem a regra (`vencimentoDe`): recalcular a partir da data da compra + cartão e gerar aviso "Conferir na planilha" quando divergir. *(Item do Claude que eu endosso forte — quem grava essa data sou eu (Muse) nos lançamentos; a conferência cruzada protege dos meus erros.)* **Alertar, nunca corrigir automaticamente** (ressalva do ChatGPT): pode existir exceção legítima; a divergência é sinalizada e a correção é sempre na planilha. Junto: validar a própria regra de corte com testes de data-limite (compra no dia do fechamento, fevereiro com `fechFev`, virada de ano) — a regra "compra até o fechamento entra na fatura daquele fechamento" é uma premissa sobre cada emissor e deve ser confirmada contra faturas reais.

**U6. Usar o valor REAL da fatura conciliada.** A aba Conciliacoes tem Valor calculado × Valor real, mas o painel só lê os tipos Conta/Saldo inicial/Reserva inicial. **Resposta à pergunta do Claude: sim, a conciliação de fatura é gravada** — Tipo **"Fatura"**, referência = vencimento, com Valor calculado e Valor real (faturas de 08/08 e 08/09/2026 conciliadas; a de 08/11 conferida com o app da Caixa). 🔴 É o único item que muda os cálculos do saldo — com DUAS travas obrigatórias:
- **Trava 1 (Claude):** só aplicar o valor real quando o vencimento da fatura for **depois** da última conciliação de Conta — se já existe uma conciliação de Conta posterior, o valor real já está dentro daquele saldo âncora, e aplicar a diferença de novo conta duas vezes.
- **Trava 2 (Muse):** hoje a diferença de conciliação já é corrigida por um lançamento de **Ajuste** na planilha ("Ajuste de conciliação da fatura", Origem Ajuste). Se o painel passar a consumir o valor real, os Ajustes de fatura precisam **parar de ser lançados** no mesmo período — os dois mecanismos juntos duplicam a correção. **[DECISÃO de processo]** (a) o painel consome a conciliação e o Muse para de lançar Ajuste de fatura, ou (b) mantém os Ajustes e o U6 vira só exibição da diferença. Recomendação (Muse): começar pela (b) — risco zero — e migrar para (a) depois de um ciclo conferido.
- **Fatos dos Ajustes (resposta do Muse, operador da planilha):** a linha de Ajuste de fatura é Categoria **Cartão**, Subcategoria **"Outros"**, Origem **"Ajuste"**, Observação "Ajuste de conciliação da fatura DD/MM/AAAA", com o Vencimento fatura da fatura conciliada. Hoje ela corrige o total da fatura (certo) **mas também entra na média de avulsos** (errado: juros/diferença viram "gasto típico"). **Proposta:** lançamentos de cartão com Origem "Ajuste" ficam **fora da média de avulsos** e **dentro da fatura**; e, pela opção (b), quando existir Ajuste para aquele vencimento, a diferença exibida ganha o selo **"já ajustada na planilha"** para não parecer pendente. Diferenças identificadas (juros, IOF, compra esquecida) são lançadas como linhas próprias, com origem normal — essas continuam na média normalmente.

**U7. Sem nenhum cartão cadastrado, o painel inventa um (fecha 29/vence 8) em silêncio.** Mostrar o aviso "nenhum cartão cadastrado" quando a aba Cartoes vier vazia — **mas manter o cartão padrão por dentro** (trava do Claude): várias contas dependem de existir um cartão; remover o padrão quebra o painel com a aba vazia. O aviso é visual; o fallback continua.

**U8. Cartão sem histórico fica sem estimativa de avulsos e sem aviso.** Quando a média das 3 últimas faturas não existir para um cartão, mostrar "sem histórico para estimar" no lugar do estimado zero silencioso.

## Bloco 3 — Multi-cartão: o que ficou para trás

**U9. Linha de fatura sem nome do cartão** (o item que as duas revisões pegaram):
- Saldos → detalhe do dia (mês atual e dias passados): tudo vira "Fatura do cartão"; dois cartões no mesmo dia viram uma linha só. *(Verificado: 3 linhas idênticas em outubro.)*
- Resumo → próximos movimentos, meses seguintes: cada compra da fatura aparece separada ("Streaming (fatura Caixa)", "Academia (fatura Caixa)"…), gastando a lista com uma fatura só.
- Proposta única: **uma linha por cartão por vencimento** em todas as telas — "Fatura Caixa · R$ 1.606,30 · vence 08/11" (tocável, abre os itens).
- **Trava de implementação (Claude):** o agrupamento é **só na tela**. No motor, os itens continuam separados (lançado × estimado por item é o que faz a chave de estimativas e o saldo diário funcionarem).

**U10. Aba Cartão sem visão consolidada** *(só a minha revisão pegou)*: falta o total em aberto somando os cartões (fixture: R$ 2.011,20) e a lista de próximos vencimentos em ordem (Platinum 28/10 → Caixa 08/11 → Raiô 12/11). Proposta: cabeçalho da aba Cartão com total em aberto + próximo vencimento (cartão, dia, valor), antes da pilha.

**U11. Totais: itens de cartão sem o nome.** No drill do mês e nas últimas compras aparece só "cartão" *(verificado: "15/10/2026 · Lazer · cartão")*. Mostrar "cartão Raiô" etc. E Performance: o item "Cartão (fatura de out)" podia abrir por cartão ao tocar.

**U12. Mais › Sobre os dados:** texto diz "fatura no dia 8" (só o principal). Listar fechamento/vencimento de cada cartão. *(As duas revisões pegaram.)*

**U13. Toque num cartão na previsão/Saldos abre a fatura do próximo mês para todos** — no Platinum (vence dia 28) a fatura aberta é a do mês atual. **[DECISÃO]** O toque abre a fatura do mês da previsão (como está) ou a fatura aberta daquele cartão?

**U14. Movimentações: assimetria** — com vários cartões dá para avançar até as próximas faturas; com um só, não. Liberar para os dois casos.

**U15. Cor e "principal" dependem da ordem das linhas da aba Cartoes — IMPLEMENTAR, SÓ NO PAINEL (decisão do dono do projeto).** Nada muda na planilha: cor de cada cartão e qual é o principal viram **configurações do painel** (tela de ajustes), salvas pelo mesmo mecanismo do tema (conta Google do Web App — vale em todos os aparelhos). Chave = **nome do cartão** vindo da aba Cartoes. Se o nome configurado não existir mais (cartão renomeado/removido na planilha), o painel volta ao padrão (ordem das linhas) **e avisa na central de qualidade (U26)** — nunca troca em silêncio.

## Bloco 4 — O que falta mostrar

**U16. "Quanto posso gastar"** *(maior valor da lista, sugestão do Claude que eu endosso; definição refinada pelo ChatGPT)*: número direto — "Livre para gastar: R$ X · R$ Y por dia" — calculado **até a próxima entrada de dinheiro** (não só até o fim do mês), descontando os compromissos do período e a meta de economia, e declarando o período considerado. **Trava de definição (Claude):** "próxima entrada" = só **entrada FIXA** — se uma entrada variável (ex.: freela em 3 dias) encurtar o período, o valor por dia dispara e engana. Nos meses seguintes: teto − meta. É a pergunta que o painel existe para responder e hoje exige juntar dois números na mão. Por definição parte do lançado (exceção declarada à chave U1).

**U17. Idade do saldo em conta**: "saldo conferido em <data da última conciliação Conta> (há N dias)", amarelo depois de X dias. Protege contra lançamento perdido que desvia o saldo para sempre.

**U18. Melhor cartão para comprar hoje** (multi-cartão): "comprando hoje no Raiô, só vence em 12/12 (54 dias); no Platinum, 28/10". Na aba Cartão e/ou na prévia do Simular.

**U19. Limite do cartão — IMPLEMENTAR (decisão do dono do projeto)**: coluna `Limite` na aba Cartoes → cada cartão mostra % do limite usado, contando parcelas futuras. (Valores de limite: o dono do projeto informa; o Muse lança na planilha junto com as colunas do U15.)

## Bloco 5 — Pendências

**U20. Simulações salvas somem no iPhone** ao fechar o app (mesma causa do tema). Guardar na conta Google, como foi feito com o tema.
**U21. Teste real no Safari/iPhone** das animações (só rodaram no Chromium até hoje — inclusive nos meus testes).
**U22. Nome do app — "EYES WIDE"** (definido pelo dono do projeto em 21/10/2026). Trocar em todos os lugares: título do Web App (`.setTitle`), cabeçalho do painel, demo e qualquer texto que cite o nome antigo.
**U23. Demo com data parada em 19/10/2026** — ao testar cenários futuros, avançar `dataReferencia` junto. *(Só afeta o demo.)*
**U24. Codigo.gs real — JÁ FEITO** (correção do Claude, conferida pelo Muse no arquivo): o Codigo.gs atual lê a aba Cartoes inteira e a coluna Apelidos. Único cuidado: confirmar que a versão **publicada** no Apps Script é a mais recente (Implantar → nova versão) ao subir o painel novo.

## Bloco 6 — Testes, alertas e rastreabilidade (acréscimos da revisão do ChatGPT)

**U25. Suíte de testes — ela JÁ EXISTE** (correção do Claude: é a suíte oficial do testes-termometro, hoje com 115 testes; ela é a trava antes de subir qualquer versão — os testes do Muse são uma conferência paralela, não a oficial). O que falta é **acrescentar os cenários novos**: estorno total e parcial de compra parcelada (total da fatura, histórico e projeções refletem o crédito; não presumir que estorno apaga parcelas futuras sem registro) · fatura conciliada (U6 com as duas travas) · datas-limite do U5 · **vencimento vazio (U28)** · estimativas ligadas/desligadas por aba após o U1. Antes de subir cada bloco desta especificação, os cenários correspondentes entram na suíte.

**U26. Central de alertas de qualidade de dados** — um lugar só (distinto dos alertas de dinheiro), com gravidade, item afetado e ação recomendada, reunindo: compra sem cartão reconhecido (já existe) · vencimento incompatível com a regra do cartão (U5) · **vencimento vazio (U28)** · fatura com diferença calculado × conciliado (U6) · nenhum cartão cadastrado (U7) · estimativa sem histórico (U8) · saldo sem conciliação recente (U17) · sequência de parcelas incompleta/inconsistente. **Trava de apresentação (Claude):** nada de faixa nova no topo (uma acabou de ser removida a pedido do dono do projeto) — um **selo com a contagem** em "Mais" e a lista dentro dele.

**U27. Origem de cada número.** Ao tocar num total/indicador, ver a composição (lançado · fixo cadastrado · aproximado · estimado · real conciliado · simulação). O painel já faz isso em várias telas ("Como é calculado", contas termo a termo) — tornar consistente em todas, sem encher a tela principal.

## Analisado e NÃO adotado

- **U29 — excluir estornos (avulsos negativos) da média de avulsos:** compra e estorno caem normalmente na MESMA fatura e se anulam dentro da média (verificado na fixture: tênis 25/08 +R$ 389,90 e estorno 28/08 −R$ 389,90, ambos venc. 08/09). Excluir só o negativo manteria a compra na média e inventaria R$ 389,90 de "gasto típico" por até 3 meses — estimativa inflada. O problema real só existiria se compra e estorno caíssem em faturas diferentes, caso raro e que a janela de 3 faturas quase sempre absorve com os dois juntos.
- **Excluir da fatura a compra com cartão não reconhecido** (proposta A1 do ChatGPT): o comportamento atual — contar no 1º cartão **com aviso** "Conferir na planilha" — preserva o total da dívida e foi verificado funcionando. Excluir faria o total em aberto ficar MENOR que o real até alguém corrigir a planilha: troca um erro visível por um invisível. Mantém o atual; o fallback silencioso restante é teórico, porque nome/apelido já são normalizados e validados na leitura (`qualCartao`).
- **Reformulação visual agora**: as três revisões concordam — primeiro consistência e integridade, visual depois.

## Verificado e CORRETO — não mexer (conferido por teste independente)

- Fatura em aberto por cartão, centavo a centavo: Caixa R$ 1.606,30 · Raiô R$ 194,90 · Platinum R$ 210,00 (fixture de 19/10/2026).
- Parcelado em cartão secundário (Raiô 3× R$ 50): fatura e "última parcela" no mês certo.
- Compra em cartão inexistente: aviso "Conferir na planilha" + valor no 1º cartão.
- Cartão vazio (sem fixos/lançamentos): renderiza R$ 0,00 sem erro.
- Previsão de fatura = fixos + variáveis já registrados, por cartão; estimativa de avulso por cartão (média das 3 últimas daquele cartão − já registrado).
- Saldos: eventos de fatura por cartão nos dias certos (mês atual e futuros); lista mensal por cartão com certo/estim. separados.
- Movimentações: filtro por cartão, nome do cartão nos itens, resumo por cartão com fatura prevista.
- Simular: seletor com todos os cartões; 1ª parcela respeita o fechamento do cartão escolhido.

## Ordem sugerida de aprovação (v3)

1. **U28 + U5** — o buraco do vencimento vazio e a conferência do vencimento gravado: resolvem juntos e não dependem de decisão. O **U28 muda números, na direção certa** (a compra que sumia passa a entrar na fatura); o U5 não muda nenhum. Nos dados de teste não existe caso de vencimento vazio, então a fotografia atual dos números não se altera.
2. **U1** (com as 3 decisões) + **U2, U3** — a confusão de estimativas é a raiz.
3. **U16** (definição fechada, com a trava da entrada fixa) — maior valor para o uso diário.
4. **U9** (agrupamento só na tela), **U17**, **U6** (com as duas travas e a decisão de processo).
5. **U10–U15**, **U26**.
6. **U4, U7, U8, U18–U23, U25 (cenários novos), U27** — conforme fôlego. U24 já está feito.

## Decisões do dono do projeto (21/10/2026) — substituem as recomendações

- **U1.1:** estimativas começam **LIGADAS**.
- **U1.2:** com a chave desligada, a estimativa de avulsos das faturas futuras **também desativa** (a chave vale para tudo).
- **U1.3:** a **barra** do Resumo continua "só lançados" (mede o comprometido); a **frase de sobra** mostra as duas sobras com nome — "Sobra: R$ X · só com o lançado: R$ Y".
- **U6:** **opção (b)** — por enquanto o painel só EXIBE a diferença da conciliação de fatura (com o selo "já ajustada na planilha" quando existir lançamento Origem "Ajuste" naquele vencimento) e os Ajustes ficam **fora da média de avulsos**, dentro da fatura. Consumir o valor real no saldo fica para depois de um ciclo conferido.
- **U13:** o toque abre a fatura do **mês da previsão** (manter como está).
- **U17:** saldo fica amarelo após **10 dias** sem conciliação de Conta.
- **U15:** **implementar só no painel** — cor e principal como configurações do app (salvas como o tema); **a planilha não muda**. Chave = nome do cartão; nome não encontrado → padrão pela ordem + aviso no U26.
- **U19:** **implementar** coluna `Limite` na aba Cartoes, com % usado por cartão.
- **U22:** nome novo = **EYES WIDE**.
- **U25 (regra de registro):** estorno de compra parcelada = **um lançamento negativo por parcela restante**, cada um no vencimento da sua parcela — **salvo** quando o emissor creditar o restante integral de uma vez; nesse caso, um negativo único e os demais não são lançados.
- **U29:** **retirado** — ver "Analisado e NÃO adotado".

Com estas decisões, o primeiro bloco (**U28 + U5**) está liberado para implementação.
