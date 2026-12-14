#!/bin/sh
# Convert the original transparent PNG to native application icon containers.
set -eu
cd "$(dirname "$0")"
out=$1
mkdir -p "$out/Nightmare.iconset"
for side in 16 32 128 256 512; do
    name="$out/Nightmare.iconset/icon_${side}x${side}"
    sips -Z "$side" Nightmare.png --out "$name.png" >/dev/null
    sips -Z "$((side * 2))" Nightmare.png --out "$name@2x.png" >/dev/null
done
iconutil -c icns "$out/Nightmare.iconset" -o "$out/Nightmare.icns"
for size in 16 24 32 48 64 128 256; do
    sips -Z "$size" Nightmare.png --out "$out/$size.png" >/dev/null
done
# ICO embeds the PNG frames unmodified, with offsets stored in a little-endian directory.
node - "$out" <<'JS'
const fs = require('node:fs'), out = process.argv[2]
const sizes = [16,24,32,48,64,128,256]
const frames = sizes.map(size => fs.readFileSync(out + '/' + size + '.png'))
const header = Buffer.alloc(6 + frames.length * 16)
header.writeUInt16LE(1,2)
header.writeUInt16LE(frames.length,4)
let pos = header.length
frames.forEach((frame, i) => {
    const start = 6 + i * 16
    header[start] = header[start + 1] = sizes[i] % 256
    header.writeUInt16LE(1, start + 4)
    header.writeUInt16LE(32, start + 6)
    header.writeUInt32LE(frame.length, start + 8)
    header.writeUInt32LE(pos, start + 12)
    pos += frame.length
})
fs.writeFileSync(out + '/Nightmare.ico', Buffer.concat([header,...frames]))
JS
