"""Ligne de temps de la version CA : place chaque réplique, assemble la voix off (assets/audio/voix-off-ca.wav),
écrit production/timeline-ca.json et les sous-titres séparés (SRT/VTT, non incrustés dans l'image).
usage : layout_ca.py [scène …]  — avec des scènes : prototype limité à ces scènes."""
import json, os, re, sys
import numpy as np, soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SCRIPT = json.load(open(os.path.join(ROOT, "production", "ca", "voiceover-ca.json")))
man = json.load(open(os.path.join(ROOT, ".media", "voice-ca", "manifest.json")))
ONLY = sys.argv[1:]
SCENES = [s for s in SCRIPT["scenes"] if not ONLY or s["id"] in ONLY]
LEAD_FIRST, LEAD, TAIL, HOLD = 2.2, 0.55, 0.65, 7.0  # ouverture sur fond sombre ; écran final tenu 8 s après la dernière phrase
GAP_COMMA, GAP = 0.15, 0.3
SR = 24000
gap = lambda text: GAP_COMMA if text.rstrip().endswith((",", ";")) else GAP

tl = {"scenes": [], "variants": {"ca": {"cues": {}, "lines": []}}}
t0 = 0.0
for si, sc in enumerate(SCENES):
    last = si == len(SCENES) - 1
    t = LEAD_FIRST if si == 0 else LEAD; cues = {}
    for i, l in enumerate(sc["lines"]):
        t += l.get("pause_before", 0) if i else 0
        d = man[f'{sc["id"]}-{l["id"]}']["duration"]
        cues[l["id"]] = round(t, 3)
        tl["variants"]["ca"]["lines"].append({"scene": sc["id"], "id": l["id"], "text": l["text"], "start": round(t0 + t, 3),
                                              "end": round(t0 + t + d, 3), "wav": man[f'{sc["id"]}-{l["id"]}']["path"]})
        t += d + (gap(l["text"]) if i < len(sc["lines"]) - 1 else 0)
    cues["end"] = round(t, 3)
    tl["variants"]["ca"]["cues"][sc["id"]] = cues
    nxt_pause = SCENES[si + 1]["lines"][0].get("pause_before", 0) if not last else 0
    dur = round(t + (HOLD if last else TAIL + nxt_pause), 2)
    tl["scenes"].append({"id": sc["id"], "theme": sc["theme"], "start": round(t0, 3), "duration": dur})
    t0 += dur
tl["total"] = round(t0, 2)

def chunks(text, maxlen=78):
    words = text.split(); out = []; cur = ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > maxlen: out.append(cur); cur = w
        else: cur = (cur + " " + w).strip()
        if re.search(r"[.:;?!]$", cur) and len(cur) > 34: out.append(cur); cur = ""
    if cur: out.append(cur)
    if len(out) > 1 and len(out[-1]) < 18: tail = out.pop(); out[-1] += " " + tail
    return out
def ts(t, sep):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h:02d}:{m:02d}:{int(s):02d}{sep}{int(round((s - int(s)) * 1000)):03d}"

buf = np.zeros(int(tl["total"] * SR) + SR, dtype=np.float32); caps = []
for l in tl["variants"]["ca"]["lines"]:
    a, sr = sf.read(os.path.join(ROOT, l["wav"]), dtype="float32"); assert sr == SR
    i = int(l["start"] * SR); buf[i:i + len(a)] += a
    parts = chunks(l["text"]); tot = sum(len(p) for p in parts); t = l["start"]; span = l["end"] - l["start"]
    for p in parts:
        d = span * len(p) / tot; caps.append({"start": round(t, 3), "end": round(t + d, 3), "text": p}); t += d
for i, c in enumerate(caps):
    nxt = caps[i + 1]["start"] if i + 1 < len(caps) else c["end"] + 1.2
    c["end"] = round(min(nxt - 0.04, c["end"] + 0.5), 3)
buf = buf / np.max(np.abs(buf)) * 0.89
sf.write(os.path.join(ROOT, "assets", "audio", "voix-off-ca.wav"), buf[: int(tl["total"] * SR)], SR)
tl["variants"]["ca"]["captions"] = caps
os.makedirs(os.path.join(ROOT, "production", "sous-titres"), exist_ok=True)
with open(os.path.join(ROOT, "production", "sous-titres", "sous-titres-ca.srt"), "w") as f:
    for i, c in enumerate(caps, 1): f.write(f"{i}\n{ts(c['start'], ',')} --> {ts(c['end'], ',')}\n{c['text']}\n\n")
with open(os.path.join(ROOT, "production", "sous-titres", "sous-titres-ca.vtt"), "w") as f:
    f.write("WEBVTT\n\n")
    for c in caps: f.write(f"{ts(c['start'], '.')} --> {ts(c['end'], '.')}\n{c['text']}\n\n")
json.dump(tl, open(os.path.join(ROOT, "production", "timeline-ca.json"), "w"), ensure_ascii=False, indent=1)
print("total", tl["total"]); [print(s) for s in tl["scenes"]]
