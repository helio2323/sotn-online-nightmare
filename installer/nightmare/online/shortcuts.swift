import AppKit

enum Shortcuts {
    static let name = "Nightmare Edition"
    static let gameID = "site.nightmare.game"
    static func install(source: URL, destination: URL, desktop: URL?) throws -> URL {
        let app = destination.appendingPathComponent(name + ".app")
        let fm = FileManager.default
        guard Bundle(url: source)?.bundleIdentifier == gameID else { throw CocoaError(.fileReadCorruptFile) }
        if fm.fileExists(atPath: app.path) {
            guard Bundle(url: app)?.bundleIdentifier == gameID,
                  try app.resourceValues(forKeys: [.isSymbolicLinkKey]).isSymbolicLink != true else {
                throw CocoaError(.fileWriteFileExists)
            }
            let tmp = destination.appendingPathComponent(".nightmare-" + UUID().uuidString + ".app")
            defer { try? fm.removeItem(at: tmp) }
            try fm.copyItem(at: source, to: tmp)
            _ = try fm.replaceItemAt(app, withItemAt: tmp)
        } else {
            try fm.copyItem(at: source, to: app)
        }
        if let desktop = desktop {
            let shortcut = desktop.appendingPathComponent(name)
            if fm.fileExists(atPath: shortcut.path) {
                guard let target = try? URL(resolvingAliasFileAt: shortcut, options: [.withoutUI, .withoutMounting]),
                      target.standardizedFileURL.path == app.standardizedFileURL.path else {
                    throw CocoaError(.fileWriteFileExists)
                }
            } else {
                let data = try app.bookmarkData(options: .suitableForBookmarkFile,
                                                includingResourceValuesForKeys: nil, relativeTo: nil)
                try URL.writeBookmarkData(data, to: shortcut)
            }
            NSWorkspace.shared.noteFileSystemChanged(desktop.path)
        }
        return app
    }
}
