#!/usr/bin/env node
// frame: one viewport PNG per time from a Hyperframes/three.js animatic, plus a colour-coverage report.
// usage: node kit3d/frame.mjs [--port 3051] [--dir hf_animatic] [--out DIR] [--url URL | --file index.html] [--tags] <t> [t...]
// Opens the composition itself (…/preview/index.html), NOT the studio shell. Own headless Chromium, no harness.
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
// plain playwright-core (patchright evaluates in an isolated world and cannot see window.__timelines). First that exists wins; set PLAYWRIGHT_CORE to override.
const CANDS = [process.env.PLAYWRIGHT_CORE, process.cwd() + "/node_modules/playwright-core", (process.env.HARNESS_HOME || process.env.HOME + "/.daily-harness") + "/node_modules/playwright-core"].filter(Boolean);
const require = createRequire(import.meta.url);
let chromium; for (const c of CANDS) { try { ({ chromium } = require(c)); break; } catch {} }
if (!chromium) { console.error("frame: no playwright-core found; set PLAYWRIGHT_CORE=/path/to/node_modules/playwright-core"); process.exit(3); }
const a = process.argv.slice(2), o = { port: 3051, dir: "hf_animatic", out: "frames", url: "" }, ts = [];
for (let i = 0; i < a.length; i++) {
  if (a[i] === "--port") o.port = a[++i]; else if (a[i] === "--dir") o.dir = a[++i];
  else if (a[i] === "--out") o.out = a[++i]; else if (a[i] === "--tags") o.tags = 1; else if (a[i] === "--file") o.url = "file://" + path.resolve(a[++i]); else if (a[i] === "--url") o.url = a[++i];
  else if (!isNaN(+a[i])) ts.push(+a[i]);
}
if (!ts.length) { console.error("give at least one time in seconds"); process.exit(2); }
if (!o.tags) o.css = ".tag{display:none!important}";
const url = o.url || `http://127.0.0.1:${o.port}/api/projects/${o.dir}/preview/index.html`;
fs.mkdirSync(o.out, { recursive: true });
const b = await chromium.launch({ headless: true, executablePath: process.env.CHROME || "/usr/bin/google-chrome", args: ["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
const p = await b.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 0.4 });
const T0 = Date.now(); await p.goto(url, { waitUntil: "load" }); if (process.env.FRAME_TIME) console.log("goto", Date.now() - T0);

if (o.css) await p.addStyleTag({ content: o.css });
const W = (fn, arg) => p.evaluate(fn, arg);
for (let i = 0; i < 100 && !(await p.evaluate(() => !!(window.__timelines && window.__timelines.main && window.__draw))); i++) await p.waitForTimeout(100);   // poll: rAF-polling waitForFunction starves under software GL
// colour coverage inside the page: quantise canvas pixels, report the biggest blocks and edge contact
// colour coverage from the screenshot itself (the GL buffer read-back was stale): quantise, report biggest blocks
const cov = (b64) => new Promise((res) => {
  const im = new Image(); im.onload = () => {
    const t = document.createElement("canvas"); t.width = 108; t.height = 192; const x = t.getContext("2d"); x.drawImage(im, 0, 0, 108, 192);
    const d = x.getImageData(0, 0, 108, 192).data, n = 108 * 192, bins = {};
    for (let i = 0; i < d.length; i += 4) { const k = (d[i] >> 5) + "." + (d[i + 1] >> 5) + "." + (d[i + 2] >> 5); bins[k] = (bins[k] || 0) + 1; }
    res(Object.entries(bins).sort((u, v) => v[1] - u[1]).slice(0, 3).map(([k, v]) => `${k}:${Math.round(100 * v / n)}%`).join(" "));
  }; im.src = "data:image/png;base64," + b64;
});
if (process.env.FRAME_TIME) console.log("ready", Date.now() - T0);
for (const t of ts) {
  await W((t) => { const m = window.__timelines.main; m.pause(); m.seek(t, false); if (window.__draw) window.__draw(window.__clock.t);
    // no Hyperframes runtime here: show only the clips alive at t (data-start/duration), like the runtime does
    document.querySelectorAll(".clip").forEach((e) => { const s = +e.dataset.start, d = +e.dataset.duration; e.style.visibility = t >= s && t < s + d ? "visible" : "hidden"; }); return window.__clock.t; }, t).then((c) => c !== t && console.log("clock", c));
  await p.waitForTimeout(150); if (process.env.FRAME_TIME) console.log("pre-shot", Date.now() - T0);
  const f = path.join(o.out, `t${t.toFixed(2).replace(".", "_")}.png`);
  const TS = Date.now(); const buf = await p.screenshot({ path: f, clip: { x: 0, y: 0, width: 1080, height: 1920 } });
  if (process.env.FRAME_TIME) console.log("shot ms", Date.now() - TS);
  console.log(`${f}  ${await W(() => [...document.querySelectorAll(".clip")].filter((e) => e.style.visibility === "visible").map((e) => e.innerText.split("\n")[0].slice(0, 60)).join(" | "))}  top colour blocks (3-bit rgb): ${await W(cov, buf.toString("base64"))}`);
}
await b.close();
