#!/usr/bin/env python3 -I
"""test_geminiimg: request shape, quote/refusal rules and response parsing against a LOCAL fake server (no network, no key, no money)."""
import base64, importlib.util, json, os, pathlib, sys, tempfile, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
R = pathlib.Path(__file__).resolve().parent.parent
seen = {}
class H(BaseHTTPRequestHandler):
    def do_POST(self):
        seen["path"] = self.path; seen["key"] = self.headers.get("x-goog-api-key"); seen["body"] = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        out = json.dumps({"modelVersion": "gemini-nano-banana-3", "usageMetadata": {"totalTokenCount": 7}, "candidates": [{"content": {"parts": [{"text": "hi"}, {"inlineData": {"mimeType": "image/png", "data": base64.b64encode(b"PNGDATA").decode()}}]}}]}).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(out))); self.end_headers(); self.wfile.write(out)
    def log_message(self, *a): pass
srv = HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
os.environ["GEMINI_API_BASE"] = f"http://127.0.0.1:{srv.server_port}/v1beta"
sp = importlib.util.spec_from_file_location("geminiimg", R / "tools/geminiimg.py"); G = importlib.util.module_from_spec(sp); sp.loader.exec_module(G)
tmp = pathlib.Path(tempfile.mkdtemp()); G.LOG = str(tmp / "log.jsonl"); bad = []
def ok(c, m):
    if not c: bad.append(m)
ref = tmp / "r.png"; ref.write_bytes(b"x")
os.environ.pop("GEMINI_API_KEY", None)
r, m = G.generate("p", str(tmp / "o.png"), dry_run=True, refs=[str(ref)]); ok(r and "DRY-RUN" in m and "$0.0504" in m, f"dry-run quote: {m}")
r, m = G.generate("p", str(tmp / "o.png")); ok(r and "DRY-RUN" in m and not (tmp / "o.png").exists(), f"no --yes must not send: {m}")
r, m = G.generate("p", str(tmp / "o.png"), yes=True); ok(not r and "GEMINI_API_KEY" in m and not seen, f"no key must refuse before any request: {m} {seen}")
r, m = G.generate("p", str(tmp / "o.png"), model="nope", yes=True); ok(not r and "no price" in m, f"unknown model: {m}")
r, m = G.generate("p", str(tmp / "o.png"), size="9K", yes=True); ok(not r and "no price" in m, f"unknown size: {m}")
r, m = G.generate("p", str(tmp / "o.png"), refs=[str(ref)] * 15, yes=True); ok(not r and "15 refs" in m, f"ref cap: {m}")
os.environ["GEMINI_API_KEY"] = "test-key"
r, m = G.generate("hello", str(tmp / "o.png"), model="gemini-nano-banana-3", size="2K", aspect="16:9", refs=[str(ref)], yes=True)
ok(r and (tmp / "o.png").read_bytes() == b"PNGDATA", f"fake-server round trip: {m}")
ok(seen.get("path", "").endswith("/models/gemini-nano-banana-3:generateContent") and seen["key"] == "test-key", f"url/key: {seen.get('path')} {seen.get('key')}")
b = seen["body"]; ok(b["generationConfig"]["imageConfig"] == {"aspectRatio": "16:9", "imageSize": "2K"} and b["generationConfig"]["responseModalities"] == ["IMAGE"], f"config: {b['generationConfig']}")
ok(len(b["contents"][0]["parts"]) == 2 and "inlineData" in b["contents"][0]["parts"][1], "ref not attached")
line = json.loads((tmp / "log.jsonl").read_text().splitlines()[-1]); ok(line["modelVersion"] == "gemini-nano-banana-3" and line["requested_model"] == "gemini-nano-banana-3" and line["est_usd"] == 0.0504, f"log: {line}")
print("geminiimg tests: " + ("OK" if not bad else f"{len(bad)} FAIL {bad}")); sys.exit(1 if bad else 0)
