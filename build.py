"""Draws the payment chart from run.json into index.html, between the chart markers. Run: python3 build.py"""
import json, re, pathlib
here = pathlib.Path(__file__).parent
run = json.loads((here / "run.json").read_text())
STOPS = ["API", "Outbox", "Queue", "Sender", "Bank"]
KEYS = ["api", "outbox", "queue", "sender", "bank"]
first = [(run["first"][k], i) for i, k in enumerate(KEYS)]
second = [(run["first"]["queue"], 1), (run["second"]["queue"], 1), (run["second"]["queue"], 2), (run["second"]["sender"], 3)]
# The payment waits in the outbox until the relay sends it, then moves.
first = [first[0], first[1], (run["first"]["queue"], 1), *first[2:]]
t1, t2, end = run["first"]["queue"], run["second"]["queue"], run["axis_ms"]

def chart(wide):
    W, H = (1200, 470) if wide else (360, 640)
    if wide:
        L, R, T, B = 108, 32, 34, 56
        at = lambda ms, s: (L + ms / end * (W - L - R), T + s * (H - T - B) / 4)
    else:
        L, R, T, B = 48, 34, 44, 20
        at = lambda ms, s: (L + s * (W - L - R) / 4, T + ms / end * (H - T - B))
    pts = lambda line: " ".join("%.1f,%.1f" % at(*p) for p in line)
    out = [f'<svg class="{"wide" if wide else "tall"}" viewBox="0 0 {W} {H}" aria-hidden="true">']
    for ms in range(0, end + 1, 50):
        (x1, y1), (x2, y2) = at(ms, 0), at(ms, 4)
        out.append(f'<line class="{"tick major" if ms % 100 == 0 else "tick"}" x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}"/>')
        if ms % (100 if wide else 200) == 0:
            x, y, a = (x1, H - 24, "middle") if wide else (L - 12, y1 + 4, "end")
            label = f"{ms} ms" if wide or ms == 0 else str(ms)
            out.append(f'<text class="time" x="{x:.1f}" y="{y:.1f}" text-anchor="{a}">{label}</text>')
    for s, name in enumerate(STOPS):
        (x1, y1), (x2, y2) = at(0, s), at(end, s)
        out.append(f'<line class="stop" x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}"/>')
        x, y, a = (L - 16, y1 + 6, "end") if wide else (x1, 24, "middle")
        out.append(f'<text class="name" x="{x:.1f}" y="{y:.1f}" text-anchor="{a}">{name}</text>')
    out.append(f'<polyline class="repeat" points="{pts(second)}"/><polyline class="paid" points="{pts(first)}"/>')
    (bx, by), (sx, sy), (dx, dy) = at(*first[-1]), at(*second[-1]), at(t1, 1)
    out.append(f'<circle class="paid-dot" cx="{bx:.1f}" cy="{by:.1f}" r="8"/>')
    out.append(f'<path class="stopped" d="M{sx-8:.1f} {sy-8:.1f}l16 16m0 -16l-16 16"/>')
    def note(x, y, cls, anchor, *lines):
        spans = "".join(f'<tspan x="{x:.1f}" dy="{0 if i == 0 else 21}">{l}</tspan>' for i, l in enumerate(lines))
        out.append(f'<text class="note {cls}" x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}">{spans}</text>')
    if wide:
        note(dx + 16, dy - 32, "bad", "start", f"{t1} ms: the relay sends it, then fails", "before it can record that")
        note(bx + 18, by - 14, "good", "start", f"{run['first']['bank']} ms: the bank pays")
        note(sx - 18, sy - 32, "bad", "end", f"{run['second']['sender']} ms: the repeat arrives.", "Already paid, so it stops here")
    else:
        note(bx, by + 30, "good", "end", "The bank pays")
        note(dx + 14, dy + 62, "bad", "start", "The relay sent it, then failed", "before recording that")
        note(sx + 4, sy - 62, "bad", "end", "The repeat arrives.", "Already paid: it stops")
    return "\n".join(out + ["</svg>"])

page = here / "index.html"
html = page.read_text()
html, n = re.subn(r"(<!-- chart -->).*?(<!-- /chart -->)", lambda m: f"{m[1]}\n{chart(True)}\n{chart(False)}\n{m[2]}", html, flags=re.S)
assert n == 1
page.write_text(html)
