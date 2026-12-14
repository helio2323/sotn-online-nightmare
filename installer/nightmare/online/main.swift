import AppKit
import SwiftUI

final class Installer: NSObject, ObservableObject, NSWindowDelegate {
    @Published var directory = FileManager.default.homeDirectoryForCurrentUser
        .appendingPathComponent("Games/sotn-nightmare").path
    @Published var status = "O download começa quando você confirmar."
    @Published var fraction = 0.0
    @Published var working = false
    @Published var installed = false
    @Published var desktop = true
    var playURL: URL {
        URL(fileURLWithPath: directory).appendingPathComponent("Nightmare Edition.app")
    }

    func finish() {
        let source = Bundle.main.bundleURL.appendingPathComponent("Contents/Helpers/Nightmare Edition.app")
        do {
            let desk = desktop ? try FileManager.default.url(for: .desktopDirectory, in: .userDomainMask,
                                                             appropriateFor: nil, create: true) : nil
            _ = try Shortcuts.install(source: source, destination: URL(fileURLWithPath: directory), desktop: desk)
            let note = (try? String(contentsOfFile: directory + "/data/nightmare-setup.txt", encoding: .utf8))?
                .trimmingCharacters(in: .whitespacesAndNewlines) ?? ""
            switch note {
            case "ready": status = "Ultimate 1.5 ativo. Use Join para entrar na partida."
            case "kept": status = "Seleção mantida. Para trocar, use Preparar Ultimate 1.5 em Mods."
            case "space": status = "Libere 5 GB e abra o jogo para montar o Ultimate."
            case let value where value.hasPrefix("missing "):
                status = "Falta conferir " + value.dropFirst(8) + ". Adicione em Importar e abra o jogo."
            default: status = "Instalado. Abra o jogo para terminar a configuração do Ultimate."
            }
        } catch {
            status = "Jogo instalado. Falha ao criar o atalho. Use Mostrar no Finder para abrir o jogo."
        }
    }
    private var output = ""

    func windowShouldClose(_ sender: NSWindow) -> Bool { !working }
    func pick() {
        let dialog = NSOpenPanel()
        dialog.canChooseDirectories = true
        dialog.canCreateDirectories = true
        dialog.canChooseFiles = false
        dialog.prompt = "Escolher pasta"
        dialog.message = "Escolha uma pasta vazia ou uma instalação anterior do Nightmare."
        if dialog.runModal() == .OK, let url = dialog.url { directory = url.path }
    }
    func progress(_ text: String) {
        output = String((output + text).suffix(1400))
        if output.contains("Preparando Ultimate") {
            status = "Preparando o Ultimate 1.5. Pode levar alguns minutos…"
            fraction = 0.99
        } else if output.contains("Conferindo arquivos") {
            status = "Conferindo os arquivos e instalando…"
            fraction = 0.97
        } else if output.contains("Conferindo SOTN") {
            status = "Verificando a integridade do pacote…"
            fraction = 0.93
        } else if let match = output.range(of: #"[0-9]+[.,][0-9]+%"#, options: [.regularExpression, .backwards]),
                  let percent = Double(output[match].dropLast().replacingOccurrences(of: ",", with: ".")) {
            fraction = percent * 0.009
            status = "Baixando o pacote  ·  \(Int(percent))%"
        }
    }
    func start() {
        let task = Process()
        let pipe = Pipe()
        guard let source = Bundle.main.path(forResource: "download", ofType: "sh") else {
            status = "Instalador incompleto. Baixe o arquivo novamente."
            return
        }
        task.executableURL = URL(fileURLWithPath: "/bin/sh")
        task.arguments = [source, directory]
        task.environment = ["HOME": NSHomeDirectory(), "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
                            "TMPDIR": NSTemporaryDirectory(), "LANG": "en_US.UTF-8"]
        task.standardOutput = pipe
        task.standardError = pipe
        output = ""
        working = true
        fraction = 0
        status = "Conectando ao servidor…"
        do { try task.run() } catch {
            working = false
            status = error.localizedDescription
            return
        }
        DispatchQueue.global(qos: .userInitiated).async {
            while true {
                let data = pipe.fileHandleForReading.availableData
                if data.isEmpty { break }
                let text = String(decoding: data, as: UTF8.self)
                DispatchQueue.main.async { self.progress(text) }
            }
            task.waitUntilExit()
            DispatchQueue.main.async {
                self.working = false
                self.installed = task.terminationStatus == 0
                if self.installed {
                    self.fraction = 1
                    self.finish()
                } else {
                    self.fraction = 0
                    self.status = self.output.split(whereSeparator: { $0.isNewline }).last.map(String.init)
                        ?? "Confira o destino e tente novamente."
                }
            }
        }
    }
}

struct Panel: View {
    @ObservedObject var model: Installer
    var body: some View {
        VStack(alignment: .leading, spacing: 15) {
            ZStack(alignment: .bottomLeading) {
                if let image = Bundle.main.image(forResource: "eclipse") {
                    Image(nsImage: image).resizable().scaledToFill().frame(width: 560,height: 148).clipped()
                }
                LinearGradient(colors: [.black.opacity(0.93),.clear], startPoint: .leading, endPoint: .trailing)
                VStack(alignment: .leading,spacing: 5) {
                    Text("S O T N   O N L I N E     /     B E T A   v0.1").font(.caption.bold()).foregroundColor(.yellow)
                    Text("Nightmare Edition").font(.custom("Georgia", size: 35))
                    Text("macOS  •  Apple Silicon  •  122 MB").font(.callout)
                }.padding(22)
            }.frame(width: 560,height: 148).clipped()
            VStack(alignment: .leading, spacing: 14) {
                Text("Pasta de instalação").font(.headline)
                HStack {
                    Text(model.directory).lineLimit(1).truncationMode(.middle).textSelection(.enabled)
                    Spacer()
                    Button("Alterar…") { model.pick() }.disabled(model.working || model.installed)
                }
                Text("Deixe seus discos de PS1, Saturn e PSP em Downloads (BIN, ISO ou ZIP). O instalador monta o Ultimate 1.5 e preserva seus saves.").foregroundColor(.secondary).fixedSize(horizontal:false,vertical:true)
                Toggle("Criar atalho na Mesa", isOn: $model.desktop)
                    .disabled(model.working || model.installed)
                ProgressView(value:model.fraction).tint(.mint)
                Text(model.status).font(.callout).lineLimit(3).frame(height:44,alignment:.topLeading)
                HStack {
                    if model.installed {
                        Button("Mostrar no Finder") { NSWorkspace.shared.open(URL(fileURLWithPath:model.directory)) }
                    }
                    Spacer()
                    Button("Fechar") { NSApp.terminate(nil) }.disabled(model.working)
                    Button(model.installed ? "Jogar agora" : "Baixar e instalar") {
                        if model.installed {
                            let url = Bundle(url: model.playURL)?.bundleIdentifier == Shortcuts.gameID
                                ? model.playURL
                                : URL(fileURLWithPath:model.directory).appendingPathComponent("Jogar SOTN Nightmare.command")
                            if NSWorkspace.shared.open(url) { NSApp.terminate(nil) }
                        } else { model.start() }
                    }.disabled(model.working).keyboardShortcut(.defaultAction)
                }
            }.padding(.horizontal,22).padding(.bottom,22)
        }.frame(width:560).preferredColorScheme(.dark)
    }
}
let application = NSApplication.shared
let model = Installer()
let window = NSWindow(contentViewController: NSHostingController(rootView: Panel(model:model)))
window.title = "Instalar Nightmare Edition"
window.styleMask = [.titled, .closable, .miniaturizable]
window.delegate = model
window.isReleasedWhenClosed = false
window.center()
let observer = NotificationCenter.default.addObserver(forName:NSWindow.willCloseNotification,object:window,queue:.main) { _ in NSApp.terminate(nil) }
application.setActivationPolicy(.regular)
window.makeKeyAndOrderFront(nil)
application.activate(ignoringOtherApps:true)
application.run()
