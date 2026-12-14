#!/bin/sh
# Instalador do SOTN Online Nightmare para macOS (instalar.command) e Linux (instalar.sh).
#
# Fica ao lado do pacote SOTN-Nightmare-<versão>-<plataforma>.zip e do SHA256SUMS.txt. Confere o
# SHA256 do pacote com as ferramentas do sistema ANTES de executar qualquer coisa dele, extrai só
# o Python que vem no pacote para uma pasta temporária e roda o instalador com ele: não precisa de
# Python instalado no computador nem de internet. Argumentos são repassados ao instalador
# (ex.: --destino PASTA --sem-gui --sim).

AQUI=$(cd "$(dirname "$0")" && pwd) || exit 1

falha() {
    echo "ERRO: $*" >&2
    exit 2
}

case "$(uname -s)" in
    Darwin) PLAT=macos ;;
    Linux) PLAT=linux ;;
    *) falha "sistema não suportado: $(uname -s)" ;;
esac

PACOTE=""
QTD=0
for p in "$AQUI"/SOTN-Nightmare-*-"$PLAT".zip; do
    [ -f "$p" ] || continue
    PACOTE=$p
    QTD=$((QTD + 1))
done
[ "$QTD" -eq 0 ] && falha "não encontrei o pacote SOTN-Nightmare-<versão>-$PLAT.zip nesta pasta ($AQUI)."
[ "$QTD" -gt 1 ] && falha "há $QTD pacotes para $PLAT nesta pasta: deixe só o da versão que quer instalar."
NOME=$(basename "$PACOTE")

[ -f "$AQUI/SHA256SUMS.txt" ] || falha "falta o SHA256SUMS.txt ao lado do pacote: baixe-o junto com o pacote."
ESPERADO=$(awk -v n="$NOME" '{ f = $2; sub(/^\*/, "", f); if (f == n) print tolower($1) }' "$AQUI/SHA256SUMS.txt" | tail -n 1)
[ -n "$ESPERADO" ] || falha "o SHA256SUMS.txt não lista $NOME."

echo "Conferindo $NOME..."
if command -v shasum >/dev/null 2>&1; then
    REAL=$(shasum -a 256 "$PACOTE" | awk '{ print tolower($1) }')
elif command -v sha256sum >/dev/null 2>&1; then
    REAL=$(sha256sum "$PACOTE" | awk '{ print tolower($1) }')
else
    falha "não achei shasum nem sha256sum para conferir o pacote."
fi
[ "$REAL" = "$ESPERADO" ] || falha "o pacote $NOME está corrompido ou incompleto (o SHA256 não confere com o SHA256SUMS.txt). Baixe-o de novo. Nada foi instalado."

TMP=$(mktemp -d "${TMPDIR:-/tmp}/sotn-nightmare.XXXXXX") || falha "não consegui criar uma pasta temporária."
trap 'rm -rf "$TMP"' EXIT
trap 'exit 130' INT TERM HUP

INST="app/installer/nightmare/nightmare_install.py"
if command -v unzip >/dev/null 2>&1; then
    unzip -q "$PACOTE" 'python/*' "$INST" -d "$TMP" || falha "não consegui extrair o Python do pacote."
elif command -v bsdtar >/dev/null 2>&1; then
    bsdtar -xf "$PACOTE" -C "$TMP" 'python/*' "$INST" || falha "não consegui extrair o Python do pacote."
else
    falha "não achei unzip nem bsdtar para abrir o pacote."
fi
PY="$TMP/python/bin/python3"
[ -x "$PY" ] || falha "o pacote não traz o Python para $PLAT (python/bin/python3)."

# -I: o Python isolado não lê variáveis PYTHON*, nem o site do usuário, nem a pasta atual
"$PY" -I "$TMP/$INST" instalar --pacote "$PACOTE" "$@"
exit $?
