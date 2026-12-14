"""Build the installer and sign its nested launcher before signing the outer bundle."""
from pathlib import Path
import json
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
                CFBundlePackageType="APPL", CFBundleVersion="12", CFBundleShortVersionString="0.1.12",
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


def archive(app, dest):
    subprocess.run(["ditto", "-c", "-k", "--keepParent", app, dest], check=True)


def notarize(app, profile, tmp):
    # Staple the launcher before sealing its parent. It can be copied out
    # of the installer, so both applications need to validate independently.
    upload = tmp / (app.stem + ".zip")
    archive(app, upload)
    response = subprocess.run(
        ["xcrun", "notarytool", "submit", upload, "--keychain-profile", profile,
         "--wait", "--output-format", "json"], capture_output=True, text=True, check=True)
    result = json.loads(response.stdout)
    if result.get("status") != "Accepted":
        raise RuntimeError(f"Notarization {result.get('status')}. Check notarytool log {result.get('id')}")
    subprocess.run(["xcrun", "stapler", "staple", app], check=True)
    subprocess.run(["xcrun", "stapler", "validate", app], check=True)
    subprocess.run(["codesign", "--verify", "--deep", "--strict", app], check=True)
    subprocess.run(["spctl", "--assess", "--type", "execute", "--verbose=2", app], check=True)


def build_mac(tmp, icons, script, out):
    profile = os.environ.get("NIGHTMARE_NOTARY_PROFILE")
    if profile and not os.environ.get("NIGHTMARE_DEVELOPER_ID", "").startswith("Developer ID Application: "):
        raise ValueError("Notarization requires a Developer ID Application: identity")
    dest = out / "Nightmare-Mac.zip"
    if dest.exists():
        raise FileExistsError("Build in a fresh directory to keep earlier installers intact")
    app = tmp / "Instalar Nightmare.app"
    resources = bundle(app, icons)
    launcher = app / "Contents/Helpers/Nightmare Edition.app"
    bundle(launcher, icons, True)
    sign(launcher)
    if profile:
        notarize(launcher, profile, tmp)
    shutil.copyfile(script, resources / "download.sh")
    shutil.copyfile(HERE.parents[2] / "launcher/assets/nightmare/eclipse.png", resources / "eclipse.png")
    sign(app)
    if profile:
        notarize(app, profile, tmp)
    archive(app, dest)
