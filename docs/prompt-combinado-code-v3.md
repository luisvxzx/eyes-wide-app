Prompt combinado — EYES WIDE: herói + Colocar em dia + teto do motor + C-10/C-11/C-12 + categorias + build (v3)

Contexto: repo eyes-wide, branch main, HEAD c529241 ("Correções v3 (C-01..C-09)"). Suíte 172/172. Esta é uma rodada combinada: implementar as novidades abaixo, verificar, e gerar os builds para teste no iPhone.

Regra de escopo desta rodada: implemente só os itens novos listados abaixo. Não altere nenhum outro elemento do app. Para tudo que já existe (abas, cartões, botões, Dock, textos, cores, tamanhos), o código atual é a fonte da verdade. Se o protótipo divergir do código atual em qualquer elemento existente, ignore o protótipo nesse ponto e mantenha o código como está. Ajustes de espaçamento causados pelo elemento novo fazem parte da novidade.

Arquivos anexados (leia antes de implementar):
1. prototipo-completo-ewapp-v1.html — o app real do repo (main, c529241) rodando com as novidades do Design por cima. O PRIMEIRO bloco <script> (dados fictícios + localStorage isolado em memória) é andaime do protótipo: NÃO copie para o app. As novidades estão no ÚLTIMO bloco <script>, marcado "PROTÓTIPO: novidades por cima do app real". Use-o como referência de comportamento, textos e layout das novidades. Os dados fictícios (salário 6200, cartões Caixa/Raiô etc.) NÃO são dados reais: nenhum valor pode ser fixo no código; tudo vem do motor e dos dados reais do usuário.
2. correcao-motor-teto-outlier-v1.md — especificação completa do teto do motor (item 3). É a autoridade do item 3; o resumo abaixo não a substitui.

Novidades (implemente só estes itens, nos arquivos-fonte do repo, conforme o CLAUDE.md):

1. Herói "Entenda este número"
- O herói do Resumo continua sendo a previsão ("Deve sobrar"). Ele passa a ser tocável, com o link "Entenda este número" no canto superior direito, 12px, linha única, à direita.
- Tocar abre a tela de breakdown ("Entenda este número", subtítulo "Como chegamos ao número de [mês]."). Linhas com a fórmula do motor (valores SEMPRE do motor, nunca fixos):
  + Entradas R$ X (Recebidas / Previstas)
  − Fixos R$ X (Pagos / A vencer)
  − Cartões R$ X (Fatura em aberto / Parcelas)
  − Diários R$ X (Lançados / Estimados · N dias pela sua média)
  − Guardado R$ X ("só o lançado, a meta não entra")
  = Deve sobrar R$ X
  A conta tem que fechar com o herói centavo por centavo. O saldo informado aparece como referência à parte ("Saldo na conta hoje R$ X", com a nota "não entra nesta conta") e NÃO entra na conta. No rodapé: "Dias que já passaram sem lançamento contam como zero. Os dias que faltam usam a sua média."
- A linha "Guardou X% · meta Y%" do herói NÃO muda.
- Na primeira abertura COM dados, o breakdown aparece sozinho uma vez, com o botão "Entendi" (título "Antes de tudo, veja de onde ele vem." + selo "SEU PRIMEIRO NÚMERO"). Depois de dispensado, nunca mais aparece sozinho; só pelo toque no link. Registre a dispensa no armazenamento do app.
- Na virada (dia >= 25), o breakdown mostra o próximo mês com os valores já lançados (como no protótipo).

2. "Colocar em dia"
- Banner no Resumo a partir de 2 dias sem lançar (dias após o último lançamento real até hoje; lançamentos de onboarding, implantação e ajuste não contam): "X dias sem lançar. Esses dias estão contando como zero." + botão "Colocar em dia" + × para dispensar (44px). Some quando resolvido. Sem vermelho, sem bloqueio, sem punição.
- Entrada também no Mais: "Colocar em dia" com "X dias sem lançar · DD a DD/MM" (ou "tudo em dia").
- Tela "Colocar em dia": título com o período dos dias em falta ("21 a 23/10"). Subtítulo: "Lance o que lembrar. Valor zero vale como dia sem gasto. Crédito vai para o [nome do cartão principal]."
- Um bloco por dia em falta, com a média do dia só como texto de referência ("sua média: R$ X"), nunca pré-preenchida. Linhas começam VAZIAS (máscara "R$ 0,00").
- Cada linha: valor + botão Débito/Crédito próprio (débito sai da conta, crédito vai para o cartão principal = cartoes[0]) + descrição opcional + categoria (abre a folha de categoria, item 7). "+ Adicionar linha" por dia; × remove a linha.
- Favoritos: os 3 lançamentos mais frequentes do histórico (descrição + valor mais recente), como chips; tocar preenche a próxima linha vazia do dia ativo. "↻ Repetir um lançamento": abre a folha com os lançamentos recentes; o método (débito/crédito + categoria) viaja junto; mostra o dia de destino.
- Categoria: folha com busca (ignora acento) e "Sem categoria" em primeiro; a lista e o cadastro seguem o item 7.
- Zero explícito vale como lançamento e mostra "Dia sem gasto". Linhas NÃO tocadas são IGNORADAS (nunca viram lançamento); só viram lançamento os valores digitados ou o zero explícito.
- Rodapé: contador "X de N dias com valor" + total + botão "Salvar tudo · N lançamentos" (desabilitado sem nada). Linha: "Dias sem nenhum valor continuam usando a média."
- A notificação (20h, opt-in) NÃO faz parte desta rodada; é fase nativa futura.

3. Teto do motor (correção de outlier)
- Seguir a especificação anexa (correcao-motor-teto-outlier-v1.md). Resumo: cada lançamento contribui com no máximo 5x a mediana dos valores do conjunto que alimenta a média, só dentro de diarioApp, mediaDiaria e mediaAvulso3; valores lançados continuam integrais no herói, no extrato e nos totais. Testes novos (a) a (e) da especificação, nos dois modos e no cartão.

4. C-10: tirar o × da folha do Lançar
- Remover o botão × do cabeçalho da folha do Lançar. O seletor de tipo passa a ocupar a linha toda, com as três opções distribuídas. O fechamento continua pelo toque fora da folha (o véu já fecha) e pelo Escape. Validar no iPhone que os três rótulos cabem dentro do seletor com folga.

5. C-11: animar a altura da folha na troca de tipo
- Na troca de tipo do Lançar (Gasto/Recebi/Guardei), ligar o helper animaAltura, já existente da C-09, no lugar do redesenho direto, com a mesma duração e easing da animação do Parcelas. O bloco "Onde pagou?" passa a entrar e sair com a folha crescendo e recolhendo animada.

6. C-12: "Gasto" → "Gastei"
- Trocar o rótulo "Gasto" por "Gastei" no seletor de tipo do Lançar, e alinhar a descrição padrão do lançamento sem descrição (hoje "Gasto" no extrato e no Colocar em dia) para "Gastei". Manter "Dia sem gasto" e os rótulos "Gastar"/"Receber" da Simulação como estão.

7. Sistema de categorias (opcional, em todos os lançamentos)
- Princípio: categoria é um detalhe opcional do lançamento, nunca uma obrigação. A seleção começa sempre vazia ("Sem categoria"). Nada no app exige categoria; herói, previsão e motor não usam categoria.
- Dados: a categoria do lançamento fica no campo subcategoria (já existe; hoje sempre vazio). A lista de categorias fica no armazenamento do app. Cada categoria tem nome + cor automática da paleta do app.
- Pré-criadas (exatamente estas 7): Moradia, Transporte, Lazer, Assinaturas, Alimentação, Contas, Saúde.
- Seletor (folha): a mesma folha do protótipo (busca ignorando acento, "Sem categoria" em primeiro, lista, "Nova categoria" no fim). Tocar "Nova categoria" abre o campo de nome; ao confirmar, a categoria é criada com a próxima cor da paleta, entra na lista e já fica selecionada.
- Onde aparece: (a) folha do Lançar, linha "Categoria" discreta abaixo da descrição; (b) Colocar em dia, botão por linha (item 2); (c) editor de Fixos, campo opcional por fixo (os lançamentos gerados pelo fixo carregam a categoria); (d) edição de lançamento, mesma linha da folha do Lançar. A linha aparece na folha para os três tipos (é a mesma folha); NÃO aparece na Simulação (simulado não é gasto real).
- Gerenciar: Mais > Categorias: lista com nome, cor e quantidade de lançamentos; tocar renomeia; apagar move os lançamentos da categoria para "Sem categoria". Vale para pré-criadas e criadas pelo usuário.
- Consultar: Mais > "Gastos por categoria": seletor de período (Último mês = últimos 30 dias; Últimos 3 meses = últimos 90 dias; Último ano = últimos 365 dias) + lista das categorias por total gasto, em ordem, com barra; linha "Sem categoria" incluída. Tocar numa categoria abre o extrato (Movimentações) filtrado pela categoria naquele período. Conta só gasto real lançado (Diário, Cartão e Fixos de saída), sem estimativa, sem Recebi nem Guardei.
- Testes: (a) lançamento sem categoria funciona normal e aparece em "Sem categoria" na consulta; (b) criar categoria no seletor e usá-la; (c) renomear/apagar categoria move os lançamentos para "Sem categoria"; (d) totais da consulta batem com o extrato filtrado no período; (e) fixo com categoria aparece na consulta.

Verificação (antes do build)
- Suíte completa sem regressões, incluindo os testes novos dos itens 3 e 7 e testes para o breakdown do herói (fecha com o herói) e para as regras do Colocar em dia (linha não tocada é ignorada; zero explícito vira lançamento; crédito vai para o cartão principal).
- Cascas regeneradas uma única vez via gerar.py, com o hash conferido (idêntico nos três HTMLs).
- Bumps de versão conforme o CLAUDE.md.
- Commit e push com a minha aprovação antes de cada push. Me informe o hash do commit e o resultado da suíte.

Build (depois da verificação)
- Gere os builds (APK + iOS) conforme o CLAUDE.md e um HTML separado de teste para eu abrir no navegador antes de instalar no celular: o app montado, com os dados de demonstração carregados na primeira abertura (use os mesmos dados fictícios do protótipo anexo como base, para que o herói, o banner do Colocar em dia e as categorias já apareçam com valores). Os dados são só para teste e não tocam nos meus dados reais. O arquivo fica na raiz do repo, fora dos builds (ex.: eyes-wide-teste.html). Me informe o nome do arquivo, os números de versão e a lista do que testar (primeiro no navegador, depois no iPhone): (a) C-08: abrir o Lançar com o teclado aberto, tocar "Simular antes de lançar", o cartão roxo tem que aparecer inteiro; (b) herói: o breakdown fecha com o herói; (c) Colocar em dia: banner, linhas vazias, débito/crédito, categoria, salvar; (d) C-10/C-11/C-12; (e) categorias: escolher categoria no Lançar, criar uma nova, consultar os totais por período.
