"""Voix off de la version « Conseil d'administration du 15 décembre 2026 » (Kokoro-82M, voix ff_siwis, une seule voix).
« OVE » ({OVE} dans le script) : prononciation calquée sur l'enregistrement fourni par la Direction juridique
(production/enregistrement/voix-ove-utilisateur.m4a) : O ouvert + v, brève coupure, puis « eu » (voyelle mesurée sur
l'enregistrement : F1 ≈ 430 Hz, F2 ≈ 1 550 Hz). La phrase est synthétisée d'un seul tenant (intonation naturelle),
puis la coupure est insérée entre « Ov » et « eu » au point détecté acoustiquement.
usage : tts_ca.py [scène …]   (sans argument : toutes les scènes). Cache par empreinte du texte."""
import hashlib, json, os, sys
import numpy as np, soundfile as sf, parselmouth
from kokoro_onnx import Kokoro

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SCRIPT = json.load(open(os.path.join(ROOT, "production", "ca", "voiceover-ca.json")))
OUT = os.path.join(ROOT, ".media", "voice-ca"); os.makedirs(OUT, exist_ok=True)
cache = os.path.expanduser("~/.cache/hyperframes/tts")
k = Kokoro(os.path.join(cache, "models", "kokoro-v1.0.onnx"), os.path.join(cache, "voices", "voices-v1.0.bin"))
SR = 24000; V = SCRIPT["voice"]; SPEED = SCRIPT["speed"]; OV = SCRIPT["ove"]
OVE_PH = OV["phonemes"] if OV.get("methode") == "flux" else f'{OV["o"]} {OV["e"]}'
ONLY = set(sys.argv[1:])

def phon(say):
    parts = say.split("{OVE}")
    out = []
    for i, p in enumerate(parts):
        if p.strip(): out.append(k.tokenizer.phonemize(p.strip(), "fr-fr"))
        if i < len(parts) - 1: out.append(OVE_PH)
    return " ".join(out), [" ".join(out[: j + 1]) for j, x in enumerate(out) if x == OVE_PH]

def trim(s):
    idx = np.where(np.abs(s) > 0.01)[0]
    return s[max(0, idx[0] - 600): idx[-1] + 2400] if len(idx) else s

def tracks(a):
    snd = parselmouth.Sound(a.astype(np.float64), SR)
    it = snd.to_intensity(time_step=0.005, minimum_pitch=100); fm = snd.to_formant_burg(time_step=0.005, max_number_of_formants=5, maximum_formant=5500)
    return it, fm

def find_cut(a, t_end):
    """Point de coupure entre « Ov » et « eu » : creux d'intensité du v, précédé d'un O ouvert (F1 élevé)
    et suivi d'un « eu » (F1 bas), au plus près de la fin estimée du mot (t_end)."""
    it, fm = tracks(a)
    best = None
    for t in np.arange(max(0.05, t_end - 0.75), min(len(a) / SR - 0.05, t_end + 0.3), 0.005):
        i0 = it.get_value(t)
        if i0 is None or np.isnan(i0): continue
        if not (i0 <= (it.get_value(t - 0.005) or 1e9) and i0 <= (it.get_value(t + 0.005) or 1e9)): continue
        pre = [fm.get_value_at_time(1, x) for x in np.arange(t - 0.13, t - 0.03, 0.005)]
        post = [fm.get_value_at_time(1, x) for x in np.arange(t + 0.03, t + 0.11, 0.005)]
        ipost = np.nanmax([it.get_value(x) or 0 for x in np.arange(t + 0.02, t + 0.12, 0.005)])
        if np.nanmedian(pre) > 560 and np.nanmedian(post) < 540 and ipost - i0 > 4:
            score = abs((t + 0.11) - t_end) - 0.02 * (ipost - i0)
            if best is None or score < best[0]: best = (score, t, np.nanmedian(pre), np.nanmedian(post))
    return best

def synth(say):
    if OV.get("methode") == "flux":  # OVE prononcé d'un seul tenant par la narratrice, dans le fil de la phrase
        return trim(k.create(phon(say)[0], voice=V, speed=SPEED, lang="fr-fr", is_phonemes=True)[0]).astype(np.float32), ["flux"] if "{OVE}" in say else []
    ph, prefixes = phon(say)
    a = trim(k.create(ph, voice=V, speed=SPEED, lang="fr-fr", is_phonemes=True)[0]).astype(np.float32)
    if not prefixes: return a, []
    cuts = []
    for pre in prefixes:
        tp = len(trim(k.create(pre, voice=V, speed=SPEED, lang="fr-fr", is_phonemes=True)[0])) / SR - 0.1  # fin estimée de « OVE »
        b = find_cut(a, tp)
        if b is None: raise SystemExit(f"coupure OVE introuvable : {say!r}")
        cuts.append(b)
    out, last = [], 0
    for _, t, f_o, f_e in sorted(cuts, key=lambda x: x[1]):
        i = int((t + 0.012) * SR); seg = a[last:i].copy(); f = int(0.006 * SR); seg[-f:] *= np.linspace(1, 0, f)
        out += [seg, np.zeros(int(OV["pause"] * SR), np.float32)]; last = i
        nxt = a[last:].copy(); nxt[:f] *= np.linspace(0, 1, f); a = np.concatenate([a[:last], nxt])
    out.append(a[last:])
    return np.concatenate(out), [(round(t, 3), round(o), round(e)) for _, t, o, e in cuts]

# ---- méthode « greffe » (retenue si SCRIPT["ove"]["methode"] == "greffe") : le mot OVE est l'enregistrement fourni,
# transformé vers la voix de la narratrice (Praat « Change gender » : formants ×1,2, hauteur 205 Hz, durée resserrée),
# puis placé dans la phrase de synthèse : en début de proposition (« ; OVE Plénior… »), il précède la suite synthétisée ;
# au milieu (« Fondation OVE, »), la narratrice marque un léger suspens (…) dont le silence reçoit le mot.
from parselmouth.praat import call
def ove_clip():
    src = os.path.join(ROOT, OV["source"]); tmp = os.path.join(OUT, "ove-source.wav")
    if not os.path.exists(tmp): os.system(f'ffmpeg -loglevel error -y -i "{src}" -ar {SR} -ac 1 "{tmp}"')
    u = parselmouth.Sound(tmp).extract_part(OV["extrait"][0], OV["extrait"][1])
    g = call(u, "Change gender", 75, 600, OV["formants"], OV["f0"], 1.0, OV["duree"])
    if int(g.sampling_frequency) != SR: g = call(g, "Resample", SR, 50)
    a = g.values[0].astype(np.float32); f = int(0.01 * SR); a[:f] *= np.linspace(0, 1, f); a[-f:] *= np.linspace(1, 0, f)
    return a
def silences(a):
    it = parselmouth.Sound(a.astype(np.float64), SR).to_intensity(time_step=0.005, minimum_pitch=100); v = it.values[0]; t = it.xs(); thr = v.max() - 32
    out = []; st = None
    for j, x in enumerate(v < thr):
        if x and st is None: st = j
        if not x and st is not None:
            if t[j] - t[st] > 0.06: out.append((t[st], t[j]))
            st = None
    return out
def say_ph(txt): return k.tokenizer.phonemize(txt.strip(), "fr-fr")
def tts(ph): return trim(k.create(ph, voice=V, speed=SPEED, lang="fr-fr", is_phonemes=True)[0]).astype(np.float32)
def level(ref, clip): return float(np.sqrt(np.mean(ref[np.abs(ref) > 0.01] ** 2)) / np.sqrt(np.mean(clip[np.abs(clip) > 0.005] ** 2)) * 0.95)
def clause(txt, clip):
    txt = txt.strip()
    if "{OVE}" not in txt: return tts(say_ph(txt))
    if txt.startswith("{OVE}"):  # OVE en tête : le mot, un souffle, puis la suite synthétisée
        rest = tts(say_ph(txt[5:])); return np.concatenate([clip * level(rest, clip), np.zeros(int(0.045 * SR), np.float32), rest])
    pre, post = txt.split("{OVE}", 1)  # OVE au milieu : suspens « … » remplacé par le mot
    ph = say_ph(pre) + " … " + say_ph(post); a = tts(ph)
    tp = len(tts(say_ph(pre) + " …")) / SR
    s0, s1 = min(silences(a), key=lambda x: abs(x[0] - tp))
    i0, i1 = int((s0 + 0.03) * SR), int((s1 - 0.015) * SR)
    return np.concatenate([a[:i0], np.zeros(int(0.04 * SR), np.float32), clip * level(a, clip), np.zeros(int(0.03 * SR), np.float32), a[i1:]])
def synth_greffe(say):
    clip = ove_clip(); parts = [x for x in say.split(" ; ")]
    out = []
    for i, c in enumerate(parts):
        out.append(clause(c + (" ;" if i < len(parts) - 1 else ""), clip))
        if i < len(parts) - 1: out.append(np.zeros(int(0.22 * SR), np.float32))
    return np.concatenate(out), "greffe"
if OV.get("methode") == "greffe":
    _synth = synth
    synth = lambda say: synth_greffe(say) if "{OVE}" in say else _synth(say)

man_p = os.path.join(OUT, "manifest.json")
man = json.load(open(man_p)) if os.path.exists(man_p) else {}
for sc in SCRIPT["scenes"]:
    if ONLY and sc["id"] not in ONLY: continue
    for l in sc["lines"]:
        key = f'{sc["id"]}-{l["id"]}'
        h = hashlib.sha1(f'{V}|{SPEED}|{json.dumps(OV, sort_keys=True)}|{l["say"]}'.encode()).hexdigest()[:10]
        path = os.path.join(OUT, f"{key}-{h}.wav")
        if not os.path.exists(path):
            a, cuts = synth(l["say"]); sf.write(path, a, SR)
            print("synth", key, f"{len(a) / SR:.2f}s", ("OVE : " + str(cuts)) if cuts else "", flush=True)
        man[key] = {"path": os.path.relpath(path, ROOT), "duration": round(sf.info(path).frames / SR, 3)}
json.dump(man, open(man_p, "w"), indent=1)
print("total", round(sum(v["duration"] for v in man.values()), 1), "s,", len(man), "répliques")
