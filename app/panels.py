"""Storyboard panels are drawn from a small, safe drawing kit.

Claude describes each panel as a list of elements: {"id": "writer", "fn": "writer", "args": {...}}.
This module checks every element against the kit, renders it to SVG (1920x1080), and reports problems as flags
instead of crashing."""
import inspect
import re
import html
from . import drawkit as K

# name -> (function, one-line description for Claude)
KIT = {
    "text": (K.text, "Text. args: x, y, s (the text), size=56, color, weight=500, anchor='middle'|'start'|'end', italic=false."),
    "rect": (K.rect, "Rectangle. args: x, y, w, h, fill, rx=12, stroke, stroke_width, opacity."),
    "circle": (K.circle, "Circle. args: cx, cy, r, fill, stroke, stroke_width, opacity."),
    "line": (K.line, "Line. args: x1, y1, x2, y2, color, width=6, dash (e.g. '12 10'), opacity."),
    "polygon": (K.polygon, "Filled polygon. args: points [[x,y],...], fill, opacity."),
    "arrow": (K.arrow, "Arrow with head. args: x1, y1, x2, y2, color, w=6, dash, op=1."),
    "dot": (K.dot, "One listener dot. args: x, y, r=16, state='lit'|'grey'|'dim', color (for lit)."),
    "scatter": (K.scatter, "Many dots spread in a box. args: n, box [x0,y0,x1,y1], state, color, r=14, seed=1, avoid [x0,y0,x1,y1] or null."),
    "ring_of_dots": (K.ring_of_dots, "Dots on a circle. args: cx, cy, R, n, state='lit', color, r=14."),
    "rings": (K.rings, "Concentric ring outlines. args: cx, cy, radii [..], color, width=4, opacity=0.5, dash."),
    "writer": (K.writer, "The recurring writer character (round head, headphones round the neck). x,y = feet centre; full figure is ~420*s tall. args: x, y, s=1.0, arms='down'|'wave'|'hold'|'type'|'up', look='front'|'left'|'right'|'up', mask=false."),
    "card": (K.card, "Rounded card with optional label. args: x, y, w, h, label, fill='#fff', color (text), size=40, stroke, rot=0, sub (small second line)."),
    "laptop": (K.laptop, "Laptop. args: x, y (bottom-left), s=1.0."),
    "desk": (K.desk, "Desk top with legs. args: x, y, w."),
    "door": (K.door, "Door, shut (with a play sign) or ajar (light inside). args: x, y, w=200, h=340, ajar=false, color."),
    "phone": (K.phone, "Phone showing a small square cover. args: x, y (top-left), s=1.0, cover (colour)."),
    "hand": (K.hand, "A hand from the bottom of frame (to hold a phone). args: x, y, s=1.0."),
    "checkbox": (K.checkbox, "Checkbox with label. args: x, y, checked, label, size=44, color, accent."),
    "dot_grid": (K.dot_grid, "10x10 grid of 100 dots for 'N of every 100'. args: x, y, solid (filled count), band (extra faint count for a range), color, gid (must equal this element's id)."),
    "episode_stones": (K.episode_stones, "A row of numbered episode cards (only 1-10 are numbered). args: x0, y, n, gap, w=120, h=80, color, wide_after (index of a wider gap), wide, labels=true, glow (how many filled)."),
    "loop_diagram": (K.loop_diagram, "A 4-step circular loop with numbered nodes. args: cx, cy, R, color, labels."),
    "meter": (K.meter, "Progress meter with an end marker. args: x, y, w, frac (0-1), color, label."),
    "hourglass": (K.hourglass, "Hourglass. args: x, y, s=1.0, color."),
    "shelf": (K.shelf, "Shelf plank. args: x, y, w, color."),
    "spine": (K.spine, "Book spine standing on a shelf. args: x, y (shelf top), h, color."),
    "qmark": (K.qmark, "Question mark. args: x, y, size=160, color."),
    "calendar": (K.calendar, "Calendar with filled days. args: x, y, w=520, h=380, color."),
    "spotlight": (K.spotlight, "Ceiling spotlight, on or off. args: x, y, on=false."),
    "button": (K.button, "UI button, live or greyed. args: x, y, w, h, label, greyed=true."),
    "clock": (K.clock, "Clock face. args: x, y, r=70."),
    "badge": (K.badge, "Small labelled badge centred on x,y. args: x, y, label."),
    "motion_lines": (K.motion_lines, "Speed lines. args: x, y, dx, n=3, color."),
    "skyline": (K.skyline, "Simple city skyline along the bottom. args: y, color."),
    "frosted": (K.frosted, "Frosted glass panel. args: x, y, w, h."),
    "wizard_hat": (K.wizard_hat, "Small wizard hat (a fantasy fan). args: x, y, s=1.0."),
    "two_rings": (K.two_rings, "Two linked rings (a marriage/romance). args: x, y, s=1.0, color."),
}

ANIM_KINDS = {
    "fade": "fade in", "fadein": "slow fade in", "fadeout": "fade out", "dimto": "dim to opts.to opacity",
    "blur": "text appears from a blur", "pop": "scale-pop in", "tick": "checkbox tick pop", "pulse": "one emphasis pulse",
    "bob": "small character hop (acting)", "wave": "character waves", "rise": "rise in from below (opts.dy)",
    "drop": "drop in from above with a bounce (opts.dy negative)", "slidex": "slide in horizontally from opts.dx",
    "set_x": "place at x offset opts.x", "to_x": "move to x offset opts.x over opts.d", "grow": "grow from an edge (opts.origin like '0% 50%')",
    "flip": "card flip in", "squeeze": "squeeze together", "spin": "slow rotate by opts.deg over the panel",
    "drift": "slow drift by opts.dx over the panel", "dash": "draw a circle arc (opts.from, opts.to dasharray)",
    "ring": "ring pops out", "popst": "the dots/items inside pop in one after another (opts.spread seconds)",
    "popst_cards": "cards inside appear one after another", "dealst": "cards dealt in one after another",
    "evdrop": "calendar days drop in", "shimmer": "faint dots shimmer in", "ripple": "rings ripple outwards (opts.each)",
    "gather": "dots fly in from scattered positions and gather (opts.spread px)", "hesitate": "move forward, hesitate (opts.dx)",
}


def kit_doc() -> str:
    lines = ["Canvas is 1920x1080. Coordinates are pixels. Colours are hex strings.", "Drawing functions:"]
    lines += [f"- {k}: {d}" for k, (_, d) in KIT.items()]
    lines += ["", "Animation kinds (target an element id; 'at' is seconds after the panel's cut, or 'w:<word>' to start when that "
              "voiceover word is spoken):"] + [f"- {k}: {d}" for k, d in ANIM_KINDS.items()]
    return "\n".join(lines)


def _clean_id(s):
    s = re.sub(r"[^a-zA-Z0-9_-]", "-", str(s))[:40]
    return s or "el"


def render_panel(panel: dict, background: str) -> tuple[str, list]:
    """Return (svg_markup, problems)."""
    problems, body = [], [K.bg(background)]
    for i, el in enumerate(panel.get("elements", [])):
        fn_name = el.get("fn")
        eid = _clean_id(el.get("id") or f"e{i}")
        if fn_name not in KIT:
            problems.append(f"element '{eid}' uses unknown drawing '{fn_name}' and was skipped")
            continue
        fn = KIT[fn_name][0]
        args = dict(el.get("args") or {})
        params = inspect.signature(fn).parameters
        for k in list(args):
            if k not in params:
                problems.append(f"element '{eid}': ignored unknown argument '{k}'")
                args.pop(k)
        if fn_name == "dot_grid":
            args["gid"] = eid
        for k in ("box", "avoid"):
            if isinstance(args.get(k), list):
                args[k] = tuple(args[k])
        if fn_name == "polygon" and isinstance(args.get("points"), list):
            args["points"] = [tuple(p) for p in args["points"]]
        if fn_name == "text" and "s" in args:
            args["s"] = str(args["s"])
        try:
            body.append(K.G(eid, fn(**args)))
        except Exception as e:
            problems.append(f"element '{eid}' ({fn_name}) couldn't be drawn: {e}")
    return K.svg("".join(body)), problems


def drawn_text(svg: str) -> list:
    return [html.unescape(t) for t in re.findall(r"<text[^>]*>([^<]*)</text>", svg)]
