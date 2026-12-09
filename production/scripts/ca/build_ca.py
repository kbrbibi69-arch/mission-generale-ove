"""Version « Conseil d'administration du 15 décembre 2026 » — motion 2D premium.
Génère le projet HyperFrames variantes/ca-2026 à partir de production/ca/voiceover-ca.json et de
production/timeline-ca.json (layout_ca.py). Réutilise les outils de la V5 (build.py) : pictogrammes, logos vectorisés
et leurs chorégraphies, calage des apparitions sur la voix (Cue).
Direction : alternance d'écrans sombres (ouverture, « Protéger », résolutions, clôture) et clairs (explications) ;
titres révélés mot à mot par défloutage puis immobiles ; la caméra et le décor bougent, pas les titres ;
transitions causées par un élément à l'écran ; aucun sous-titre incrusté (fichiers SRT/VTT séparés)."""
import json, os, re, sys
sys.argv = [sys.argv[0], "none"] + sys.argv[1:]  # build.py ne génère rien à l'import
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import build as B
sys.argv = [sys.argv[0]] + sys.argv[2:]

ROOT = B.ROOT
TL = json.load(open(os.path.join(ROOT, "production", "timeline-ca.json")))
B.TL = TL; B.DYN = True; B.INS.clear()
PROJ = os.path.join(ROOT, "variantes", "ca-2026")
icon, e, logo_svg, logo_js, Cue = B.icon, B.e, B.logo_svg, B.logo_js, B.Cue
SFX = []  # habillage sonore : (temps absolu, type) — écrit dans production/ca/habillage-ca.json pour sfx_ca.py
def sfx(scene, t, kind):
    SFX.append({"t": round(next(x["start"] for x in TL["scenes"] if x["id"] == scene) + t, 3), "kind": kind})

# ---------------------------------------------------------------- styles propres à la version CA
CA_CSS = """
#root { --vert:#B4C908; --vclair:#DCE58A; --vtexte:#5C6600; --encre:#25282B; --nuit:#1F2326; --gris:#878787; }
#root .bg.dark { background: radial-gradient(120% 90% at 50% 42%, #2A2F33 0%, #1F2326 55%, #181B1E 100%); }
#root .dk, #root .dk .h1, #root .dk .h2 { color: #FFFFFF; }
#root .hero { font-family: "Montserrat", sans-serif; font-weight: 700; letter-spacing: -0.015em; line-height: 1.05; }
#root .kicker { font-family: "Source Sans 3", sans-serif; font-weight: 700; font-size: 30px; letter-spacing: 0.16em; text-transform: uppercase; color: var(--vert); }
#root .pill { display: inline-flex; align-items: center; gap: 16px; padding: 14px 30px; border-radius: 999px; border: 2px solid rgba(255,255,255,0.28); color: #FFFFFF; font-size: 32px; font-weight: 600; white-space: nowrap; background: rgba(255,255,255,0.04); }
#root .pill .dot { width: 14px; height: 14px; border-radius: 50%; background: var(--vert); box-shadow: 0 0 18px rgba(180,201,8,0.8); }
#root .acc { color: var(--vert); }
#root .glow { position: absolute; border-radius: 50%; pointer-events: none; background: radial-gradient(circle, rgba(180,201,8,0.22) 0%, rgba(180,201,8,0.0) 65%); }
#root .beam { position: absolute; height: 120px; border-radius: 60px; pointer-events: none; }
#root .wb { display: inline-block; }
"""

JS_CA = """
  // titres : chaque mot se défloute (6 px → 0) puis reste immobile
  const words = (s, t, st = 0.067, d = 0.32) => { q(s).forEach((el) => { if (!el.dataset.split) { el.dataset.split = "1";
      const walk = (n) => [...n.childNodes].forEach((c) => { if (c.nodeType === 3) { const f = document.createDocumentFragment();
        c.textContent.split(/(\\s+)/).forEach((w) => { if (!w) return; if (/^\\s+$/.test(w)) f.append(w); else { const sp = document.createElement("span"); sp.className = "wb"; sp.textContent = w; f.append(sp); } });
        c.replaceWith(f); } else if (c.nodeType === 1 && !c.classList.contains("wb")) walk(c); }); walk(el); } });
    tl.fromTo(s + " .wb", { opacity: 0, filter: "blur(6px)" }, { opacity: 1, filter: "blur(0px)", duration: d, ease: "power2.out", stagger: st }, t); };
  const blurIn = (s, t, d = 0.45, o = {}) => tl.fromTo(s, { opacity: 0, filter: "blur(10px)", scale: o.s ?? 1.04 }, { opacity: 1, filter: "blur(0px)", scale: 1, duration: d, ease: "expo.out", stagger: o.st ?? 0 }, t);
  const blurOut = (s, t, d = 0.22) => tl.to(s, { opacity: 0, filter: "blur(8px)", duration: d, ease: "power2.in" }, t);
  const land = (s, t, o = {}) => tl.fromTo(s, { opacity: 0, y: o.y ?? 26, filter: "blur(4px)" }, { opacity: 1, y: 0, filter: "blur(0px)", duration: o.d ?? 0.7, ease: "expo.out", stagger: o.st ?? 0 }, t);
"""

def stage_file(sid, D, html, js, theme, first, last, s0, total, under=""):
    p = "c" + sid[:2]
    dark = theme == "sombre"
    css = B.COMMON_CSS + B.DYN_CSS + CA_CSS
    bg = f'<div class="bg{" dark" if dark else ""}"></div>'
    world = (f'<div class="{p}-world abs" style="inset:0">'
             f'<div class="dots{" dk" if dark else ""}"></div>'
             f'<div class="amb{" dk" if dark else ""} {p}-amb"><i></i><i></i><i></i></div></div>')
    world_js = [  # le décor dérive lentement (le titre, lui, reste immobile)
        f'tl.fromTo(".{p}-amb", {{ x: 0, y: 0 }}, {{ x: -90, y: 24, duration: {D}, ease: "none" }}, 0);',
        f'tl.fromTo(".{p}-world .dots", {{ x: 0 }}, {{ x: -28, duration: {D}, ease: "none" }}, 0);']
    return f"""<template>
<style>{css}</style>
<div id="root" data-composition-id="{sid}" data-width="1920" data-height="1080" data-duration="{D}">
  <div id="{p}-scene" class="clip" data-start="0" data-duration="{D}" data-track-index="0" style="position:absolute;inset:0">
  {bg}
  {world}
  {under}
  <div class="{p}-content{" dk" if dark else ""}" style="position:absolute;inset:0">
  <div class="{p}-cam" style="position:absolute;inset:0">
  {html}
  </div>
  </div>
  {B.bands_html(p)}
  </div>
</div>
<script>
(() => {{
  const tl = gsap.timeline({{ paused: true }});
{B.JS_HELPERS.replace("const rise =", "const rise0 =").replace("const pop =", "const pop0 =").replace("const slide =", "const slide0 =")}
{B.JS_DYN}
{JS_CA}
  {chr(10).join("  " + x for x in world_js)}
  {js}
  {B.bands_js(p, D, first, last)}
  window.__timelines["{sid}"] = tl;
}})();
</script>
</template>
"""

# ---------------------------------------------------------------- scène 01 — ouverture (sombre)
def c01(c, D):
    p = "c01"
    html = f"""
  <div class="glow {p}-glow" style="left:460px;top:-40px;width:1000px;height:1000px"></div>
  <div class="abs {p}-plate" style="left:840px;top:140px;width:240px;height:220px;background:#fff;border-radius:26px;box-shadow:0 24px 60px rgba(0,0,0,0.45);display:flex;align-items:center;justify-content:center">
    {logo_svg("fondation-ove", p + "-logo", 184)}
  </div>
  <div class="abs {p}-badge" style="left:0;top:404px;width:1920px;display:flex;justify-content:center">
    <span class="pill"><i class="dot"></i>Conseil d’administration · 15 décembre 2026 · Direction juridique</span>
  </div>
  <div class="abs hero {p}-title" style="left:96px;top:520px;width:1728px;text-align:center;font-size:86px;white-space:nowrap;color:#fff">Prévenir les atteintes à la <span class="acc">probité</span></div>
  <div class="abs {p}-line" style="left:810px;top:650px;width:300px;height:6px;border-radius:3px;background:#B4C908;transform-origin:center center"></div>
  <div class="abs {p}-sub" style="left:160px;top:684px;width:1600px;text-align:center;font-family:Montserrat,sans-serif;font-weight:600;font-size:48px;color:#DCE58A">Une question de confiance</div>
  <div class="abs {p}-keys" style="left:0;top:812px;width:1920px;display:flex;justify-content:center;gap:22px">
    <span class="pill {p}-k0">{icon("doc", 34)}Démarche structurée</span>
    <span class="pill {p}-k1">{icon("scale", 34)}Inspirée de la loi Sapin 2</span>
    <span class="pill {p}-k2">{icon("flag", 34)}Intérêt stratégique</span>
  </div>"""
    lj, _ = logo_js("fondation-ove", f".{p}-logo", 1.15, "build")
    js = [f'blurIn(".{p}-glow", 0.6, 2.2, {{ s: 0.8 }});',
          f'land(".{p}-plate", 0.95, {{ y: 30, d: 0.9 }});', *lj,
          f'blurIn(".{p}-badge .pill", 1.9, 0.6);',
          f'words(".{p}-title", {c.at("a"):.2f}, 0.09, 0.38);',
          f'tl.fromTo(".{p}-line", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.9, ease: "expo.out" }}, {c.at("b", "confiance", -0.5):.2f});',
          f'words(".{p}-sub", {c.at("b", "confiance", -0.35):.2f});',
          f'land(".{p}-k0", {c.at("c", "démarche structurée", -0.1):.2f});',
          f'land(".{p}-k1", {c.at("c", "inspirée", -0.1):.2f});',
          f'land(".{p}-k2", {c.at("c", "intérêt stratégique", -0.1):.2f});',
          # la lueur verte respire une seule fois quand le mot « confiance » est prononcé (pas de boucle)
          f'tl.fromTo(".{p}-glow", {{ scale: 1 }}, {{ scale: 1.12, duration: 1.6, ease: "power2.inOut", yoyo: true, repeat: 1, immediateRender: false }}, {c.at("b", "confiance"):.2f});']
    B.log_ins("01-ouverture", 0.95, D, B.LOGO_FILES["fondation-ove"], "Fondation OVE",
              "Signature d’ouverture devant le Conseil d’administration.",
              "Logo vectorisé (couleurs mesurées sur le fichier), sur plaque blanche (charte) posée sur fond sombre.",
              "Construction lettre à lettre (O, V, barres du E, soleil, FONDATION).", "Plaque qui se pose en se défloutant.", "Volet des trois bandes.")
    return html, js

# ---------------------------------------------------------------- scène 06 — protéger (sombre, moment fort)
def c06(c, D):
    p = "c06"
    cx, cy = 960, 610
    items = [("flag", "Mission d’intérêt général", "mission", 240), ("care", "Personnes accompagnées", "personnes", 300),
             ("gov", "Décideurs", "décideurs", 0), ("people", "Collaborateurs", "collaborateurs", 60),
             ("coins", "Ressources", "ressources", 120), ("handshake", "Confiance des partenaires", "confiance", 180)]
    import math
    pos = [(round(cx + 545 * math.cos(math.radians(a))), round(cy + 285 * math.sin(math.radians(a)))) for *_, a in items]
    lines = "".join(f'<line class="{p}-ln" x1="{cx}" y1="{cy}" x2="{x}" y2="{y}" pathLength="1" stroke="#B4C908" stroke-opacity="0.55" stroke-width="3" stroke-dasharray="1" stroke-dashoffset="1"/>' for x, y in pos)
    html = [f'<div class="glow {p}-glow" style="left:{cx-520}px;top:{cy-520}px;width:1040px;height:1040px;opacity:0"></div>',
            # temps 1 : « plus qu'une réponse juridique »
            f'<div class="abs kicker {p}-k" style="left:160px;top:330px;width:1600px;text-align:center">Pour la Fondation OVE · les principes de la loi Sapin 2</div>',
            f'<div class="abs hero {p}-t1" style="left:160px;top:410px;width:1600px;text-align:center;font-size:92px">Plus qu’une réponse <span style="color:#878787">juridique</span></div>',
            # temps 2 : protéger
            f'<div class="abs kicker {p}-k2" style="left:160px;top:96px;width:1600px;text-align:center;opacity:0">Au-delà de la conformité</div>',
            f'<svg class="abs" style="left:0;top:0" width="1920" height="1080" viewBox="0 0 1920 1080">{lines}</svg>',
            f"""<div class="abs {p}-core" style="left:{cx-190}px;top:{cy-190}px;width:380px;height:380px;border-radius:50%;background:radial-gradient(circle at 50% 40%, #2E3438 0%, #22272A 70%);border:4px solid #B4C908;box-sizing:border-box;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;box-shadow:0 0 70px rgba(180,201,8,0.35);opacity:0">
    <span style="color:#B4C908">{icon("shield", 104)}</span>
    <span class="hero {p}-hero" style="font-size:66px;color:#fff">Protéger</span></div>""",
            f'<div class="ring {p}-ring" style="left:{cx-190}px;top:{cy-190}px;width:380px;height:380px;box-sizing:border-box"></div>']
    js = [f'land(".{p}-k", {c.at("a"):.2f}, {{ y: 14 }});',
          f'words(".{p}-t1", {c.at("a", "appliquer"):.2f}, 0.08, 0.36);',
          f'tl.to(".{p}-t1 .wb:last-child", {{ opacity: 0.35, duration: 0.6, ease: "power2.inOut" }}, {c.at("a", "juridique"):.2f});',
          # pause de 0,5 s : la phrase s'efface, le cœur « Protéger » s'ouvre (le décor change d'échelle, pas le titre)
          f'blurOut(".{p}-k, .{p}-t1", {c.at("b") - 0.55:.2f}, 0.25);',
          f'tl.fromTo(".{p}-core", {{ opacity: 0, scale: 0.6, filter: "blur(12px)" }}, {{ opacity: 1, scale: 1, filter: "blur(0px)", duration: 0.9, ease: "expo.out" }}, {c.at("b") - 0.25:.2f});',
          f'tl.fromTo(".{p}-glow", {{ opacity: 0, scale: 0.7 }}, {{ opacity: 1, scale: 1, duration: 1.4, ease: "power2.out" }}, {c.at("b") - 0.25:.2f});',
          f'ring(".{p}-ring", {c.at("b") + 0.1:.2f});',
          f'land(".{p}-k2", {c.at("b") + 0.2:.2f}, {{ y: 12 }});']
    for i, ((ic, lab, ph, a), (x, y)) in enumerate(zip(items, pos)):
        w = 470 if len(lab) > 16 else 360
        left = x - 42 if a in (300, 0, 60) else (x - w + 42 if a in (120, 180, 240) else x - w // 2)
        html.append(f"""<div class="abs {p}-it{i}" style="left:{left}px;top:{y-46}px;width:{w}px;height:92px;display:flex;align-items:center;gap:18px;{'flex-direction:row-reverse;text-align:right;' if a in (120, 180, 240) else ''}">
    <div style="flex:none;width:84px;height:84px;border-radius:50%;background:#B4C908;color:#1F2326;display:flex;align-items:center;justify-content:center">{icon(ic, 46)}</div>
    <div style="font-family:Montserrat,sans-serif;font-weight:700;font-size:34px;line-height:1.12;color:#fff">{e(lab)}</div></div>""")
        t = c.at("b", ph, -0.15)
        js += [f'draw(".{p}-ln:nth-of-type({i+1})", {t - 0.25:.2f}, 0.5);',
               f'tl.fromTo(".{p}-it{i}", {{ opacity: 0, scale: 0.86, filter: "blur(6px)" }}, {{ opacity: 1, scale: 1, filter: "blur(0px)", duration: 0.55, ease: "back.out(1.4)" }}, {t:.2f});']
    sfx("06-message", c.at("b") - 0.25, "eclosion")
    t_end = c.end("b")
    # bouclier complet : une seule onde parcourt la couronne, la lueur s'élargit (fin de phrase « la confiance de ses partenaires »)
    js += [f'ring(".{p}-ring", {t_end - 0.4:.2f});',
           f'tl.to(".{p}-glow", {{ scale: 1.18, duration: 1.2, ease: "power2.out" }}, {t_end - 0.4:.2f});',
           f'tl.to(".{p}-core", {{ boxShadow: "0 0 120px rgba(180,201,8,0.55)", duration: 1.2, ease: "power2.out" }}, {t_end - 0.4:.2f});']
    return "\n  ".join(html), js

# ---------------------------------------------------------------- scène 10 — résolutions et clôture (sombre)
def c10(c, D):
    p = "c10"
    res = [("Reconnaître l’intérêt stratégique de la démarche", "a", "reconnaître"),
           ("Autoriser le diagnostic et la cartographie des risques", "b", None),
           ("Confier le portage à la Direction générale", "c", None),
           ("Confier le pilotage à la Direction juridique, avec un comité de pilotage transversal", "d", None),
           ("Compte rendu annuel au Conseil d’administration, suivi intermédiaire par le Bureau", "e", None)]
    html = [f'<div class="abs {p}-list" style="inset:0">',
            f'<div class="abs kicker {p}-k" style="left:192px;top:110px">Délibération · Conseil d’administration du 15 décembre 2026</div>',
            f'<div class="abs hero {p}-t" style="left:192px;top:160px;width:1536px;font-size:64px;color:#fff">Ce qui est proposé au <span class="acc">Conseil d’administration</span></div>']
    js = [f'land(".{p}-k", {c.at("a") - 0.2:.2f}, {{ y: 12 }});', f'words(".{p}-t", {c.at("a"):.2f});']
    for i, (lab, lid, ph) in enumerate(res):
        y = 290 + i * 112
        html.append(f"""<div class="abs {p}-r{i}" style="left:192px;top:{y}px;width:1536px;height:94px;border-radius:18px;background:rgba(255,255,255,0.06);border:1px solid rgba(255,255,255,0.10);display:flex;align-items:center;gap:26px;padding:0 30px;box-sizing:border-box">
    <div class="num" style="width:58px;height:58px;font-size:28px">{i+1}</div><div style="font-size:34px;font-weight:600;line-height:1.15;color:#fff">{e(lab)}</div></div>""")
        js.append(f'tl.fromTo(".{p}-r{i}", {{ opacity: 0, x: -40, filter: "blur(6px)" }}, {{ opacity: 1, x: 0, filter: "blur(0px)", duration: 0.7, ease: "expo.out" }}, {c.at(lid, ph, -0.15):.2f});')
    html.append(f'<div class="abs {p}-n row" style="left:192px;top:880px;gap:16px;font-size:32px;font-weight:600;color:#DCE58A">{icon("doc", 38)}Le dispositif définitif restera soumis aux instances compétentes.</div>')
    html.append("</div>")
    js.append(f'land(".{p}-n", {c.at("f"):.2f}, {{ y: 14 }});')
    # clôture : la liste se retire, la signature s'installe et reste jusqu'à la fin
    tE = c.at("g", None, -0.55)
    html.append(f"""<div class="abs {p}-end" style="inset:0">
    <div class="glow {p}-glow" style="left:460px;top:-120px;width:1000px;height:1000px"></div>
    <div class="abs {p}-plate" style="left:840px;top:130px;width:240px;height:220px;background:#fff;border-radius:26px;box-shadow:0 24px 60px rgba(0,0,0,0.45);display:flex;align-items:center;justify-content:center">{logo_svg("fondation-ove", p + "-logo", 184)}</div>
    <div class="abs hero {p}-m" style="left:192px;top:430px;width:1536px;text-align:center;font-size:62px;color:#fff">Protéger la mission, les personnes, les décideurs et la confiance</div>
    <div class="abs {p}-s" style="left:192px;top:620px;width:1536px;text-align:center;font-family:Montserrat,sans-serif;font-weight:600;font-size:44px;color:#B4C908">Une trajectoire prudente mais résolue</div>
    <div class="abs {p}-b" style="left:810px;top:712px;width:300px;display:flex;flex-direction:column;gap:8px;align-items:center"><i style="display:block;width:300px;height:10px;border-radius:5px;background:#B4C908"></i><i style="display:block;width:220px;height:10px;border-radius:5px;background:#DCE58A"></i><i style="display:block;width:140px;height:10px;border-radius:5px;background:#878787"></i></div>
    <div class="abs {p}-f" style="left:0;top:840px;width:1920px;display:flex;justify-content:center"><span class="pill"><i class="dot"></i>Délibération soumise au Conseil d’administration · 15 décembre 2026</span></div>
  </div>""")
    lj, _ = logo_js("fondation-ove", f".{p}-logo", tE + 0.6, "resolve")
    js += [f'blurOut(".{p}-list", {tE:.2f}, 0.35);',
           f'tl.fromTo(".{p}-end", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.01 }}, {tE + 0.3:.2f});',
           f'blurIn(".{p}-glow", {tE + 0.3:.2f}, 2, {{ s: 0.8 }});',
           f'land(".{p}-plate", {tE + 0.4:.2f}, {{ y: 24, d: 0.9 }});', *lj,
           f'words(".{p}-m", {c.at("g", "Protéger"):.2f});',
           f'words(".{p}-s", {c.at("g", "prudente", -0.2):.2f});',
           f'tl.fromTo(".{p}-b i", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.8, ease: "expo.out", stagger: 0.12 }}, {c.at("g", "valider"):.2f});',
           f'blurIn(".{p}-f .pill", {c.end("g") + 0.5:.2f}, 0.8);']
    sfx("10-decisions", tE + 0.3, "eclosion")
    B.log_ins("10-decisions", tE + 0.4, D, B.LOGO_FILES["fondation-ove"], "Fondation OVE",
              "Clôture : signature de la délibération soumise au Conseil d’administration.",
              "Même vectorisation que l’ouverture ; plaque blanche sur fond sombre ; aucune recoloration.",
              "Résolution : les trois barres du E arrivent comme les trois bandes de la charte, O et V glissent, soleil et rayons, puis FONDATION.",
              "Fondu depuis la liste des résolutions.", "Fin du film.")
    return "\n  ".join(html), js

BUILDERS = {"01-ouverture": c01, "06-message": c06, "10-decisions": c10}  # scènes refondues ; les autres reprennent la V5

class CueCA(Cue):
    """Repères de la V5 réutilisés : un mot absent du nouveau texte est cherché sous sa forme CA (chiffres mis à jour)."""
    ALIAS = {"15 000": "6 000"}
    def at(self, lid, phrase=None, off=0.0):
        if phrase and phrase not in self.lines[lid]["text"]:
            phrase = self.ALIAS.get(phrase, phrase)
        return super().at(lid, phrase, off)

V5_PATCH = {"02-fondation": [('count(".s02-n0", 180,', 'count(".s02-n0", 280,'), ('count(".s02-n2", 15000,', 'count(".s02-n2", 6000,'),
                             ("budget annuel (environ)", "budget consolidé, réseau compris"), ("personnes accompagnées chaque année", "personnes accompagnées chaque année")]}

def index_file():
    total = TL["total"]
    hosts = "\n".join(f'    <div id="scene-{s["id"]}" data-composition-id="{s["id"]}" data-composition-src="compositions/ca/{s["id"]}.html" '
                      f'data-start="{s["start"]}" data-duration="{s["duration"]}" data-track-index="1" data-track-kind="scenes" data-width="1920" data-height="1080"></div>'
                      for s in TL["scenes"])
    return f"""<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=1920, height=1080" />
  <title>Fondation OVE — Prévenir les atteintes à la probité — Conseil d’administration du 15 décembre 2026</title>
  <script src="assets/vendor/gsap.min.js"></script>
  <style>
    body {{ margin: 0; background: #1F2326; overflow: hidden; }}
    #root {{ position: relative; width: 100%; height: 100%; overflow: hidden; background: #1F2326; }}
  </style>
</head>
<body>
  <div id="root" data-composition-id="main" data-start="0" data-width="1920" data-height="1080" data-duration="{total}" data-fps="30">
{hosts}
    <audio id="voix-off" src="assets/audio/voix-off-ca.wav" data-start="0" data-duration="{total}" data-track-index="3" data-volume="1"></audio>
    <audio id="musique" src="assets/audio/musique-ca.mp3" data-start="0" data-duration="{total}" data-track-index="4" data-volume="1"></audio>
    <audio id="habillage" src="assets/audio/habillage-ca.wav" data-start="0" data-duration="{total}" data-track-index="5" data-volume="1"></audio>
  </div>
  <script>
    window.__timelines["main"] = gsap.timeline({{ paused: true }});
  </script>
</body>
</html>
"""

if __name__ == "__main__":
    os.makedirs(os.path.join(PROJ, "compositions", "ca"), exist_ok=True)
    link = os.path.join(PROJ, "assets")
    if not os.path.islink(link): os.symlink(os.path.relpath(os.path.join(ROOT, "assets"), PROJ), link)
    for f in ("hyperframes.json", "package.json"):
        open(os.path.join(PROJ, f), "w").write(open(os.path.join(ROOT, f)).read())
    open(os.path.join(PROJ, "meta.json"), "w").write(json.dumps({"id": "OVE - CA 15 decembre 2026", "name": "OVE - CA 15 décembre 2026"}, ensure_ascii=False, indent=2))
    n = len(TL["scenes"])
    for i, s in enumerate(TL["scenes"]):
        c = CueCA(s["id"], "ca")
        if s["id"] in BUILDERS:
            html, js = BUILDERS[s["id"]](c, s["duration"])
            out = stage_file(s["id"], s["duration"], html, "\n  ".join(js), s["theme"], i == 0, i == n - 1, s["start"], TL["total"])
        else:  # scène de la V5, reprise telle quelle sur la nouvelle voix
            html, js = B.BUILDERS[s["id"]](c, "sobre", s["duration"])
            for a, b in V5_PATCH.get(s["id"], []):
                assert a in html + js, (s["id"], a); html, js = html.replace(a, b), js.replace(a, b)
            out = B.scene_file(s["id"], s["duration"], html, js, i == 0, i == n - 1, s["start"], TL["total"])
            out = re.sub(r'<div class="prog"><i class="s\d\d-pg"></i></div>', "", out)  # barre de progression retirée (projection)
            out = re.sub(r"\n\s*tl\.fromTo\(\.?\"\.s\d\d-pg\"[^\n]*", "", out)
        open(os.path.join(PROJ, "compositions", "ca", s["id"] + ".html"), "w").write(out)
    open(os.path.join(PROJ, "index.html"), "w").write(index_file())
    for i, s in enumerate(TL["scenes"]):  # volets des trois bandes : un souffle à chaque passage
        if i == 0: SFX.append({"t": 0.1, "kind": "souffle"})
        if i < n - 1: SFX.append({"t": round(s["start"] + s["duration"] - 0.8, 3), "kind": "souffle"})
    json.dump({"total": TL["total"], "events": sorted(SFX, key=lambda x: x["t"])}, open(os.path.join(ROOT, "production", "ca", "habillage-ca.json"), "w"), indent=1)
    json.dump(sorted(B.INS, key=lambda x: x["in"]), open(os.path.join(ROOT, "production", "ca", "insertions-ca.json"), "w"), ensure_ascii=False, indent=1)
    print("ok", TL["total"], [s["id"] for s in TL["scenes"]])
