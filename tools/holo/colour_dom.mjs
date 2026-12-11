// holo colour measurement, DOM half: for each film time, list every visible text element inside the hologram layer with its bounding box
// (screen px, after the pane's 3D transform), computed ink colour and the product of opacities up the tree. The PIXEL half is colour.py.
// usage: node colour_dom.mjs <preview-url> <out.json> <t1,t2,...>
import { createRequire } from 'module'; import fs from 'fs'; import os from 'os';
const req = createRequire((process.env.HF_STUDIO_CLI_DIR || (os.homedir() + '/.daily-harness/studio-fork/packages/cli')) + '/package.json'); const puppeteer = req('puppeteer-core');
const [url, out, ts] = process.argv.slice(2); const times = ts.split(',').map(Number);
const chrome = fs.readdirSync(os.homedir() + '/.cache/puppeteer/chrome').map(d => os.homedir() + '/.cache/puppeteer/chrome/' + d + '/chrome-linux64/chrome').find(p => fs.existsSync(p));
const b = await puppeteer.launch({ executablePath: chrome, headless: true, args: ['--no-sandbox'] }); const pg = await b.newPage(); await pg.setViewport({ width: 1080, height: 1920 });
await pg.goto(url, { waitUntil: 'networkidle2', timeout: 90000 }); await new Promise(r => setTimeout(r, 4000));
const res = [];
for (const t of times) {
  await pg.evaluate(async (t) => { const p = window.__player; if (p?.renderSeek) p.renderSeek(t, { exact: true }); else if (window.__hf?.seek) window.__hf.seek(t); else for (const k of Object.keys(window.__timelines || {})) window.__timelines[k].pause().seek(t); window.gsap?.ticker?.tick?.(); await new Promise(r => setTimeout(r, 300)); }, t);
  const items = await pg.evaluate(() => {
    const o = []; const pas = [...document.querySelectorAll('.pa')];
    for (const pa of pas) {
      const shot = pa.id || pa.closest('[id]')?.id || '?';
      for (const el of pa.querySelectorAll('*')) {
        const own = [...el.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim()).map(n => n.textContent.trim()).join(' '); if (!own) continue;
        const cs = getComputedStyle(el); const svg = el instanceof SVGElement; const col = svg ? cs.fill : cs.color;
        let op = 1; for (let e = el; e && e !== document.body; e = e.parentElement) { const v = parseFloat(getComputedStyle(e).opacity); op *= isNaN(v) ? 1 : v; }
        const r = el.getBoundingClientRect(); if (r.width < 2 || r.height < 2) continue;
        o.push({ shot, text: own.slice(0, 40), cls: el.className?.baseVal ?? el.className, color: col, op: +op.toFixed(3), fs: parseFloat(cs.fontSize), fw: cs.fontWeight, x: r.left, y: r.top, w: r.width, h: r.height });
      }
    }
    return o;
  });
  res.push({ t, items });
}
fs.writeFileSync(out, JSON.stringify(res, null, 1)); await b.close(); console.log('dom ->', out, res.map(r => r.items.filter(i => i.op > .1).length).join(','));
