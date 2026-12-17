"""Tiny SVG drawing kit for storyboard panels (1920x1080 canvas)."""
import math, random
from xml.sax.saxutils import escape
W, H = 1920, 1080
INK = "#2B2A33"; GREY = "#B4B2A9"; DIM = "#E4E1D8"; PAPER = "#F6F1E7"
SKIN = "#E8B08A"; SHIRT = "#3C3489"; PHONES = "#D85A30"
FONT = "Inter, DejaVu Sans, sans-serif"

def bg(c): return f'<rect width="{W}" height="{H}" fill="{c}"/>'

def text(x, y, s, size=56, color=INK, weight=500, anchor="middle", italic=False):
    st = ' font-style="italic"' if italic else ""
    return (f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" '
            f'fill="{color}" text-anchor="{anchor}"{st}>{escape(s)}</text>')

def dot(x, y, r=16, state="lit", color="#1D9E75"):
    return f'<g class="d">{_dot(x, y, r, state, color)}</g>'

def _dot(x, y, r=16, state="lit", color="#1D9E75"):
    if state == "grey": return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{GREY}"/>'
    if state == "dim": return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{DIM}" stroke="{GREY}" stroke-width="3" stroke-dasharray="5 4"/>'
    # lit: filled with a tiny play triangle
    t = r * 0.45
    return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/>'
            f'<path d="M{x-t*0.6},{y-t} L{x+t},{y} L{x-t*0.6},{y+t} Z" fill="#fff" opacity="0.9"/>')

def scatter(n, box, state="grey", color="#1D9E75", r=14, seed=1, avoid=None):
    rnd = random.Random(seed); x0, y0, x1, y1 = box; out = []; pts = []
    tries = 0
    while len(pts) < n and tries < n * 60:
        tries += 1
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        if avoid and avoid[0] < x < avoid[2] and avoid[1] < y < avoid[3]: continue
        if all((x - a) ** 2 + (y - b) ** 2 > (2.6 * r) ** 2 for a, b in pts): pts.append((x, y))
    for x, y in pts: out.append(dot(x, y, r, state, color))
    return "".join(out)

def ring_of_dots(cx, cy, R, n, state="lit", color="#1D9E75", r=14):
    return "".join(dot(cx + R * math.cos(2 * math.pi * k / n), cy + R * math.sin(2 * math.pi * k / n), r, state, color) for k in range(n))

def rings(cx, cy, radii, color=INK, width=4, opacity=0.5, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return "".join(f'<g class="d"><circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{color}" stroke-width="{width}" opacity="{opacity}"{d}/></g>' for r in radii)

def writer(x, y, s=1.0, arms="down", look="front", mask=False):
    """x,y = feet centre. Full figure ~ 420*s tall."""
    hx, hy = x, y - 360 * s
    p = []
    # legs
    p.append(f'<rect x="{x-40*s}" y="{y-120*s}" width="{28*s}" height="{120*s}" rx="{10*s}" fill="{INK}"/>')
    p.append(f'<rect x="{x+12*s}" y="{y-120*s}" width="{28*s}" height="{120*s}" rx="{10*s}" fill="{INK}"/>')
    # body
    p.append(f'<rect x="{x-75*s}" y="{y-290*s}" width="{150*s}" height="{185*s}" rx="{55*s}" fill="{SHIRT}"/>')
    # arms
    def arm(x1, y1, x2, y2): return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{SHIRT}" stroke-width="{26*s}" stroke-linecap="round"/>'
    sl, sr = (x - 62 * s, y - 250 * s), (x + 62 * s, y - 250 * s)
    if arms == "down": p += [arm(*sl, x - 95 * s, y - 140 * s), arm(*sr, x + 95 * s, y - 140 * s)]
    elif arms == "wave": p += [arm(*sl, x - 95 * s, y - 140 * s), arm(*sr, x + 140 * s, y - 380 * s)]
    elif arms == "hold": p += [arm(*sl, x - 40 * s, y - 200 * s), arm(*sr, x + 120 * s, y - 220 * s)]
    elif arms == "type": p += [arm(*sl, x + 60 * s, y - 175 * s), arm(*sr, x + 150 * s, y - 175 * s)]
    elif arms == "up": p += [arm(*sl, x - 130 * s, y - 330 * s), arm(*sr, x + 130 * s, y - 330 * s)]
    # head
    p.append(f'<circle cx="{hx}" cy="{hy}" r="{70*s}" fill="{SKIN}"/>')
    ex = {"front": 0, "right": 18, "left": -18, "up": 0}[look] * s
    ey = -14 * s if look == "up" else 0
    if not mask:
        p.append(f'<circle cx="{hx-22*s+ex}" cy="{hy-5*s+ey}" r="{7*s}" fill="{INK}"/><circle cx="{hx+22*s+ex}" cy="{hy-5*s+ey}" r="{7*s}" fill="{INK}"/>')
        p.append(f'<path d="M{hx-16*s+ex},{hy+25*s} Q{hx+ex},{hy+36*s} {hx+16*s+ex},{hy+25*s}" stroke="{INK}" stroke-width="{4*s}" fill="none" stroke-linecap="round"/>')
    else:
        p.append(f'<rect x="{hx-60*s}" y="{hy-30*s}" width="{120*s}" height="{40*s}" rx="{18*s}" fill="#fff" stroke="{INK}" stroke-width="{4*s}"/>'
                 f'<circle cx="{hx-25*s}" cy="{hy-10*s}" r="{8*s}" fill="{INK}"/><circle cx="{hx+25*s}" cy="{hy-10*s}" r="{8*s}" fill="{INK}"/>')
    # headphones around neck
    p.append(f'<path d="M{hx-62*s},{hy+40*s} Q{hx},{hy+120*s} {hx+62*s},{hy+40*s}" stroke="{PHONES}" stroke-width="{12*s}" fill="none" stroke-linecap="round"/>')
    p.append(f'<rect x="{hx-82*s}" y="{hy+22*s}" width="{30*s}" height="{42*s}" rx="{10*s}" fill="{PHONES}"/><rect x="{hx+52*s}" y="{hy+22*s}" width="{30*s}" height="{42*s}" rx="{10*s}" fill="{PHONES}"/>')
    return "".join(p)

def card(x, y, w, h, label="", fill="#fff", color=INK, size=40, stroke=INK, rot=0, sub=""):
    cx, cy = x + w / 2, y + h / 2
    r = f' transform="rotate({rot} {cx} {cy})"' if rot else ""
    s = f'<g{r}><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="{fill}" stroke="{stroke}" stroke-width="4"/>'
    if label: s += text(cx, cy + size * 0.35 - (size * 0.4 if sub else 0), label, size, color)
    if sub: s += text(cx, cy + size * 0.9, sub, size * 0.55, color, 400)
    return s + "</g>"

def laptop(x, y, s=1.0):
    return (f'<rect x="{x}" y="{y-150*s}" width="{220*s}" height="{140*s}" rx="{10*s}" fill="{INK}"/>'
            f'<rect x="{x+12*s}" y="{y-138*s}" width="{196*s}" height="{116*s}" rx="{6*s}" fill="#9FE1CB"/>'
            f'<rect x="{x-30*s}" y="{y-12*s}" width="{280*s}" height="{18*s}" rx="{8*s}" fill="{INK}"/>')

def desk(x, y, w):
    return f'<rect x="{x}" y="{y}" width="{w}" height="22" rx="8" fill="{INK}"/><rect x="{x+30}" y="{y+22}" width="16" height="200" fill="{INK}"/><rect x="{x+w-46}" y="{y+22}" width="16" height="200" fill="{INK}"/>'

def door(x, y, w=200, h=340, ajar=False, color=INK):
    s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="none" stroke="{color}" stroke-width="8"/>'
    if ajar:
        s += f'<path d="M{x},{y} L{x+w*0.55},{y+30} L{x+w*0.55},{y+h-30} L{x},{y+h} Z" fill="{color}"/>'
        s += f'<rect x="{x+w*0.55}" y="{y+30}" width="{w*0.45-4}" height="{h-60}" fill="#FFF3C4"/>'
    else:
        s += f'<rect x="{x+8}" y="{y+8}" width="{w-16}" height="{h-16}" fill="{color}" opacity="0.85"/>'
        s += f'<path d="M{x+w/2-20},{y+h/2-28} L{x+w/2+28},{y+h/2} L{x+w/2-20},{y+h/2+28} Z" fill="#fff"/>'
    return s

def arrow(x1, y1, x2, y2, color=INK, w=6, dash=None, op=1):
    ang = math.atan2(y2 - y1, x2 - x1); a = 26
    p1 = (x2 - a * math.cos(ang - 0.45), y2 - a * math.sin(ang - 0.45)); p2 = (x2 - a * math.cos(ang + 0.45), y2 - a * math.sin(ang + 0.45))
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<g opacity="{op}"><line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{w}" stroke-linecap="round"{d}/>'
            f'<path d="M{x2},{y2} L{p1[0]},{p1[1]} L{p2[0]},{p2[1]} Z" fill="{color}"/></g>')

def phone(x, y, s=1.0, cover="#EF9F27"):
    return (f'<rect x="{x}" y="{y}" width="{300*s}" height="{580*s}" rx="{40*s}" fill="{INK}"/>'
            f'<rect x="{x+18*s}" y="{y+50*s}" width="{264*s}" height="{480*s}" rx="{18*s}" fill="#fff"/>'
            f'<rect x="{x+105*s}" y="{y+200*s}" width="{90*s}" height="{90*s}" rx="{10*s}" fill="{cover}"/>'
            f'<circle cx="{x+150*s}" cy="{y+232*s}" r="{18*s}" fill="#fff" opacity="0.8"/>'
            f'<rect x="{x+118*s}" y="{y+262*s}" width="{64*s}" height="{10*s}" rx="4" fill="#fff" opacity="0.8"/>')

def hand(x, y, s=1.0):
    return f'<path d="M{x},{y} q{-40*s},{120*s} {20*s},{260*s} l{200*s},0 q{40*s},{-140*s} {-10*s},{-260*s} Z" fill="{SKIN}"/>'

def checkbox(x, y, checked, label, size=44, color=INK, accent="#D85A30"):
    s = f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="8" fill="#fff" stroke="{color}" stroke-width="5"/>'
    if checked: s += f'<path d="M{x+9},{y+size/2} L{x+size*0.42},{y+size-10} L{x+size-6},{y+8}" stroke="{accent}" stroke-width="8" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
    if label: s += text(x + size + 24, y + size * 0.75, label, 40, color, 500, "start")
    return s

def grid100(x, y, lit_a, lit_b=None, color="#534AB7", r=15, gap=44):
    """10x10 grid; dots < lit_a solid lit, lit_a..lit_b band (hatched), rest grey."""
    out = []
    for k in range(100):
        cx, cy = x + (k % 10) * gap, y + (k // 10) * gap
        if k < lit_a: out.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}"/>')
        elif lit_b and k < lit_b: out.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}" opacity="0.35"/>')
        else: out.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{GREY}" opacity="0.6"/>')
    return "".join(out)

def episode_stones(x0, y, n, gap, w=120, h=80, color="#534AB7", wide_after=None, wide=0, labels=True, glow=0):
    out = []; x = x0
    for k in range(1, n + 1):
        fill = color if k <= glow else "#fff"
        tc = "#fff" if k <= glow else INK
        out.append(card(x, y, w, h, str(k) if (labels and k <= 10) else "", fill=fill, color=tc, size=36, stroke=color))
        x += w + gap + (wide if wide_after and k == wide_after else 0)
    return "".join(out)

def loop_diagram(cx, cy, R, color="#1D9E75", labels=("read", "pick", "show", "watch")):
    out = [f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{color}" stroke-width="8" stroke-dasharray="2 22" stroke-linecap="round"/>']
    for k, lb in enumerate(labels):
        a = -math.pi / 2 + k * math.pi / 2
        x, y = cx + R * math.cos(a), cy + R * math.sin(a)
        out.append(f'<g class="d"><circle cx="{x}" cy="{y}" r="46" fill="#fff" stroke="{color}" stroke-width="6"/>' + text(x, y + 12, str(k + 1), 34, color) + '</g>')
    out.append(arrow(cx + R * 0.72, cy - R * 0.72, cx + R * 0.76, cy - R * 0.66, color, 6))
    return "".join(out)

def meter(x, y, w, frac, color="#D85A30", label=""):
    s = f'<rect x="{x}" y="{y}" width="{w}" height="56" rx="28" fill="#fff" stroke="{INK}" stroke-width="5"/>'
    s += f'<rect x="{x+6}" y="{y+6}" width="{max(0,(w-12)*frac)}" height="44" rx="22" fill="{color}"/>'
    s += f'<line x1="{x+w-6}" y1="{y-20}" x2="{x+w-6}" y2="{y+76}" stroke="{INK}" stroke-width="5"/>'
    if label: s += text(x + w, y - 34, label, 40, INK, 500, "end")
    return s

def hourglass(x, y, s=1.0, color=INK):
    return (f'<path d="M{x-50*s},{y-80*s} L{x+50*s},{y-80*s} L{x},{y} L{x+50*s},{y+80*s} L{x-50*s},{y+80*s} L{x},{y} Z" fill="none" stroke="{color}" stroke-width="{7*s}" stroke-linejoin="round"/>'
            f'<path d="M{x-24*s},{y+70*s} L{x+24*s},{y+70*s} L{x},{y+30*s} Z" fill="#EF9F27"/>')

def wizard_hat(x, y, s=1.0):
    return f'<path d="M{x-26*s},{y} L{x+26*s},{y} L{x+4*s},{y-60*s} Z" fill="#534AB7"/><circle cx="{x+4*s}" cy="{y-38*s}" r="{5*s}" fill="#FAC775"/>'

def two_rings(x, y, s=1.0, color="#D4537E"):
    return f'<circle cx="{x-16*s}" cy="{y}" r="{26*s}" fill="none" stroke="{color}" stroke-width="{8*s}"/><circle cx="{x+16*s}" cy="{y}" r="{26*s}" fill="none" stroke="{color}" stroke-width="{8*s}"/>'

def shelf(x, y, w, color="#BA7517"):
    return f'<rect x="{x}" y="{y}" width="{w}" height="22" fill="{color}"/>'

def spine(x, y, h, color="#EF9F27"):
    return f'<rect x="{x}" y="{y-h}" width="54" height="{h}" rx="6" fill="{color}" stroke="{INK}" stroke-width="4"/>'

def qmark(x, y, size=160, color=INK): return text(x, y, "?", size, color, 500)

def calendar(x, y, w=520, h=380, color="#D85A30"):
    s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="20" fill="#fff" stroke="{INK}" stroke-width="5"/><rect x="{x}" y="{y}" width="{w}" height="70" rx="20" fill="{color}"/>'
    cw, ch = w / 7, (h - 90) / 4
    for r in range(4):
        for c in range(7):
            cx, cy = x + c * cw + cw / 2, y + 90 + r * ch + ch / 2
            if (r * 7 + c) % 3 == 0: s += f'<rect x="{cx-22}" y="{cy-16}" width="44" height="32" rx="6" fill="{color}" opacity="0.8"/>'
            else: s += f'<circle cx="{cx}" cy="{cy}" r="4" fill="{GREY}"/>'
    return s

def spotlight(x, y, on=False):
    s = f'<path d="M{x-40},{y} L{x+40},{y} L{x+30},{y+50} L{x-30},{y+50} Z" fill="{INK}"/>'
    if on: s += f'<path d="M{x-30},{y+50} L{x+30},{y+50} L{x+200},{y+600} L{x-200},{y+600} Z" fill="#FAC775" opacity="0.5"/>'
    else: s += f'<path d="M{x-30},{y+50} L{x+30},{y+50} L{x+200},{y+600} L{x-200},{y+600} Z" fill="none" stroke="{GREY}" stroke-width="4" stroke-dasharray="14 12"/>'
    return s

def button(x, y, w, h, label, greyed=True):
    f = DIM if greyed else "#D85A30"; c = "#5F5E5A" if greyed else "#fff"
    return card(x, y, w, h, label, fill=f, color=c, size=40, stroke=GREY if greyed else INK)

def clock(x, y, r=70):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="#fff" stroke="{INK}" stroke-width="6"/><line x1="{x}" y1="{y}" x2="{x}" y2="{y-r*0.6}" stroke="{INK}" stroke-width="6" stroke-linecap="round"/><line x1="{x}" y1="{y}" x2="{x+r*0.45}" y2="{y}" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>'

def badge(x, y, label="followers"):
    return card(x - 130, y - 40, 260, 80, label, fill="#fff", size=34)

def motion_lines(x, y, dx, n=3, color=INK):
    return "".join(f'<line x1="{x}" y1="{y+k*26}" x2="{x+dx}" y2="{y+k*26}" stroke="{color}" stroke-width="5" stroke-linecap="round" opacity="0.4"/>' for k in range(n))

def skyline(y, color="#F5C4B3"):
    xs = [(0, 180), (200, 260), (420, 150), (600, 300), (860, 200), (1100, 280), (1340, 170), (1540, 240), (1760, 200)]
    return "".join(f'<rect x="{x}" y="{y-h}" width="{180}" height="{h}" fill="{color}"/>' for x, h in xs)

def frosted(x, y, w, h):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="24" fill="#fff" opacity="0.55" stroke="#fff" stroke-width="6"/>'

def G(name, body):
    return f'<g data-el="{name}">{body}</g>'

def grid_parts(x, y, a, b=None, color="#534AB7", r=15, gap=44):
    """10x10 grid split into three groups: grey base (all 100), solid (<a), band (a..b)."""
    base, solid, band = [], [], []
    for k in range(100):
        cx, cy = x + (k % 10) * gap, y + (k // 10) * gap
        base.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{GREY}" opacity="0.6"/>')
        if k < a: solid.append(f'<g class="d"><circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}"/></g>')
        elif b and k < b: band.append(f'<g class="d"><circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}" opacity="0.35"/></g>')
    return G("gbase", "".join(base)), G("gsolid", "".join(solid)), G("gband", "".join(band))

def svg(body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{body}</svg>'

# ---- generic shapes (added for the app) ----
def rect(x, y, w, h, fill="#fff", rx=12, stroke="none", stroke_width=0, opacity=1):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width}" opacity="{opacity}"/>'

def circle(cx, cy, r, fill=INK, stroke="none", stroke_width=0, opacity=1):
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width}" opacity="{opacity}"/>'

def line(x1, y1, x2, y2, color=INK, width=6, dash=None, opacity=1):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}" stroke-linecap="round" opacity="{opacity}"{d}/>'

def polygon(points, fill=INK, opacity=1):
    pts = " ".join(f"{x},{y}" for x, y in points)
    return f'<polygon points="{pts}" fill="{fill}" opacity="{opacity}"/>'

def dot_grid(x, y, solid, band=0, color="#534AB7", gid="grid"):
    """10x10 grid of 100 dots: `solid` dots filled, the next `band` dots faint (a range), the rest grey.
    Sub-groups for animation: <gid>-base, <gid>-solid, <gid>-band."""
    base, sol, bnd = grid_parts(x, y, solid, (solid + band) if band else None, color)
    return (base.replace('data-el="gbase"', f'data-el="{gid}-base"') + sol.replace('data-el="gsolid"', f'data-el="{gid}-solid"')
            + bnd.replace('data-el="gband"', f'data-el="{gid}-band"'))
