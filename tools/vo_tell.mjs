// vo_tell.mjs - voice a daily short's spoken lines with ElevenLabs v3 (voice ids come from lines.json; keep your cast in local/cast).
// node tools/vo_tell.mjs <lines.json> <outdir> [--quota]   lines: [{id, voice, text}]
import fs from "node:fs"; import path from "node:path";
import { secret } from "./hconf.mjs";
const key = secret("ELEVENLABS_API_KEY");
const [, , linesF, out] = process.argv;
const q = await (await fetch("https://api.elevenlabs.io/v1/user/subscription", { headers: { "xi-api-key": key } })).json();
console.log("chars left", q.character_limit - q.character_count);
if (process.argv.includes("--quota")) process.exit(0);
for (const l of JSON.parse(fs.readFileSync(linesF, "utf8"))) {
  const f = path.join(out, `${l.id}.mp3`); if (fs.existsSync(f)) { console.log("cached", l.id); continue; }
  const r = await fetch(`https://api.elevenlabs.io/v1/text-to-speech/${l.voice}?output_format=mp3_44100_128`, {
    method: "POST", headers: { "xi-api-key": key, "Content-Type": "application/json" },
    body: JSON.stringify({ text: l.text, model_id: "eleven_v3" }) });
  if (!r.ok) throw new Error(`${l.id} ${r.status} ${(await r.text()).slice(0, 200)}`);
  fs.writeFileSync(f, Buffer.from(await r.arrayBuffer())); console.log("ok", l.id);
}
