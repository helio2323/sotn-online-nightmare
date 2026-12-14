"""Build the installer and sign its nested launcher before signing the outer bundle."""
from pathlib import Path
import os
import plistlib
import shutil
import subprocess

HERE = Path(__file__).resolve().parent


def bundle(path, icons, game=False):
    resources = path / "Contents/Resources"
    resources.mkdir(parents=True)
    binary = path / "Contents/MacOS/Nightmare"
    binary.parent.mkdir()
    info = dict(CFBundleIdentifier="site.nightmare." + ("game" if game else "installer"),
                CFBundleName=path.stem, CFBundleExecutable="Nightmare", CFBundleIconFile="Nightmare.icns",
                CFBundlePackageType="APPL", CFBundleVersion="10", CFBundleShortVersionString="0.1.10",
                LSMinimumSystemVersion="13.0", NSHighResolutionCapable=True)
    if game:
        info["LSUIElement"] = True
    else:
        info["NSDesktopFolderUsageDescription"] = "Criar o atalho do Nightmare na Mesa quando solicitado."
    (path / "Contents/Info.plist").write_bytes(plistlib.dumps(info))
    shutil.copyfile(icons / "Nightmare.icns", resources / "Nightmare.icns")
    sources = ["game.swift"] if game else ["main.swift", "shortcuts.swift"]
    subprocess.run(["swiftc", "-target", "arm64-apple-macosx13.0", "-O", *sources, "-o", binary],
                   check=True, cwd=HERE)
    return resources


def sign(app):
    identity = os.environ.get("NIGHTMARE_DEVELOPER_ID", "-")
    flags = [] if identity == "-" else ["--options", "runtime", "--timestamp"]
    subprocess.run(["codesign", "-s", identity, "--force", *flags, app], check=True)
    subprocess.run(["codesign", "--verify", "--deep", "--strict", app], check=True)


def build_mac(tmp, icons, script, out):
    app = tmp / "Instalar Nightmare.app"
    resources = bundle(app, icons)
    launcher = app / "Contents/Helpers/Nightmare Edition.app"
    bundle(launcher, icons, True)
    sign(launcher)
    shutil.copyfile(script, resources / "download.sh")
    shutil.copyfile(HERE.parents[2] / "launcher/assets/nightmare/eclipse.png", resources / "eclipse.png")
    sign(app)
    subprocess.run(["ditto", "-c", "-k", "--keepParent", "--norsrc", app, out / "Nightmare-Mac.zip"], check=True)
