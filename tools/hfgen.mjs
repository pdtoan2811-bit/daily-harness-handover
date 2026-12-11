#!/usr/bin/env node
// hfgen — the ONLY way scripts and chats should spend Higgsfield credits.
//
// Why a wrapper: every Higgsfield retake costs full credits (one finished video
// was counted at 160 credits), the installed higgsfield-* skills tell the agent
// NOT to pre-estimate cost, and the owner once lost $17 to unasked image runs. So the rule lives here, in code, not in a prompt:
//   1. price the job first (`higgsfield generate cost`, free),
//   2. refuse above a cap (HF_MAX_CREDITS, default 40) unless --max raises it,
//   3. refuse without --yes (the chat must have asked the owner: count, model, credits),
//   4. refuse when HF_NO_SPEND=1 (set in the overnight units: no unattended spend),
//   5. log every job to $HARNESS_HOME/state/higgsfield-usage.jsonl.
//
// Usage:
//   hfgen cost   <model> [higgsfield args…]                 price only, spends nothing
//   hfgen create <model> [args…] --yes [--max N] [--out DIR] [--tag ITEM]
//   hfgen virality <video.mp4> --yes [--max N] [--tag ITEM] score a finished video (brain_activity)
//   hfgen balance                                            credits left + plan
//   hfgen ledger [--days 7]                                  what was spent
//
// Everything after <model> that hfgen doesn't own is passed straight to the CLI,
// e.g. hfgen create seedance_2_5 --prompt "…" --aspect_ratio 9:16 --duration 5 --yes
import { spawnSync } from "node:child_process";
import { appendFileSync, mkdirSync, readFileSync, existsSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { join, resolve, extname, dirname } from "node:path";

const LEDGER = process.env.HF_LEDGER || join(process.env.HARNESS_HOME || join(homedir(), ".daily-harness"), "state", "higgsfield-usage.jsonl");
const DEFAULT_CAP = Number(process.env.HF_MAX_CREDITS || 40);
const OWN = new Set(["--yes", "--max", "--out", "--tag", "--days"]);

function die(msg, code = 2) { console.error(`hfgen: ${msg}`); process.exit(code); }

function hf(args, { json = true } = {}) {
  const r = spawnSync("higgsfield", json ? [...args, "--json"] : args, { encoding: "utf8", maxBuffer: 64 << 20 });
  if (r.error) die(`could not run higgsfield (${r.error.message}) — is the CLI installed?`);
  const out = (r.stdout || "").trim();
  if (r.status !== 0) {
    const err = (r.stderr || out).trim();
    if (/not authenticated|session expired|login/i.test(err)) die("not signed in — run `higgsfield auth login`");
    if (/no workspace/i.test(err)) die("no workspace selected — run `higgsfield workspace list` then `higgsfield workspace set <id>`");
    die(err.split("\n").slice(-6).join("\n"), r.status || 1);
  }
  if (!json) return out;
  try { return JSON.parse(out); } catch { return { raw: out }; }
}

// The CLI's JSON shapes aren't documented, so read them defensively: the first
// numeric field whose key smells like a price, and every media URL anywhere.
function findCredits(o) {
  let hit = null;
  (function walk(v, k = "") {
    if (hit !== null || v == null) return;
    if (typeof v === "number" && /credit|cost|price|amount|total/i.test(k)) { hit = v; return; }
    if (typeof v === "string" && /credit|cost|price/i.test(k) && /^\d+(\.\d+)?$/.test(v)) { hit = Number(v); return; }
    if (typeof v === "object") for (const [kk, vv] of Object.entries(v)) walk(vv, kk);
  })(o);
  return hit;
}
function findUrls(o) {
  const urls = new Set();
  (function walk(v) {
    if (typeof v === "string" && /^https?:\/\/\S+\.(png|jpe?g|webp|gif|mp4|mov|webm|mp3|wav|glb|svg)(\?|$)/i.test(v)) urls.add(v);
    else if (v && typeof v === "object") Object.values(v).forEach(walk);
  })(o);
  return [...urls];
}
function findIds(o) {
  const ids = new Set();
  (function walk(v, k = "") {
    if (typeof v === "string" && /^(id|job_id|jobId)$/.test(k)) ids.add(v);
    else if (v && typeof v === "object") for (const [kk, vv] of Object.entries(v)) walk(vv, kk);
  })(o);
  return [...ids];
}

function split(argv) {
  const own = {}, pass = [];
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (OWN.has(a)) {
      if (a === "--yes") own.yes = true;
      else own[a.slice(2)] = argv[++i];
    } else pass.push(a);
  }
  return { own, pass };
}

function log(row) {
  mkdirSync(dirname(LEDGER), { recursive: true });
  appendFileSync(LEDGER, JSON.stringify({ ts: new Date().toISOString(), cwd: process.cwd(), ...row }) + "\n");
}

async function download(urls, dir, stem) {
  if (!dir) return [];
  mkdirSync(dir, { recursive: true });
  const files = [];
  for (const [i, u] of urls.entries()) {
    const ext = extname(new URL(u).pathname) || ".bin";
    const f = resolve(dir, `${stem}${urls.length > 1 ? `-${i + 1}` : ""}${ext}`);
    const r = await fetch(u);
    if (!r.ok) { console.error(`hfgen: download failed ${r.status} ${u}`); continue; }
    writeFileSync(f, Buffer.from(await r.arrayBuffer()));
    files.push(f);
  }
  return files;
}

function gate(kind, model, pass, own) {
  if (process.env.HF_NO_SPEND === "1") die("HF_NO_SPEND=1 — this run may not spend Higgsfield credits (unattended jobs never do)");
  const cap = own.max ? Number(own.max) : DEFAULT_CAP;
  const quote = hf(kind === "workflow" ? ["generate", "cost", "workflow", model, ...pass] : ["generate", "cost", model, ...pass]);
  const credits = findCredits(quote);
  if (credits === null) die(`couldn't read a price from \`higgsfield generate cost\` — refusing to spend blind.\n${JSON.stringify(quote).slice(0, 400)}`);
  console.error(`hfgen: ${model} will cost ${credits} credits (cap ${cap})`);
  if (credits > cap) die(`${credits} credits is over the cap of ${cap}. Ask the owner, then pass --max ${Math.ceil(credits)}.`);
  if (!own.yes) die(`not approved. Ask the owner first ("1 × ${model}, ${credits} credits"), then re-run with --yes.`);
  return credits;
}

async function create(argv) {
  const [model, ...rest] = argv;
  if (!model) die("usage: hfgen create <model> [args…] --yes [--max N] [--out DIR] [--tag ITEM]");
  const { own, pass } = split(rest);
  const credits = gate("model", model, pass, own);
  const t0 = Date.now();
  const res = hf(["generate", "create", model, ...pass, "--wait"]);
  const urls = findUrls(res);
  const files = await download(urls, own.out, `${model}-${Date.now().toString(36)}`);
  const prompt = pass[pass.indexOf("--prompt") + 1] ?? null;
  log({ kind: "create", model, credits, jobIds: findIds(res), prompt: pass.includes("--prompt") ? prompt : null, urls, files, tag: own.tag ?? null, secs: Math.round((Date.now() - t0) / 1000) });
  console.log(JSON.stringify({ model, credits, urls, files }, null, 2));
}

async function virality(argv) {
  const [video, ...rest] = argv;
  if (!video || !existsSync(video)) die("usage: hfgen virality <video.mp4> --yes [--max N] [--tag ITEM]");
  const { own } = split(rest);
  const up = hf(["upload", "create", resolve(video)]);
  const uploadId = findIds(up)[0];
  if (!uploadId) die(`upload gave no id: ${JSON.stringify(up).slice(0, 300)}`);
  const pass = ["--video", uploadId];
  const credits = gate("model", "brain_activity", pass, own);
  const res = hf(["generate", "create", "brain_activity", ...pass, "--wait"]);
  log({ kind: "virality", model: "brain_activity", credits, jobIds: findIds(res), video: resolve(video), tag: own.tag ?? null });
  // Plain-text report is what a human (or the Today hand-off) reads.
  console.log(hf(["generate", "get", findIds(res)[0]], { json: false }));
}

function ledger(argv) {
  const { own } = split(argv);
  const days = Number(own.days || 7), since = Date.now() - days * 864e5;
  if (!existsSync(LEDGER)) return console.log(`no Higgsfield spend logged yet (${LEDGER})`);
  const rows = readFileSync(LEDGER, "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l)).filter((r) => Date.parse(r.ts) >= since);
  const by = {};
  for (const r of rows) (by[r.model] ??= { jobs: 0, credits: 0 }), by[r.model].jobs++, (by[r.model].credits += r.credits || 0);
  const total = rows.reduce((s, r) => s + (r.credits || 0), 0);
  console.log(`last ${days}d: ${rows.length} jobs, ${total} credits`);
  for (const [m, v] of Object.entries(by).sort((a, b) => b[1].credits - a[1].credits)) console.log(`  ${m.padEnd(28)} ${String(v.jobs).padStart(3)} jobs  ${v.credits} cr`);
}

const [cmd, ...argv] = process.argv.slice(2);
switch (cmd) {
  case "cost": {
    const [model, ...rest] = argv;
    if (!model) die("usage: hfgen cost <model> [args…]");
    const q = hf(["generate", "cost", model, ...split(rest).pass]);
    console.log(`${model}: ${findCredits(q) ?? "?"} credits`);
    break;
  }
  case "create": await create(argv); break;
  case "virality": await virality(argv); break;
  case "balance": console.log(hf(["account"], { json: false })); break;
  case "ledger": ledger(argv); break;
  default:
    console.log(readFileSync(new URL(import.meta.url), "utf8").split("\n").slice(1, 23).map((l) => l.replace(/^\/\/ ?/, "")).join("\n"));
}
