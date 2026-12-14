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
dest="${XDG_DATA_HOME:-$HOME/.local/share}/sotn-nightmare"
if [ "${1:-}" = --destino ] && [ -n "${2:-}" ] && [ "${3:-}" = --sim ]; then
    dest=$2
    install_package
elif command -v zenity >/dev/null && [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then
    dest=$(zenity --entry --title='Nightmare Edition • Linux' --width=520 \
        --text='Pasta do Nightmare • 158 MB de download. Os saves serão preservados.\nNa primeira abertura, selecione seus discos.' --entry-text="$dest") || exit 0
    [ -n "$dest" ] || exit 0
    (install_package >"$work/log" 2>&1) &
    job=$!
    (while kill -0 "$job" 2>/dev/null; do
        bytes=$(wc -c <"$file" 2>/dev/null || echo 0)
        echo "$((bytes*95/size))"
        if [ "$bytes" -ge "$size" ]; then echo '# Conferindo e instalando…'; fi
        sleep 1
    done; echo 100) | zenity --progress --title='Nightmare Edition' --text='Baixando…' --no-cancel --auto-close || :
    if ! wait "$job"; then
        zenity --error --no-markup --text="$(tail -c 450 "$work/log")"; exit 1
    fi
    if zenity --question --text='Instalação concluída. Abrir o jogo agora?'; then
        "$dest/jogar-sotn-nightmare.sh" >/dev/null 2>&1 &
    fi
else
    printf '\nNIGHTMARE EDITION  /  Linux x64\nDownload de 158 MB. Seus saves serão preservados.\nPasta [%s] ' "$dest"
    read -r chosen
    dest=${chosen:-$dest}
    printf 'Instalar em "%s"? [s/N] ' "$dest"
    read -r answer
    case "$answer" in [sSyY]|sim) install_package;; *) exit 0;; esac
fi
