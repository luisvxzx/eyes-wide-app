# Correção do motor: teto automático para compra pontual grande (v1)

Data: 24/10/2026. Decisão do dono do projeto: terminar o Design primeiro. Na hora de implantar, pedir esta correção JUNTO com a implantação do design, tudo no mesmo prompt para o Code (uma rodada combinada: herói + Colocar em dia + este teto).

## O problema (verificado no motor, build/template2.html)

O motor não tem proteção contra compra pontual grande. Exemplo real: média de diário de 20/dia, janela de 30 dias, uma TV de 3000 no débito.

Hoje a média vai a 120/dia no dia seguinte, fica elevada por até 90 dias e o herói do mês atual sente duas vezes (os 3000 lançados mais a taxa inflada nos dias restantes). O mesmo vale para o avulso do cartão na média das últimas 3 faturas.

Detalhes verificados no código:
- `diarioApp`: obs = soma dos lançamentos diários da janela (até 90 dias, só conta `data < hoje`) / jan. Sem mediana, sem teto, sem exclusão de outlier. Só exclui `origem === "onboarding"`.
- `mesNumeros`: `prevDiario = mediaDiaria × diasRestantes` (dias após hoje; hoje só entra se lançado). Sem redistribuição: dia sem gasto conta zero.
- `previsaoMes`: diário estimado = `md × dias − diaReg` (desconta o lançado). O herói do mês atual (`mesNumeros`) não desconta, por isso o golpe duplo.
- `mediaAvulso3`: média do avulso das últimas 3 faturas vencidas (`faturaDe` por fatura). O teto não pode ir dentro de `faturaDe` (os totais reais de fatura precisam ficar inteiros); vai só dentro de `mediaAvulso3`.
- Regra assimétrica existente: gastou mais que o declarado (7+ dias de uso), a média real vale na hora; gastou menos, desce devagar. A semente segura a descida nos primeiros 45 dias.

## A regra (automática, sem ação do usuário por compra)

1. Onde: só dentro das médias usadas para estimativa: `diarioApp` (modo app), `mediaDiaria` (modo planilha) e `mediaAvulso3` (avulso do cartão), em `build/template2.html`.
2. Referência R: mediana dos valores dos lançamentos individuais do conjunto que alimenta a média. Diário: lançamentos diários da janela. Cartão: lançamentos avulsos das faturas da base. Se houver menos de 5 lançamentos no conjunto ou a mediana for 0, usa a semente diária (`S.diarioSemente`) no caso do diário. No cartão, sem referência, sem teto (comportamento atual).
3. Teto: cada lançamento contribui com no máximo 5 × R para a soma da média. O excedente é ignorado só na média.
4. O que não muda: todo valor lançado continua integral no herói (parte lançada), no extrato, nos totais do mês e nos totais de fatura. Os itens "certo" de `previsaoMes` não mudam. A semente, a regra assimétrica (gastou mais, a média vale na hora; gastou menos, desce devagar) e a janela de 90 dias continuam como estão.

## Verificação com o exemplo da TV

Média 20/dia, janela 30 dias, TV de 3000 no débito: com o teto, a TV contribui com no máximo 5 × R (R por volta de 20 a 40) e a média fica entre 21 e 27/dia, em vez de 120/dia. O herói cai os 3000 lançados no dia, sem o segundo golpe da taxa inflada. Janela de 90 dias: média fica por volta de 21/dia, em vez de 53/dia.

## Testes novos na suíte

(a) lançamento isolado grande não infla a média (exemplo da TV, nos dois modos e no cartão); (b) lançamentos normais passam sem corte; (c) mudança real e sustentada de padrão eleva a média (a mediana sobe e o teto sobe junto); (d) sem semente e sem mediana, comportamento atual preservado; (e) o valor lançado continua integral no herói e no extrato.

## Processo da rodada (padrão)

Suíte completa sem regressões, cascas regeneradas uma única vez via gerar.py com o hash conferido (idêntico nos três HTMLs), bumps de versão conforme o CLAUDE.md, commit e push (aguardo aprovação por push no terminal).
