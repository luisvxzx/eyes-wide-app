import SwiftUI
import UIKit
import WebKit

// MARK: - Espelho dos dados em arquivo
/// O iOS pode limpar o armazenamento do navegador interno (localStorage) quando falta espaço.
/// Por isso cada gravação do app também vai para um arquivo próprio, e ao abrir o app
/// devolvemos ao navegador o que estiver faltando. Assim os lançamentos não se perdem.
enum Espelho {
    private static var arquivo: URL {
        let pasta = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("EyesWide", isDirectory: true)
        try? FileManager.default.createDirectory(at: pasta, withIntermediateDirectories: true)
        return pasta.appendingPathComponent("dados.json")
    }

    static func ler() -> [String: String] {
        guard let d = try? Data(contentsOf: arquivo),
              let o = try? JSONSerialization.jsonObject(with: d) as? [String: String] else { return [:] }
        return o
    }

    static func gravar(_ chave: String, _ valor: String?) {
        var tudo = ler()
        if let valor = valor { tudo[chave] = valor } else { tudo.removeValue(forKey: chave) }
        if let d = try? JSONSerialization.data(withJSONObject: tudo) {
            try? d.write(to: arquivo, options: [.atomic, .completeFileProtectionUntilFirstUserAuthentication])
        }
    }
}

// MARK: - Servidor interno
/// Entrega o index.html de dentro do app no endereço eyeswide://app/ .
/// Uma origem fixa e própria faz o armazenamento do navegador funcionar de forma confiável.
final class ServidorLocal: NSObject, WKURLSchemeHandler {
    static let esquema = "eyeswide"
    static let inicio = URL(string: "eyeswide://app/index.html")!

    func webView(_ webView: WKWebView, start tarefa: WKURLSchemeTask) {
        guard let url = tarefa.request.url else { return }
        var nome = url.path.isEmpty || url.path == "/" ? "index.html" : String(url.path.dropFirst())
        if nome.contains("..") { nome = "index.html" }
        let base = (nome as NSString).deletingPathExtension, ext = (nome as NSString).pathExtension
        guard let caminho = Bundle.main.url(forResource: base, withExtension: ext), let dados = try? Data(contentsOf: caminho) else {
            tarefa.didFailWithError(URLError(.fileDoesNotExist)); return
        }
        let tipo = ext == "html" ? "text/html" : ext == "json" ? "application/json" : ext == "png" ? "image/png" : "application/octet-stream"
        let resp = HTTPURLResponse(url: url, statusCode: 200, httpVersion: "HTTP/1.1",
                                   headerFields: ["Content-Type": tipo + (ext == "html" ? "; charset=utf-8" : ""), "Cache-Control": "no-cache"])!
        tarefa.didReceive(resp)
        tarefa.didReceive(dados)
        tarefa.didFinish()
    }

    func webView(_ webView: WKWebView, stop tarefa: WKURLSchemeTask) {}
}

// MARK: - Tela
struct Tela: UIViewRepresentable {
    @ObservedObject var estado: EstadoTema

    func makeCoordinator() -> Coordenador { Coordenador(estado: estado) }

    func makeUIView(context: Context) -> WKWebView {
        let conf = WKWebViewConfiguration()
        conf.setURLSchemeHandler(ServidorLocal(), forURLScheme: ServidorLocal.esquema)
        conf.websiteDataStore = .default()
        conf.allowsInlineMediaPlayback = true

        let uc = WKUserContentController()
        uc.add(context.coordinator, name: "ew")
        uc.addUserScript(WKUserScript(source: Self.scriptInicio(), injectionTime: .atDocumentStart, forMainFrameOnly: true))
        uc.addUserScript(WKUserScript(source: Self.scriptSemZoom, injectionTime: .atDocumentEnd, forMainFrameOnly: true))
        conf.userContentController = uc

        let web = WKWebView(frame: .zero, configuration: conf)
        web.isOpaque = false
        web.backgroundColor = UIColor(red: 12 / 255, green: 13 / 255, blue: 16 / 255, alpha: 1)
        web.scrollView.backgroundColor = web.backgroundColor
        web.scrollView.contentInsetAdjustmentBehavior = .never   // a página usa env(safe-area-inset-*)
        web.scrollView.bounces = false
        web.allowsBackForwardNavigationGestures = false
        web.navigationDelegate = context.coordinator
        web.uiDelegate = context.coordinator
        if #available(iOS 16.4, *) { web.isInspectable = true }   // permite depurar pelo Safari do Mac
        context.coordinator.web = web
        web.load(URLRequest(url: ServidorLocal.inicio))
        return web
    }

    func updateUIView(_ web: WKWebView, context: Context) {
        let cor = estado.escuro ? UIColor(red: 12 / 255, green: 13 / 255, blue: 16 / 255, alpha: 1)
                                : UIColor(red: 245 / 255, green: 246 / 255, blue: 248 / 255, alpha: 1)
        web.backgroundColor = cor
        web.scrollView.backgroundColor = cor
    }

    /// Roda antes de qualquer script da página: devolve dados que o iOS tenha apagado
    /// e cria a ponte window.EWNativo que o app usa (mesmos nomes da versão Android).
    static func scriptInicio() -> String {
        let salvo = Espelho.ler()
        let json = (try? JSONSerialization.data(withJSONObject: salvo)).flatMap { String(data: $0, encoding: .utf8) } ?? "{}"
        return """
        (function () {
          var E = \(json);
          try { for (var k in E) { if (localStorage.getItem(k) === null) localStorage.setItem(k, E[k]); } } catch (e) {}
          var marca = function () { document.documentElement.classList.add("ew-ios"); };
          if (document.documentElement) marca(); else document.addEventListener("readystatechange", marca, { once: true });
          var m = function (o) { try { window.webkit.messageHandlers.ew.postMessage(o); } catch (e) {} };
          window.EWNativo = {
            salvarBackup: function (nome, texto) { m({ tipo: "backup", nome: String(nome), texto: String(texto) }); },
            tema: function (escuro) { m({ tipo: "tema", escuro: !!escuro }); },
            espelho: function (chave, valor) { m({ tipo: "espelho", chave: String(chave), valor: valor == null ? null : String(valor) }); },
            lembretes: function (lista) { m({ tipo: "lembretes", lista: String(lista) }); },
            pedeLembretes: function () { m({ tipo: "pedeLembretes" }); },
            travaLigada: function () { return \(Trava.unica.ligada); },
            trava: function (ligar) { m({ tipo: "trava", ligar: !!ligar }); }
          };
        })();
        """
    }

    /// Campos com letra pequena fazem o iPhone dar zoom ao tocar; num app isso só atrapalha.
    static let scriptSemZoom = """
    (function () {
      var v = document.querySelector('meta[name=viewport]');
      if (v && v.content.indexOf('maximum-scale') < 0) v.content += ', maximum-scale=1';
    })();
    """

    // MARK: Coordenador: recebe os pedidos do HTML e mostra as janelas do sistema
    final class Coordenador: NSObject, WKScriptMessageHandler, WKNavigationDelegate, WKUIDelegate {
        let estado: EstadoTema
        weak var web: WKWebView?
        init(estado: EstadoTema) { self.estado = estado }

        func userContentController(_ uc: WKUserContentController, didReceive msg: WKScriptMessage) {
            guard let o = msg.body as? [String: Any], let tipo = o["tipo"] as? String else { return }
            switch tipo {
            case "espelho":
                if let chave = o["chave"] as? String {
                    Espelho.gravar(chave, o["valor"] as? String)
                    // o script de abertura leva uma cópia dos dados; renova para a próxima carga da página
                    // (sem isto, "Apagar todos os dados" traria os dados de volta ao recarregar)
                    uc.removeAllUserScripts()
                    uc.addUserScript(WKUserScript(source: Tela.scriptInicio(), injectionTime: .atDocumentStart, forMainFrameOnly: true))
                    uc.addUserScript(WKUserScript(source: Tela.scriptSemZoom, injectionTime: .atDocumentEnd, forMainFrameOnly: true))
                }
            case "tema":
                let escuro = (o["escuro"] as? Bool) ?? true
                Espelho.gravar("termometro.tema", escuro ? "dark" : "light")
                DispatchQueue.main.async { self.estado.escuro = escuro }
            case "backup":
                if let nome = o["nome"] as? String, let texto = o["texto"] as? String { compartilhaBackup(nome, texto) }
            case "lembretes":
                if let lista = o["lista"] as? String { Lembretes.troca(lista) }
            case "pedeLembretes":
                Lembretes.pede { [weak self] sim in self?.avisaPagina("lembretesOk(\(sim))") }
            case "trava":
                Trava.unica.muda((o["ligar"] as? Bool) ?? false) { [weak self] ligada, semCodigo in self?.avisaPagina("travaMudou(\(ligada), \(semCodigo))") }
            default: break
            }
        }
        private func avisaPagina(_ chamada: String) { web?.evaluateJavaScript("window.EW_APP && EW_APP." + chamada, completionHandler: nil) }

        /// Backup: abre a folha de compartilhar do iPhone (Salvar em Arquivos, AirDrop, WhatsApp, e-mail…).
        /// O app só marca "último backup" se a pessoa concluiu.
        private func compartilhaBackup(_ nome: String, _ texto: String) {
            let url = FileManager.default.temporaryDirectory.appendingPathComponent(nome.replacingOccurrences(of: "/", with: "-"))
            do { try texto.data(using: .utf8)?.write(to: url, options: .atomic) } catch { return }
            let vc = UIActivityViewController(activityItems: [url], applicationActivities: nil)
            vc.completionWithItemsHandler = { [weak self] _, concluiu, _, _ in
                if concluiu { self?.web?.evaluateJavaScript("window.EW_APP && EW_APP.backupFeito && EW_APP.backupFeito()", completionHandler: nil) }
            }
            apresenta(vc)
        }

        @discardableResult
        private func apresenta(_ vc: UIViewController) -> Bool {
            guard let web = web, var topo = web.window?.rootViewController else { return false }
            while let p = topo.presentedViewController { topo = p }
            if let pop = vc.popoverPresentationController {
                pop.sourceView = web
                pop.sourceRect = CGRect(x: web.bounds.midX, y: web.bounds.midY, width: 1, height: 1)
            }
            topo.present(vc, animated: true)
            return true
        }

        // Nada de fora abre dentro do app: links externos vão para o Safari.
        func webView(_ webView: WKWebView, decidePolicyFor acao: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
            guard let url = acao.request.url else { decisionHandler(.cancel); return }
            if url.scheme == ServidorLocal.esquema || url.scheme == "about" || url.scheme == "blob" || url.scheme == "data" {
                decisionHandler(.allow); return
            }
            UIApplication.shared.open(url)
            decisionHandler(.cancel)
        }

        // Se o sistema matar o processo do navegador (pouca memória), recarrega em vez de deixar a tela branca.
        func webViewWebContentProcessDidTerminate(_ webView: WKWebView) { webView.load(URLRequest(url: ServidorLocal.inicio)) }

        // confirm() e alert() do HTML: sem isto, no iPhone eles não aparecem e o "Apagar"/"Restaurar" nunca confirmaria.
        func webView(_ webView: WKWebView, runJavaScriptConfirmPanelWithMessage texto: String, initiatedByFrame frame: WKFrameInfo,
                     completionHandler: @escaping (Bool) -> Void) {
            let a = UIAlertController(title: nil, message: texto, preferredStyle: .alert)
            a.addAction(UIAlertAction(title: "Cancelar", style: .cancel) { _ in completionHandler(false) })
            a.addAction(UIAlertAction(title: "OK", style: .default) { _ in completionHandler(true) })
            if !apresenta(a) { completionHandler(false) }   // o WebKit exige resposta sempre
        }

        func webView(_ webView: WKWebView, runJavaScriptAlertPanelWithMessage texto: String, initiatedByFrame frame: WKFrameInfo,
                     completionHandler: @escaping () -> Void) {
            let a = UIAlertController(title: nil, message: texto, preferredStyle: .alert)
            a.addAction(UIAlertAction(title: "OK", style: .default) { _ in completionHandler() })
            if !apresenta(a) { completionHandler() }
        }
    }
}
