# EYES WIDE

**See beyond the numbers. / Veja além dos números.**

**EN —** Most finance apps tell you where your money went. EYES WIDE tells you where it is going: it projects the next months from your income, fixed bills, card bills and installments, and day-to-day spending, so you know ahead of time how much will be left and which month will be tight.

**PT —** A maioria dos apps de finanças mostra para onde o dinheiro foi. O EYES WIDE mostra para onde ele vai: projeta os próximos meses a partir da sua renda, contas fixas, faturas e parcelas do cartão e gastos do dia a dia, para você saber com antecedência quanto vai sobrar e qual mês vai apertar.

> **100% offline.** No account, no server, no network requests. Your data stays only on your device.
> **100% offline.** Sem conta, sem servidor, sem requisição de rede. Seus dados ficam só no seu aparelho.

> **Sample data is fictitious.** Every name and amount in the demo data, tests, docs and images is made up.
> **Os dados de exemplo são fictícios.** Todos os nomes e valores dos dados de demonstração, testes, documentos e imagens são inventados.

---

## Screenshots / Prints

| Resumo (Summary) | Previsão (Forecast) | Cartão (Cards) |
|---|---|---|
| <img src="docs/prints/resumo.png" alt="Resumo: how much should be left this month and the forecast for next month" width="260"> | <img src="docs/prints/previsao.png" alt="Previsão: projected balance for a month, broken down by income, fixed bills, cards and daily spending" width="260"> | <img src="docs/prints/cartao.png" alt="Cartões: open card bill and the next months" width="260"> |

_Demo data, fictitious. The interface is in Brazilian Portuguese. / Dados de demonstração, fictícios. A interface é em português._

---

## What it does / O que ele faz

**EN**
- **Month summary (Resumo):** how much should be left this month, how much you saved against your goal, and next month's forecast side by side in two numbers: what is left with what is already logged, and what is left including estimates.
- **Monthly forecast (Previsão):** the projected balance for any month, broken down into income, fixed bills, card bills and estimated daily spending.
- **Upcoming months:** a horizon view of the months ahead, so you can spot the tight one early.
- **Cards (Cartão):** open bill, closing and due dates, and the estimated bills for the coming months.
- **Explain this number ("Entenda este número"):** a breakdown of how the month's main number was calculated.
- **Simulate before logging ("Simular antes de lançar"):** see how an expense would change the forecast before you save it.

**PT**
- **Resumo do mês:** quanto deve sobrar no mês, quanto você guardou em relação à meta e a previsão do próximo mês lado a lado em dois números: a sobra com o que já está lançado e a sobra com as estimativas.
- **Previsão mensal (Previsão):** o saldo previsto de qualquer mês, dividido em entradas, saídas fixas, cartões e diários estimados.
- **Próximos meses:** visão do horizonte para você enxergar cedo qual mês vai apertar.
- **Cartões (Cartão):** fatura em aberto, datas de fechamento e vencimento e as faturas estimadas dos próximos meses.
- **"Entenda este número":** a conta aberta de como o número principal do mês foi calculado.
- **"Simular antes de lançar":** veja como um gasto mudaria a previsão antes de salvar.

## Why / Por quê

**EN —** Tracking the past doesn't answer the question people actually have: *will I make it to the end of the month, and what about the next ones?* EYES WIDE is built around that question. It is manual entry by design (no bank connection), and it turns what you log into a forward-looking forecast.

**PT —** Olhar para o passado não responde à pergunta que as pessoas realmente têm: *vou chegar ao fim do mês, e os próximos?* O EYES WIDE foi construído em torno dessa pergunta. O cadastro é manual por decisão de projeto (sem conexão bancária) e transforma o que você lança em uma previsão para frente.

## Status / Situação

**EN —** In development, not finished. The forecast engine and the main screens (Summary, Forecast, Cards) work and are covered by a Playwright test suite (203 tests), plus fast engine tests that need no browser. The latest Android and iOS builds still need to be generated and checked on a device. The app is not on the app stores. There is no AI or Grok feature in the app yet.

**PT —** Em desenvolvimento, não finalizado. O motor de previsão e as telas principais (Resumo, Previsão, Cartão) funcionam e são cobertos por uma suíte de testes Playwright (203 testes) e por testes rápidos do motor, sem navegador. As builds mais recentes de Android e iOS ainda precisam ser geradas e conferidas no aparelho. O app não está nas lojas. Ainda não há nenhum recurso de IA ou Grok no app.

## Roadmap: Grok integration (planned) / Integração com o Grok (planejada)

**EN —** *Planned, not implemented.* The next step is to add Grok through the xAI API (OpenAI-compatible) as an optional assistant on top of the forecast:
- **Explain the forecast in plain words:** why a month looks tight and what is driving the number.
- **What-if scenarios:** for example, "what if I cut daily spending by 10%?" or "what if I pay this installment early?"
- **Auto-categorize statement entries:** suggest a category for each entry, so spending by category stays accurate with less manual work.

**Privacy by default:** these features would be opt-in, the app stays 100% offline unless you turn them on, and only aggregated numbers (totals per month or category, no personal details) would be sent to the API.

**PT —** *Planejado, não implementado.* O próximo passo é adicionar o Grok pela API da xAI (compatível com a da OpenAI) como um assistente opcional sobre a previsão:
- **Explicar a previsão em palavras simples:** por que um mês parece apertado e o que está pesando no número.
- **Cenários "e se":** por exemplo, "e se eu cortar 10% dos gastos diários?" ou "e se eu antecipar esta parcela?"
- **Categorizar lançamentos automaticamente:** sugerir a categoria de cada lançamento, para os gastos por categoria ficarem certos com menos trabalho manual.

**Privacidade por padrão:** esses recursos seriam opcionais, o app continua 100% offline enquanto você não ligar, e só números agregados (totais por mês ou categoria, sem dados pessoais) seriam enviados à API.

## How to run / Como rodar

**Browser / Navegador**
- Open / Abra `build/app/eyes-wide-app.html` (single file, works offline / arquivo único, funciona offline).
- On Windows, `pc/Abrir EYES WIDE.bat` serves it on `localhost:8000` to avoid `file://` warnings. / No Windows, `pc/Abrir EYES WIDE.bat` serve o app em `localhost:8000` para evitar avisos de `file://`.
- Demo with sample data / Demonstração com dados de exemplo: `python ferramentas/gerar_teste.py` creates / cria `eyes-wide-teste.html` (in-memory storage only / armazenamento só em memória).

**Android / iOS:** thin WebView shells in `android/` and `ios/` load the same HTML. / Cascas WebView em `android/` e `ios/` carregam o mesmo HTML.

**Tests / Testes**
```
pip install playwright
python -m playwright install chromium
python testes/rodar.py painel-termometro.html
```

<details>
<summary>Project layout / Estrutura do projeto</summary>

| Path | What it is |
|---|---|
| `build/motor.js` | Calculation engine, no screen code; shared by the app and the spreadsheet panel |
| `build/template2.html` | UI shared by the app and the spreadsheet panel |
| `build/app/` | App-only code (onboarding, entry sheet, local storage) and the built single-file app |
| `ferramentas/gerar.py` | Builds everything and copies the app HTML to the Android and iOS shells |
| `painel-termometro.html`, `Codigo.gs` | Panel version that reads a Google Sheets spreadsheet (optional) |
| `testes/` | Playwright test suite and golden numbers |
| `docs/` | Specs, design decisions and the UI prototype (in Portuguese) |

</details>

## Privacy / Privacidade

**EN —** EYES WIDE runs entirely on your device. No account, no server, no analytics, no network requests. Your data is stored locally (browser `localStorage` / the app's own storage) and can be backed up from the app. There is no bank connection: you type entries in or import a statement file (OFX/CSV), which is read on the device.

**PT —** O EYES WIDE roda inteiramente no seu aparelho. Sem conta, sem servidor, sem analytics, sem requisição de rede. Seus dados ficam guardados localmente (`localStorage` do navegador / armazenamento do próprio app) e podem ser salvos em backup pelo app. Não há conexão com banco: você lança à mão ou importa um arquivo de extrato (OFX/CSV), lido no próprio aparelho.

## Built by / Feito por

**EN —** Built by **Luis Valerio** ([@luisvxzx](https://github.com/luisvxzx)), who designs Grok Bots. EYES WIDE was built by directing AI coding agents: Luis defined the product, the calculation rules and the design, and steered the agents that wrote and tested the code.

**PT —** Feito por **Luis Valerio** ([@luisvxzx](https://github.com/luisvxzx)), que desenha Grok Bots. O EYES WIDE foi construído dirigindo agentes de código de IA: o Luis definiu o produto, as regras de cálculo e o design, e orientou os agentes que escreveram e testaram o código.

## License / Licença

[MIT](LICENSE)
