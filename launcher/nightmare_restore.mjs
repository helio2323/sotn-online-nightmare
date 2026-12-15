// Restore one authenticated private backup into a new, installer-owned temporary file.
// The restore key is read only from stdin and never travels in an HTTP request.
import {createDecipheriv, createHash, createHmac} from "node:crypto";
import {createWriteStream, readFileSync} from "node:fs";
import {get} from "node:https";
import {pipeline} from "node:stream/promises";

export function derive(code) {
    if (!/^[0-9a-f]{32}$/.test(code)) throw Error("key");
    const key = createHash("sha256").update(code).digest();
    return {key, folder: createHmac("sha256", key).update("nightmare-backup-v1").digest("hex")};
}

function download(folder, slot, expected) {
    return new Promise((resolve, reject) => {
        const url = new URL("/nightmare/backup-v1/" + folder + "/" + slot + ".enc",
                            "https://vmi2988659.contaboserver.net");
        const req = get(url, response => {
            if (response.statusCode !== 200 || Number(response.headers["content-length"]) !== expected + 28) {
                response.destroy();
                reject(Error(response.statusCode === 404 ? "key" : "download"));
            } else resolve(response);
        });
        req.setTimeout(45000, () => req.destroy(Error("timeout")));
        req.on("error", reject);
    });
}

export async function* decode(input, slot, key, expected, digest, notify) {
    let header = Buffer.alloc(0), decipher, count = 0;
    const hash = createHash("sha256");
    for await (let block of input) {
        if (!decipher) {
            const take = Math.min(28 - header.length, block.length);
            header = Buffer.concat([header, block.subarray(0, take)]);
            block = block.subarray(take);
            if (header.length < 28) continue;
            decipher = createDecipheriv("aes-256-gcm", key, header.subarray(0, 12));
            decipher.setAAD(Buffer.from(slot));
            decipher.setAuthTag(header.subarray(12));
        }
        count += block.length;
        if (count > expected) throw Error("length");
        const clear = decipher.update(block);
        hash.update(clear);
        notify(count);
        yield clear;
    }
    if (!decipher || count !== expected) throw Error("length");
    decipher.final();
    if (hash.digest("hex") !== digest) throw Error("digest");
}

async function main() {
    const [slot, path, size, digest] = process.argv.slice(2);
    const expected = Number(size);
    if (!["PS1","Saturn","PSP"].includes(slot) || !Number.isSafeInteger(expected)) throw Error("arguments");
    const {key, folder} = derive(readFileSync(0, "ascii").trim());
    const response = await download(folder, slot, expected);
    let last = 0;
    await pipeline(decode(response, slot, key, expected, digest, n => {
        if (n - last >= 4194304 || n === expected) {
            console.log(n);
            last = n;
        }
    }), createWriteStream(path, {flags:"wx", mode:0o600}));
}

if (import.meta.main) main().catch(err => {
    process.exitCode = err.message === "key" ? 2 : err.code === "ENOSPC" ? 3 : 1;
});
