import SwiftUI

/// EYES WIDE para iPhone: o app é o mesmo HTML do painel, rodando dentro de um WKWebView.
/// Este arquivo só monta a janela; o trabalho está em Tela.swift.
@main
struct EyesWideApp: App {
    @StateObject private var estado = EstadoTema()

    var body: some Scene {
        WindowGroup {
            Tela(estado: estado)
                .ignoresSafeArea()   // a página cuida das áreas seguras (notch, Dynamic Island, barra de baixo)
                .background((estado.escuro ? EstadoTema.fundoEscuro : EstadoTema.fundoClaro).ignoresSafeArea())
                .overlay(Cadeado(trava: Trava.unica))
                .preferredColorScheme(estado.escuro ? .dark : .light)   // relógio e bateria acompanham o tema do app
        }
    }
}

/// Tema atual do app (o HTML avisa quando muda).
final class EstadoTema: ObservableObject {
    static let fundoEscuro = Color(red: 12 / 255, green: 13 / 255, blue: 16 / 255)
    static let fundoClaro = Color(red: 245 / 255, green: 246 / 255, blue: 248 / 255)
    @Published var escuro: Bool
    init() { escuro = Espelho.ler()["termometro.tema"] != "light" }   // abre já no tema que a pessoa escolheu
}
