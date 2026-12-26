# Pendências

## Documento de correções v3 (C-01..C-09)
O arquivo vigente é `correcoes-eyes-wide-v3.md` (nesta pasta `docs/`). **Não usar o v2**: ele continha 2 erros já corrigidos no v3 — o "porquinho" do C-06 (nunca existiu) e a fórmula do C-04 (dobrada; a certa desconta os avulsos já lançados no ciclo).
Status: **executado em 24/10/2026** (todos, C-03 e C-04 incluídos). Escolhas de implementação: `decisoes.md`.

Ainda falta:
- **C-08 no iPhone:** o card cortado da Simulação não reproduz no Chromium, nem com a área segura do iPhone emulada (todas as telas do app começam abaixo dela). A correção feita trata a causa mais provável: o teclado do iOS fechando durante a troca do Lançar para a Simulação deixa a página deslocada; agora a Simulação espera o teclado sair e volta ao topo. Conferir no aparelho: abrir o Lançar (teclado aberto) → "Simular antes de lançar" → o card roxo tem que aparecer inteiro.
- **Gerar e instalar:** substituído pela rodada combinada (APK 8 e build 4, abaixo). O 7 e o 3 nunca foram gerados.

Pontos da revisão (registro; todos tratados na execução):
- **C-06 (decidido em 23/10):** não existe ícone de porquinho; o chip de Economizado hoje é "%". Guardei usa o "E" de Economia.
- **Sinal "−" (decidido em 23/10):** "−" como direção genérica vale **só na Simulação** (seguir o Claude). No Lançar, o Gasto **não** usa "−".
- **C-04:** a fórmula também precisa descontar os avulsos já lançados no app no ciclo atual, senão conta duas vezes.
- **C-02:** cuidado com a meta no modo "%" e com saldo negativo; testes mudam.
- **C-07:** afeta também o detalhe da Previsão e o chip "F" do Editar.
- **C-08:** provavelmente causado por esconder o cabeçalho na Simulação.
- **C-03 (2):** parte já existe.

Feito na execução: suíte verde (172/172), capturas conferidas, cascas regeneradas uma vez (Android versionCode 7, iOS build 3) com o MD5 do HTML igual nas duas.

## Rodada combinada (24/10/2026)
Implementada e testada no Chromium. Falta:
- **Gerar no Mac:** APK versionCode 8 (mesma chave; senha pedida na hora) e iOS build 4 pelo Xcode.
- **Conferir primeiro no navegador** (`eyes-wide-teste.html`, gerado por `ferramentas/gerar_teste.py`) e **depois no iPhone:** C-08; a conta do herói fechando com ele; Colocar em dia (aviso, linhas vazias, débito/crédito, categoria, salvar); C-10/C-11/C-12, inclusive os três rótulos do seletor do Lançar cabendo com folga; categorias (escolher no Lançar, criar, consultar por período).
- Lembretes e digital ou rosto entraram (26/12/2026). Conferir nos dois aparelhos: permissão de notificação, aviso na hora, trava ao abrir e depois de 1 minuto fora.

## Correções de 26/12/2026
- Testadas no Chromium. As cascas já têm o HTML novo; o APK versionCode 8 e a build 4 ainda não foram gerados, então saem com estas correções.
- A segunda cópia dos dados no Android entrou (também na versionCode 8). A casca agora mira a API 36: conferir num aparelho o teclado no Lançar, as barras no tema claro e escuro e o gesto de voltar.
- "Paguei a fatura" também entra no APK versionCode 8 e na build 4. Conferir no Android: campo de data e botão Voltar fechando a folha.
- As funções novas (assinaturas, estorno, anuais, limites, "Pode gastar hoje", previsto contra realizado, ocultar valores) também entram no APK versionCode 8 e na build 4.
- Open Finance: possibilidade para uma atualização futura.

## iOS (sideload)
- Backup antes de cada renovação do sideload iOS (7 dias): os dados do app vivem só no iPhone; reinstalar por cima pelo Xcode com o mesmo bundle mantém os dados, mas se o app for apagado do aparelho antes de reinstalar, os dados vão junto. Fazer o backup em Mais antes de cada renovação, até a fase com conta Apple Developer paga (janeiro de 2027), quando o ciclo de 7 dias acaba.
