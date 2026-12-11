// hconf.mjs - same lookup rules as hconf.py for node tools: env > <repo>/.env > local/.env > $HARNESS_HOME/.env
import fs from "node:fs"; import os from "node:os"; import path from "node:path"; import { fileURLToPath } from "node:url";
export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
export const HOME = process.env.HARNESS_HOME || path.join(os.homedir(), ".daily-harness");
export const STATE = path.join(HOME, "state");
export function secret(name, required = true) {
  if (process.env[name]) return process.env[name];
  for (const f of [path.join(ROOT, ".env"), path.join(ROOT, "local", ".env"), path.join(HOME, ".env")]) {
    if (!fs.existsSync(f)) continue;
    const m = fs.readFileSync(f, "utf8").match(new RegExp("^" + name + "=(.*)$", "m"));
    if (m) return m[1].trim().replace(/^["']|["']$/g, "");
  }
  if (required) throw new Error(`missing ${name}: put it in ${path.join(ROOT, ".env")} (see .env.example)`);
  return "";
}
