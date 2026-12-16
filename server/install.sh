#!/bin/sh
# Run as root from a reviewed checkout or its five-file server bundle.
set -eu
cd "$(dirname "$0")/.."
dest=/opt/nightmare-lobby
if ! systemctl is-active --quiet nightmare-lobby && [ -n "$(ss -Hlun 'sport = :47882')" ]; then
    echo 'Porta 47882 ocupada' >&2
    exit 1
fi
install -d -m 755 "$dest" "$dest/server" "$dest/link"
install -m 644 server/lobby.py "$dest/server/"
install -m 644 link/lobby_wire.py "$dest/link/"
touch "$dest/server/__init__.py" "$dest/link/__init__.py"
install -m 644 server/nightmare-lobby.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable nightmare-lobby
systemctl restart nightmare-lobby
sleep 1
systemctl is-active --quiet nightmare-lobby
if ufw status | grep -q 'Status: active'; then
    ufw allow proto udp from 0.0.0.0/0 to any port 47882 comment 'Nightmare lobby'
fi
