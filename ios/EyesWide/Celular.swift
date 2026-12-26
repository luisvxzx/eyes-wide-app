import LocalAuthentication
import SwiftUI
import UserNotifications

// MARK: - Lembretes
/// O HTML entrega a lista dos próximos avisos ({quando: "2026-11-09T09:00", titulo, texto}, na hora do aparelho)
/// e ela substitui a anterior. Tudo local: nenhum servidor envolvido.
enum Lembretes {
    static func pede(_ resposta: @escaping (Bool) -> Void) {
        UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound]) { sim, _ in DispatchQueue.main.async { resposta(sim) } }
    }

    static func troca(_ lista: String) {
        guard let d = lista.data(using: .utf8), let avisos = try? JSONSerialization.jsonObject(with: d) as? [[String: Any]] else { return }
        let centro = UNUserNotificationCenter.current(), leitor = DateFormatter()
        leitor.locale = Locale(identifier: "en_US_POSIX")
        leitor.dateFormat = "yyyy-MM-dd'T'HH:mm"
        centro.removeAllPendingNotificationRequests()
        for (n, a) in avisos.enumerated() {
            guard let quando = a["quando"] as? String, let data = leitor.date(from: quando), data > Date() else { continue }
            let c = UNMutableNotificationContent()
            c.title = a["titulo"] as? String ?? "EYES WIDE"
            c.body = a["texto"] as? String ?? ""
            c.sound = .default
            let partes = Calendar.current.dateComponents([.year, .month, .day, .hour, .minute], from: data)
            centro.add(UNNotificationRequest(identifier: "ew-\(n)", content: c, trigger: UNCalendarNotificationTrigger(dateMatching: partes, repeats: false)))
        }
    }
}

// MARK: - Abrir com Face ID, Touch ID ou o código do iPhone
final class Trava: ObservableObject {
    static let unica = Trava()
    private static let chave = "ew.trava", foraSemTrancar: TimeInterval = 60   // sair rapidinho não pede de novo
    @Published private(set) var trancado: Bool
    private var saiuEm: Date?, conferindo = false

    private init() { trancado = UserDefaults.standard.bool(forKey: Self.chave) }

    var ligada: Bool { UserDefaults.standard.bool(forKey: Self.chave) }

    func saiu() { if saiuEm == nil { saiuEm = Date() } }
    func voltou() {
        guard let s = saiuEm else { return }   // a própria janela do Face ID tira o app da frente: cancelar não pode pedir de novo sem parar
        if ligada, Date().timeIntervalSince(s) > Self.foraSemTrancar { trancado = true }
        saiuEm = nil
        if trancado { desbloqueia() }
    }
    func desbloqueia() { confere { certo, semCodigo in if certo || semCodigo { self.trancado = false } } }   // tirar o código do iPhone já exige o código

    /// Ligar e desligar também pedem a digital, o rosto ou o código. Responde: ligada agora, falta cadastrar código.
    func muda(_ ligar: Bool, _ resposta: @escaping (Bool, Bool) -> Void) {
        confere { certo, semCodigo in
            if certo || (semCodigo && !ligar) { UserDefaults.standard.set(ligar, forKey: Self.chave); resposta(ligar, false) }
            else if semCodigo { resposta(false, true) }
        }
    }

    private func confere(_ fim: @escaping (_ certo: Bool, _ semCodigo: Bool) -> Void) {
        guard !conferindo else { return }
        let c = LAContext()
        var erro: NSError?
        guard c.canEvaluatePolicy(.deviceOwnerAuthentication, error: &erro) else { fim(false, erro?.code == LAError.passcodeNotSet.rawValue); return }
        conferindo = true
        c.evaluatePolicy(.deviceOwnerAuthentication, localizedReason: "Confirme que é você para ver suas finanças") { certo, _ in
            DispatchQueue.main.async { self.conferindo = false; fim(certo, false) }
        }
    }
}

/// Por cima do app: trancado, ou enquanto ele está fora da frente com a trava ligada (a miniatura dos apps recentes não mostra os números).
struct Cadeado: View {
    @ObservedObject var trava: Trava
    @Environment(\.scenePhase) private var fase

    var body: some View {
        ZStack {
            if trava.trancado || (trava.ligada && fase != .active) {
                EstadoTema.fundoEscuro.ignoresSafeArea()
                if trava.trancado {
                    Button(action: trava.desbloqueia) {
                        VStack(spacing: 14) {
                            Image(systemName: "lock.fill").font(.system(size: 34))
                            Text("EYES WIDE trancado").font(.headline)
                            Text("Toque para desbloquear").font(.subheadline)
                        }
                        .foregroundColor(Color(red: 184 / 255, green: 230 / 255, blue: 46 / 255))
                        .frame(maxWidth: .infinity, maxHeight: .infinity)
                        .contentShape(Rectangle())
                    }
                }
            }
        }
        .onAppear { if trava.trancado { trava.desbloqueia() } }
        .onChange(of: fase) { nova in
            if nova == .background { trava.saiu() } else if nova == .active { trava.voltou() }
        }
    }
}
