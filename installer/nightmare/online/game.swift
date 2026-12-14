import AppKit

// Always resolve the installation next to this app, including on external drives.
let root = Bundle.main.bundleURL.deletingLastPathComponent()
let script = root.appendingPathComponent("Jogar SOTN Nightmare.command")
let command = Process()
command.executableURL = URL(fileURLWithPath: "/bin/sh")
command.arguments = [script.path]
command.currentDirectoryURL = root
command.environment = ["PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "HOME": NSHomeDirectory(),
                       "TMPDIR": NSTemporaryDirectory(), "LANG": "en_US.UTF-8"]
func failed(_ message: String) -> Never {
    NSApplication.shared.activate(ignoringOtherApps: true)
    let alert = NSAlert()
    alert.messageText = "Nightmare Edition"
    alert.informativeText = message
    alert.runModal()
    exit(1)
}
guard FileManager.default.fileExists(atPath: script.path) else {
    failed("Mantenha o aplicativo junto à instalação do Nightmare. Para a Mesa, use um atalho.")
}
do { try command.run() } catch { failed(error.localizedDescription) }
command.waitUntilExit()
if command.terminationStatus != 0 {
    failed("O launcher fechou com erro. Confira a instalação em " + root.path)
}
