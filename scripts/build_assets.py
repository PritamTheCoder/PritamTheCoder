"""Build every static SVG used by the profile README, in dark and light pairs.

Visual world: "Thermal" — the profile reads like an infrared camera feed.
One ember accent per theme, GitHub-native neutrals, Righteous display type,
Outfit for reading text, JetBrains Mono only for data (tags, confidence).

All lettering is converted to outlined paths because GitHub serves README
SVGs through an <img> proxy where web fonts never load.

Usage (fonts are OFL; download them once, not committed):
    pip install fonttools==4.53.1
    python scripts/build_assets.py --fonts /path/to/fonts
Expected files in --fonts:
    Righteous-Regular.ttf, Outfit-Regular.ttf, Outfit-SemiBold.ttf,
    JetBrainsMono-Medium.ttf (or JetBrainsMono.ttf), JetBrainsMono-Bold.ttf
Icons come from the simple-icons npm package (pass --icons <node_modules/simple-icons>).
"""

import argparse
from xml.sax.saxutils import escape
import json
import os
import shutil

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")

# ---------------------------------------------------------------- tokens ---
THEMES = {
    "dark": dict(
        fg="#E6EDF3", muted="#8B949E", faint="#6E7681", line="#30363D",
        surface="#161B22", accent="#FF8A3D", hot="#FFB066", ember="#7A2E0E",
        on_accent="#0D1117", mono_icon="#E6EDF3",
    ),
    "light": dict(
        fg="#1F2328", muted="#57606A", faint="#8C959F", line="#D0D7DE",
        surface="#F6F8FA", accent="#C2410C", hot="#EA580C", ember="#FDBA74",
        on_accent="#FFFFFF", mono_icon="#1F2328",
    ),
}

PROJECTS = [
    dict(slug="cervical-cytology", name="AI-Assisted Cervical Cancer Cytology",
         desc="End-to-end clinical workflow simulation, proof of concept",
         tags="PYTORCH  CELLPOSE  FASTAPI",
         url="https://github.com/PritamTheCoder/cervical_cytology_ai"),
    dict(slug="yolo-forge", name="YOLO-Forge",
         desc="Scan, convert, split and augment YOLO datasets",
         tags="OPENCV  ALBUMENTATIONS",
         url="https://github.com/PritamTheCoder/YOLO-Forge"),
    dict(slug="midas-depth", name="MiDaS Depth Texture Mask API",
         desc="Structure and depth masks, served over an API",
         tags="PYTORCH  FASTAPI",
         url="https://github.com/PritamTheCoder/midas-depth-texture-mask-api"),
    dict(slug="cats-vs-dogs", name="Cat vs Dog Classifier",
         desc="A CNN that tells cats from dogs",
         tags="PYTORCH  FLASK",
         url="https://github.com/PritamTheCoder/Cats_vs_Dogs_CNN"),
    dict(slug="starlight-collector", name="Starlight Collector",
         desc="A Java Swing game built from scratch",
         tags="JAVA  SWING",
         url="https://github.com/PritamTheCoder/Starlight_Collector"),
    dict(slug="mentexa", name="Mentexa",
         desc="A mental health partner for the web",
         tags="JAVASCRIPT  HTML  CSS",
         url="https://github.com/PritamTheCoder/Mentexa"),
    dict(slug="goldbach", name="Goldbach Conjecture Visualizer",
         desc="Programming meets math curiosity",
         tags="PYTHON",
         url="https://github.com/PritamTheCoder/GoldbachConjecture"),
]

# Tech dock injected into the 3D skyline. Only tools verified in the repos.
DOCK = [
    ("LANG", ["java", "siPython", "siC", "siJavascript", "siPhp"]),
    ("ML", ["siPytorch", "siOpencv", "siScikitlearn", "siNumpy", "siScipy", "siJupyter"]),
    ("LLM", ["siHuggingface", "siOpenai", "siOllama", "siLangchain", "langgraph", "siPydantic"]),
    ("MLOPS", ["siMlflow", "siWeightsandbiases"]),
    ("FRONTEND", ["siReact", "siVite", "siStreamlit", "siHtml5", "siCss3"]),
    ("BACKEND", ["siFastapi", "siFlask", "siNodedotjs", "siCelery"]),
    ("DATA", ["siPostgresql", "siMysql", "siRedis"]),
    ("DEVOPS", ["siDocker", "siGithubactions", "siGit", "siPytest"]),
    ("OS", ["siLinux", "siApple"]),
]
# Java's official mark is trademarked and absent from simple-icons: an authored steaming cup.
CUSTOM_ICONS = {
    "java": dict(
        title="Java", hex="E76F00",
        path=(
            "M3.5 9.5h13.5v4.2a6.3 6.3 0 0 1-6.3 6.3h-.9a6.3 6.3 0 0 1-6.3-6.3Z"
            "M17 10.6h1.6a2.9 2.9 0 0 1 0 5.8H16.6v-1.7h2a1.2 1.2 0 0 0 0-2.4H17Z"
            "M2.5 21.4h16.5v1.6H2.5Z"
            "M7.6 1.6c-1.5 1.6 1.3 2.9-.1 4.9l-1-.7c.8-1.2-1.6-2.4.1-4.7Z"
            "M11.6 1c-1.5 1.6 1.3 2.9-.1 4.9l-1-.7c.8-1.2-1.6-2.4.1-4.7Z"
        ),
    ),
    "langgraph": dict(
        title="LangGraph", hex="1C3C3C",
        path=(
            "M2 5a3 3 0 1 0 6 0a3 3 0 1 0 -6 0Z"
            "M16 8a3 3 0 1 0 6 0a3 3 0 1 0 -6 0Z"
            "M6 19.5a3 3 0 1 0 6 0a3 3 0 1 0 -6 0Z"
            "M6.4 4.2L18.6 7.1L18.2 8.9L6 6Z"
            "M4.3 6.6L6 6.1L9.9 18.6L8.2 19.1Z"
            "M18.3 9.1L19.6 10.2L10.7 20.4L9.4 19.3Z"
        ),
    ),
}
# Wordmark logos are unreadable at icon size; give them more room.
ICON_SCALE = {"siMysql": 1.55, "siPhp": 1.35}
ICON_TITLE = {"siOpenai": "OpenAI API", "siCss3": "CSS", "siHtml5": "HTML", "siApple": "macOS", "siPostgresql": "PostgreSQL"}
# Brand colors that vanish on one of the backgrounds get a theme-safe stand-in.
ICON_FIX = {
    "siFlask": {"dark": "mono", "light": "mono"},
    "java": {"light": "#B35500"},
    "siPostgresql": {"dark": "#6E9BD1"},
    "siApple": {"dark": "mono", "light": "mono"},
    "siLangchain": {"dark": "mono", "light": "mono"},
    "siOpenai": {"dark": "mono", "light": "mono"},
    "siOllama": {"dark": "mono", "light": "mono"},
    "siWeightsandbiases": {"light": "#B88600"},
    "siHuggingface": {"light": "#E0A800"},
    "langgraph": {"dark": "mono", "light": "mono"},
    "siNumpy": {"dark": "#4DABCF", "light": "#013243"},
    "siC": {"light": "#3B4A6B"},
    "siReact": {"light": "#087EA4"},
    "siScipy": {"light": "#4B79B8"},
}


# ------------------------------------------------------------ type → path ---
class Face:
    def __init__(self, path):
        self.font = TTFont(path)
        self.glyphs = self.font.getGlyphSet()
        self.cmap = self.font.getBestCmap()
        self.upm = self.font["head"].unitsPerEm
        self.hmtx = self.font["hmtx"]

    def _gname(self, ch):
        return self.cmap.get(ord(ch), ".notdef")

    def width(self, text, size, track=0.0):
        adv = sum(self.hmtx[self._gname(c)][0] for c in text) * size / self.upm
        return adv + track * max(len(text) - 1, 0)

    def path(self, text, x, y, size, track=0.0, anchor="start"):
        w = self.width(text, size, track)
        if anchor == "middle":
            x -= w / 2
        elif anchor == "end":
            x -= w
        s = size / self.upm
        pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
        cx = x
        for c in text:
            g = self._gname(c)
            self.glyphs[g].draw(TransformPen(pen, (s, 0, 0, -s, cx, y)))
            cx += self.hmtx[g][0] * s + track
        return pen.getCommands()

    def bounds(self, text, size, track=0.0):
        """Ink bounds (x0, top, x1, bottom) relative to origin/baseline."""
        s = size / self.upm
        xs0, ys0, xs1, ys1 = [], [], [], []
        cx = 0.0
        for c in text:
            g = self._gname(c)
            bp = BoundsPen(self.glyphs)
            self.glyphs[g].draw(bp)
            if bp.bounds:
                a, b, c2, d = bp.bounds
                xs0.append(cx + a * s); xs1.append(cx + c2 * s)
                ys0.append(-d * s); ys1.append(-b * s)
            cx += self.hmtx[g][0] * s + track
        return min(xs0), min(ys0), max(xs1), max(ys1)


def svg(w, h, body, title):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="{title}">'
        f"<title>{title}</title>{body}</svg>\n"
    )


def write(rel, content):
    p = os.path.join(ASSETS, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content)


def arrow(x, y, color, size=11):
    """North-east arrow drawn as strokes, top-left at (x, y)."""
    s = size
    return (
        f'<path d="M{x} {y + s} L{x + s} {y} M{x + s * 0.3:.2f} {y} H{x + s} V{y + s * 0.7:.2f}" '
        f'stroke="{color}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
    )


# ------------------------------------------------------------------ avatar ---
def avatar(F, t, active):
    """A detection viewfinder around an original pixel portrait: a man with a
    medium-long wolf cut, fair skin, charcoal hoodie with ember drawstrings.

    active: he nods to a beat (one blink per loop), a note rises, a scan
            sweeps, brackets lock on, the detector labels him "pritam 0.97".
    idle:   eyes shut, z's drift up, brackets wander, label "idle".
    """
    import pixel_avatar as pd

    W = H = 176
    c = THEMES[t]
    px = 4
    ox = (W - pd.GW * px) / 2
    oy = H - pd.GH * px  # bust is cropped by the frame's bottom edge, like a portrait

    frames = {n: pd.frame(n) for n in ("open", "nod", "blink", "sleep")}
    ink = [(x, y) for g in frames.values() for y in range(pd.GH) for x in range(pd.GW)
           if g[y][x] not in (None, "n")]
    rows = [y for _, y in ink]
    cols = [x for x, _ in ink]
    pad = 7
    tl = (ox + min(cols) * px - pad, oy + min(rows) * px - pad)
    br = (ox + (max(cols) + 1) * px + pad, min(oy + (max(rows) + 1) * px + pad, H - 4))
    wide, arm = 10, 13
    stroke = c["accent"] if active else c["muted"]

    def bracket(corner):
        sx = 1 if corner in ("tl", "bl") else -1
        sy = 1 if corner in ("tl", "tr") else -1
        return (f'<path d="M0 {sy * arm} V0 H{sx * arm}" stroke="{stroke}" stroke-width="2.4" '
                f'stroke-linecap="round" stroke-linejoin="round"/>')

    corners = {
        "tl": ((wide, wide), tl),
        "tr": ((W - wide, wide), (br[0], tl[1])),
        "bl": ((wide, H - wide), (tl[0], br[1])),
        "br": ((W - wide, H - wide), br),
    }
    dur = "6s"
    spline = "0.16 1 0.3 1;0 0 1 1;0.7 0 0.84 0"

    # sensor grid that fades out toward the frame edge
    dots = " ".join(f"M{gx} {gy}h.01" for gx in range(8, W, 16) for gy in range(8, H, 16))
    parts = [
        '<defs><radialGradient id="fade" cx="50%" cy="50%" r="50%">'
        '<stop offset=".45" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>'
        '</radialGradient><mask id="vignette"><rect width="176" height="176" fill="url(#fade)"/></mask></defs>',
        f'<path mask="url(#vignette)" d="{dots}" stroke="{c["faint"]}" stroke-opacity="{0.5 if t == "dark" else 0.6}" '
        f'stroke-width="1.6" stroke-linecap="round"/>',
        '<g shape-rendering="crispEdges">',
    ]

    if active:
        # beat-synced pixel frames, one blink per loop
        seq = ["open", "nod", "open", "nod", "open", "nod", "blink", "nod"]
        step = 0.3
        for name in dict.fromkeys(seq):
            vals = ";".join("1" if n == name else "0" for n in seq)
            parts.append(
                f'<g opacity="{1 if seq[0] == name else 0}">{pd.rects(frames[name], px, ox, oy)}'
                f'<animate attributeName="opacity" values="{vals}" dur="{step * len(seq):g}s" '
                'calcMode="discrete" repeatCount="indefinite"/></g>'
            )
    else:
        z = "".join(pd.sleep_z(px, ox, oy, c["muted"]))
        parts.append(pd.rects(frames["sleep"], px, ox, oy))
        parts.append(
            f'<g>{z}<animateTransform attributeName="transform" type="translate" values="0 0;0 -4;0 -8" '
            'dur="2.4s" calcMode="discrete" repeatCount="indefinite"/>'
            '<animate attributeName="opacity" values="1;.7;.35" dur="2.4s" calcMode="discrete" repeatCount="indefinite"/></g>'
        )
    parts.append("</g>")

    # scan line: sweeps then locks (active) / sweeps and never finds anything (idle)
    scan_col = c["hot"] if active else c["muted"]
    parts.append(
        f'<rect x="10" y="-2" width="156" height="1.5" rx=".75" fill="{scan_col}" opacity="{1 if active else .7}">'
        f'<animate attributeName="y" values="-2;176;176;-2" keyTimes="0;0.38;0.9;1" dur="{dur}" '
        f'calcMode="spline" keySplines="{spline}" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.37;0.4;1" dur="{dur}" repeatCount="indefinite"/></rect>'
    )

    if active:
        for name, (start, end) in corners.items():
            dx, dy = end[0] - start[0], end[1] - start[1]
            parts.append(
                f'<g transform="translate({start[0]:.2f} {start[1]:.2f})"><g>{bracket(name)}'
                f'<animateTransform attributeName="transform" type="translate" '
                f'values="0 0;{dx:.2f} {dy:.2f};{dx:.2f} {dy:.2f};0 0" keyTimes="0;0.38;0.9;1" dur="{dur}" '
                f'calcMode="spline" keySplines="{spline}" repeatCount="indefinite"/></g></g>'
            )
        lab, conf = "pritam", "0.97"
        fs = 9.5
        lw = F["mono_b"].width(lab, fs) + 6 + F["mono"].width(conf, fs)
        lx, ly = tl[0], tl[1] - 17
        parts.append(
            f'<g opacity="0"><rect x="{lx:.2f}" y="{ly:.2f}" width="{lw + 10:.2f}" height="14" rx="3" fill="{c["accent"]}"/>'
            f'<path d="{F["mono_b"].path(lab, lx + 5, ly + 10.3, fs)}" fill="{c["on_accent"]}"/>'
            f'<path d="{F["mono"].path(conf, lx + 5 + F["mono_b"].width(lab, fs) + 6, ly + 10.3, fs)}" fill="{c["on_accent"]}" fill-opacity=".72"/>'
            f'<animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;0.36;0.42;0.86;0.9;1" dur="{dur}" repeatCount="indefinite"/></g>'
        )
    else:
        drift = "0 0;-5 3;4 -2;2 5;0 0"
        inner = "".join(
            f'<g transform="translate({start[0]:.2f} {start[1]:.2f})">{bracket(name)}</g>'
            for name, (start, _end) in corners.items()
        )
        parts.append(
            f'<g>{inner}<animateTransform attributeName="transform" type="translate" values="{drift}" '
            f'dur="7s" calcMode="spline" keySplines="0.45 0 0.55 1;0.45 0 0.55 1;0.45 0 0.55 1;0.45 0 0.55 1" '
            f'repeatCount="indefinite"/></g>'
        )
        lab, fs = "idle", 9.5
        lw = F["mono_b"].width(lab, fs)
        parts.append(
            f'<rect x="{wide + 4}" y="{wide + 4}" width="{lw + 10:.2f}" height="14" rx="3" stroke="{c["muted"]}" stroke-width="1"/>'
            f'<path d="{F["mono_b"].path(lab, wide + 9, wide + 14.3, fs)}" fill="{c["muted"]}"/>'
        )

    title = "Pixel portrait of Pritam, detected" if active else "Pixel portrait of Pritam, asleep"
    return svg(W, H, "".join(parts), title)


# ---------------------------------------------------------- work section ---
WORK_W = 824  # two 410 entries plus the inline gap, so every left edge lines up
CELL_W = 410


def work_label(F, t):
    c = THEMES[t]
    H = 64
    body = (
        f'<path d="{F["display"].path("WORK", 8, 36, 30, track=1.5)}" fill="{c["accent"]}"/>'
        f'<path d="{F["sans_b"].path("SELECTED BUILDS", 9, 55, 10.5, track=2.6)}" fill="{c["muted"]}"/>'
        f'<path d="M8 {H - 0.5}H{WORK_W - 8}" stroke="{c["line"]}" stroke-width="1"/>'
    )
    return svg(WORK_W, H, body, "Work: selected builds")


def work_entry(F, t, p, lead=False):
    """One index entry. Lead spans the full column; the rest pair up two per line
    and wrap to one per line on narrow screens, staying legible."""
    c = THEMES[t]
    W = WORK_W if lead else CELL_W
    H = 120 if lead else 112
    name_fs, desc_fs, tag_fs = (27, 17, 11.5) if lead else (20, 14.5, 10.5)
    ny, dy, ty = (46, 74, 101) if lead else (38, 62, 92)
    track = 1.3
    for face, txt, fs, room in (
        (F["sans_b"], p["name"], name_fs, W - 56),
        (F["sans"], p["desc"], desc_fs, W - 16),
        (F["mono"], p["tags"], tag_fs, W - 16),
    ):
        assert face.width(txt, fs, track if face is F["mono"] else 0) < room, f"overflow: {txt}"
    body = (
        f'<path d="{F["sans_b"].path(p["name"], 8, ny, name_fs)}" fill="{c["fg"]}"/>'
        f'<path d="{F["sans"].path(p["desc"], 8, dy, desc_fs)}" fill="{c["muted"]}"/>'
        f'<path d="{F["mono"].path(p["tags"], 8, ty, tag_fs, track)}" fill="{c["accent"]}"/>'
        + arrow(W - 22, ny - 16, c["muted"], 12 if lead else 11)
        + f'<path d="M8 {H - 0.5}H{W - 8}" stroke="{c["line"]}" stroke-width="1" stroke-dasharray="3 5"/>'
    )
    return svg(W, H, body, f'{p["name"]}: {p["desc"]}')


# --------------------------------------------------------------- connect ---
def connect_label(F, t):
    c = THEMES[t]
    H = 46
    word = "CONNECT"
    fs = 21
    w = F["display"].width(word, fs, 1.2)
    W = round(w + 28)
    body = (
        f'<path d="{F["display"].path(word, 2, 24, fs, 1.2)}" fill="{c["accent"]}"/>'
        f'<path d="{F["sans_b"].path("REACH OUT", 3, 39, 8.5, 2.4)}" fill="{c["muted"]}"/>'
        f'<path d="M{W - 0.5} 2V{H - 2}" stroke="{c["line"]}" stroke-width="1" stroke-dasharray="3 4"/>'
    )
    return svg(W, H, body, "Connect, reach out")


def tile(icon, t, color=None):
    c = THEMES[t]
    S = 46
    fill = color or ("#" + icon["hex"])
    return svg(
        S, S,
        f'<rect x=".75" y=".75" width="{S - 1.5}" height="{S - 1.5}" rx="12" fill="{c["surface"]}" stroke="{c["line"]}" stroke-width="1.2"/>'
        f'<g transform="translate(12 12) scale(.9167)"><path fill="{fill}" d="{icon["path"]}"/></g>',
        icon["title"],
    )


# ------------------------------------------------------------------ dock ---
def dock(icons, t):
    """Fragment injected into the 3D contribution SVG (1280 wide canvas)."""
    c = THEMES[t]
    step, scale = 44, 1.12
    w = 115 + step * max(len(k) for _, k in DOCK) + 12
    x, y = 1245 - w, 142
    row_h = 40
    h = 40 + row_h * (len(DOCK) - 1) + 30
    out = [f'<g id="tech-stack-dock" xmlns="http://www.w3.org/2000/svg">']
    out.append(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{c["surface"]}" '
        f'fill-opacity="{0.6 if t == "dark" else 0.85}" stroke="{c["line"]}" stroke-width="1"/>'
    )
    for i, (label, keys) in enumerate(DOCK):
        ry = y + 44 + i * row_h
        out.append(
            f'<text x="{x + 25}" y="{ry}" font-family="Ubuntu, -apple-system, sans-serif" font-size="12.5px" '
            f'font-weight="600" fill="{c["muted"]}" letter-spacing="1.5px">{label}</text>'
        )
        for j, k in enumerate(keys):
            ic = icons[k]
            fix = ICON_FIX.get(k, {}).get(t)
            col = c["mono_icon"] if fix == "mono" else (fix or "#" + ic["hex"])
            title = escape(ICON_TITLE.get(k, ic["title"]))  # e.g. "Weights & Biases"
            k_scale = scale * ICON_SCALE.get(k, 1)
            off = 12 * (k_scale - scale)  # keep oversized marks centred on the slot
            out.append(
                f'<g transform="translate({x + 115 + j * step - off:.1f}, {ry - 17.5 - off:.1f}) scale({k_scale:g})"><title>{title}</title>'
                f'<path fill="{col}" d="{ic["path"]}"/></g>'
            )
    out.append("</g>")
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------ main ---
def load_icons(icons_dir):
    import subprocess

    keys = sorted(({k for _, ks in DOCK for k in ks} | {"siGmail", "siLinkedin"}) - set(CUSTOM_ICONS))
    js = (
        "const si=require(process.argv[1]);const o={};"
        f"for(const k of {json.dumps(keys)}){{const i=si[k];o[k]={{title:i.title,hex:i.hex,path:i.path}}}}"
        "process.stdout.write(JSON.stringify(o))"
    )
    icons = json.loads(subprocess.check_output(["node", "-e", js, icons_dir]))
    icons.update(CUSTOM_ICONS)
    return icons


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fonts", required=True)
    ap.add_argument("--icons", required=True, help="path to node_modules/simple-icons")
    a = ap.parse_args()

    def font(*names):
        for n in names:
            p = os.path.join(a.fonts, n)
            if os.path.exists(p):
                return Face(p)
        raise SystemExit(f"missing font: {names}")

    F = dict(
        display=font("Righteous-Regular.ttf"),
        sans=font("Outfit-Regular.ttf"),
        sans_b=font("Outfit-SemiBold.ttf"),
        mono=font("JetBrainsMono-Medium.ttf", "JetBrainsMono.ttf"),
        mono_b=font("JetBrainsMono-Bold.ttf"),
    )
    icons = load_icons(os.path.abspath(a.icons))

    for t in THEMES:
        write(f"avatar/active-{t}.svg", avatar(F, t, True))
        write(f"avatar/idle-{t}.svg", avatar(F, t, False))
        write(f"work/label-{t}.svg", work_label(F, t))
        for i, p in enumerate(PROJECTS):
            write(f"work/{p['slug']}-{t}.svg", work_entry(F, t, p, lead=(i == 0)))
        write(f"connect/label-{t}.svg", connect_label(F, t))
        write(f"connect/mail-{t}.svg", tile(icons["siGmail"], t))
        write(f"connect/linkedin-{t}.svg", tile(icons["siLinkedin"], t))
        write(f"dock-{t}.xml", dock(icons, t))
        # seed the live avatar until the workflow decides the state
        cur = os.path.join(ASSETS, f"avatar-{t}.svg")
        if not os.path.exists(cur):
            shutil.copyfile(os.path.join(ASSETS, f"avatar/idle-{t}.svg"), cur)
    print("assets built")


if __name__ == "__main__":
    main()
