#!/usr/bin/env python3 -I
"""lessons: query LESSONS.md (134 KB, 300+ one-line tagged lessons) without reading it whole.
  python3 -I tools/lessons.py find voice takes audio      # best 8 matches, each cut to 220 chars, with its line number
  python3 -I tools/lessons.py find camera --tag daily -n 5  # --tag both|daily|realism ; -n how many
  python3 -I tools/lessons.py recent 10                    # newest 10
  python3 -I tools/lessons.py show 117                     # one lesson in full (line number from find)
  python3 -I tools/lessons.py tags                         # counts per tag
  python3 -I tools/lessons.py core [camera]                # LESSONS-CORE.md (rules in force, ~4k tokens) or one section of it by word
  python3 -I tools/lessons.py core --new                   # lessons newer than LESSONS-CORE.md's last cite (to curate)
Never `cat` LESSONS.md. To add a lesson: append ONE line `- YYYY-MM-DD [both|daily] lesson - why/evidence`."""
import pathlib, re, sys
F = pathlib.Path(__file__).resolve().parent.parent / "LESSONS.md"
RAW = F.read_text().splitlines()
L = [(i + 1, ln) for i, ln in enumerate(RAW) if ln.startswith("- ")]
CORE = F.parent / "LESSONS-CORE.md"

def full(no):  # the lesson line plus its indented continuation lines (numbered lists under a lesson)
    out = [RAW[no - 1]]
    for ln in RAW[no:]:
        if ln.startswith("  ") and ln.strip(): out.append(ln)
        else: break
    return "\n".join(out)

def core(rest):
    t = CORE.read_text()
    if rest and rest[0] == "--new":
        last = max([int(x) for x in re.findall(r"\bL(\d{1,4})\b", t)] or [0])
        new = [(n, ln) for n, ln in L if n > last]
        for n, ln in new: print(f"L{n} {cut(ln[2:], 160)}")
        print(f"({len(new)} lessons after L{last}: fold the ones still in force into LESSONS-CORE.md)"); return
    if not rest: print(t, end=""); return
    secs = re.split(r"(?m)^(?=## )", t); ws = [w.lower() for w in rest]
    hit = [s for s in secs if s.startswith("## ") and any(w in s.split("\n")[0].lower() for w in ws)]
    if not hit: hit = [s for s in secs if s.startswith("## ") and any(w in s.lower() for w in ws)][:2]     # body fallback: sections mentioning the word
    print("".join(hit) if hit else "no section: " + " | ".join(s.split("\n")[0][3:] for s in secs if s.startswith("## ")), end="")

def cut(ln, n=220): return ln if len(ln) <= n else ln[:n].rsplit(" ", 1)[0] + " ... (show N for the rest)"

def main(a):
    if not a or a[0] in ("-h", "--help"): print(__doc__); return
    cmd, rest = a[0], a[1:]
    if cmd == "find":
        tag = None; n = 8
        if "--tag" in rest: i = rest.index("--tag"); tag = rest[i + 1]; del rest[i:i + 2]
        if "-n" in rest: i = rest.index("-n"); n = int(rest[i + 1]); del rest[i:i + 2]
        ws = [w.lower() for w in rest if len(w) > 2]; hits = []
        for no, ln in L:
            if tag and f"[{tag}]" not in ln: continue
            low = ln.lower(); sc = sum(low.count(w) for w in ws) + 3 * sum(w in low[:80] for w in ws)
            if sc: hits.append((sc, no, ln))
        hits.sort(key=lambda h: (-h[0], -h[1]))
        for sc, no, ln in hits[:n]: print(f"L{no} {cut(ln[2:])}")
        print(f"({len(hits)} matches, showing {min(n, len(hits))}; refine words or --tag)" if hits else "no match: try other words or `tags`")
    elif cmd == "recent":
        n = int(rest[0]) if rest else 10
        for no, ln in L[-n:]: print(f"L{no} {cut(ln[2:])}")
    elif cmd == "show":
        no = int(rest[0].lstrip("L")); print(full(no) if any(k == no for k, _ in L) else "no such lesson line")
    elif cmd == "tags":
        from collections import Counter
        c = Counter(re.findall(r"\[(both|daily|realism)\]", "\n".join(ln for _, ln in L))); print(dict(c), f"{len(L)} lessons, {F.stat().st_size // 1024} KB")
    elif cmd == "core": core(rest)
    else: print(__doc__)

if __name__ == "__main__": main(sys.argv[1:])
