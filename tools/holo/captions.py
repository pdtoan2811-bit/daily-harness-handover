"""holo captions: the spoken lines as subtitle cards, from the takes' own transcription (tools/transcribe.py writes takes/<take>.lines.json = the SCRIPT words at the
time the audio says them). Pure python. Output: edit/<lab>/captions.json {caps:[{take,start,end,text}]} (take-local seconds), read by build.main -> compositions/captions.html.
Rules: exact script words (never the ASR spelling); phonetic spellings in the prompts become the written form (the say_as spelling -> the written brand); no speaker label;
two lines at most (<= MAXCH characters); overlapping or run-on neighbours (a script line split in two by the aligner) are merged when the sentence has not ended,
else clamped so no two captions overlap; a caption holds >= 0.9 s when the next line allows, and 0.2 s past the last word."""
import json, re, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); import hconf, say
MAXCH = 62; GAP = 0.05
_B = say.BRANDS   # heard-forms -> written brand, derived from local/brand/brand.json
FIX = [(d['heard'], d['caption']) for d in _B.values()]
def clean(s):
    for a, b in FIX: s = re.sub(a, b, s, flags=re.I)
    return re.sub(r'\s+', ' ', s).strip()
def build(takes_dir, take_files, order):
    caps = []
    for tk in order:
        p = (takes_dir/take_files[tk]).with_suffix('.lines.json')
        if not p.exists(): continue
        L = sorted(({'start': l['start'], 'end': l['end'], 'text': clean(l['text'])} for l in json.load(open(p))), key=lambda l: l['start']); out = []
        for l in L:
            if out and l['start'] < out[-1]['end'] + 0.3 and not re.search(r'[.?!;:]$', out[-1]['text']) and len(out[-1]['text']) + len(l['text']) + 1 <= MAXCH:
                out[-1]['text'] += ' ' + l['text']; out[-1]['end'] = max(out[-1]['end'], l['end'])
            else: out.append(dict(l))
        for i, l in enumerate(out):
            nxt = out[i+1]['start'] if i+1 < len(out) else 1e9
            l['end'] = min(max(l['end'] + 0.2, l['start'] + 0.9), nxt - GAP) if nxt - GAP > l['start'] + 0.3 else l['end']
            l['end'] = round(min(l['end'], nxt - GAP), 2); l['start'] = round(l['start'], 2)
            caps.append({'take': tk, 'start': l['start'], 'end': l['end'], 'text': l['text'].replace('&', '&amp;').replace("'", '’')})
    return caps
