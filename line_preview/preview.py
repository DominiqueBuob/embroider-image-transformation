"""Synthetic sun reference -> two-color line drawing -> intersection report -> index.html.

Stdlib only. Run: python3 line_preview/preview.py
"""
import math
from pathlib import Path

EPS = 1e-9


def circle(cx, cy, r, n):
    pts = [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    return pts + [pts[0]]  # exact closure, so the checker sees a closed loop


def simplify(pts, tol):
    """Douglas-Peucker: fewer points, same shape within tol."""
    if len(pts) < 3:
        return pts
    (ax, ay), (bx, by) = pts[0], pts[-1]
    L = math.hypot(bx - ax, by - ay)
    def dist(p):
        if L < EPS:
            return math.hypot(p[0] - ax, p[1] - ay)
        return abs((bx - ax) * (ay - p[1]) - (ax - p[0]) * (by - ay)) / L
    i, d = max(((i, dist(p)) for i, p in enumerate(pts[1:-1], 1)), key=lambda t: t[1])
    if d <= tol:
        return [pts[0], pts[-1]]
    return simplify(pts[: i + 1], tol)[:-1] + simplify(pts[i:], tol)


def _orient(a, b, c):
    v = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return 0 if abs(v) < EPS else (1 if v > 0 else -1)


def _on_seg(a, b, p):
    return min(a[0], b[0]) - EPS <= p[0] <= max(a[0], b[0]) + EPS and min(a[1], b[1]) - EPS <= p[1] <= max(a[1], b[1]) + EPS


def seg_contact(p1, p2, q1, q2):
    """None, ('cross', pt) for a proper crossing, or ('touch', pt) when an endpoint lies on the other segment."""
    o1, o2, o3, o4 = _orient(p1, p2, q1), _orient(p1, p2, q2), _orient(q1, q2, p1), _orient(q1, q2, p2)
    if o1 * o2 < 0 and o3 * o4 < 0:
        t = ((q1[0] - p1[0]) * (q2[1] - q1[1]) - (q1[1] - p1[1]) * (q2[0] - q1[0])) / (
            (p2[0] - p1[0]) * (q2[1] - q1[1]) - (p2[1] - p1[1]) * (q2[0] - q1[0]))
        return 'cross', (p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1]))
    for o, a, b, p in ((o1, p1, p2, q1), (o2, p1, p2, q2), (o3, q1, q2, p1), (o4, q1, q2, p2)):
        if o == 0 and _on_seg(a, b, p):
            return 'touch', p
    return None


def check(strokes):
    """All crossings and touches between strokes, and within a stroke between non-neighbouring segments."""
    segs = [(si, k, s["pts"][k], s["pts"][k + 1]) for si, s in enumerate(strokes) for k in range(len(s["pts"]) - 1)]
    found = []
    for i in range(len(segs)):
        for j in range(i + 1, len(segs)):
            si, ki, a, b = segs[i]
            sj, kj, c, d = segs[j]
            if si == sj:
                n = len(strokes[si]["pts"]) - 1
                closed = strokes[si]["pts"][0] == strokes[si]["pts"][-1]
                if kj - ki == 1 or (closed and ki == 0 and kj == n - 1):
                    continue  # neighbours share a vertex by design
            hit = seg_contact(a, b, c, d)
            if hit:
                found.append({"kind": hit[0], "pt": hit[1], "a": strokes[si]["name"], "b": strokes[sj]["name"]})
    # dedupe touches reported once per adjacent segment at the same vertex
    uniq = {}
    for f in found:
        uniq.setdefault((f["kind"], round(f["pt"][0], 3), round(f["pt"][1], 3), f["a"], f["b"]), f)
    return list(uniq.values())


def _length(pts):
    return sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))


def fix_crossings(strokes, gap=3.0, max_rounds=50):
    """Cut the second stroke of each crossing at the crossing point, keep its longer piece, leave a gap.

    shortcut: keeps the longer piece even if the shorter one matters more; upgrade to rerouting when real images show it.
    """
    strokes = [dict(s, pts=list(s["pts"])) for s in strokes]
    for _ in range(max_rounds):
        cross = next((f for f in check(strokes) if f["kind"] == "cross"), None)
        if cross is None:
            return strokes
        s = next(s for s in strokes if s["name"] == cross["b"])
        pts, pt = s["pts"], cross["pt"]
        k = next(k for k in range(len(pts) - 1) if seg_contact(pts[k], pts[k + 1], pt, pt))
        head, tail = pts[: k + 1] + [pt], [pt] + pts[k + 1:]
        keep = head[::-1] if _length(head) >= _length(tail) else tail  # cut end first
        d = math.dist(keep[0], keep[1])
        t = min(gap / d, 0.5) if d > EPS else 0
        keep[0] = (keep[0][0] + t * (keep[1][0] - keep[0][0]), keep[0][1] + t * (keep[1][1] - keep[0][1]))
        s["pts"] = keep
    raise RuntimeError("crossings remain after max_rounds")


def build(tol=1.5):
    """Synthetic reference: a sun (disc + 8 rays). Candidate: outline in color 1, rays in color 2."""
    cx, cy, r = 150, 150, 60
    strokes = [{"name": "sun outline", "color": "#c0392b", "pts": simplify(circle(cx, cy, r, 72), tol)}]
    for i in range(8):
        a = 2 * math.pi * i / 8
        start = r if i % 2 == 0 else r + 12  # even rays start ON the outline: deliberate touch
        strokes.append({"name": f"ray {i + 1}", "color": "#1f4e79",
                        "pts": [(cx + start * math.cos(a), cy + start * math.sin(a)),
                                (cx + (r + 45) * math.cos(a), cy + (r + 45) * math.sin(a))]})
    # one sloppy ray that cuts through the outline: deliberate crossing
    strokes.append({"name": "ray 9 (sloppy)", "color": "#1f4e79", "pts": [(cx + 20, cy - 80), (cx + 20, cy - 30)]})
    return (cx, cy, r), strokes


def _poly(strokes):
    return "".join(f'<polyline fill="none" stroke="{s["color"]}" stroke-width="2.5" points="'
                   + " ".join(f"{x:.1f},{y:.1f}" for x, y in s["pts"]) + '"/>' for s in strokes)


def render(ref, strokes, issues, fixed):
    cx, cy, r = ref
    rays = "".join(f'<line x1="{cx + r * math.cos(a)}" y1="{cy + r * math.sin(a)}" x2="{cx + (r + 45) * math.cos(a)}" '
                   f'y2="{cy + (r + 45) * math.sin(a)}" stroke="#e0a800" stroke-width="10"/>'
                   for a in (2 * math.pi * i / 8 for i in range(8)))
    ref_svg = f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#f5c400"/>{rays}'
    lines = _poly(strokes)
    fixed_issues = check(fixed)
    fixed_crosses = sum(f["kind"] == "cross" for f in fixed_issues)
    marks = "".join(f'<circle cx="{f["pt"][0]:.1f}" cy="{f["pt"][1]:.1f}" r="5" fill="none" '
                    f'stroke="{"red" if f["kind"] == "cross" else "orange"}" stroke-width="2"/>' for f in issues)
    rows = "".join(f'<tr><td>{f["kind"]}</td><td>{f["a"]}</td><td>{f["b"]}</td>'
                   f'<td>{f["pt"][0]:.1f}, {f["pt"][1]:.1f}</td></tr>' for f in issues)
    crosses = sum(f["kind"] == "cross" for f in issues)
    pts = sum(len(s["pts"]) for s in strokes)
    return f"""<!doctype html><meta charset="utf-8"><title>Line embroidery preview</title>
<style>body{{font-family:system-ui;margin:2em}}svg{{border:1px solid #ccc;margin-right:1em}}td,th{{padding:2px 10px;text-align:left}}</style>
<h1>Line embroidery preview (synthetic sun)</h1>
<p>Two colors, {len(strokes)} strokes, {pts} points. <b>{crosses} crossing(s)</b> (red), {len(issues) - crosses} touch(es) (orange).</p>
<svg width="300" height="300" viewBox="0 0 300 300">{ref_svg}</svg>
<svg width="300" height="300" viewBox="0 0 300 300">{lines}{marks}</svg>
<svg width="300" height="300" viewBox="0 0 300 300">{_poly(fixed)}</svg>
<p>Left: reference. Middle: candidate line drawing with problems circled. Right: auto-fixed, crossing strokes cut
at the crossing with a 3 px gap, longer piece kept ({fixed_crosses} crossing(s) left).</p>
<table><tr><th>Kind</th><th>Stroke</th><th>Other stroke</th><th>Where</th></tr>{rows}</table>
"""


if __name__ == "__main__":
    ref, strokes = build()
    issues = check(strokes)
    out = Path(__file__).with_name("index.html")
    out.write_text(render(ref, strokes, issues, fix_crossings(strokes)), encoding="utf-8")
    print(f"{len(issues)} issues -> {out}")
