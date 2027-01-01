"""Draws the README art: a pixel-art support desk, and the four tool tickets below it.

python scripts/room.py room OUT.svg   the room, with live time, weather, commits and languages
python scripts/room.py tickets        the ticket cards, into assets/
"""
import base64, datetime, io, json, math, os, random, re, sys, textwrap, urllib.request, zoneinfo
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
HERE = Path(__file__).parent
W, H, S = 210, 102, 4
RED = "#C9605F"
def rgb(h): return tuple(int(h[i:i+2], 16) for i in (1, 3, 5))

class Font:
    def __init__(s, p):
        t = TTFont(p); t.flavor = None; b = io.BytesIO(); t.save(b)
        s.t, s.gs, s.u, s.f = t, t.getGlyphSet(), t["head"].unitsPerEm, hb.Font(hb.Face(b.getvalue()))
    def shape(s, x):
        b = hb.Buffer(); b.add_str(x); b.guess_segment_properties(); hb.shape(s.f, b); return b
    def width(s, x, z): return sum(p.x_advance for p in s.shape(x).glyph_positions) * z / s.u
    def draw(s, x, X, Y, z, fill, extra=""):
        b, k, pen = s.shape(x), z / s.u, SVGPathPen(s.gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        for g, p in zip(b.glyph_infos, b.glyph_positions):
            s.gs[s.t.getGlyphName(g.codepoint)].draw(TransformPen(pen, (k, 0, 0, -k, X + p.x_offset*k, Y - p.y_offset*k))); X += p.x_advance*k
        return f'<path fill="{fill}" {extra} d="{pen.getCommands()}"/>'
PX = Font(HERE/"fonts"/"pixelify-sans-latin-700-normal.woff2")
P5 = Font(HERE/"fonts"/"pixelify-sans-latin-500-normal.woff2")
TT = Font(HERE/"fonts"/"silkscreen-latin-400-normal.woff2")

def art(night, langs, weather="clear"):
    wet = weather != "clear"
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    glow = Image.new("L", (W, H), 0); e = ImageDraw.Draw(glow)          # parts that make their own light
    def r(x, y, w, h, c): d.rectangle((x, y, x+w-1, y+h-1), fill=c)
    def lit(x, y, w, h): e.rectangle((x, y, x+w-1, y+h-1), fill=255)
    # wall, skirting, floor
    r(0, 0, W, H, "#8FA6C6"); rnd = random.Random(5)
    for x in range(0, W, 14): r(x, 0, 1, 86, "#869DBE")
    r(0, 84, W, 4, "#DDE4EE"); r(0, 87, W, 1, "#9FB0C8")
    r(0, 88, W, 14, "#8A6A55")
    for i, y in enumerate((88, 92, 96, 100)):
        r(0, y, W, 1, "#775A48")
        for x in range((i*17) % 31, W, 31): r(x, y, 1, 4, "#775A48")
    # window
    X, Y, w, h = 10, 9, 58, 46
    r(X-3, Y-3, w+6, h+6, "#EEF2F8"); r(X-3, Y+h+2, w+6, 1, "#A9B7CC")
    sky = ["#0C1626", "#101E33", "#162841", "#1D3350", "#294361", "#3A5779"] if night else ["#5F8FD0", "#6E9AD6", "#7FA7DB", "#91B5E1", "#A9C5E8", "#C6D9F0"]
    for i, c in enumerate(sky): r(X, Y+i*8, w, 8, c)
    if wet: sky = ["#141E2C", "#18243400"[:7], "#1D2A3B", "#223144", "#28394E", "#2F4259"] if night else ["#7F93AE", "#8A9DB7", "#95A7BF", "#A1B1C7", "#AEBCCF", "#BBC7D7"]
    for i, c in enumerate(sky): r(X, Y+i*8, w, 8, c)
    if night and not wet:
        for _ in range(20): d.point((rnd.randint(X, X+w-1), rnd.randint(Y, Y+24)), fill="#DCE5F2")
        d.ellipse((X+44, Y+4, X+51, Y+11), fill="#F1EBD3"); d.ellipse((X+41, Y+3, X+48, Y+10), fill=sky[0])
    ct, cs = ("#5D7699", "#435C7E") if night else ("#FBFCFE", "#CAD2DE")
    if wet: ct, cs = ("#3E5069", "#314259") if night else ("#C9D2DE", "#A9B6C7")
    for cx, cy, k in ((X+15, Y+15, 1), (X+40, Y+25, 1.35)):
        for c, o in ((cs, 0), (ct, -1)):
            for dx, rr in ((-7, 3), (-2, 5), (4, 4), (9, 2)):
                q = rr*k; d.ellipse((cx+dx*k-q, cy-q+o, cx+dx*k+q, cy+q+o), fill=c)
        r(int(cx-12*k), cy+1, int(26*k), 9, sky[min(5, (cy+1-Y)//8)])
    d.polygon([(X, Y+36), (X+18, Y+31), (X+36, Y+35), (X+57, Y+30), (X+57, Y+46), (X, Y+46)], fill="#22364E" if night else "#5C7CA8")
    x = X+1; roof = "#0F1A28" if night else "#2C4058"
    while x < X+w-6:
        bw, bh = rnd.randint(5, 9), rnd.randint(4, 8); r(x, Y+43-bh, bw, bh+1, roof)
        if rnd.random() < .5: d.polygon([(x-1, Y+43-bh), (x+bw/2, Y+39-bh), (x+bw, Y+43-bh)], fill=roof)
        for wx in range(x+1, x+bw-1, 3):
            if rnd.random() < .6: d.point((wx, Y+45-bh), fill="#F3D9A0" if night else "#7E9CC4")
        x += bw+1
    ink = "#070D15" if night else "#101D2A"
    r(X, Y+43, w, 3, ink)
    for a, b in (((X+50, Y+10), (X+27, Y+20)), ((X+27, Y+20), (X+12, Y+26)), ((X+50, Y+10), (X+70, Y+2))):
        for o in (0, 3): 
            for t in range(41):
                t /= 40; d.point((round(a[0]+(b[0]-a[0])*t), round(a[1]+o+(b[1]-a[1])*t + 9*t*(1-t))), fill=ink) if X <= a[0]+(b[0]-a[0])*t < X+w else None
    for px, py, arm in ((X+50, Y+9, 4), (X+27, Y+19, 3), (X+12, Y+25, 2)):
        r(px, py, 1, Y+44-py, ink); r(px-arm, py+1, arm*2+1, 1, ink); r(px-arm+1, py+4, arm*2-1, 1, ink)
    d.polygon([(X+37, Y+19), (X+39, Y+19), (X+38, Y+21)], fill=RED)
    lit(X, Y, w, h)
    r(X+28, Y, 2, h, "#EEF2F8"); r(X, Y+22, w, 1, "#EEF2F8"); e.rectangle((X+28, Y, X+29, Y+h-1), fill=0); e.rectangle((X, Y+22, X+w-1, Y+22), fill=0)
    r(X-5, Y+h+3, w+10, 3, "#F6F8FB"); r(X-4, Y+h+6, w+8, 1, "#9AAAC2")     # sill
    # white cat asleep on the sill
    before = im.copy(); cx, cy = 45, 58
    for y0, x0, n in ((-9, 5, 9), (-8, 3, 14), (-7, 1, 18), (-6, 0, 20), (-5, 0, 21), (-4, 0, 21), (-3, 0, 21), (-2, 1, 20), (-1, 2, 18)): r(cx+x0, cy+y0, n, 1, "#F4F1EA")
    r(cx+3, cy-2, 16, 1, "#D9D6D2"); r(cx+2, cy-1, 18, 1, "#D9D6D2")
    r(cx-3, cy-7, 9, 6, "#F4F1EA"); r(cx-2, cy-1, 7, 1, "#D9D6D2"); r(cx-3, cy-9, 2, 2, "#F4F1EA"); r(cx+3, cy-9, 2, 2, "#F4F1EA"); d.point((cx-3, cy-10), "#F4F1EA"); d.point((cx+4, cy-10), "#F4F1EA")
    d.point((cx-2, cy-8), "#E2A9A4"); r(cx-2, cy-4, 2, 1, "#4A4650"); r(cx+2, cy-4, 2, 1, "#4A4650"); d.point((cx+1, cy-3), "#D98C8A")
    d.polygon([(cx+6, cy-9), (cx+6, cy-6), (cx+8, cy-7)], fill="#2F5148")                 # hair clip from the avatar
    r(cx+17, cy-3, 5, 2, "#E6E2DB"); r(cx+20, cy-1, 2, 5, "#E6E2DB"); r(cx+19, cy+3, 2, 1, "#E6E2DB")
    white = (np.asarray(before) != np.asarray(im)).any(-1)
    diff = (np.asarray(before) != np.asarray(im)).any(-1); glow.paste(0, mask=Image.fromarray((diff*255).astype("uint8"))); cat = diff[..., None]
    # plant on the floor, boxes of cards
    for a, b, c in ((16, 70, "#3F6B57"), (21, 66, "#4C7D64"), (26, 71, "#3F6B57"), (12, 76, "#35594A"), (30, 77, "#35594A"), (21, 74, "#588E72")):
        d.ellipse((a-4, b-4, a+4, b+3), fill=c); d.line((a, b, 21, 84), fill="#35594A")
    r(15, 82, 13, 2, "#C4785A"); d.polygon([(16, 84), (26, 84), (25, 93), (17, 93)], fill="#AE654A")
    r(41, 82, 22, 11, "#C9A57E"); r(41, 82, 22, 2, "#DDBD97"); r(50, 82, 4, 11, "#B98F66"); r(44, 78, 9, 4, "#6E4F7A"); r(45, 77, 7, 1, "#8A6996"); r(55, 79, 6, 3, RED)
    # bookshelf: one book a language, thicker for the ones used most
    r(168, 33, 38, 2, "#7B5A47"); r(168, 35, 38, 1, "#5E4436"); r(171, 36, 2, 3, "#5E4436"); r(201, 36, 2, 3, "#5E4436"); bx = 170
    for i, (c, bw) in enumerate(langs):
        bh = (17, 15, 18, 14, 16, 13, 15)[i % 7]; r(bx, 33-bh, bw, bh, c); dk = tuple(int(v*.72) for v in rgb(c))
        r(bx+bw-1, 33-bh, 1, bh, dk); r(bx, 36-bh, bw, 1, "#F1EEE6"); bx += bw
    r(bx+2, 28, 5, 5, "#AE654A"); r(bx+2, 24, 2, 4, "#588E72"); r(bx+5, 25, 2, 3, "#4C7D64"); d.point((bx+4, 23), "#588E72")
    # name plate
    r(167, 43, 38, 13, "#7B5A47"); r(168, 44, 36, 11, "#16222F")
    # desk
    r(78, 76, 130, 3, "#A97E60"); r(78, 76, 130, 1, "#C39A7A"); r(78, 79, 130, 1, "#6D4F3D")
    r(82, 80, 3, 16, "#6D4F3D"); r(182, 80, 23, 15, "#8A664F"); r(182, 87, 23, 1, "#6D4F3D"); r(191, 83, 5, 1, "#E5D2B8"); r(191, 90, 5, 1, "#E5D2B8")
    r(163, 80, 12, 15, "#26313F"); r(163, 80, 12, 1, "#3A4859"); r(165, 89, 8, 1, "#141C26"); r(165, 91, 8, 1, "#141C26")
    # monitor
    r(101, 44, 62, 28, "#1B2430"); r(101, 44, 62, 1, "#344152"); r(103, 46, 58, 24, "#0E1822"); lit(103, 46, 58, 24)
    r(128, 72, 8, 3, "#2A3542"); r(122, 75, 20, 1, "#344152")
    r(112, 77, 34, 1, "#D5DAE2"); r(149, 77, 4, 1, "#D5DAE2")
    # lamp
    r(84, 75, 11, 1, "#33485F"); r(89, 60, 1, 15, "#4A627D"); d.polygon([(84, 60), (87, 54), (93, 54), (96, 60)], fill=RED); r(84, 60, 13, 1, "#FFE9B8" if night else "#E6EBF2"); lit(84, 60, 13, 1) if night else None
    # headset on its stand
    r(168, 75, 9, 1, "#33485F"); r(172, 63, 1, 12, "#4A627D"); d.arc((167, 60, 177, 72), 180, 360, fill="#1B2430"); d.arc((168, 61, 176, 71), 180, 360, fill="#1B2430")
    r(166, 66, 3, 6, "#1B2430"); r(176, 66, 3, 6, "#1B2430"); r(169, 67, 1, 4, "#5C7CA8"); r(175, 67, 1, 4, "#5C7CA8"); r(163, 72, 4, 1, "#1B2430"); d.point((162, 72), RED)
    # ticket printer, mug
    r(182, 69, 13, 7, "#DDE4EE"); r(182, 69, 13, 1, "#F6F8FB"); r(184, 70, 9, 1, "#33485F"); d.point((192, 73), "#6FBF8E"); lit(192, 73, 1, 1)
    r(199, 71, 5, 5, "#F4F1EA"); r(204, 72, 1, 3, "#F4F1EA"); r(199, 71, 5, 1, "#6B4A3A"); r(199, 73, 5, 1, "#5C7CA8")
    # rug
    r(92, 95, 74, 6, "#3B5577"); r(92, 95, 74, 1, "#91ACD4"); r(92, 100, 74, 1, "#91ACD4")
    for x in range(96, 164, 6): r(x, 97, 3, 2, "#CAD2DE")
    # orange cat curled up on the rug under the desk
    before, ox, oy = im.copy(), 106, 98; o1, o2, o3 = "#E8914A", "#C66E2E", "#F6C48E"
    for y0, x0, n in ((-12, 11, 11), (-11, 8, 17), (-10, 6, 21), (-9, 4, 24), (-8, 3, 26), (-7, 2, 28), (-6, 1, 29), (-5, 1, 30), (-4, 1, 30), (-3, 1, 30), (-2, 2, 29), (-1, 3, 26)): r(ox+x0, oy+y0, n, 1, o1)
    for x0, y0, n in ((13, -12, 4), (17, -12, 5), (21, -11, 5), (25, -9, 5)): r(ox+x0, oy+y0, 2, n, o2)
    r(ox-1, oy-8, 12, 7, o1); r(ox, oy-1, 10, 1, o1); r(ox-1, oy-10, 3, 2, o1); r(ox+8, oy-10, 3, 2, o1); d.point((ox-1, oy-11), o1); d.point((ox+10, oy-11), o1); d.point((ox, oy-9), "#D9857A"); d.point((ox+9, oy-9), "#D9857A")
    r(ox+3, oy-8, 1, 2, o2); r(ox+5, oy-8, 1, 2, o2); r(ox+7, oy-8, 1, 2, o2)
    r(ox+1, oy-5, 3, 1, "#4A2F22"); r(ox+6, oy-5, 3, 1, "#4A2F22"); r(ox+3, oy-3, 4, 2, o3); d.point((ox+4, oy-4), "#D9857A"); d.point((ox+5, oy-4), "#D9857A")
    r(ox+10, oy-2, 20, 2, o2); r(ox+12, oy-2, 3, 2, o1); r(ox+18, oy-2, 3, 2, o1); r(ox+24, oy-2, 3, 2, o1); r(ox+8, oy-2, 3, 2, o3)
    ginger = ((np.asarray(before) != np.asarray(im)).any(-1))[..., None]
    # light
    a = np.asarray(im).astype(float)/255; g = (np.asarray(glow) > 0)[..., None]
    yy, xx = np.mgrid[0:H, 0:W]; bay = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])/16
    def q(v, n=7): return np.floor(np.clip(v, 0, 1)*n + bay[yy % 4, xx % 4])/n      # dithered steps, so light looks drawn
    if night:
        L = np.array([.29, .36, .51])[None, None]*np.ones((H, W, 3))
        lamp = q(np.exp(-(((xx-90)/38)**2+((yy-66)/24)**2))); scr = q(np.exp(-(((xx-140)/60)**2+((yy-62)/30)**2))*.75); moon = q(np.exp(-(((xx-38)/34)**2+((yy-74)/26)**2))*.5)
        L += lamp[..., None]*np.array([.95, .70, .38]) + scr[..., None]*np.array([.30, .46, .66]) + moon[..., None]*np.array([.2, .3, .46])
    else:
        sun = q(np.clip(1-np.abs((xx-44)-(yy-52)*.9)/26, 0, 1)*(yy > 58)*.9); L = np.array([.93, .95, .98])*np.ones((H, W, 3)) + sun[..., None]*np.array([.22, .18, .08])
    out = np.where(g, a, np.clip(a*L, 0, 1))
    if night: out = np.where(cat, a*np.array([.66, .72, .88]), out); out = np.where(ginger, a*np.array([.84, .78, .80]), out)
    return Image.fromarray((out*255).round().astype("uint8"))

def room(night, commits, langs, weather="clear"):
    im = art(night, langs, weather).resize((W*S, H*S), Image.NEAREST); b = io.BytesIO(); im.quantize(200, dither=0).save(b, "PNG", optimize=True)
    fg, sh = ("#F4F6FA", "#0B1420") if night else ("#101D2A", "#A9BBD6")
    lines = []
    for m in commits:
        ws = textwrap.wrap(m, 19); lines += [("> ", ws[0])] + [("  ", x) for x in ws[1:2]] + [None]
    LH = 19; tot = len(lines)*LH; body = ""
    for rep in (0, 1):
        for i, l in enumerate(lines):
            if l: body += TT.draw(l[1], 438, 202+i*LH+rep*tot, 16, "#B9D2F0" if l[0] == "> " else "#7F9CC2") + (f'<rect x="424" y="{194+i*LH+rep*tot}" width="6" height="6" fill="{RED}"/>' if l[0] == "> " else "")
    z = "".join(f'<g class="z" style="animation-delay:{k*1.3}s">{PX.draw("z", 158-k*7, 190, 20+k*3, fg if night else "#F4F6FA")}</g>' for k in range(3)) + "".join(f'<g class="z" style="animation-delay:{.7+k*1.3}s">{PX.draw("z", 440-k*7, 344, 18+k*3, "#F4F6FA")}</g>' for k in range(3))
    steam = "".join(f'<rect class="s" style="animation-delay:{k*.9}s" x="{800+k*6}" y="272" width="4" height="8" fill="#F4F6FA"/>' for k in range(3))
    alt = "A pixel-art support desk. I build tools that make hard tickets easier. Raj Prasad, support engineer."
    sky = ""
    if weather in ("rain", "snow"):
        rr, snow = random.Random(2), weather == "snow"
        drops = "".join(f'<rect class="{"n" if snow else "r"}" style="animation-delay:{-rr.random()*(7 if snow else .9):.2f}s" x="{rr.randrange(40, 272, 4)}" y="20" width="{4 if snow else 2}" height="{4 if snow else 10}" fill="{"#F4F6FA" if snow else "#B9D2F0"}" opacity=".75"/>' for _ in range(34))
        sky = '<clipPath id="w"><path d="M40 36h112v88H40zM160 36h112v88H160zM40 128h112v92H40zM160 128h112v64H160z"/></clipPath><g clip-path="url(#w)">' + drops + "</g>"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W*S} {H*S}" role="img"><title>{alt}</title><style>'
      f'.c{{animation:c {len(lines)*1.1:.0f}s steps({len(lines)}) infinite}}@keyframes c{{to{{transform:translateY(-{tot}px)}}}}'
      '.z{animation:z 4s steps(8) infinite;opacity:0}@keyframes z{20%{opacity:1}to{opacity:0;transform:translate(-22px,-34px)}}'
      '.s{animation:s 3s steps(6) infinite;opacity:0}@keyframes s{30%{opacity:.6}to{opacity:0;transform:translateY(-26px)}}'
      '.t{animation:t 9s steps(9) infinite}@keyframes t{0%,20%{transform:translateY(40px)}55%,92%{transform:none}to{transform:translateY(40px)}}'
      '.l{animation:l 1.6s steps(1) infinite}@keyframes l{50%{opacity:.15}}.r{animation:r .9s linear infinite}@keyframes r{to{transform:translateY(210px)}}.n{animation:r 7s linear infinite}'
      '@media(prefers-reduced-motion:reduce){*{animation:none!important}.z,.s{opacity:.8}}</style>'
      f'<defs><clipPath id="m"><rect x="416" y="186" width="224" height="92"/></clipPath><clipPath id="p"><rect x="728" y="220" width="52" height="60"/></clipPath><clipPath id="f"><rect width="{W*S}" height="{H*S}" rx="10"/></clipPath></defs>'
      f'<g clip-path="url(#f)"><image href="data:image/png;base64,{base64.b64encode(b.getvalue()).decode()}" width="{W*S}" height="{H*S}" style="image-rendering:pixelated"/>{sky}'
      + "".join(PX.draw(t, 300+o, 62+i*46+o, 45, c) for o, c in ((3, sh), (0, fg)) for i, t in enumerate(("I build tools", "that make hard", "tickets easier.")))
      + PX.draw('Raj Prasad', 680, 195, 20, '#F4F6FA') + P5.draw('support engineer', 680, 211, 15, '#B9D2F0')
      + f'<g clip-path="url(#m)"><g class="c">{body}</g></g>{z}{steam}'
      f'<g clip-path="url(#p)"><g class="t"><path fill="{"#DCE3EE" if night else "#fff"}" d="M738 240h32v40h-32z"/><path fill="{RED}" d="M742 246h14v4h-14z"/><path fill="#7C8CA3" d="M742 256h24v3h-24zM742 263h20v3h-20z"/></g></g>'
      f'<rect class="l" x="660" y="328" width="4" height="4" fill="#6FBF8E"/><rect class="l" style="animation-delay:-.8s" x="670" y="328" width="4" height="4" fill="#91ACD4"/></g></svg>')

ICON = {"har-analyzer": ["........", "######..", "........", "####x.x.", ".....x..", "####x.x.", "........", "######.."],
 "sso-debugger": ["..####..", ".##..##.", ".#....#.", "########", "###..###", "###xx###", "####x###", "########"],
 "stripe-event-explainer": ["########", "#......#", "########", "########", "#xx....#", "#......#", "########", "........"],
 "ticket-triage": ["########", "#......#", ".#.xxx.#", "#......#", "#.xxxx.#", ".#......", "#......#", "########"]}
CARDS = [("har-analyzer", "“The page is broken.”", "HAR Analyzer", "finds the request that failed, and why."),
 ("sso-debugger", "“Nobody can log in.”", "SSO Debugger", "shows which token or SAML check fails."),
 ("stripe-event-explainer", "“Where’s my refund?”", "Stripe Event Explainer", "turns webhooks into a money timeline."),
 ("ticket-triage", "“URGENT!!!”", "Ticket Triage", "sorts it and drafts the first reply.")]
SANS = Font(HERE/"fonts"/"zen-kaku-gothic-new-latin-500-normal.woff2"); SB = Font(HERE/"fonts"/"zen-kaku-gothic-new-latin-900-normal.woff2")
def ticket(key, quote, name, does, dark):
    bg, ln, hd, tx, lk = ("#16263A", "#35506F", "#F1F4F9", "#A9B4C4", "#91ACD4") if dark else ("#F4F6FA", "#B9C5D6", "#101D2A", "#4A5260", "#3D5F92")
    W_, H_ = 410, 262; ys = 70; cut = f"M10 .5H400L409.5 10V{ys-8}a8 8 0 0 0 0 16V252L400 261.5H10L.5 252V{ys+8}a8 8 0 0 0 0-16V10z"
    im = Image.open(HERE/"crops"/f"{key}.webp").crop((0, 0, 820, 160)); b = io.BytesIO(); im.save(b, "WEBP", quality=84)
    ic = "".join(f'<rect x="{368+x*3}" y="{24+y*3}" width="3" height="3" fill="{RED if c=="x" else lk}"/>' for y, row in enumerate(ICON[key]) for x, c in enumerate(row) if c != ".")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W_} {H_}" role="img"><title>{quote} {name} {does}</title><defs><clipPath id="k"><path d="{cut}"/></clipPath></defs><path d="{cut}" fill="{bg}"/>'
      f'<g clip-path="url(#k)"><image href="data:image/webp;base64,{base64.b64encode(b.getvalue()).decode()}" x="0" y="{ys+14}" width="410" height="80"/></g>'
      + PX.draw(quote, 18, 46, 28, hd) + ic + f'<path d="M14 {ys}H396" stroke="{ln}" stroke-width="2" stroke-dasharray="6 6"/>'
      + SB.draw(name, 18, 199, 18, hd) + SANS.draw(does, 18, 221, 15, tx) + f'<path fill="{RED}" d="M18 235h3v3h3v3h3v3h-3v3h-3v3h-3z"/>' + SB.draw("Try it live", 36, 247, 15, lk)
      + f'<path d="{cut}" fill="none" stroke="{ln}"/></svg>')

USER = "lordr-dev"
BOOKS = {"HTML": "#D9735B", "TypeScript": "#3B6FA8", "Blood": "#8E1F2B", "Python": "#4C8C7A", "JavaScript": "#E2C25B", "CSS": "#7B6AA8", "Shell": "#9FB0C4", "Rust": "#B5794E", "Go": "#63B3C9"}

def get(url):
    q = urllib.request.Request(url, headers={"User-Agent": USER})
    if url.startswith("https://api.github.com/") and os.environ.get("GITHUB_TOKEN"): q.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    with urllib.request.urlopen(q, timeout=30) as r: return json.load(r)

def outside():
    """Is it dark, and what is the weather, in Northern California. Falls back to the clock."""
    hour = datetime.datetime.now(zoneinfo.ZoneInfo("America/Los_Angeles")).hour
    try:
        c = get("https://api.open-meteo.com/v1/forecast?latitude=38.6&longitude=-121.5&current=is_day,weather_code")["current"]
        k = c["weather_code"]
        return not c["is_day"], "snow" if k in (71, 73, 75, 77, 85, 86) else "rain" if k >= 51 else "cloudy" if k in (3, 45, 48) else "clear"
    except Exception as e:
        print("weather unavailable:", e); return not 7 <= hour < 17, "clear"

def tidy(m):
    m = re.sub(r"\s*\(#\d+\)", "", m.split("\n")[0]); m = re.sub(r"^(\w+(\([\w-]+\))?|v?\d+(\.\d+)+): ", "", m)
    m = re.split(r"[;,:] | \(", m)[0]; return m.encode("ascii", "ignore").decode().strip().capitalize()

def github():
    repos = [r for r in get(f"https://api.github.com/users/{USER}/repos?per_page=100&sort=pushed") if not r["fork"] and r["name"] != USER]
    size, log = {}, []
    for r in repos:
        api = f"https://api.github.com/repos/{USER}/{r['name']}"
        for k, v in get(api + "/languages").items(): size[k] = size.get(k, 0) + v
        # GitHub doesn't recognise Blood yet, so count its files here
        size["Blood"] = size.get("Blood", 0) + sum(t.get("size", 0) for t in get(f"{api}/git/trees/{r['default_branch']}?recursive=1")["tree"] if t["path"].endswith(".blood"))
    for r in repos[:8]:
        log += [(c["commit"]["author"]["date"], tidy(c["commit"]["message"])) for c in get(f"https://api.github.com/repos/{USER}/{r['name']}/commits?author={USER}&per_page=5") if not c["commit"]["message"].startswith("Merge ")]
    seen = []
    for _, m in sorted(log, reverse=True):
        if m and m not in seen: seen.append(m)
    top = [k for k, v in sorted(size.items(), key=lambda kv: -kv[1]) if k in BOOKS and v][:7]
    return seen[:8], [(BOOKS[k], w) for k, w in zip(top, (5, 5, 4, 4, 3, 3, 2))]

if __name__ == "__main__":
    if sys.argv[1] == "room":
        night, weather = outside(); commits, langs = github()
        print("night" if night else "day", weather, commits, len(langs)); Path(sys.argv[2]).write_text(room(night, commits, langs, weather))
    else:
        for c in CARDS:
            for dark in (0, 1): (HERE.parent/"assets"/f"{c[0]}-{'dark' if dark else 'light'}.svg").write_text(ticket(*c, dark))
