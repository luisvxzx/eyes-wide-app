# EYES WIDE — instruções para o Claude Code

App de finanças pessoais em português que **prevê os próximos meses** (quanto sobra, qual mês aperta).
Fale com o dono do projeto em português, direto, sem rodeio e sem validar por validar.
Ele quer ser desafiado: se um pedido tiver furo (número que não fecha, regra que conflita, risco escondido), diga antes de executar.

## O que é cada coisa

| Pasta / arquivo | O que é |
|---|---|
| `build/template2.html` | **O coração.** Motor de cálculo + interface. Compartilhado pelo app e pela planilha. |
| `build/app/app.js`, `build/app/app.css` | Tudo que só existe no modo app (onboarding, Lançar, Mais, telas secundárias, armazenamento local). |
| `build/build_app.py` | Monta `build/app/eyes-wide-app.html` (arquivo único, 100% offline). |
| `build/build_painel.py` | Monta `painel-termometro.html` (versão que lê a planilha Google; dados embutidos vêm do próprio arquivo atual). |
| `Codigo.gs` | Apps Script da planilha "Finanças – Termômetro". |
| `ferramentas/gerar.py` | **Use sempre este.** Roda os dois builds e copia o HTML do app para Android e iOS, conferindo MD5. |
| `ferramentas/gerar_teste.py` | Gera `eyes-wide-teste.html` (raiz, fora do git e das cascas): o app com dados de demonstração e armazenamento só em memória, para abrir no navegador antes de instalar. Cenas por `#cena=` (ver `ferramentas/teste_demo.js`). |
| `testes/rodar.py` | Suíte Playwright (179 testes). Veja `testes/LEIAME.md`. |
| `android/` | Casca Android (WebView). Pacote `com.eyeswide.app`. |
| `ios/` | Casca iOS (WKWebView, SwiftUI). Bundle `com.eyeswide.app`. |
| `pc/` | Lançador para abrir o app no Windows sem o aviso de `file://` (servidor PowerShell em localhost:8000). |
| `docs/` | Especificações, protótipo da UI v2, decisões e pendências. **Leia `docs/decisoes.md` e `docs/pendencias.md` antes de mexer.** |
| `marketing/` | Roteiros e código dos vídeos (referência; os caminhos dentro deles são da máquina antiga). |
| `build/_legado/` | Arquivos antigos de antes da v2. Não usar como base. |

## Fluxo obrigatório de qualquer mudança

1. Edite **só** `build/template2.html`, `build/app/app.js`, `build/app/app.css` (ou as cascas, se a mudança for de casca).
   **Nunca** edite à mão `build/app/eyes-wide-app.html`, `android/app/src/main/assets/index.html`, `ios/EyesWide/index.html` nem `painel-termometro.html` fora do bloco de dados: são gerados.
2. `python3 ferramentas/gerar.py`
3. `python3 testes/rodar.py painel-termometro.html` → tem que dar **179/179** (ou mais, se você adicionou testes). Nada de seguir com teste vermelho.
4. Olhe as capturas em `testes/saida/` quando a mudança for visual.
5. Commit pequeno, com mensagem em português dizendo o quê e por quê.

Requisitos dos testes: `pip install playwright` e `python3 -m playwright install chromium`.
No Windows, use `python` ou `py` no lugar de `python3` em todos os comandos.

## Regras invioláveis

- **100% offline, arquivo único.** Sem CDN, sem fonte nova, sem requisição de rede.
- **Chave de dados `eyeswide.dados.v1`** (e `eyeswide.prefs.v1`) não muda. Mudar = a pessoa que usa o app perde os dados.
- **Pacote/bundle `com.eyeswide.app`**, nome **EYES WIDE**, ícone e tela de abertura não mudam sem pedido explícito.
- **iOS:** o endereço interno `eyeswide://app/` mantém a origem do localStorage. Não troque por `file://`.
- **Android:** `versionCode` só sobe. Hoje é **8** (versão 1.0, rodada combinada de 24/10/2026; o 7 nunca chegou a ser gerado). Próximo APK: **9 ou mais**. Assinar sempre com a **mesma chave** (`eyes-wide.keystore`, alias `eyeswide`), senão a atualização não instala por cima.
- **iOS:** versão hoje 1.0 (build 4). Build sobe a cada entrega.
- **Motor de cálculo:** mudança de número só com autorização do dono do projeto. Se o `golden.json` falhar, é bug até prova em contrário. `--golden` só depois de conferir o número novo à mão.
- **IDs e seletores usados pelos testes** (`testes/LEIAME.md`) não podem sumir. Se precisar renomear, atualize o teste junto, de propósito.
- **Interface:** texto mínimo 12px; alvo de toque mínimo 44px; limão único `#B8E62E`; tokens `--v2-*`. Máscara de centavos no campo de valor do Lançar é intocável.
- **Dock** (barra de baixo) não muda: rótulos e estrutura ficam.
- Textos sem inglês, exceto o nome EYES WIDE.

## Motor (o que já foi decidido e testado)

- IIFE `T` em `template2.html`: `prepara`, `simular`, `saldoEm`, `ancoraSaldo`, `previsaoMes`, `mediaDiariaApp`, `diarioInfo`.
- Modo app ligado por `R.S.app` (`config.inicioApp`).
- **Saldo informado vale no momento do registro:** cada conciliação guarda `ateId` (maior id de lançamento quando o saldo foi informado). Lançamentos do mesmo dia com id > `ateId` contam; origens `onboarding`, `implantacao` e `ajuste` ficam dentro do saldo informado. `novoId` nunca reaproveita id ≤ algum `ateId`. Duas conciliações no mesmo dia: vale a última registrada.
- **Teto para compra pontual grande** (só nas médias que estimam: `diarioApp`, `mediaDiaria`, `mediaAvulso3`): cada lançamento contribui com no máximo 5 × a mediana do conjunto (5+ lançamentos acima de zero; senão a semente diária; sem as duas, sem teto). Totais de onboarding/implantação entram inteiros e fora da mediana. Valores lançados nunca mudam. Spec: `docs/correcao-motor-teto-outlier-v1.md`.
- **Mês aberto (app):** fixos de entrada/saída e **fixos de cartão** que ainda não têm lançamento entram no herói (`mesNumeros`), como já entram na Previsão e no Cartão.
- **Categoria** é opcional e mora no campo `subcategoria` do lançamento/fixo; a lista fica em `D.categorias`. Herói, previsão e médias não usam categoria.
- Ganchos de teste: `EW`, `EW_APP`, `EW_TESTE`.

## Segredos — nunca no git

- `eyes-wide.keystore` e a senha dela **não entram no repositório** (já estão no `.gitignore`). Ficam fora da pasta do projeto.
- Para gerar APK assinado (no Mac, com Android SDK instalado):
  ```
  cd android
  EW_KEYSTORE=/caminho/seguro/eyes-wide.keystore EW_KS_PASS='<senha>' ./gradlew assembleRelease
  ```
  Peça a senha ao dono do projeto na hora; não grave em arquivo do projeto, não imprima no terminal, não coloque em commit.
- `android/local.properties` (caminho do SDK) é da máquina e também fica fora do git.

## Estado atual

UI v2 concluída e aprovada (Resumo → Previsão → Saldos → Cartão → Movimentações → Lançar → Mais).
Correções v3 (C-01..C-09) executadas em 24/10/2026, na mesma rodada (incluindo C-03 e C-04) — ver `docs/correcoes-eyes-wide-v3.md`.
Rodada combinada de 24/10/2026: "Entenda este número" no herói, "Colocar em dia", teto do motor, fixos de cartão no herói, C-10/C-11/C-12 e categorias — ver `docs/decisoes.md`.
Falta: gerar no Mac o APK 8 e o build 4 e testar no iPhone (inclui o C-08, que não reproduz no Chromium) — ver `docs/pendencias.md`.
