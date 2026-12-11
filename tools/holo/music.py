"""holo music: a music bed for the MAIN project, pre-DUCKED under the takes' own speech and rendered to media/music.m4a (AAC 192k).
Driven by edit/<main>/music.json. Why pre-rendered: Hyperframes' <audio> honours data-volume but a per-moment volume envelope on it is not verified, so the duck is
baked (deterministic, editable by re-running `holo.py main`). Speech spans come from the takes' own audio (RMS > speech_db, gaps merged), the duck is a one-pole
smoother (attack down, release up), fades are linear, the gain is auto-set so the music sits `under_lu` below the dialogue (integrated, measured) in speech spans.
music.json: file, start (film s), in (track s), gain_db (null = auto), under_lu (17), fade_in (1), fade_out (3), duck_db (4), gap_boost_db (3), attack (.3), release (.6), speech_db (-32), min_gap (.35)."""
import json, pathlib, re, subprocess, numpy as np
SR = 48000
def _pcm(args):
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error'] + args + ['-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True).stdout, np.float32).reshape(-1, 2)
def _lufs(x):
    """integrated LUFS + true peak of a float32 stereo array"""
    p = subprocess.run(['ffmpeg', '-nostats', '-v', 'info', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', 'ebur128=peak=true', '-f', 'null', '-'], input=x.astype(np.float32).tobytes(), capture_output=True).stderr.decode()
    s = p[p.rindex('Summary'):]; return float(re.search(r'I:\s+(-?[\d.]+) LUFS', s).group(1)), float(re.search(r'Peak:\s+(-?[\d.]+) dBFS', s).group(1))
def dialogue(media, offsets, total):
    buf = np.zeros((int(total*SR), 2), np.float32)
    for k, o in offsets.items():
        f = media/f'{k}.m4a'
        if not f.exists(): continue
        a = _pcm(['-i', str(f)]); i = int(o*SR); n = min(len(a), len(buf)-i); buf[i:i+n] += a[:n]
    return buf
def speech_spans(d, db=-32.0, min_gap=0.35, min_len=0.15):
    w = int(0.05*SR); x = d.mean(1); r = np.sqrt(np.convolve(x**2, np.ones(w)/w, 'same')); on = 20*np.log10(r[::w//2]+1e-9) > db; hop = (w//2)/SR; sp = []; i = 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j]: j += 1
            sp.append([i*hop, j*hop]); i = j
        else: i += 1
    out = []
    for a, b in sp:
        if out and a - out[-1][1] < min_gap: out[-1][1] = b
        else: out.append([a, b])
    return [s for s in out if s[1]-s[0] >= min_len]
def build(cfg, media, offsets, total, base):
    d = dialogue(media, offsets, total); sp = speech_spans(d, cfg.get('speech_db', -32), cfg.get('min_gap', .35))
    st, ln = cfg.get('start', 0.0), total - cfg.get('start', 0.0); src = (base/cfg['file']).resolve() if not str(cfg['file']).startswith('/') else pathlib.Path(cfg['file'])
    m = _pcm(['-ss', str(cfg.get('in', 0.0)), '-t', str(ln), '-i', str(src)]); mfull = np.zeros((int(total*SR), 2), np.float32); n = min(len(m), len(mfull)-int(st*SR)); mfull[int(st*SR):int(st*SR)+n] = m[:n]
    dl, _ = _lufs(d); ml, _ = _lufs(m[:n])
    g = cfg.get('gain_db')
    if g is None: g = dl - cfg.get('under_lu', 17.0) - ml + cfg.get('duck_db', 4.0)     # nominal; speech spans sit duck_db lower = under_lu below the dialogue
    hop = SR//100; nf = len(mfull)//hop + 1; tgt = np.full(nf, g + cfg.get('gap_boost_db', 3.0))
    for a, b in sp: tgt[int(a*100):int(b*100)+1] = g - cfg.get('duck_db', 4.0)
    env = np.empty(nf); cur = tgt[0]; ka = 1-np.exp(-0.01/cfg.get('attack', .3)); kr = 1-np.exp(-0.01/cfg.get('release', .6))
    for i in range(nf): cur += (tgt[i]-cur)*(ka if tgt[i] < cur else kr); env[i] = cur            # down = attack, up = release
    gain = 10**(np.interp(np.arange(len(mfull))/hop, np.arange(nf), env)/20)
    t = np.arange(len(mfull))/SR; fi, fo = cfg.get('fade_in', 1.0), cfg.get('fade_out', 3.0)
    fade = np.clip((t-st)/max(fi, 1e-3), 0, 1)*np.clip((total-t)/max(fo, 1e-3), 0, 1); mix = mfull*(gain*fade)[:, None]
    out = media/'music.m4a'; subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'aac', '-b:a', '192k', str(out)], input=mix.astype(np.float32).tobytes(), check=True)
    info = {'gain_db_nominal': round(float(g), 2), 'dialogue_lufs': round(dl, 1), 'music_raw_lufs': round(ml, 1), 'speech_spans': len(sp), 'speech_s': round(sum(b-a for a, b in sp), 1)}
    (media.parent/'music.measured.json').write_text(json.dumps(dict(info, spans=[[round(a, 2), round(b, 2)] for a, b in sp]), indent=1)); return info
def measure(media, offsets, total, sp):
    d = dialogue(media, offsets, total); m = _pcm(['-i', str(media/'music.m4a')]); m = np.pad(m, ((0, max(0, len(d)-len(m))), (0, 0)))[:len(d)]
    sel = np.zeros(len(d), bool)
    for a, b in sp: sel[int(a*SR):int(b*SR)] = True
    out = {}
    out['dialogue_in_speech_lufs'] = _lufs(d[sel])[0]; out['music_in_speech_lufs'] = _lufs(m[sel])[0]; out['music_in_gaps_lufs'] = _lufs(m[~sel])[0]
    out['LU_gap_speech'] = round(out['dialogue_in_speech_lufs'] - out['music_in_speech_lufs'], 1)
    mixed = d + m; out['mix_integrated_lufs'], out['mix_true_peak_dbfs'] = _lufs(mixed); out['dialogue_only_true_peak_dbfs'] = _lufs(d)[1]; return out
