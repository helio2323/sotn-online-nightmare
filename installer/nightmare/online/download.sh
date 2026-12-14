#!/bin/sh
# Built with the versioned URL, byte count and SHA-256 of one verified release.
set -eu
url='@URL@'
sha='@SHA@'
size=@SIZE@
platform='@PLATFORM@'
fail() { printf '%s\n' "$*" >&2; exit 1; }
[ "$(uname -s):$(uname -m)" = "$platform" ] || fail "Este instalador é para $platform."
command -v curl >/dev/null || fail "Instale o curl para baixar o pacote."
work=$(mktemp -d "${TMPDIR:-/tmp}/nightmare.XXXXXXXX") || exit 1
trap 'rm -rf "$work"' EXIT
trap 'exit 1' HUP INT TERM
file="$work/${url##*/}"
install_package() {
    printf '%s\n' "Baixando o Nightmare…"
    curl -fS --progress-bar --proto '=https' --connect-timeout 15 --max-time 1800 --retry 2 \
        --max-filesize "$size" -o "$file" "$url" || fail "Falha no download. Confira a conexão e tente de novo."
    [ "$(wc -c <"$file" | tr -d ' ')" = "$size" ] || fail "Download incompleto."
    printf '%s  %s\n' "$sha" "${url##*/}" >"$work/SHA256SUMS.txt"
    cat >"$work/instalar.sh" <<'OFFLINE_NIGHTMARE'
@INSTALL@
OFFLINE_NIGHTMARE
    /bin/sh "$work/instalar.sh" --sem-gui --sim --destino "$dest"
}
if [ "$platform" = 'Darwin:arm64' ]; then
    dest=$1
    install_package
    exit
fi
icon="$work/Nightmare.png"
base64 -d >"$icon" <<'ICON_BASE64'
@LOGO@
ICON_BASE64
dialog() {
    if zenity --help-all 2>&1 | grep -q -- '--window-icon'; then
        zenity --window-icon="$icon" "$@"
    elif zenity --help-all 2>&1 | grep -q -- '--icon='; then
        zenity --icon="$icon" "$@"
    else
        zenity "$@"
    fi
}
shortcuts() {
    "$dest/python/bin/python3" -I - "$dest" "$icon" "$1" <<'PYTHON'
import os
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(sys.argv[1]).resolve()
logo = root / "Nightmare-v01.png"
source = root / "SOTN Online Nightmare.desktop"
if not source.is_file() or any(x in str(root) for x in "%\\\n\r"):
    sys.exit("O caminho não é compatível com atalhos. Use jogar-sotn-nightmare.sh.")

def put(path, content, mode):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(content)
    Path(tmp.name).chmod(mode)
    os.replace(tmp.name, path)

put(logo, Path(sys.argv[2]).read_bytes(), 0o644)
data = source.read_text(encoding="utf8")
data = "\n".join(line for line in data.splitlines() if not line.startswith("Icon=")) + "\nIcon=" + str(logo) + "\n"
put(source, data.encode(), 0o755)
if sys.argv[3] == "yes":
    desktop = Path.home() / "Desktop"
    try:
        name = subprocess.check_output(["xdg-user-dir", "DESKTOP"], text=True).strip()
        if name:
            desktop = Path(name)
    except (FileNotFoundError, subprocess.CalledProcessError):
        pass
    if not desktop.is_dir() or desktop.resolve() == Path.home():
        sys.exit("Use o atalho na pasta de instalação.")
    link = desktop / "Nightmare Edition.desktop"
    if link.is_symlink() or (link.exists() and link.read_bytes() != data.encode()):
        sys.exit("Já existe outro atalho na área de trabalho. O anterior foi mantido.")
    put(link, data.encode(), 0o755)
PYTHON
}
dest="${XDG_DATA_HOME:-$HOME/.local/share}/sotn-nightmare"
if [ "${1:-}" = --destino ] && [ -n "${2:-}" ] && [ "${3:-}" = --sim ]; then
    dest=$2
    install_package
    shortcuts "${4:-no}" || :
elif command -v zenity >/dev/null && [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then
    dest=$(dialog --entry --title='Nightmare Edition • Linux' --width=520 \
        --text='Pasta do Nightmare • 158 MB de download. Os saves serão preservados.\nDeixe seus discos de PS1, Saturn e PSP em Downloads (BIN, ISO ou ZIP).' --entry-text="$dest") || exit 0
    [ -n "$dest" ] || exit 0
    (install_package >"$work/log" 2>&1) &
    job=$!
    (while kill -0 "$job" 2>/dev/null; do
        bytes=$(wc -c <"$file" 2>/dev/null || echo 0)
        echo "$((bytes*95/size))"
        if [ "$bytes" -ge "$size" ]; then echo '# Instalando e preparando Ultimate 1.5. Pode levar alguns minutos…'; fi
        sleep 1
    done; echo 100) | dialog --progress --title='Nightmare Edition' --text='Baixando…' --no-cancel --auto-close || :
    if ! wait "$job"; then
        dialog --error --no-markup --text="$(tail -c 450 "$work/log")"; exit 1
    fi
    make_link=no
    if dialog --question --text='Criar um atalho do Nightmare na área de trabalho?'; then make_link=yes; fi
    shortcuts "$make_link" || dialog --warning --text='Instalação concluída. Use o atalho na pasta do jogo.'
    note=$(head -c 64 "$dest/data/nightmare-setup.txt" 2>/dev/null || :)
    case "$note" in
        ready) message="Ultimate 1.5 ativo. Use Join para entrar na partida." ;;
        kept) message="Seleção mantida. Para trocar, use Preparar Ultimate 1.5 em Mods." ;;
        missing*) message="Falta conferir ${note#missing }. Adicione em Importar." ;;
        space) message="Libere 5 GB para montar o Ultimate." ;;
        *) message="Instalado. Abra o jogo para terminar a configuração do Ultimate." ;;
    esac
    if dialog --question --no-markup --text="$message Abrir o jogo agora?"; then
        "$dest/jogar-sotn-nightmare.sh" >/dev/null 2>&1 &
    fi
else
    printf '\nNIGHTMARE EDITION  /  Linux x64\nDownload de 158 MB. Deixe seus discos de PS1, Saturn e PSP em Downloads.\nPasta [%s] ' "$dest"
    read -r chosen
    dest=${chosen:-$dest}
    printf 'Instalar em "%s"? [s/N] ' "$dest"
    read -r answer
    case "$answer" in [sSyY]|sim) install_package;; *) exit 0;; esac
    printf 'Criar atalho na área de trabalho? [S/n] '
    read -r answer || answer=n
    case "$answer" in [nN]|nao) shortcuts no || :;; *) shortcuts yes || :;; esac
fi
