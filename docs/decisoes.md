# Decisões fechadas

Tudo aqui já foi aprovado pelo dono do projeto. Não reabrir sem ele pedir.

## UI v2 (de `especificacao-ui-v2.md`, seção 2)
D1 a D9 estão na especificação. Resumo: tagline "VEJA ALÉM DOS NÚMEROS."; próximo mês co-herói na home com as duas sobras nomeadas; sobras da home sem centavos; termômetro em duas camadas com marcas de 80% e 100%; faixa de horizonte sem barras; virada automática a partir do dia 25; engrenagem abre a aba Mais; rodapé de documento fora das telas principais.

## Pacote de decisões de 22/10/2026
1. "Próximos movimentos" e "Últimas compras" **não voltam** para a home.
2. A pílula **Lançar saiu do Resumo**; fica só **Extrato** (corrige D7).
3. **Um limão só em tudo:** `#B8E62E` (o antigo `#c5f472` foi eliminado).
4. **Economizado em mês futuro:** cor neutra, com a linha "meta de R$ X pendente".
5. A etapa "Mais" cobriu também o cartão aberto e o Dia a dia.
6. **Próximas (metadados):** uma linha só, por prioridade: última parcela → parcelas → avulsos estimados → fixos.
7. Somente cadastro (sem integração bancária).

## Motor
- **Saldo informado vale no momento do registro** (`ateId`). Autorizado pelo dono do projeto. Teste: "saldo informado vale no momento do registro".

## Lançar (aprovado)
- Tipos no topo + botão fechar; chips Hoje / Ontem / Outra data (campo de data só aparece em "Outra data").
- Valor com máscara de centavos, teclado numérico; salvar fica apagado com valor vazio.
- "Simular antes de lançar ›" abaixo do salvar.

## Cascas
- Android 1.0 = versionCode 6. iOS 1.0 = build 2. Mesma chave de assinatura desde a 0.5.
- Correções v3 (24/10/2026): Android versionCode 7, iOS build 3 (nome de versão continua 1.0). Nunca chegaram a ser gerados.
- Rodada combinada (24/10/2026): Android versionCode 8, iOS build 4 (nome de versão continua 1.0). APK e build do iPhone são gerados no Mac (o PC não tem Android SDK, JDK nem a chave; iOS só compila no Xcode).
- Distribuição atual (24/10/2026): Android por APK direto, iOS por sideload via Xcode (conta gratuita, renovação de 7 dias); Play Console e Apple Developer são fases futuras do plano de beta.

## Decisões de 23/10/2026 (correções C-01..C-09)
- **Guardei usa o ícone "E" de Economia** (a linha Economizado usa "%"; a categoria Economia usa "E").
- **"−" como direção genérica só na Simulação.** No Lançar, o Gasto não usa "−".
- **"Pode executar" dado em 24/10/2026**, com C-03 e C-04 na mesma rodada.

## Escolhas de implementação das correções v3 (24/10/2026)
- **Confirmadas pelo dono do projeto em 24/10/2026:** as duas de C-06 abaixo (ícone do Gasto; Simulação só no app, com a máscara do C-02).
- **C-06, ícone do Gasto no Lançar:** sem "−" (decidido); o chip mostra para onde o gasto vai: "D" (Diários) no débito/Pix e "C" (Cartões) no cartão. Recebi "+", Guardei "E".
- **C-06 na Simulação:** a troca de ícones vale só no modo app; a versão da planilha continua com os ícones dela.
- **C-02 na Simulação:** a máscara de centavos vale no campo de valor da Simulação do app (a da planilha não muda).
- **C-03:** o guia "Sua estimativa inicial" aparece uma vez, logo depois do onboarding, e substitui o atalho "Abrir e detalhar a última fatura agora" do fim do onboarding (virou item do guia).
- **C-04:** a conta da fatura em aberto é a do próprio motor (o que ele já põe na fatura: fixos, parcelas e compras lançadas no app no ciclo). Os avulsos derivados entram como um lançamento "Compras avulsas até hoje" (origem implantação) na fatura em aberto; parcelada nova entra a partir da parcela seguinte às que já vieram. Total menor que o que já está na fatura: mostra a diferença e não grava.

## Rodada combinada (24/10/2026): herói, Colocar em dia, teto do motor, C-10..C-12, categorias
Pedido: `prompt-combinado-code-v3.md`; teto: `correcao-motor-teto-outlier-v1.md` (os dois nesta pasta).
- **Confirmadas pelo dono do projeto em 24/10/2026:**
  - No "Entenda este número", a linha Cartões do mês se divide em **"Fatura de <mês>"** e **"Parcelas"** (não "Fatura em aberto": o número do herói é a fatura que vence no mês, que costuma ser a já fechada).
  - **Motor:** no mês aberto (modo app), **fixos de cartão sem lançamento** na fatura que vence no mês entram no herói, como já entravam na Previsão e no Cartão. Fixo de cartão nunca vira lançamento no app, então o herói ficava maior do que devia. Planilha e golden não mudam.
  - APK e build do iPhone gerados no Mac.
- **Escolhas de implementação:**
  - **Teto:** valores zero ("Dia sem gasto") ficam fora da mediana. Totais de onboarding e implantação ("Compras avulsas", "Outras compras avulsas", "Compras avulsas até hoje", última fatura) são agregados, não compras: entram inteiros na média e ficam fora da mediana; sem isso, o total da implantação seria cortado como se fosse uma compra grande.
  - **Entenda este número na virada:** o rodapé diz "Só o que já está lançado ou é fixo: o dia a dia e as compras avulsas estimadas ficam de fora", porque a conta da virada não usa a média. Voltar (Android) na primeira vez conta como "Entendi". A dispensa fica em `eyeswide.prefs.v1` (`entendaVisto`).
  - **Colocar em dia:** sem nenhum lançamento de verdade, os dias contam desde o início do app. Zero é sempre "Dia sem gasto" no dia a dia, mesmo se a linha estiver em Crédito. Crédito sem descrição vira "Compra" (como no Lançar); débito vira "Gastei". O × do aviso dispensa só naquele dia. Favoritos e "Repetir" ignoram descrições padrão ("Gastei", "Compra", "Dia sem gasto") e compras parceladas; o jeito de pagar e a categoria vão junto.
  - **Categorias:** a lista fica em `D.categorias` (vai junto no backup); paleta de 8 cores automáticas. Mais › Categorias também cria categoria. Apagar tem "Desfazer".
  - **Gastos por categoria:** conta pela data da compra (parcelado entra inteiro na data); fora ficam onboarding, implantação, ajuste, Recebi, Guardei e estimativas. O extrato aberto por ela usa a mesma regra, então os totais batem por construção.
  - **C-10:** sem o fechar, a edição também cancela tocando fora da folha (ou com Escape).

## Correções da previsão e dos dados (26/12/2026)
Pedido do dono do projeto depois da análise do repositório. Escolhas de implementação:
- **Fixo de cartão vira lançamento no vencimento da fatura** (origem "Fixo cartão"), um por mês; antes disso continua só previsto. Substitui a regra "fixo de cartão nunca vira lançamento no app". `lancadoAte` no fixo evita repetir e evita que um apagado volte. Não conta como dia lançado nem como base da média de avulsos.
- **Contas não confirmadas** de meses anteriores continuam em "Contas para confirmar" e na projeção, até "Pago", "Recebi" ou "Dispensar". Só valem as que venceram do último saldo informado em diante: as anteriores já estão dentro daquele saldo. A sobra do mês atual não muda por causa delas.
- **Contas fixas têm `id`** e o pagamento guarda `fixoId`: renomear não solta mais o pagamento, e o nome antigo fica no histórico.
- **Vencimento 29, 30 ou 31** em mês curto cai no último dia do mês (cartão e conta fixa). Compras já gravadas na fatura errada são corrigidas uma vez, na abertura.
- **"Hoje" é conferido** quando o app volta para a tela e a cada minuto.
- **Dados ilegíveis** abrem uma tela própria (restaurar, salvar a cópia, começar do zero), nunca o onboarding direto. A cópia fica em `eyeswide.dados.danificado`.

## "Paguei a fatura" (26/12/2026)
Pedido do dono do projeto (um amigo pagou a fatura antes do vencimento e não tinha como apontar). Escolhas de implementação:
- **O dinheiro sai do saldo na data do pagamento**; no vencimento sai só o que faltar. A sobra do mês não muda. Sem apontamento, vale a regra de sempre: a fatura inteira sai no vencimento.
- **Pagamento em partes** é permitido. Juros do que ficar sem pagar estão fora desta versão.
- **Guardado em `pagamentosFatura`** (`id`, `cartao`, `mes` do vencimento, `data`, `valor`), fora dos lançamentos: não vira gasto, categoria nem média. Vai junto no backup.
- **Pagou mais do que está lançado:** sai da conta o valor pago; a compra esquecida, quando lançada, entra já paga.
- **Saldo já corrigido na mão:** se o último saldo foi informado no mesmo dia, a folha pergunta se ele já desconta o pagamento (`noSaldo`). Informado depois, já conta.
- **Desfazer** fica na linha do pagamento, na aba Cartão, inclusive nas últimas faturas.

## Velocidade, segunda cópia no Android, API 36 e testes no GitHub (26/12/2026)
Pedido do dono do projeto ("pode aplicar todas as pendentes"). Escolhas de implementação:
- **Velocidade:** cada conta cara é feita uma vez por fotografia dos dados (`guarda`) e o desenho inteiro usa a mesma fotografia (`T.umaVez`). Nenhum número muda. Quem chama essas funções não pode alterar o que elas devolvem. Fora do desenho a fotografia é sempre refeita, então dado alterado nunca aparece velho.
- **Abertura:** a tela era montada duas vezes; agora é uma.
- **Abas escondidas continuam sendo desenhadas junto:** depois das mudanças acima o ganho de adiar seria pequeno, com risco de aba desatualizada.
- **Segunda cópia no Android:** arquivos do próprio app (`files/espelho`), gravados a cada alteração. Protege contra a perda do armazenamento do navegador interno. Não protege contra desinstalar ou perder o aparelho: para isso continua valendo o backup em Mais. O backup automático do Google segue desligado (os dados ficam só no aparelho).
- **API 36:** o app passa a ocupar a tela inteira e a casca reserva o espaço das barras e do teclado; o voltar usa o registro novo do sistema (Android 13+).
- **`build/_legado` removida** (rascunhos antigos sem uso; continuam no histórico do git).

## Funções novas (26/12/2026)
Pedido do dono do projeto ("pode aplicar todas as pendentes"). Escolhas de implementação:
- **Assinaturas do cartão em Editar**, sem refazer a fatura. A nova começa na fatura em aberto. Mudar o valor vale para as faturas que ainda não venceram. Removida, sai da fatura em aberto em diante; "Última fatura com ela" serve para quem cancelou e ainda vai pagar mais uma.
- **Estorno** é um lançamento negativo (origem "Estorno") na fatura em que o crédito cai, aberto pela edição da compra. Abate a fatura, a sobra do mês dela e o gasto da categoria. Numa compra parcelada, o valor sugerido é o total, porque as parcelas continuam vindo. Não entra em sugestões nem quita conta fixa.
- **Uma vez por ano** (`mesAnual`, 1 a 12) em conta fixa, renda e assinatura: só pesa no mês dela e fica fora dos totais "por mês". Não entra na implantação da fatura.
- **Limite por categoria** fica na própria categoria (`limite`). Conta fixa conta pelo que já foi pago; o resto é projetado pelo ritmo dos dias que passaram. O aviso de ritmo só aparece a partir do dia 5; o de limite passado, sempre.
- **"Pode gastar hoje"**: sobra do mês sem a estimativa do dia a dia, com a meta guardada, dividida pelos dias que faltam (contando hoje), menos o que já foi gasto hoje. Se o saldo da conta ficar mais apertado que isso até o fim do mês, vale o saldo. Sem nenhuma entrada no mês, a linha não aparece.
- **Previsto contra realizado**: a sobra prevista na primeira abertura de cada mês fica em `previsoes` e não muda mais. O mês em que a versão nova for instalada começa a contar da instalação.
- **Ocultar valores**: o olho no topo troca todo valor escrito por "R$ ••••" e fica como a pessoa deixou. Percentuais, barras e campos em edição continuam visíveis. É privacidade de tela, não senha: digital ou rosto vem na fase nativa.

## Lembretes e digital ou rosto (26/12/2026)
Fase nativa que estava prevista. Tudo começa desligado e fica em Mais › Neste celular (no navegador a seção não aparece). Escolhas de implementação:
- **Lembretes:** contas e faturas na véspera às 9h (no próprio dia, se a véspera já passou), fatura fechando às 9h e "Colocar em dia" às 20h nos dias sem lançamento, no máximo uma semana seguida sem abrir o app. Conta ou fatura paga não avisa.
- **Sem valores no texto**, porque ele aparece na tela bloqueada.
- **Sem internet:** o app entrega a lista dos próximos avisos ao celular a cada mudança. No Android o alarme não é exato (evita uma permissão a mais) e pode atrasar alguns minutos.
- **Digital, rosto ou senha do celular** ao abrir e depois de 1 minuto fora. Ligar e desligar também pedem. Trancado, a página fica escondida e a miniatura dos apps recentes não mostra os números. "Apagar todos os dados" não desliga a trava.
- A trava protege a tela; os dados não são criptografados pelo app.

## Importar extrato ou fatura (26/12/2026)
- **OFX ou CSV, lido no próprio aparelho.** Nada é enviado. Fica em Mais › Seus dados. PDF e Excel ficam de fora.
- **Nada entra sem conferir:** a lista aparece antes. Vêm desmarcados, com o motivo: o que já está no app, pagamento de fatura (já sai do saldo pelo cartão), o que parece investimento, o que é anterior ao início do uso e o que a implantação da fatura já contou.
- **Repetido:** mesmo identificador do banco, ou mesmo valor com até 3 dias de diferença, na mesma conta ou fatura. Cada lançamento do app só casa com uma linha do arquivo.
- **Conta fixa:** nome igual ou mesmo valor perto do dia de cobrança vira o pagamento dela.
- **Fatura do cartão:** compra na fatura da data; crédito vira estorno; "3/10" cria também as parcelas que faltam. O sinal das compras é o da maioria do arquivo, porque cada banco usa um.

## Várias contas (26/12/2026)
- **Conta principal** é o saldo total menos as outras contas que entram nele. Faturas, contas fixas e previsão saem sempre dela. Quem não cria outra conta não vê diferença.
- **Conta que entra no saldo** (carteira, outro banco): soma no saldo total e na previsão. Transferir entre elas não é gasto nem entrada.
- **Conta separada** (vale-refeição, vale-alimentação): saldo próprio, fora do saldo, da sobra, da média e da previsão. O gasto dela aparece só em Gastos por categoria e nos limites.
- **Corrigir o saldo** de uma conta grava a diferença (`ajustesConta`) e não uma conferência nova, para não sumir com contas pendentes. O saldo digitado em Editar é o da principal; a conferência guarda quanto havia em cada uma das outras.
- **Remover** passa o saldo para a principal; a separada só deixa de aparecer. O histórico fica.

## Motor separado da tela (26/12/2026)
O cálculo saiu de `build/template2.html` e ficou em `build/motor.js`; o gerador junta os dois no mesmo HTML de antes (byte a byte igual no dia da separação). Ganha testes em menos de um segundo (`node testes/motor.js`).
