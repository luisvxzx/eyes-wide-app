# EYES WIDE

**See beyond the numbers.**

**EN —** Most finance apps tell you where your money went. EYES WIDE tells you where it is going: it projects the next months from your income, fixed bills, card installments and day-to-day spending, so you can see ahead of time how much will be left and which month will be tight.

**PT —** A maioria dos apps de finanças mostra para onde o dinheiro foi. O EYES WIDE mostra para onde ele vai: projeta os próximos meses a partir da sua renda, contas fixas, parcelas do cartão e gastos do dia a dia, para você saber com antecedência quanto vai sobrar e qual mês vai apertar.

> **100% offline.** No account, no server, no network requests. Your data stays only on your device (browser `localStorage` / the app's own storage).
> **100% offline.** Sem conta, sem servidor, sem requisição de rede. Seus dados ficam só no seu aparelho.

> **Sample data is fictitious.** Every name and amount in the demo data, tests, docs and images is made up.
> **Os dados de exemplo são fictícios.** Todos os nomes e valores dos dados de demonstração, testes, documentos e imagens são inventados.

The app interface is in Brazilian Portuguese. / A interface do app é em português.

## Screenshots / Prints

| Resumo | Previsão | Cartão |
|---|---|---|
| <img src="docs/prints/resumo.png" alt="Resumo" width="260"> | <img src="docs/prints/previsao.png" alt="Previsão" width="260"> | <img src="docs/prints/cartao.png" alt="Cartão" width="260"> |

_Demo data, fictitious. / Dados de demonstração, fictícios._

## Try it / Experimente

- **Browser:** open `build/app/eyes-wide-app.html` (single file, works offline).
  On Windows, `pc/Abrir EYES WIDE.bat` serves it on `localhost:8000` to avoid `file://` warnings.
- **Demo with sample data:** `python ferramentas/gerar_teste.py` creates `eyes-wide-teste.html` (in-memory storage only).
- **Android / iOS:** thin WebView shells in `android/` and `ios/` load the same HTML.

## Project layout / Estrutura

| Path | What it is |
|---|---|
| `build/template2.html` | Calculation engine + UI, shared by the app and the spreadsheet panel |
| `build/app/` | App-only code (onboarding, entry sheet, local storage) and the built single-file app |
| `ferramentas/gerar.py` | Builds everything and copies the app HTML to the Android and iOS shells |
| `painel-termometro.html`, `Codigo.gs` | Panel version that reads a Google Sheets spreadsheet (optional) |
| `testes/` | Playwright test suite and golden numbers |
| `docs/` | Specs, design decisions and the UI prototype (in Portuguese) |

## Tests / Testes

```
pip install playwright
python -m playwright install chromium
python testes/rodar.py painel-termometro.html
```

## License / Licença

[MIT](LICENSE)
