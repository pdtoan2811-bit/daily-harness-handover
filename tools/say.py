#!/usr/bin/env python3
"""say.py - how brand words are SPOKEN by in-take voices (Seedance), heard (whisper) and SHOWN (captions). 
Owner 2026-12-05: get the brand pronounced right every time. Takes mispronounced it:
the model reads the written brand as one unknown word. Brand name, domain and say_as come from local/brand/brand.json (hconf.brand()).

One table, three uses:
  takegen.py  bind(): every quoted dialogue line in the bound prompt gets the SPOKEN spelling + one PRONOUNCE line in AUDIO
  transcribe.py:      whisper's hearing is checked against the HEARD forms -> "MISSAID <brand>" flag when it is off
  autocut.py:         captions from whisper text show the brand's own spelling (CAPTION)
The story, brief and on-screen text keep the real spelling; only what the model is asked to SAY is respelled.

  python3 -I tools/say.py "Keep your case. Acme says next week."   -> prints the spoken form (a quick check)
"""
import re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hconf

def _loose(say_as):
    """a forgiving 'heard' regex from the say_as spelling: syllables split on - or space, each may be separated by space/dot/hyphen."""
    parts = [x for x in re.split(r"[-\s]+", say_as.strip()) if x]
    return r"\s*[-.]?\s*".join(re.escape(x) for x in parts)

def _build():
    br = hconf.brand(); name, dom, say = br["name"], br["domain"], br["say_as"]
    loose = _loose(say); alt = rf"({loose}|{re.escape(name.lower())})"
    spoken_name = "-".join(w.capitalize() for w in re.split(r"[-\s]+", say.strip()))
    return {
        # the domain first, so "name.tld" is not half-matched by the bare name
        dom: {
            "spoken": f"{spoken_name} dot {dom.rsplit('.', 1)[-1]}",
            "say": f'the address "{spoken_name} dot {dom.rsplit(".", 1)[-1]}" is said as the brand name, then the word dot, then the extension; never read the dots as letters',
            "heard": rf"\b{alt}\s*(\.|dot)\s*{re.escape(dom.rsplit('.', 1)[-1])}\b",
            "caption": dom,
        },
        name: {
            "spoken": spoken_name,
            "say": f'the brand "{spoken_name}" is said in clear separate beats; never one blended word',
            # whisper writes the right sound in several ways; anything else on a line that should hold the brand = MISSAID
            "heard": rf"\b{alt}\b",
            "caption": name,
        },
    }

BRANDS = _build()

def spoken(line):
    """The text an in-take voice is asked to say."""
    for b, d in BRANDS.items():
        line = re.sub(rf"\b{re.escape(b)}\b(?!\.[a-z])", d["spoken"], line, flags=re.I)
    return line

def pronounce_lines(text):
    """PRONOUNCE lines for every brand a bound prompt's dialogue uses."""
    return [f'PRONOUNCE: {d["say"]}.' for b, d in BRANDS.items() if re.search(re.escape(d["spoken"]) + (r"(?! dot )" if "." not in b else ""), text)]

def bind_prompt(t):
    """Respell brands inside quoted dialogue of the AUDIO block and add a PRONOUNCE line under the dialogue header."""
    if "AUDIO" not in t: return t
    head, audio = t.split("AUDIO", 1)
    # an old hint like 'Acme is pronounced "E-C-vision".' in the Global line did NOT work (takes A, D): drop it
    audio = re.sub(r"\s*\b\w+ is pronounced \"[^\"]+\"\.", "", audio)
    audio = re.sub(r'"([^"\n]+)"', lambda m: '"' + spoken(m.group(1)) + '"', audio)
    pl = pronounce_lines(audio)
    if pl and "PRONOUNCE:" not in audio:
        audio = re.sub(r"(\[Dialogue[^\n]*\n)", lambda m: m.group(1) + "\n".join(pl) + "\n", audio, count=1)
    return head + "AUDIO" + audio

def missaid(script_line, heard_text):
    """Brands the script line holds that whisper did not hear in an accepted form."""
    out = []
    for b, d in BRANDS.items():
        if re.search(rf"\b({re.escape(b)}|{re.escape(d['spoken'])})\b", script_line, re.I) and not re.search(d["heard"], heard_text, re.I):
            out.append(b)
    return out

def caption(text):
    """On-screen caption text: the brand's own spelling, whatever whisper wrote."""
    for b, d in BRANDS.items():
        text = re.sub(d["heard"], d["caption"], text, flags=re.I)
    return text

if __name__ == "__main__":
    print(spoken(" ".join(sys.argv[1:]) or "Acme tracks your store."))
