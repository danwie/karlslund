"""Bilden överst: Karlslunds hus. Låga, platta tak, röd stående panel, svart takband, svarta
eller vita fönster (föreningens färgregler, NCS S 5040-Y80R). Färgerna ligger i style.css."""


def house(x, y, w, h, windows):
    boards = "".join(f"M{i} {y}v{h}" for i in range(x + 9, x + w, 9))
    wins = "".join(f'<rect class="s-frame" x="{x + a}" y="{y + b}" width="{c}" height="{d}"/>'
                   f'<rect class="s-glass" x="{x + a + 3}" y="{y + b + 3}" width="{c - 6}" height="{d - 6}"/>' for a, b, c, d in windows)
    return (f'<rect class="s-wall" x="{x}" y="{y}" width="{w}" height="{h}"/><path class="s-board" d="{boards}"/>{wins}'
            f'<rect class="s-roof" x="{x - 7}" y="{y - 15}" width="{w + 14}" height="18"/>')


def tree(x, y, r):
    blobs = [(0, 0, 1), (-.75, .35, .7), (.78, .3, .72), (-.35, -.6, .68), (.42, -.55, .64)]
    crown = "".join(f'<circle cx="{x + a * r:.0f}" cy="{y + b * r:.0f}" r="{c * r:.0f}"/>' for a, b, c in blobs)
    return f'<path class="s-trunk" d="M{x - 5} {y}h10l3 {r + 62}h-16z"/><g class="s-tree">{crown}</g>'


def hedge(x, y, n, r=19):
    return '<g class="s-hedge">' + "".join(f'<circle cx="{x + i * r * 1.25:.0f}" cy="{y - (i * 7 % 5)}" r="{r}"/>' for i in range(n)) + \
        f'<rect x="{x - r}" y="{y}" width="{(n - 1) * r * 1.25 + 2 * r:.0f}" height="{r}" rx="6"/></g>'


def wheelie(x, y, name):
    return (f'<g class="s-bin {name}"><path d="M{x + 2} {y}h22l-3 36h-16z"/><rect x="{x - 1}" y="{y - 6}" width="28" height="7" rx="3"/>'
            f'<circle class="s-wheel" cx="{x + 20}" cy="{y + 36}" r="4"/></g>')


BINS = ["plast", "metall", "fargat-glas", "ofargat-glas", "papper"]
SCENE = f"""<svg class="scene" viewBox="0 0 1200 290" preserveAspectRatio="xMidYMax slice" aria-hidden="true" focusable="false">
<rect class="s-sky" width="1200" height="290"/><circle class="s-sun" cx="800" cy="52" r="25"/>
<g class="s-far"><circle cx="40" cy="170" r="62"/><circle cx="135" cy="160" r="52"/><circle cx="300" cy="165" r="50"/><circle cx="385" cy="150" r="56"/><circle cx="480" cy="165" r="48"/><circle cx="650" cy="160" r="52"/><circle cx="740" cy="170" r="46"/><circle cx="960" cy="155" r="58"/><circle cx="1060" cy="165" r="52"/><circle cx="1160" cy="155" r="62"/></g>
<path class="s-grass2" d="M0 205q300-18 600-6t600-4v95H0z"/>
{house(70, 142, 190, 76, [(30, 20, 30, 30), (110, 20, 52, 30)])}{house(930, 142, 220, 76, [(36, 20, 52, 30), (140, 20, 30, 30)])}
{house(300, 136, 150, 86, [(24, 22, 32, 32), (84, 22, 32, 32)])}{house(450, 122, 250, 104, [(26, 26, 58, 40), (108, 26, 58, 40), (196, 24, 32, 18)])}
<path class="s-grass" d="M0 228q320-20 640-8t560-6v76H0z"/>
<path class="s-path" d="M716 290q-4-38 42-60l30 0q-26 26-14 60z"/>
{hedge(292, 222, 9)}{tree(232, 130, 42)}{tree(905, 122, 48)}{tree(1185, 120, 46)}{hedge(1000, 226, 7)}{hedge(40, 226, 6)}
{"".join(wheelie(530 + i * 31, 218, b) for i, b in enumerate(BINS))}
<g class="s-flower"><circle cx="330" cy="262" r="3"/><circle cx="352" cy="272" r="3"/><circle cx="405" cy="258" r="3"/><circle cx="468" cy="274" r="3"/><circle cx="820" cy="262" r="3"/><circle cx="858" cy="274" r="3"/><circle cx="902" cy="258" r="3"/></g></svg>"""
