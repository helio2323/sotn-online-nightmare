// Public tests use tiny, synthetic inputs only.
import assert from "node:assert/strict";
import {createCipheriv, createHash, randomBytes} from "node:crypto";
import {test} from "node:test";
import {decode, derive} from "../../../launcher/nightmare_restore.mjs";

const {key} = derive("1".repeat(32));
const source = Buffer.from("synthetic bytes only");
const digest = createHash("sha256").update(source).digest("hex");
const iv = randomBytes(12);
const cipher = createCipheriv("aes-256-gcm", key, iv);
cipher.setAAD(Buffer.from("PS1"));
const data = Buffer.concat([cipher.update(source), cipher.final()]);
const file = Buffer.concat([iv, cipher.getAuthTag(), data]);

async function read(bytes, slot="PS1", hash=digest) {
    const pieces = [bytes.subarray(0, 5), bytes.subarray(5, 27), bytes.subarray(27)];
    const out = [];
    for await (const part of decode(pieces, slot, key, source.length, hash, () => {})) out.push(part);
    return Buffer.concat(out);
}
test("handles split headers and validates the original data", async () => {
    assert.deepEqual(await read(file), source);
    assert.throws(() => derive("invalid"), /key/);
});
test("rejects incomplete, surplus or unauthenticated content", async () => {
    await assert.rejects(read(file.subarray(1)), /length/);
    await assert.rejects(read(Buffer.concat([file, source])), /length/);
    await assert.rejects(read(file, "PSP"));
    const corrupt = Buffer.from(file);
    corrupt[12] ^= 1;
    await assert.rejects(read(corrupt));
    await assert.rejects(read(file, "PS1", "bad"), /digest/);
});
