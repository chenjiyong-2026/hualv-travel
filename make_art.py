#!/usr/bin/env python3
"""Generate self-contained, Apple-grade minimalist SVG artwork for every card."""
from pathlib import Path

OUT = Path(__file__).parent / 'assets' / 'art'
OUT.mkdir(parents=True, exist_ok=True)

PALETTES = {
    'hero':      ('#efe3d6', '#d9b9a3', '#b8362c'),
    'forbidden-city': ('#f3e5da', '#d9a58e', '#7d2a22'),
    'great-wall': ('#e6e9df', '#b9c5a8', '#586b4a'),
    'terracotta-army': ('#f0ded1', '#c99a7d', '#8a4b34'),
    'the-bund':  ('#dfe6ee', '#a9bdd0', '#263d59'),
    'west-lake': ('#e3ece6', '#a9c7b8', '#3e6b5c'),
    'zhangjiajie': ('#e2e8e6', '#a8bdbc', '#45605d'),
    'panda-base': ('#e6eee1', '#aec9a4', '#2f5134'),
    'yu-garden': ('#efe7dc', '#cfbfaa', '#6b4f38'),
    'hongyadong': ('#2b2738', '#5c3f4e', '#e8a35a'),
    'zhangye-danxia': ('#f5e2d3', '#dca886', '#b85d43'),
    'datang-everbright': ('#2d2230', '#6b3b42', '#f0b860'),
    'tianmen-glass': ('#dde6ee', '#9fb6cb', '#3a5474'),
    'dali-erhai': ('#e1ecef', '#a4c9d1', '#2f5f6e'),
    'harbin-ice': ('#dce8f3', '#a6c8e6', '#3e6f9c'),
}


def svg(name, kind):
    c1, c2, ink = PALETTES[name]
    night = name in ('hongyadong', 'datang-everbright')
    sun = '#f7d9a8' if night else '#fff6ec'
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 520" role="img">',
        f'<defs><linearGradient id="g" x1="0" y1="0" x2="0.25" y2="1">'
        f'<stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient>'
        f'<radialGradient id="h"><stop offset="0" stop-color="{sun}" stop-opacity=".85"/>'
        f'<stop offset="1" stop-color="{sun}" stop-opacity="0"/></radialGradient></defs>',
        f'<rect width="800" height="520" fill="url(#g)"/>',
        f'<circle cx="620" cy="130" r="190" fill="url(#h)"/>',
        f'<circle cx="620" cy="130" r="46" fill="{sun}" opacity=".72"/>',
    ]
    if kind == 'mountains':
        parts += [
            f'<path d="M0 380 Q140 250 280 350 T560 300 T800 360 V520 H0Z" fill="{ink}" opacity=".18"/>',
            f'<path d="M0 430 Q180 330 340 410 T660 370 T800 420 V520 H0Z" fill="{ink}" opacity=".32"/>',
            f'<path d="M0 470 Q220 400 460 460 T800 440 V520 H0Z" fill="{ink}" opacity=".55"/>',
        ]
    elif kind == 'city':
        parts += [f'<path d="M0 420 Q160 350 320 400 T800 390 V520 H0Z" fill="{ink}" opacity=".16"/>']
        bars = [(60,300,46),(120,240,58),(195,330,40),(250,200,54),(320,275,48),(390,150,62),
                (470,230,44),(530,120,66),(612,250,50),(680,190,56),(745,290,42)]
        for x, y, w in bars:
            parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{520-y}" rx="4" fill="{ink}" opacity=".48"/>')
        parts.append(f'<rect x="524" y="90" width="8" height="75" fill="{ink}" opacity=".55"/>')
        parts.append(f'<path d="M0 470 H800 V520 H0Z" fill="{ink}" opacity=".72"/>')
    elif kind == 'wall':
        parts += [
            f'<path d="M0 400 Q200 240 420 340 T800 260 V520 H0Z" fill="{ink}" opacity=".2"/>',
            f'<path d="M0 460 Q220 360 440 420 T800 340 V520 H0Z" fill="{ink}" opacity=".38"/>',
            f'<path d="M60 430 Q220 310 380 380 T740 300" fill="none" stroke="{ink}" stroke-width="26" opacity=".72" stroke-linecap="round"/>',
            f'<path d="M60 430 Q220 310 380 380 T740 300" fill="none" stroke="{sun}" stroke-width="5" opacity=".55" stroke-dasharray="18 14"/>',
        ]
        for x, y in [(150,372),(300,348),(470,362),(640,322)]:
            parts.append(f'<rect x="{x-14}" y="{y-34}" width="28" height="34" rx="3" fill="{ink}" opacity=".82"/>')
    elif kind == 'palace':
        parts += [
            f'<path d="M0 440 Q200 390 400 430 T800 410 V520 H0Z" fill="{ink}" opacity=".22"/>',
            f'<rect x="140" y="330" width="520" height="150" fill="{ink}" opacity=".62"/>',
            f'<path d="M100 330 Q400 250 700 330 Q400 300 100 330Z" fill="{ink}" opacity=".85"/>',
            f'<path d="M160 270 Q400 205 640 270 Q400 245 160 270Z" fill="{ink}" opacity=".9"/>',
            f'<rect x="220" y="350" width="360" height="130" fill="{ink}" opacity=".45"/>',
        ]
        for x in range(240, 580, 56):
            parts.append(f'<rect x="{x}" y="370" width="24" height="110" rx="12" fill="{c1}" opacity=".5"/>')
    elif kind == 'pillars':
        parts += [
            f'<path d="M0 450 Q200 380 400 430 T800 400 V520 H0Z" fill="{ink}" opacity=".25"/>',
        ]
        for x, w, h in [(90,48,300),(170,62,390),(270,44,270),(350,70,430),(460,52,340),(550,66,400),(650,48,300)]:
            parts.append(f'<path d="M{x} 520 V{520-h} Q{x+w/2} {470-h} {x+w} {520-h} V520Z" fill="{ink}" opacity=".6"/>')
        parts.append(f'<path d="M0 480 H800 V520 H0Z" fill="{ink}" opacity=".75"/>')
    elif kind == 'lake':
        parts += [
            f'<path d="M0 330 Q180 220 360 310 T800 270 V420 H0Z" fill="{ink}" opacity=".22"/>',
            f'<rect x="0" y="360" width="800" height="160" fill="{ink}" opacity=".28"/>',
            f'<path d="M160 360 Q400 300 640 360" fill="none" stroke="{ink}" stroke-width="14" opacity=".7"/>',
            f'<path d="M420 250 h16 v90 h-16Z" fill="{ink}" opacity=".8"/>',
            f'<path d="M410 250 Q428 215 446 250Z" fill="{ink}" opacity=".9"/>',
            f'<path d="M0 410 Q200 396 400 410 T800 405" fill="none" stroke="{sun}" stroke-width="3" opacity=".45"/>',
        ]
    elif kind == 'bamboo':
        parts += [f'<path d="M0 440 Q220 380 440 430 T800 400 V520 H0Z" fill="{ink}" opacity=".22"/>']
        for x in (70,150,240,560,650,730):
            parts.append(f'<rect x="{x}" y="90" width="14" height="430" fill="{ink}" opacity=".45"/>')
            for y in (180, 280, 380):
                parts.append(f'<path d="M{x+7} {y} q40 -26 70 -10 q-30 24 -70 10Z" fill="{ink}" opacity=".55"/>')
        parts.append(f'<ellipse cx="400" cy="410" rx="64" ry="56" fill="{ink}" opacity=".75"/>')
        parts.append(f'<circle cx="378" cy="392" r="9" fill="{sun}"/><circle cx="422" cy="392" r="9" fill="{sun}"/>')
        parts.append(f'<circle cx="368" cy="350" r="24" fill="{ink}" opacity=".75"/><circle cx="432" cy="350" r="24" fill="{ink}" opacity=".75"/>')
    elif kind == 'lanterns':
        parts += [
            f'<rect x="0" y="380" width="800" height="140" fill="{ink}" opacity=".72"/>',
            f'<path d="M80 380 V210 L160 170 L240 210 V380Z" fill="{ink}" opacity=".85"/>',
            f'<path d="M240 380 V170 L320 130 L400 170 V380Z" fill="{ink}" opacity=".9"/>',
            f'<path d="M400 380 V200 L480 160 L560 200 V380Z" fill="{ink}" opacity=".85"/>',
            f'<path d="M560 380 V220 L640 180 L720 220 V380Z" fill="{ink}" opacity=".8"/>',
        ]
        for x, y in [(130,250),(215,230),(310,210),(440,240),(520,225),(630,255),(700,245)]:
            parts.append(f'<line x1="{x}" y1="{y-40}" x2="{x}" y2="{y}" stroke="{sun}" stroke-width="2" opacity=".7"/>')
            parts.append(f'<ellipse cx="{x}" cy="{y+14}" rx="13" ry="17" fill="{sun}" opacity=".85"/>')
    elif kind == 'stripes':
        parts += [
            f'<path d="M0 420 L120 300 L220 380 L360 260 L470 360 L620 240 L800 360 V520 H0Z" fill="{ink}" opacity=".32"/>',
            f'<path d="M0 460 L160 360 L280 420 L430 320 L560 400 L700 310 L800 380 V520 H0Z" fill="{ink}" opacity=".55"/>',
            f'<path d="M0 490 L140 420 L300 470 L470 390 L640 450 L800 400 V520 H0Z" fill="{ink}" opacity=".78"/>',
        ]
    elif kind == 'glass':
        parts += [
            f'<path d="M0 400 Q180 180 340 320 Q470 190 620 300 T800 260 V520 H0Z" fill="{ink}" opacity=".3"/>',
            f'<path d="M340 360 Q400 290 460 360 Q400 330 340 360Z" fill="{sun}" opacity=".85"/>',
            f'<path d="M80 460 H720" stroke="{sun}" stroke-width="8" opacity=".7"/>',
        ]
        for x in range(120, 700, 60):
            parts.append(f'<line x1="{x}" y1="460" x2="{x}" y2="520" stroke="{ink}" stroke-width="3" opacity=".5"/>')
    elif kind == 'ice':
        parts += [
            f'<path d="M0 430 Q200 360 400 410 T800 390 V520 H0Z" fill="{ink}" opacity=".25"/>',
            f'<path d="M180 430 V270 L260 210 L340 270 V430Z" fill="{sun}" opacity=".72"/>',
            f'<path d="M340 430 V220 L440 150 L540 220 V430Z" fill="{sun}" opacity=".82"/>',
            f'<path d="M540 430 V280 L610 230 L680 280 V430Z" fill="{sun}" opacity=".68"/>',
            f'<rect x="0" y="430" width="800" height="90" fill="{ink}" opacity=".3"/>',
        ]
    else:  # default layered hills
        parts += [
            f'<path d="M0 380 Q200 280 400 360 T800 320 V520 H0Z" fill="{ink}" opacity=".25"/>',
            f'<path d="M0 450 Q220 370 440 430 T800 390 V520 H0Z" fill="{ink}" opacity=".5"/>',
        ]
    parts.append('</svg>')
    return '\n'.join(parts)


KINDS = {
    'hero':'city','forbidden-city':'palace','great-wall':'wall','terracotta-army':'pillars',
    'the-bund':'city','west-lake':'lake','zhangjiajie':'pillars','panda-base':'bamboo',
    'yu-garden':'lake','hongyadong':'lanterns','zhangye-danxia':'stripes',
    'datang-everbright':'lanterns','tianmen-glass':'glass','dali-erhai':'lake','harbin-ice':'ice'
}

for name, kind in KINDS.items():
    (OUT / (name + '.svg')).write_text(svg(name, kind), encoding='utf-8')
print('generated', len(KINDS), 'SVG artworks in', OUT)
