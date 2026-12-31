"""Draws the README images. Run: pip install fonttools brotli uharfbuzz && python scripts/build_assets.py"""
import base64, io, math, random
from pathlib import Path
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

ROOT = Path(__file__).parent
OUT = ROOT.parent / "assets"

# Sampled from the avatar
NAVY, CLOUD, SKY, SLATE, RED = "#101D2A", "#CAD2DE", "#91ACD4", "#666A74", "#B0565A"
THEMES = {
    "light": dict(panel="#F4F6FA", line="#CAD2DE", title=NAVY, body="#4A5260", link="#3D5F92"),
    "dark": dict(panel=NAVY, line="#2B3C50", title="#EDF1F7", body="#A9B4C4", link=SKY),
}


class Font:
    def __init__(self, name):
        tt = TTFont(ROOT / "fonts" / name)
        tt.flavor = None
        buf = io.BytesIO(); tt.save(buf)
        self.tt, self.gs, self.upm = tt, tt.getGlyphSet(), tt["head"].unitsPerEm
        self.hb = hb.Font(hb.Face(buf.getvalue()))

    def draw(self, text, x, y, size, fill):
        """Outlines the text, because GitHub does not load fonts inside SVG images."""
        b = hb.Buffer(); b.add_str(text); b.guess_segment_properties(); hb.shape(self.hb, b)
        s, pen = size / self.upm, SVGPathPen(self.gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        for g, p in zip(b.glyph_infos, b.glyph_positions):
            self.gs[self.tt.getGlyphName(g.codepoint)].draw(
                TransformPen(pen, (s, 0, 0, -s, x + p.x_offset * s, y - p.y_offset * s)))
            x += p.x_advance * s
        return f'<path fill="{fill}" d="{pen.getCommands()}"/>'


BOLD = Font("zen-kaku-gothic-new-latin-900-normal.woff2")
TEXT = Font("zen-kaku-gothic-new-latin-500-normal.woff2")


def cloud(x, y, w, seed, top, shade):
    """A flat-shaded cloud: overlapping puffs on a rounded base, with the shade underneath."""
    r = random.Random(seed); n = max(5, round(w / 30)); gap = w / (n - 1); puffs = []
    for i in range(n):
        hump = math.sin(math.pi * (i + .5) / n)
        rad = gap * (.72 + .75 * hump * r.uniform(.75, 1.2))
        puffs.append((x + gap * i, y - rad * (.25 + .4 * hump), rad))
    base = gap * .72
    body = lambda dx, dy, k: "".join(f'<circle cx="{a+dx:.1f}" cy="{b+dy:.1f}" r="{c*k:.1f}"/>' for a, b, c in puffs)
    cid = f"c{seed}"
    return (f'<clipPath id="{cid}"><rect x="{x-base:.1f}" y="-60" width="{w+2*base:.1f}" height="{y+60}" rx="{base*.6:.1f}"/></clipPath>'
            f'<g clip-path="url(#{cid})"><g fill="{shade}">{body(0,0,1)}</g><g fill="{top}">{body(-gap*.1,-gap*.26,.93)}</g></g>')


def town(base, w, fill, window):
    r = random.Random(11); x, d, lit = 330, "", ""
    while x < w:
        bw, bh = r.randint(16, 40), r.randint(8, 24)
        if r.random() < .45:
            d += f"M{x-2} {base-bh}L{x+bw/2} {base-bh-8}L{x+bw+2} {base-bh}Z"
        d += f"M{x} {base}V{base-bh}H{x+bw}V{base}Z"
        for wx in range(x + 5, x + bw - 5, 8):
            if r.random() < .4:
                lit += f'<rect x="{wx}" y="{base-bh+4}" width="3" height="4"/>'
        x += bw + r.randint(0, 5)
    return f'<path fill="{fill}" d="{d}"/><g fill="{window}">{lit}</g>'


def pole(x, top, base, s, c):
    arms = "".join(f'<path d="M{x-17*s} {top+k*s}H{x+17*s}"/>' for k in (9, 19))
    pins = "".join(f'<path d="M{x+o*s} {top+k*s}v{-4*s}"/>' for k in (9, 19) for o in (-15, -8, 8, 15))
    return f'<g stroke="{c}" fill="none"><path stroke-width="{3.4*s}" d="M{x} {base}V{top}"/><g stroke-width="{2*s}">{arms}{pins}</g></g>'


def banner(theme):
    W, H = 830, 290
    day = theme == "light"
    sky = [("0", "#5F8FD0"), (".6", SKY), ("1", "#D5E1F1")] if day else [("0", "#0B1420"), (".6", "#1B3048"), ("1", "#4C6B94")]
    top, shade = ("#FBFCFE", CLOUD) if day else ("#6E87AB", "#3C5474")
    ink = NAVY if day else "#070D15"
    head, sub = (NAVY, NAVY) if day else ("#F1F4F9", CLOUD)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img">'
           '<title>I build tools that make hard tickets easier. Raj Prasad, support engineer, Sacramento.</title>'
           '<style>.a{animation:d 80s ease-in-out infinite alternate}.b{animation:d 120s ease-in-out infinite alternate-reverse}'
           '@keyframes d{from{transform:translateX(-14px)}to{transform:translateX(26px)}}'
           '@media (prefers-reduced-motion:reduce){.a,.b{animation:none}}</style>'
           '<defs><linearGradient id="s" x1="0" y1="0" x2="0" y2="1">'
           + "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in sky) +
           f'</linearGradient><clipPath id="f"><rect width="{W}" height="{H}" rx="10"/></clipPath>'
           '<filter id="g" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="4"/>'
           '<feColorMatrix values="0 0 0 0 .5  0 0 0 0 .5  0 0 0 0 .5  0 0 0 1.1 -.42"/></filter></defs>'
           f'<g clip-path="url(#f)"><rect width="{W}" height="{H}" fill="url(#s)"/>']
    if not day:
        r = random.Random(3)
        out.append('<g fill="#DCE5F2">' + "".join(
            f'<circle cx="{r.uniform(405,W-10):.0f}" cy="{r.uniform(8,130):.0f}" r="{r.choice([.6,.8,1.2])}"/>' for _ in range(46)) + "</g>")
    out.append(f'<g class="b">{cloud(668,70,104,21,top,shade)}{cloud(440,58,70,22,top,shade)}</g>')
    out.append(f'<g class="a">{cloud(700,246,190,9,top,shade)}{cloud(492,246,215,7,top,shade)}</g>')
    hill = "#5C7CA8" if day else "#22364E"
    out.append(f'<path fill="{hill}" d="M0 262C90 244 170 250 260 240S430 214 520 226 700 204 830 218V290H0Z"/>')
    out.append(town(268, W + 20, "#2C4058" if day else "#101B29", "#F3E3C0" if not day else "#5C7CA8"))
    out.append(f'<path fill="{ink}" d="M0 270C200 262 420 268 830 262V290H0Z"/>')
    poles = [(812, 62, 1.5), (604, 124, 1.0), (470, 164, .7), (386, 190, .48)]
    for (x1, t1, s1), (x2, t2, s2) in zip(poles, poles[1:]):
        for o, k in ((-15, 5), (15, 5), (-15, 15), (15, 15)):
            ax, ay, bx, by = x1 + o * s1, t1 + k * s1, x2 + o * s2, t2 + k * s2
            out.append(f'<path d="M{ax:.1f} {ay:.1f}Q{(ax+bx)/2:.1f} {(ay+by)/2+16*s1:.1f} {bx:.1f} {by:.1f}" stroke="{ink}" stroke-width="{.9*s1:.2f}" fill="none"/>')
    out += [pole(x, t, 272, s, ink) for x, t, s in poles]
    # A small red pennant hanging from the lowest wire, midway between the two nearest poles
    (x1, t1, s1), (x2, t2, s2) = poles[0], poles[1]
    ax, ay, bx, by = x1 - 15 * s1, t1 + 15 * s1, x2 - 15 * s2, t2 + 15 * s2
    fx, fy = (ax + 2 * (ax + bx) / 2 + bx) / 4, (ay + 2 * ((ay + by) / 2 + 16 * s1) + by) / 4
    out.append(f'<path fill="{RED}" d="M{fx-7:.1f} {fy:.1f}h14l-7 13z"/>')
    out.append(f'<rect width="{W}" height="{H}" filter="url(#g)" opacity="{.16 if day else .12}"/>')
    out.append(BOLD.draw("I build tools", 36, 82, 44, head) + BOLD.draw("that make hard", 36, 130, 44, head)
               + BOLD.draw("tickets easier.", 36, 178, 44, head))
    out.append(TEXT.draw("Raj Prasad, support engineer, Sacramento", 38, 214, 17, sub))
    return "".join(out) + "</g></svg>"


CARDS = {
    "har-analyzer": ("HAR Analyzer", ["“The page is broken.” Find the request", "that failed, and why."]),
    "sso-debugger": ("SSO Debugger", ["“Nobody can log in.” See which check", "the token or SAML response fails."]),
    "stripe-event-explainer": ("Stripe Event Explainer", ["“Where’s my refund?” Turn webhook JSON", "into a timeline of the money."]),
    "ticket-triage": ("Ticket Triage", ["“URGENT!!!” Sort it by what it says,", "then draft the first reply."]),
}


def card(key, theme):
    t, (name, lines) = THEMES[theme], CARDS[key]
    W, H, IH = 410, 330, 181
    img = base64.b64encode((ROOT / "crops" / f"{key}.webp").read_bytes()).decode()
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img"><title>{name}</title>'
            f'<defs><clipPath id="f"><rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="9.5"/></clipPath></defs>'
            f'<g clip-path="url(#f)"><rect width="{W}" height="{H}" fill="{t["panel"]}"/><rect width="{W}" height="{IH}" fill="#0E1218"/>'
            f'<image href="data:image/webp;base64,{img}" x="0" y="0" width="{W}" height="{IH}" preserveAspectRatio="xMidYMid slice"/>'
            f'<rect y="{IH}" width="{W}" height="3" fill="{SKY}"/></g>'
            f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="9.5" fill="none" stroke="{t["line"]}"/>'
            + BOLD.draw(name, 20, 220, 22, t["title"])
            + "".join(TEXT.draw(l, 20, 246 + i * 21, 15.5, t["body"]) for i, l in enumerate(lines))
            + f'<path fill="{RED}" d="M20 294l11 6l-11 6z"/>' + BOLD.draw("Try it live", 38, 305.5, 15.5, t["link"]) + "</svg>")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for theme in THEMES:
        (OUT / f"banner-{theme}.svg").write_text(banner(theme))
        for key in CARDS:
            (OUT / f"{key}-{theme}.svg").write_text(card(key, theme))
