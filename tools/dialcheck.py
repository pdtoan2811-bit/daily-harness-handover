#!/usr/bin/env python3
"""dialcheck.py - the dialogue gate (free, local). research/DIGEST-dialogue.md is the method.

  python3 -I tools/dialcheck.py SLUG        reads the '## DIALOGUE' section of projects/SLUG/story.md

owner, 2026-12-05: "dialogue and screen writing is our weakness ... go research" -> "adopt the method as the default".
Format (the talk written as ONE continuous scene, before any shot):
  ## DIALOGUE
  WANT: Mira needs <what> from <whom> before <deadline>, or else <cost>.
  LENGTH: 60 s
  VALUE: the one ad they bet on (234 copies) -> line 2 (c03)        <- what the product GIVES, from real readings
  VALUE TEST: PASS (<the listen-only agent named: ...>)
  LISTEN TEST: PASS (<fresh agent, dialogue only: what it understood>)
  - antagonist_1 [bait]: "Two minutes, detective."
  - (two knocks on the door glass)                    <- an action / silence beat
  - mira [turn]: "Exactly. All public."
Rules (errors):
  WANT line with 'before' | LISTEN TEST: PASS | VALUE TEST: PASS | >= 3 'VALUE: <what the product gives> -> line <n> (<card>)'
  | LENGTH: <s> sets the budget (default 40 s): lines L/6.5..L/3.3, words 1.15L..1.9L (40 s = 6-12 lines, 46-76 words) | at most one line > 15 words
  | median line <= 7 words (STYLE: flowing: 14, words 2.1-2.9/s (a FLOOR since 2026-12-09; 2.3 until 2026-12-09 "Go"), at most 1 beat per 4 lines, no long-line cap) | every line has a [verb] (its move) | the same speaker never speaks twice in a row without
  an action beat between | a third voice speaks at most 2 lines of <= 5 words (an interruption, never narration)
  | exactly one [turn] line | a (silence ...) or other beat within the two entries before the turn
  | the turn reuses a word the OPPONENT said in the first third (his own words become the weapon)
  | >= 2 'BELIEF: <who>: <belief>' lines that differ (2026-12-06: the clash is what makes the talk rich)
Warnings: no delivery marks (... pause, *stress*) | no 1-3 word line (feed/cue) | the last line sounds like a goodbye.
Numbers are counted as spoken words ("710" = three words). Exit 1 on any error.
"""
import os, re, sys, statistics

STOP = set("that that's this with your you're you'll have from what they them then there their into just been were will "
           "would could about it's i've don't".split())

def spoken_words(t):
    n = 0
    for w in re.findall(r"[A-Za-z0-9'$.,-]+", t):
        d = re.sub(r"\D", "", w)
        n += (3 if len(d) >= 3 else 1) if d else (1 if re.search(r"[A-Za-z]", w) else 0)
    return n

def content(t):
    return {w for w in re.findall(r"[a-z']+", t.lower()) if len(w) >= 4 and w not in STOP}

def main():
    slug = sys.argv[1]
    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "projects")
    path = slug if os.path.isfile(slug) else os.path.join(base, slug, "story.md")  # a bench idea file works too
    t = open(path, encoding="utf-8").read()
    m = re.search(r"^## DIALOGUE\b[^\n]*\n(.*?)(?=^## |\Z)", t, re.S | re.M)
    if not m:
        sys.exit("ERROR: no '## DIALOGUE' section in story.md (write the talk as one scene first: research/DIGEST-dialogue.md)")
    sec = m.group(1)
    errs, warns = [], []
    want = re.search(r"^WANT:\s*(.+)$", sec, re.M)
    if not want or " before " not in want.group(1):
        errs.append("no 'WANT: <hero> needs ___ from ___ before ___, or else ___' line (Mamet: who wants what, why now)")
    beliefs = re.findall(r"^BELIEF:\s*([\w-]+)\s*:\s*(.+)$", sec, re.M)
    if len(beliefs) < 2 or len({b[1].strip().lower() for b in beliefs}) < 2:
        errs.append("need 'BELIEF: <who>: <what they believe>' for both sides of the conflict, and the beliefs must clash (owner, 2026-12-06 'too plain dialogue'; research/dialogue/05: the scene runs on two opposed beliefs)")
    if not re.search(r"^LISTEN TEST:\s*PASS", sec, re.M):
        errs.append("no 'LISTEN TEST: PASS': a fresh agent given ONLY the lines must say who wants what and who won")
    items = []
    for ln in sec.splitlines():
        s = ln.strip()
        if not s.startswith("- "): continue
        s = s[2:].strip()
        lm = re.match(r"([\w-]+)\s*\[([^\]]+)\]\s*(?:\([^)]*\)\s*)?:\s*\"(.+)\"\s*$", s)
        if lm:
            items.append(dict(kind="line", who=lm.group(1).lower(), verb=lm.group(2).strip().lower(), text=lm.group(3)))
        elif s.startswith("("):
            items.append(dict(kind="beat", text=s))
        elif re.match(r"[\w-]+\s*:", s):
            errs.append(f"line without a [verb] (its move: bait, corner, deflect, concede, feed, turn...): {s[:60]}")
        else:
            errs.append(f"unparsed dialogue entry: {s[:60]}")
    lines = [x for x in items if x["kind"] == "line"]
    for x in lines: x["n"] = spoken_words(x["text"])
    total = sum(x["n"] for x in lines)
    lm_ = re.search(r"^LENGTH:\s*(\d+)", sec, re.M)
    L = int(lm_.group(1)) if lm_ else 40
    flowing = bool(re.search(r"^STYLE:\s*flowing", sec, re.M))  # owner, 2026-12-08 "chop chop chop": explainers talk in sentences, faster
    wlo, whi, llo, lhi = round(L * 1.15), round(L * (2.9 if flowing else 1.9)), max(6, round(L / 6.5)), round(L / 3.3)
    if not llo <= len(lines) <= lhi: errs.append(f"{len(lines)} spoken lines: want {llo}-{lhi} for {L} s (LENGTH line)")
    if flowing: wlo = round(L * 2.1)  # 2026-12-09 density floor (the owner: Museum had 111 words in 65 s = 1.7 w/s, "empty and awkward time"). Was 2.3 until the owner said "Go" on the 74 s cut: 2.3 = 92% of shotcheck's 2.5 w/s ceiling, unreachable once lines have gaps; 41 real takes: speech median 2.8 w/s, gap median 1.0 s
    if not wlo <= total <= whi: errs.append(f"{total} spoken words: want {wlo}-{whi} for {L} s (LENGTH line; " + ("flowing: 2.1-2.9 words per second, a floor on dead air" if flowing else "about 1.15-1.9 words per second of film") + ")")
    if flowing:
        nb = sum(1 for x in items if x["kind"] == "beat")
        if nb > max(2, len(lines) // 4):
            errs.append(f"{nb} non-speech beats for {len(lines)} lines: flowing talk has at most one beat per 4 lines (the turn's silence + picture beats that happen UNDER a line, written inside it, not between lines)")
        if total and L:
            print(f"density {total / L:.2f} words/s, speech about {total * 0.35:.0f} s of {L} s ({total * 0.35 / L:.0%}), the rest is air")
    vals = re.findall(r"^VALUE:\s*(.+?)\s*->\s*line\s*(\d+)", sec, re.M)
    if len(vals) < 3:
        errs.append(f"{len(vals)} VALUE lines: list at least 3 things the product GIVES (from real readings), each landing on a line: 'VALUE: <what> -> line <n> (<card>)'")
    for v, n in vals:
        if not 1 <= int(n) <= len(lines): errs.append(f"VALUE '{v[:30]}' points at line {n}, which does not exist")
    if not re.search(r"^VALUE TEST:\s*PASS", sec, re.M):
        errs.append("no 'VALUE TEST: PASS': the listen-only agent must name at least 3 things the tool behind the glass gives (owner, 2026-12-05: 'didnt get to what the brand can provide')")
    long = [x for x in lines if x["n"] > 15]
    if len(long) > 1 and not flowing: errs.append(f"{len(long)} lines over 15 words: one at most, and it belongs to whoever is winning")
    if lines and statistics.median(x["n"] for x in lines) > (14 if flowing else 7):
        errs.append(f"median line {statistics.median(x['n'] for x in lines)} words: want about 4, at most 7")
    prev = None
    for x in items:
        if x["kind"] == "beat": prev = None; continue
        if prev == x["who"]: errs.append(f"{x['who']} speaks twice in a row with no beat between: \"{x['text'][:40]}\"")
        prev = x["who"]
    counts = {}
    for x in lines: counts[x["who"]] = counts.get(x["who"], 0) + 1
    ranked = sorted(counts, key=lambda k: -counts[k])
    for who in ranked[2:]:
        mine = [x for x in lines if x["who"] == who]
        if len(mine) > 2 or any(x["n"] > 5 for x in mine):
            errs.append(f"third voice {who}: {len(mine)} lines, longest {max(x['n'] for x in mine)} words: an interruption only (<= 2 lines of <= 5 words)")
    turns = [i for i, x in enumerate(items) if x["kind"] == "line" and "turn" in x["verb"]]
    if len(turns) != 1:
        errs.append(f"{len(turns)} [turn] lines: want exactly one")
    else:
        ti = turns[0]
        if not any(items[j]["kind"] == "beat" for j in range(max(0, ti - 2), ti)):
            errs.append("no silence / action beat within the two entries before the turn (the pause is a line)")
        hero = items[ti]["who"]
        first = lines[: max(1, len(lines) // 3)]
        opp = set().union(*[content(x["text"]) for x in first if x["who"] != hero] or [set()])
        hit = content(items[ti]["text"]) & opp
        if not hit:
            errs.append("the turn reuses none of the opponent's words from the first third (Landa / the Joker: his own words are the weapon)")
    if not any(x["n"] <= 3 for x in lines): warns.append("no 1-3 word feed or cue line")
    if not any("..." in x["text"] or "\u2026" in x["text"] or "*" in x["text"] for x in lines):
        warns.append("no delivery marks: add a thinking pause (...) or one *stressed* word where a person would hunt for the word (research/dialogue/05)")
    if lines and re.search(r"\b(bye|goodbye|next time|see you|later)\b", lines[-1]["text"], re.I):
        warns.append("the last line sounds like a goodbye: end on the turn or a button")
    print(f"{len(lines)} lines, {total} words, median {statistics.median(x['n'] for x in lines) if lines else 0}, speakers {counts}")
    for w in warns: print("WARN:", w)
    for e in errs: print("ERROR:", e)
    sys.exit(1 if errs else 0)

if __name__ == "__main__":
    main()
