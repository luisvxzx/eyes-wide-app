# PROMPT — Painel Financeiro "Termômetro" (para enviar ao Claude)

> ⚠️ NOTA PARA O DONO DO PROJETO (não enviar ao Claude): não cole valores reais da sua planilha nesta conversa. Compartilhe apenas este prompt (estrutura + regras). Os dados reais serão injetados localmente depois, pelo Muse, a partir da sua planilha.

---

Você vai construir um **painel financeiro em HTML único** ("Painel Termômetro"). Leia tudo abaixo com atenção antes de escrever qualquer código — o método financeiro aqui é próprio, com regras específicas que o painel precisa respeitar.

## 1. O método: Gestão Financeira "Termômetro"

É um método pessoal de controle financeiro com estas premissas:

- **A planilha Google "Finanças – Termômetro" é a única fonte de dados.** Todo número do painel vem dela. Nada de valores inventados ou fixos no código.
- **Cálculos seguem regras fixas** (seção 5 abaixo). Não crie métricas próprias nem renomeie as existentes.
- **Tom do painel:** direto e factual, sem frases motivacionais. Aponta onde o dinheiro está saindo.
- Formato de valores: **R$ 1.234,56**. Datas: **DD/MM/AAAA**. Idioma: **português brasileiro**.

### Categorias (nunca criar subcategoria nova por conta própria)

| Categoria | O que é | Subcategorias |
|---|---|---|
| Entrada | Dinheiro que entra na conta como renda | Salário, Renda extra, Outros |
| Saída | Gasto fixo pago no débito/Pix/boleto | Moradia, Carro, Contas, Educação, Saúde, Encargos, Outros |
| Diário | Gasto avulso no débito/Pix | Transporte, Lazer, Comida, Saúde, Compras, Extraordinário, Outros |
| Economia | Envio para a reserva de emergência | Reserva |
| Cartão | Qualquer compra no crédito | Transporte, Lazer, Comida, Saúde, Compras, Assinaturas, Encargos, Extraordinário, Outros |

- **Natureza:** "Fixa" ou "Variável" (toda Entrada tem essa marcação).
- **Sinal:** "+" (soma) ou "-" (subtrai). Reembolsos e estornos usam Sinal "-" na mesma categoria do gasto original — **nunca são Entrada**.
- **Pagamento da fatura do cartão NÃO é lançamento** (a fatura já está representada pelas compras).
- **Valor assinado** = Valor × (+1 ou −1 conforme o Sinal). É a coluna que todos os cálculos usam.

### Aba "Fixos" — contas recorrentes

Colunas: Descrição | Valor | Valor variável | Tolerância % | Categoria | Subcategoria | Natureza | Dia da cobrança | Cartão | Início | Fim | Ativo

- **Valor variável = "Sim"** significa que o valor muda todo mês — a coluna Valor é só referência, o valor real vem do boleto/fatura do mês.
- **Tolerância %**: variação aceitável mês a mês (ex.: financiamento 2%, demais 5%).
- Fixos de exemplo (valores e nomes fictícios): Financiamento imóvel (R$ 1.200, variável, tol. 2%, dia 5, desde 05/11/2026); Salário base (R$ 5.000, dia 6); Parcela do carro (R$ 650,00 ref., variável, tol. 5%, dia 10, até 10/05/2028); Taxa extra do condomínio (R$ 35,00, dia 13, out–dez/2026); Streaming (R$ 39,90, cartão, dia 8); Academia (R$ 129,90, cartão, dia 8); Seguro auto (R$ 250,00, cartão, dia 8).

### Aba "Lancamentos" — todos os movimentos

Colunas: ID | Data | Descrição | Valor | Sinal | Categoria | Subcategoria | Natureza | Cartão | Parcela | Total parcelas | Vencimento fatura | Registrado em | Origem | Observação | Valor assinado

- Compras parceladas no cartão geram **uma linha por parcela**, todas com a Data da compra real; cada parcela tem seu Vencimento fatura (08/MM/AAAA).
- **Vencimento fatura** segue a regra de corte do cartão Caixa: fechamento dia 29 (28 em fevereiro), vencimento dia 8. Compra até o fechamento → vence dia 8 do mês seguinte; depois do fechamento → dia 8 do outro mês.
- Origem: "Manual" (lançado à mão), "Fixo" (gerado de um fixo), "Ajuste" (correção — nunca se apaga nem edita linha existente).

### Aba "Cartoes"

Colunas: Nome | Fechamento | Fechamento fevereiro | Vencimento. Ex.: Caixa | 29 | 28 | 8.

### Aba "Conciliacoes"

Colunas: Data | Tipo | Referência | Valor calculado | Valor real | Diferença | Observação. Tipos: "Saldo inicial", "Reserva inicial", "Conta", "Fatura".

## 2. Cálculos oficiais do método (mês de referência M)

Todos usam a coluna **Valor assinado**:

- **Entradas** = soma de Entrada com Data em M
- **Entradas fixas** = Entrada, Natureza Fixa, Data em M
- **Saídas fixas** = Saída com Data em M
- **Diários** = Diário com Data em M (inclui Extraordinário)
- **Cartão do mês** = Cartão com Vencimento fatura em M
- **Custo de vida** = Saídas fixas + Diários + Cartão do mês (+ previsão de diário se mês aberto)
- **Performance** = Entradas − (Custo de vida + Economias)
- **Economizado %** = Economias ÷ Entradas fixas — faixa ideal **20% a 30%**
- **Meta de economia** = 20% das entradas fixas (mínima)

### Previsão de fatura — REGRA DURA
A previsão de fatura é **SEMPRE = gastos fixos + variáveis já registrados** (parcelas lançadas com Vencimento fatura no mês + fixos de cartão). **Nunca apresente só o piso dos fixos como se fosse o total.** Para meses futuros, separar em três colunas:
- **CERTO:** fixos não-variáveis (entradas, saídas e cartão)
- **APROXIMADO:** fixos variáveis, usando o último valor efetivamente pago
- **ESTIMADO:** cartão avulso (média das últimas 3 faturas), diários (média histórica × dias do mês), economia (meta mínima de 20%)

## 3. Requisitos técnicos do HTML

- **Arquivo HTML único, 100% offline**: sem CDN, sem fontes externas, sem chamadas de rede. Todo CSS e JS inline.
- **Dados via bloco JSON marcado**: todo o conteúdo dinâmico vem de UM único objeto JavaScript no topo do arquivo, claramente delimitado, ex.:
  `/* ===== DADOS-TERMOMETRO-INICIO ===== */ const DADOS = {...}; /* ===== DADOS-TERMOMETRO-FIM ===== */`
  Nenhum valor real pode estar espalhado pelo código fora desse bloco — ele será regenerado a cada atualização.
- **Visual**: dark mode como padrão, limpo e legível no celular. Pode usar um visual marcante no cabeçalho (o dono gosta de capricho visual), mas sem comprometer a legibilidade dos números.
- **Sem frameworks**: HTML/CSS/JS puros.

## 4. Funcionalidades obrigatórias

### ABA 1 — Principal
- **Últimas compras**: lista das compras mais recentes (descrição, data, valor, categoria, forma: débito/Pix ou cartão).
- **Entradas − Saídas do mês**: totalizadores do mês atual com os componentes nomeados.
- **Balanço geral do mês**: Performance do mês (com a conta aberta: Entradas − Custo de vida − Economias).
- **Previsão de balanço do próximo mês**: usando a regra da seção 2 (CERTO + APROXIMADO + ESTIMADO) — entradas previstas × gastos previstos, com o saldo projetado.

### ABA 2 — Cartão
- **Card animado do cartão de crédito**: um cartão visual (estilo cartão de banco, com animação sutil de brilho/virada) exibindo nome do cartão, fatura atual e vencimento.
- **Últimas faturas**: histórico das faturas vencidas (mês, valor).
- **Fatura atual**: em aberto — total acumulado até agora, com a conta aberta (fixos + parcelas + avulsos).
- **Previsões para os próximos meses**: fatura projetada mês a mês (regra CERTO/APROXIMADO/ESTIMADO), destacando quando o parcelamento em andamento termina.

### ALERTA DE 80% (destaque visual em todas as abas)
- Quando os **gastos previstos do próximo mês** (saídas fixas + cartão previsto + diários estimados) atingirem **80% das entradas previstas**, exibir um aviso visual de atenção (amarelo).
- Se passarem de **100%**, aviso crítico (vermelho): o mês fecha no negativo.
- O cálculo deve mostrar a conta aberta: gastos previstos ÷ entradas previstas.

### ABA 3 — Performance
- Gráfico/barras da **Performance mensal** (Entradas − Custo de vida − Economias), mês a mês, com a conta aberta por mês.
- Indicadores: melhor e pior mês, média.

### ABA 4 — Economias
- Total economizado no mês e acumulado (Economia/Reserva).
- **Economizado %** vs. a faixa ideal de 20%–30%, com indicador visual (dentro/abaixo/acima).
- Meta mínima do mês (20% das entradas fixas) e quanto falta para atingi-la.

## 5. O que NÃO fazer

- Não inventar categorias, subcategorias ou métricas fora das listadas.
- Não exibir a previsão de fatura como um número único sem a separação CERTO/APROXIMADO/ESTIMADO.
- Não usar frases motivacionais ("você consegue!", "continue assim!") — o tom é factual.
- Não embutir valores reais de exemplo no código fora do bloco de dados.
- Não presumir que todo mês tem os mesmos fixos — respeitar Início/Fim/Ativo da aba Fixos e a flag de Valor variável.

## 6. Entrega

Um único arquivo HTML. Antes de entregar, confira: (1) todos os números vêm do bloco DADOS; (2) as fórmulas da seção 2 estão implementadas fielmente, incluindo a regra dura da previsão de fatura; (3) o alerta de 80% funciona com valores de teste (ex.: gastos = 85% das entradas → amarelo; 105% → vermelho); (4) o arquivo abre offline (desconecte a rede e teste).
