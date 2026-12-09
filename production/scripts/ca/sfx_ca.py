"""Habillage sonore discret et déterministe (aucun aléa, aucune banque externe) pour la version CA :
« souffle » = bruit filtré à enveloppe douce sur chaque volet des trois bandes ; « éclosion » = nappe grave et
tintement feutré à l'ouverture du cœur « Protéger ». Sortie : assets/audio/habillage-ca.wav (stéréo 44,1 kHz)."""
import json, os
import numpy as np, soundfile as sf
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
H = json.load(open(os.path.join(ROOT, "production", "ca", "habillage-ca.json")))
SR = 44100; N = int(H["total"] * SR) + SR; L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(15122026)  # graine fixe : rendu identique à chaque génération
def lowpass(x, a): 
    y = np.zeros_like(x); acc = 0.0
    for i, v in enumerate(x): acc += a * (v - acc); y[i] = acc
    return y
def souffle(d=0.9):
    n = int(d * SR); t = np.arange(n) / SR
    nz = rng.standard_normal(n); a = np.linspace(0.02, 0.22, n) * np.exp(-((t - d * 0.55) / (d * 0.32)) ** 2)  # balayage du filtre
    y = lowpass(nz, 0.08) - lowpass(nz, 0.008)
    env = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2
    return y * env * (0.6 + a), (t / d)
def eclosion(d=2.6):
    n = int(d * SR); t = np.arange(n) / SR
    env = (1 - np.exp(-t / 0.25)) * np.exp(-t / 1.1)
    y = sum(np.sin(2 * np.pi * f * t) * g for f, g in ((73.4, 0.5), (110, 0.35), (146.8, 0.25)))  # ré, la, ré : tonalité de la musique
    ch = np.sin(2 * np.pi * 1174.7 * t) * np.exp(-t / 0.7) * 0.18 + np.sin(2 * np.pi * 1760 * t) * np.exp(-t / 0.5) * 0.08
    return y * env + ch * (1 - np.exp(-t / 0.01)), None
for ev in H["events"]:
    y, pan = (souffle() if ev["kind"] == "souffle" else eclosion())
    i = int(ev["t"] * SR); m = min(len(y), N - i)
    pl = np.full(len(y), 0.5) if pan is None else 0.25 + 0.5 * pan  # le souffle traverse l'image de gauche à droite, comme les bandes
    L[i:i + m] += y[:m] * (1 - pl[:m]) * 2; R[i:i + m] += y[:m] * pl[:m] * 2
st = np.stack([L, R], 1)[: int(H["total"] * SR)]
st = st / (np.max(np.abs(st)) + 1e-9) * 0.5
sf.write(os.path.join(ROOT, ".media", "habillage-raw-ca.wav"), st, SR)
print("ok", len(H["events"]), "événements")
