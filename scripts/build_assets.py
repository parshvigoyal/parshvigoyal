#!/usr/bin/env python3
"""Build the static SVGs for the profile README (galaxy theme).

    python3 scripts/build_assets.py
"""
import math
import random

from svgkit import (AURORA, INK, INK2, INK3, LINE, MUTED, NEBULA, PAPER, PINK,
                    font, svg, text, wrap, write)

R = random.Random(27)  # deterministic skies


# ─────────────────────────── shared pieces ────────────────────────────
def stars(w, h, n, ymax=None, seed=1):
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        x, y = rnd.uniform(0, w), rnd.uniform(0, ymax or h)
        r = rnd.choice([0.6, 0.8, 0.8, 1.0, 1.2, 1.6])
        col = rnd.choice([PAPER, PAPER, PAPER, NEBULA, AURORA])
        tw = ' class="tw" style="animation-delay:-%.1fs;animation-duration:%.1fs"' % (rnd.uniform(0, 4), rnd.uniform(2.5, 5)) if i % 3 == 0 else ""
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{col}" opacity="{rnd.uniform(.35, .95):.2f}"{tw}/>')
    return "".join(out)


STAR_CSS = ".tw{animation:tw 4s ease-in-out infinite}@keyframes tw{50%{opacity:.12}}"


def panel(w, h, r=22, glow=NEBULA, gid="pg"):
    return (
        f'<rect width="{w}" height="{h}" rx="{r}" fill="{INK}"/>'
        f'<rect width="{w}" height="{h}" rx="{r}" fill="url(#{gid})"/>'
        f'<rect x=".75" y=".75" width="{w-1.5}" height="{h-1.5}" rx="{r}" fill="none" stroke="{LINE}" stroke-width="1.5"/>'
    ), (
        f'<radialGradient id="{gid}" cx="12%" cy="0%" r="90%"><stop offset="0" stop-color="{glow}" stop-opacity=".22"/>'
        f'<stop offset=".55" stop-color="{glow}" stop-opacity=".03"/><stop offset="1" stop-color="{glow}" stop-opacity="0"/></radialGradient>'
    )


# ─────────────────────────────── hero ─────────────────────────────────
def hero():
    W, H = 1200, 460
    body, defs = panel(W, H, 26, NEBULA, "hg")
    defs += (
        f'<radialGradient id="planet" cx="50%" cy="0%" r="70%"><stop offset="0" stop-color="{INK3}"/>'
        f'<stop offset="1" stop-color="{INK}"/></radialGradient>'
        f'<linearGradient id="rim" x1="0" x2="1"><stop offset="0" stop-color="{NEBULA}" stop-opacity="0"/>'
        f'<stop offset=".35" stop-color="{NEBULA}"/><stop offset=".62" stop-color="{AURORA}"/>'
        f'<stop offset="1" stop-color="{AURORA}" stop-opacity="0"/></linearGradient>'
        '<filter id="soft" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="14"/></filter>'
        '<filter id="soft2" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3"/></filter>'
        f'<linearGradient id="beam" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{AURORA}" stop-opacity=".55"/>'
        f'<stop offset="1" stop-color="{AURORA}" stop-opacity="0"/></linearGradient>'
        f'<clipPath id="hc"><rect width="{W}" height="{H}" rx="26"/></clipPath>'
    )
    g = [f'<g clip-path="url(#hc)">', stars(W, H, 170, 380, seed=7)]
    # shooting star
    g.append(f'<g class="shoot"><line x1="1010" y1="60" x2="1090" y2="34" stroke="{PAPER}" stroke-width="1.6" stroke-linecap="round"/></g>')
    # planet limb + glowing rim
    cx, cy, r = 820, 1480, 1120
    g.append(f'<circle cx="{cx}" cy="{cy}" r="{r+6}" fill="none" stroke="url(#rim)" stroke-width="22" filter="url(#soft)" class="rim"/>')
    g.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#planet)"/>')
    g.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="url(#rim)" stroke-width="2"/>')
    # city lights on the limb (Bhopal-ish cluster)
    rnd = random.Random(3)
    for i in range(70):
        a = math.radians(rnd.uniform(-118, -62))
        rr = r - rnd.uniform(6, 60)
        x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
        if 0 < x < W and y < H:
            g.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rnd.choice([.8,1,1.3])}" fill="{rnd.choice([AURORA, PINK, PAPER])}" opacity="{rnd.uniform(.25,.8):.2f}"/>')
    # orbit path + satellite with scanning beam
    orbit = "M 700 330 C 820 170, 1010 90, 1250 110"
    g.append(f'<path d="{orbit}" fill="none" stroke="{MUTED}" stroke-opacity=".25" stroke-dasharray="2 7"/>')
    sat = (
        '<g>'
        f'<path d="M0 6 L-46 150 L46 150 Z" fill="url(#beam)" opacity=".5" class="beamp"/>'
        f'<rect x="-22" y="-5" width="15" height="10" rx="1.5" fill="{NEBULA}" opacity=".9"/>'
        f'<rect x="7" y="-5" width="15" height="10" rx="1.5" fill="{NEBULA}" opacity=".9"/>'
        f'<line x1="-7" y1="0" x2="7" y2="0" stroke="{PAPER}" stroke-width="1.4"/>'
        f'<rect x="-5" y="-6" width="10" height="12" rx="2.5" fill="{PAPER}"/>'
        f'<circle cx="0" cy="8" r="2" fill="{AURORA}" class="blink"/>'
        '</g>'
    )
    g.append(f'<g><animateMotion dur="14s" repeatCount="indefinite" path="{orbit}" keyPoints="0;1" keyTimes="0;1" calcMode="linear"/>{sat}</g>')
    g.append("</g>")
    body += "".join(g)

    # copy
    x = 72
    body += text("Hi there, I'm", 16, x, 92, AURORA, "mono", tracking=0.02)
    body += text("Parshvi Goyal", 108, x - 4, 196, PAPER, "display", tracking=-0.025)
    body += text("AI/ML Engineer  |  Founding Developer @ Qord", 27, x, 250, PAPER, "body")
    body += text("Core Team & Forward Deployed Engineer @ Curling AI  |  Former AI Intern @ AICTE IDEA Lab", 18, x, 288, MUTED, "body")
    body += text("B.Tech CSE (AI/ML) @ LNCT Bhopal, class of 2027", 15, x, 352, MUTED, "mono")
    # status pill
    pill = "Open to AI/ML fresher roles"
    pw = font("body-bold").width(pill, 15) + 46
    body += (
        f'<g transform="translate({x},378)"><rect width="{pw:.0f}" height="34" rx="17" fill="{AURORA}" fill-opacity=".1" stroke="{AURORA}" stroke-opacity=".45"/>'
        f'<circle cx="18" cy="17" r="4.5" fill="{AURORA}"/><circle cx="18" cy="17" r="4.5" fill="none" stroke="{AURORA}" class="ping"/>'
        + text(pill, 15, 32, 22.5, PAPER, "body-bold") + "</g>"
    )
    css = (
        STAR_CSS
        + ".blink{animation:blink 1.2s steps(1) infinite}@keyframes blink{50%{opacity:0}}"
        + ".ping{transform-box:fill-box;transform-origin:center;animation:ping 2s ease-out infinite}@keyframes ping{0%{transform:scale(1);opacity:.9}100%{transform:scale(3.2);opacity:0}}"
        + ".rim{animation:rim 6s ease-in-out infinite}@keyframes rim{50%{opacity:.55}}"
        + ".beamp{animation:beam 3s ease-in-out infinite}@keyframes beam{50%{opacity:.18}}"
        + ".shoot{opacity:0;animation:shoot 11s linear infinite}@keyframes shoot{0%,78%{opacity:0;transform:translate(0,0)}80%{opacity:1}88%{opacity:0;transform:translate(-300px,100px)}100%{opacity:0}}"
    )
    return svg(W, H, body, "Hi there, I'm Parshvi Goyal. AI/ML Engineer and Founding Developer at Qord. Core Team and Forward Deployed Engineer at Curling AI, former AI Intern at AICTE IDEA Lab. B.Tech CSE (AI/ML) at LNCT Bhopal, class of 2027. Open to AI/ML fresher roles.", css, defs)


# ─────────────────────────────── highlights ───────────────────────────
def highlights():
    W, H = 1200, 200
    body, defs = panel(W, H, 22, NEBULA, "hlg")
    body += stars(W, H, 70, H, seed=23)
    tiles = [
        ("Top 3%", "of 200+ students,", "six semesters in a row", AURORA),
        ("#223", "of 7,000+ in GFG", "institution rank", NEBULA),
        ("517", "test cases written", "for Qord in production", PINK),
        ("SIH x2", "Smart India Hackathon", "2024 and 2025", PAPER),
        ("GSSoC '25", "GirlScript Summer of Code", "Tech Contributor", AURORA),
    ]
    tw_ = (W - 80) / len(tiles)
    for i, (big, l1, l2, col) in enumerate(tiles):
        x = 40 + i * tw_
        if i:
            body += f'<line x1="{x-14:.0f}" y1="48" x2="{x-14:.0f}" y2="{H-48}" stroke="{LINE}"/>'
        body += f'<circle cx="{x+6:.0f}" cy="52" r="4" fill="{col}" class="tw" style="animation-delay:-{i*.7:.1f}s"/>'
        body += text(big, 38, x, 108, PAPER, "display")
        body += text(l1, 14, x, 136, MUTED, "body")
        body += text(l2, 14, x, 156, MUTED, "body")
    return svg(W, H, body, "Highlights: top 3% of 200+ students for six semesters, rank 223 of 7,000+ in GFG institution rank, 517 test cases written for Qord, Smart India Hackathon 2024 and 2025, GSSoC 2025 Tech Contributor.", STAR_CSS, defs)


def divider():
    W, H = 1200, 28
    defs = (f'<linearGradient id="dl" x1="0" x2="1"><stop offset="0" stop-color="{NEBULA}" stop-opacity="0"/>'
            f'<stop offset=".5" stop-color="{NEBULA}" stop-opacity=".7"/><stop offset="1" stop-color="{AURORA}" stop-opacity="0"/></linearGradient>')
    body = f'<line x1="0" y1="14" x2="{W}" y2="14" stroke="url(#dl)" stroke-width="1.5"/>'
    body += stars(W, H, 28, H, seed=5)
    body += f'<circle cx="{W/2}" cy="14" r="3.5" fill="{AURORA}" class="tw"/>'
    return svg(W, H, body, "", STAR_CSS, defs)


if __name__ == "__main__":
    write("hero.svg", hero())
    write("highlights.svg", highlights())
    write("divider.svg", divider())
    print("assets built")
