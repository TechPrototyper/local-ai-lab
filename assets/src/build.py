"""Build the local-ai-lab architecture diagrams (overview + one per level), light and dark.

Usage:  python3 -I assets/diagrams/src/build.py   (writes assets/diagrams/*.svg)
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from iso import THEMES, Scene, mix  # noqa: E402

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


# --------------------------------------------------------------------------- shared pieces
def header(sc: Scene, title: str, sub: str, x: float = 48, y: float = 62):
    t = sc.t
    sc.text("labels", (x, y), title, size=30, weight=750, anchor="start", halo=False)
    sc.text("labels", (x, y + 32), sub, size=16, weight=450, anchor="start", color=t["muted"], halo=False)


def legend(sc: Scene, x: float, y: float, items):
    """items: list of (kind, color, text); kind in solid|dashed|planned|line|door."""
    t = sc.t
    cx = x
    for kind, color, txt in items:
        if kind == "solid":
            sc.add("labels", f'<rect x="{cx}" y="{y - 11}" width="22" height="14" rx="3" fill="{color}"/>')
        elif kind in ("dashed", "planned"):
            sc.add("labels", f'<rect x="{cx}" y="{y - 11}" width="22" height="14" rx="3" fill="{color}" '
                             f'fill-opacity="0.12" stroke="{color}" stroke-width="1.6" stroke-dasharray="5 3"/>')
        elif kind == "line":
            sc.add("labels", f'<line x1="{cx}" y1="{y - 4}" x2="{cx + 22}" y2="{y - 4}" stroke="{color}" '
                             f'stroke-width="2"/>')
        elif kind == "dline":
            sc.add("labels", f'<line x1="{cx}" y1="{y - 4}" x2="{cx + 22}" y2="{y - 4}" stroke="{color}" '
                             f'stroke-width="2" stroke-dasharray="5 4"/>')
        sc.text("labels", (cx + 30, y), txt, size=15, weight=500, anchor="start", color=t["muted"], halo=False)
        cx += 30 + len(txt) * 15 * 0.53 + 30


def ground_plane(sc: Scene, x0, y0, x1, y1, z=0.0, thick=0.7):
    t = sc.t
    P = sc.P
    sc.shadow("bg", x0, y0, z - thick, x1 - x0, y1 - y0, spread=1.2, op=t["shadow_op"] * 0.8)
    edge = t["plane_edge"]
    sc.poly("bg", [P(x0, y1, z), P(x1, y1, z), P(x1, y1, z - thick), P(x0, y1, z - thick)],
            fill=mix(edge, t["shade_dark"], 0.05), stroke=edge, sw=1)
    sc.poly("bg", [P(x1, y0, z), P(x1, y1, z), P(x1, y1, z - thick), P(x1, y0, z - thick)],
            fill=mix(edge, t["shade_dark"], 0.18), stroke=edge, sw=1)
    sc.poly("bg", [P(x0, y0, z), P(x1, y0, z), P(x1, y1, z), P(x0, y1, z)], fill=t["plane"], stroke=edge, sw=1.2)


def rect_outline(sc: Scene, layer, x0, y0, x1, y1, z, color, dash="9 6", sw=1.8, fill_op=0.0):
    P = sc.P
    sc.poly(layer, [P(x0, y0, z), P(x1, y0, z), P(x1, y1, z), P(x0, y1, z)], fill=color, op=fill_op,
            stroke=color, sw=sw, dash=dash)


def gate(sc: Scene, x, y, label, color):
    """A router + firewall appliance on the perimeter."""
    top = sc.box("mid", x - 1.1, y - 0.8, 0, 2.2, 1.6, 1.4, mix(color, sc.t["infra"], 0.55))
    sc.shield("top", (top[0], top[1] - 4), 11, color)
    return top


def network_ground(sc: Scene, ox0, oy0, ox1, oy1, inset=2.0, with_labels=True, internet_at=None):
    """Two nested perimeters: transfer zone between the two router+firewall pairs, lab zone inside."""
    t = sc.t
    net = t["net"]
    ground_plane(sc, ox0, oy0, ox1, oy1)
    rect_outline(sc, "bg", ox0 + 0.5, oy0 + 0.5, ox1 - 0.5, oy1 - 0.5, 0.01, net, dash="10 6", sw=1.6, fill_op=0.03)
    ix0, iy0, ix1, iy1 = ox0 + inset, oy0 + inset, ox1 - inset, oy1 - inset
    rect_outline(sc, "bg", ix0, iy0, ix1, iy1, 0.01, net, dash="3 5", sw=2.2, fill_op=0.04)
    return (ix0, iy0, ix1, iy1)


# --------------------------------------------------------------------------- overview
def level_badge(sc: Scene, xy, num: str, name: str, sub: str, color: str):
    x, y = xy
    sc.add("labels", f'<circle cx="{x:.1f}" cy="{y:.1f}" r="17" fill="{color}"/>')
    sc.text("labels", (x, y + 6), num, size=17, weight=800, color="#ffffff", halo=False)
    sc.text("labels", (x + 28, y - 1), name, size=17, weight=800, anchor="start", color=color)
    sc.text("labels", (x + 28, y + 18), sub, size=13, weight=500, anchor="start", color=sc.t["muted"])


def tower(sc: Scene, tx, ty, tw, td, ztop, plates, plate_labels=None, label_size=12):
    """The gateway iMac: base box, a column of app-server plates, the concentrator cap at ztop."""
    t = sc.t
    base = sc.box("top", tx, ty, 0, tw, td, 1.4, t["tower"])
    span = ztop - 1.8
    step = span / plates
    tops = []
    for i in range(plates):
        z = 1.6 + i * step
        c = mix(t["tower"], t["shade_light"], 0.10 + 0.04 * (i % 2))
        tops.append(sc.box("top", tx + 0.35, ty + 0.35, z, tw - 0.7, td - 0.7, step - 0.35, c, shadow=False))
    cap = sc.box("top", tx - 0.25, ty - 0.25, ztop, tw + 0.5, td + 0.5, 1.6, mix(t["tower"], t["door"], 0.4))
    return base, tops, cap


def build_overview(theme: str) -> str:
    t = THEMES[theme]
    W, H = 1600, 1420
    sc = Scene(t, W, H, s=16, ox=590, oy=790,
               title="local-ai-lab: the stack as a building (overview)",
               desc=("Isometric overview of the private lab. Ground floor, infrastructure: an isolated network behind "
                     "two router and firewall pairs, a Kubernetes cluster with three nodes (node-a carries the RTX "
                     "5090), the DGX Spark and the M4 Max Mac next to it. Level 1, inference: Qwen4 on the RTX, a "
                     "rotating second model on the Spark, embedders, rerankers and speech on the Mac, LiteLLM and "
                     "harness-gateway on top; llm-d is drawn dashed as a pilot (prefill on the Spark, decode on the "
                     "RTX). Level 2, agentic: agentgateway as the only door, the agents hosted on the M4 Max, Temporal "
                     "flows with dmsLogics and Twenty CRM, Keycloak and n8n, knowledge and legal-source adapters, "
                     "cluster MCP servers; NATS dashed as a 2027 plan. Beside the stack a tower: the gateway iMac with "
                     "the MCP concentrator on top and the app MCP servers below, joined to level 2 by a bridge."))
    P = sc.P
    header(sc, "The stack as a building",
           "Private homelab, state 2026-12-31 · three levels on one isolated network · the gateway Mac stands beside the stack")
    F1, F2 = 17, 15  # primary and secondary label sizes

    Z1, Z2, TH = 15.0, 30.0, 0.9
    A = t["agentic"]
    # ---------------- ground: network
    network_ground(sc, -2, -2, 44, 17, inset=2.0)
    cl = P(50.5, -2.0, 0)
    sc.cloud("top", (cl[0], cl[1] - 50), 32, t["net"], "Internet")
    g1 = sc.box("mid", 42.8, 0.6, 0, 1.4, 1.8, 1.3, mix(t["net"], t["infra"], 0.55))
    g2 = sc.box("mid", 41.3, 9.0, 0, 1.4, 1.8, 1.3, mix(t["net"], t["infra"], 0.55))
    sc.shield("top", (g1[0], g1[1] - 6), 11, t["net"])
    sc.shield("top", (g2[0], g2[1] - 6), 11, t["net"])
    sc.path("base", f"M{cl[0] - 30:.1f},{cl[1] - 44:.1f} L{g1[0]:.1f},{g1[1] + 6:.1f}", stroke=t["net"], sw=2.2)
    sc.path("base", f"M{g1[0]:.1f},{g1[1] + 8:.1f} L{g2[0]:.1f},{g2[1] + 8:.1f}", stroke=t["net"], sw=2.2)
    swc = sc.box("mid", 24.5, 6.6, 0, 3.0, 1.6, 0.7, t["infra"])
    hub = (26.0, 7.4)
    for (bx, by) in [(6.5, 11.0), (11.5, 11.2), (11.5, 3.8), (19.4, 4.2), (20.4, 11.2), (33.0, 6.8), (41.3, 9.9)]:
        sc.line("base", P(hub[0], hub[1], 0.04), P(bx, by, 0.04), t["line"], sw=1.4, op=0.75)
    rect_outline(sc, "base", 0.5, 0.5, 13.0, 14.5, 0.02, t["cluster"], dash="8 5", sw=1.8, fill_op=0.07)
    na = sc.box("mid", 1.5, 8.5, 0, 5.0, 5.0, 3.4, t["cluster"])
    sc.box("mid", 2.9, 9.9, 3.4, 2.2, 2.2, 0.45, t["gpu"], shadow=False)
    sc.box("mid", 8.0, 2.2, 0, 3.5, 3.4, 2.6, t["cluster"])
    nb = sc.box("mid", 8.0, 9.6, 0, 3.5, 3.4, 2.6, t["cluster"])
    sp = sc.box("mid", 15.0, 2.2, 0, 4.4, 4.0, 2.4, t["spark"])
    mac = sc.box("mid", 15.0, 9.6, 0, 5.4, 3.6, 0.9, t["mac"])

    # ---------------- level 1: inference
    for (px, py, z0, pc) in [(1.9, 13.1, 3.4, t["gpu"]), (6.1, 13.1, 3.4, t["gpu"]), (6.1, 8.9, 3.4, t["gpu"]),
                             (8.4, 12.6, 2.6, t["cluster"]), (11.1, 12.6, 2.6, t["cluster"]),
                             (15.4, 5.8, 2.4, t["spark"]), (19.0, 5.8, 2.4, t["spark"]), (19.0, 2.6, 2.4, t["spark"]),
                             (15.4, 12.8, 0.9, t["mac"]), (20.0, 12.8, 0.9, t["mac"])]:
        sc.line("mid", P(px, py, z0), P(px, py, Z1), pc, sw=3.4, op=0.7)
    sc.slab("mid", -1.0, -1.0, Z1, 23.0, 16.5, TH, t["inference"])
    z1 = Z1 + TH
    gw = sc.box("mid", 0.5, 0.2, z1, 21.0, 1.9, 1.4, t["gateway"])
    e_sp = sc.box("mid", 15.0, 2.2, z1, 4.4, 4.0, 1.6, t["inference"])
    olah = sc.box("mid", 8.0, 9.6, z1, 3.5, 3.4, 1.0, mix(t["inference"], t["infra"], 0.5))
    e_rtx = sc.box("mid", 1.5, 8.5, z1, 5.0, 5.0, 1.8, t["inference"])
    e_mac = sc.box("mid", 15.0, 9.6, z1, 5.4, 3.6, 1.2, mix(t["inference"], t["mac"], 0.35))
    a, b = P(15.0, 5.6, z1 + 1.2), P(6.5, 10.2, z1 + 1.5)
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 40
    sc.path("top", f"M{a[0]:.1f},{a[1]:.1f} Q{mx:.1f},{my:.1f} {b[0]:.1f},{b[1]:.1f}", stroke=t["planned"], sw=2.4,
            dash="7 6", marker="arrow")

    # ---------------- level 2: agentic
    sc.slab("mid", -1.0, -1.0, Z2, 23.0, 16.5, TH, A)
    z2 = Z2 + TH
    flows = [sc.box("top", 1.0, 1.0, z2, 3.2, 3.0, 1.6, A), sc.box("top", 4.8, 1.0, z2, 3.2, 3.0, 2.1, A),
             sc.box("top", 8.6, 1.0, z2, 2.8, 3.0, 1.3, A)]
    ident = [sc.box("top", 13.0, 1.0, z2, 3.0, 3.0, 1.4, A), sc.box("top", 16.6, 1.0, z2, 2.6, 3.0, 1.2, A)]
    data = [sc.box("top", 1.0, 5.6, z2, 3.2, 3.2, 1.3, A), sc.box("top", 4.8, 5.6, z2, 3.4, 3.2, 1.6, A)]
    mcpc = sc.box("top", 1.0, 10.2, z2, 7.0, 3.0, 1.1, mix(A, t["shade_light"], 0.08))
    door = sc.box("top", 13.6, 5.2, z2, 5.6, 3.6, 3.0, t["door"])
    host = sc.box("top", 13.2, 9.8, z2, 7.2, 3.4, 1.7, mix(A, t["mac"], 0.3))
    sc.ghost_box("top", 0.4, 14.0, z2 + 0.02, 21.4, 1.0, 0.5, t["planned"], dash="8 6", sw=1.8, fill_op=0.07)
    sc.line("mid", P(17.7, 11.4, 0.9), P(17.7, 11.4, z2), t["mac"], sw=2, dash="3 6", op=0.7)
    # door -> data services arrows (MCP federation)
    sc.line("top", P(13.6, 6.4, z2 + 0.6), P(8.6, 6.4, z2 + 0.6), t["door"], sw=2.2, marker="arrow-door", op=0.9)
    sc.line("top", P(14.4, 9.8, z2 + 0.8), P(14.4, 8.9, z2 + 0.8), t["door"], sw=2.2, marker="arrow-door", op=0.9)

    # ---------------- tower
    tx, ty, tw, td = 33.0, 4.8, 4.2, 4.0
    base, ptops, cap = tower(sc, tx, ty, tw, td, z2 - 0.2, plates=9)
    bx0, bx1, zb = 19.2, tx - 0.25, z2 + 1.4
    sc.poly("top", [P(bx0, 6.0, zb), P(bx1, 6.0, zb), P(bx1, 8.2, zb), P(bx0, 8.2, zb)],
            fill=t["door"], op=0.28, stroke=t["door"], sw=1.6)
    for xx in range(int(bx0) + 2, int(bx1), 2):
        sc.line("top", P(xx, 6.0, zb), P(xx, 6.0, zb - 0.6), t["door"], sw=1.2, op=0.6)
    sc.line("top", P(bx0 + 0.4, 7.1, zb + 0.05), P(bx1 - 0.3, 7.1, zb + 0.05), t["door"], sw=2.8, marker="arrow-door")

    # ---------------- labels
    L = lambda xy, txt, **kw: sc.text("labels", xy, txt, **kw)  # noqa: E731
    level_badge(sc, (P(-1.0, 15.5, Z2)[0] - 300, P(-1.0, 15.5, Z2)[1] - 40), "2", "AGENTIC",
                "the door, agents, flows, data", A)
    level_badge(sc, (P(-1.0, 15.5, Z1)[0] - 300, P(-1.0, 15.5, Z1)[1] - 40), "1", "INFERENCE",
                "engines and the LLM gateway", t["inference"])
    level_badge(sc, (P(-2.0, 17.0, 0)[0] - 270, P(-2.0, 17.0, 0)[1] - 70), "0", "INFRASTRUCTURE",
                "isolated network, cluster, boxes", t["cluster"])
    # ground
    L((na[0] - 112, na[1] + 128), "node-a · RTX 5090", size=F1, weight=700, anchor="end")
    L((na[0] - 112, na[1] + 148), "Kubernetes control plane", size=F2, weight=500, anchor="end", color=t["muted"])
    sc.path("labels", f"M{na[0] - 108:.1f},{na[1] + 122:.1f} L{na[0] - 30:.1f},{na[1] + 46:.1f}", stroke=t["line"], sw=1.3)
    nbl = (na[0] - 112, na[1] + 196)
    L(nbl, "node-b · node-c", size=F1, weight=700, anchor="end")
    L((nbl[0], nbl[1] + 20), "storage workers", size=F2, weight=500, anchor="end", color=t["muted"])
    sc.path("labels", f"M{nbl[0] + 4:.1f},{nbl[1] - 6:.1f} L{nb[0] - 20:.1f},{nb[1] + 40:.1f}", stroke=t["line"], sw=1.3)
    L((sp[0] + 78, sp[1] + 6), "DGX Spark", size=F1, weight=700, anchor="start")
    L((sp[0] + 78, sp[1] + 26), "outside the cluster", size=F2, weight=500, anchor="start", color=t["muted"])
    L((mac[0] + 44, mac[1] + 66), "M4 Max Mac", size=F1, weight=700)
    L((mac[0] + 44, mac[1] + 86), "agent host", size=F2, weight=500, color=t["muted"])
    L((cl[0], cl[1] - 112), "outer router + firewall", size=F2, weight=700, color=t["net"], bg=True)
    L((cl[0], cl[1] - 92), "at the Internet edge", size=F2, weight=500, color=t["net"], bg=True)
    L((g2[0] + 26, g2[1] + 30), "inner router + firewall", size=F2, weight=700, color=t["net"], anchor="start",
      bg=True)
    tzl = P(44, 13.5, 0)
    L((tzl[0] + 12, tzl[1] + 6), "transfer zone", size=F2, weight=650, color=t["net"], anchor="start")
    il = P(44, 15.5, 0)
    L((il[0] - 10, il[1] + 44), "isolated lab network · no inbound path", size=F2, weight=700, color=t["net"],
      anchor="end")
    kz = P(0.5, 14.5, 0)
    L((kz[0] - 16, kz[1] + 2), "Kubernetes cluster", size=F2, weight=700, color=t["cluster"], anchor="end")
    # level 1
    L((e_rtx[0], e_rtx[1] - 4), "RTX: Qwen4", size=F1, weight=800, bg=True)
    L((e_rtx[0], e_rtx[1] + 16), "vLLM", size=F2, weight=650, bg=True)
    L((e_sp[0] + 6, e_sp[1] - 4), "Spark", size=F1, weight=800, bg=True)
    L((e_sp[0] + 6, e_sp[1] + 16), "Glimmer · Mistral · Inkling", size=F2, weight=650, bg=True)
    L((e_mac[0], e_mac[1] + 4), "M4 Max: embed · rerank", size=F2, weight=700, bg=True)
    L((olah[0], olah[1] + 6), "olah", size=F2, weight=700, bg=True)
    L((mx + 4, my + 40), "llm-d pilot", size=F2, weight=700, color=t["muted"], bg=True)
    L((60, 700), "LiteLLM · harness-gateway", size=F1, weight=750, anchor="start", color=t["gateway"], bg=True)
    L((60, 720), "functions, not models", size=F2, weight=500, anchor="start", color=t["muted"])
    gb = P(0.5, 2.1, z1 + 0.7)
    sc.path("labels", f"M{gb[0]:.1f},{gb[1]:.1f} L{60 + 230:.1f},{694:.1f}", stroke=t["line"], sw=1.3)
    sc.add("labels", f'<circle cx="{gb[0]:.1f}" cy="{gb[1]:.1f}" r="3" fill="{t["line"]}"/>')
    # level 2
    def lead(target, at, title, anchor="start"):
        L(at, title, size=F1, weight=750, anchor=anchor, bg=True)
        w = len(title) * F1 * 0.6
        ex = at[0] + (w if anchor == "start" else 0) if anchor == "start" else at[0] - w
        ex = at[0] - 8 if anchor == "start" else at[0] + 8
        sc.path("labels", f"M{target[0]:.1f},{target[1]:.1f} L{ex:.1f},{at[1] - 6:.1f}", stroke=t["line"], sw=1.3)
        sc.add("labels", f'<circle cx="{target[0]:.1f}" cy="{target[1]:.1f}" r="3" fill="{t["line"]}"/>')
    lead(flows[1], (flows[1][0] - 40, flows[1][1] - 90), "Temporal · dmsLogics · Twenty CRM", anchor="end")
    lead(((ident[0][0] + ident[1][0]) / 2, ident[0][1]), (ident[1][0] + 60, ident[1][1] - 70), "Keycloak · n8n")
    lead(((data[0][0] + data[1][0]) / 2, data[0][1]), (60, 480), "knowledge · legal adapters")
    lead(mcpc, (60, 530), "cluster MCP servers")
    L((door[0], door[1] - 8), "agentgateway", size=19, weight=800, bg=True)
    L((door[0], door[1] + 14), "the only door", size=F2, weight=600, color=t["muted"], bg=True)
    L((host[0] + 10, host[1] + 8), "agents on the M4 Max", size=F1, weight=750, bg=True)
    pn = P(0.4, 15.0, z2 + 0.5)
    L((pn[0] - 14, pn[1] + 10), "NATS · 2027", size=F2, weight=700, color=t["muted"], anchor="end", bg=True)
    # tower
    tt = P(tx + tw + 0.25, ty - 0.25, z2 + 1.4)
    L((tt[0] + 18, tt[1] - 4), "gateway iMac (macOS)", size=19, weight=800, anchor="start", color=t["tower"])
    for i, ln in enumerate(["MCP concentrator on top,", "app MCP servers below:", "calendar, mail, messages,",
                            "photos, files, tasks, notes"]):
        L((tt[0] + 18, tt[1] + 20 + i * 20), ln, size=F2, weight=500, anchor="start", color=t["muted"])
    br = P((bx0 + bx1) / 2, 6.0, zb)
    L((br[0] + 6, br[1] - 16), "bridge · MCP", size=F2, weight=750, color=t["door"])

    legend(sc, 48, H - 34, [
        ("solid", t["cluster"], "infrastructure"),
        ("solid", t["inference"], "inference"),
        ("solid", A, "agentic"),
        ("solid", t["door"], "the door"),
        ("solid", t["tower"], "gateway iMac"),
        ("dashed", t["planned"], "dashed: pilot or 2027 plan"),
        ("dline", t["net"], "network boundary"),
    ])
    return sc.svg()


def main():
    os.makedirs(OUT, exist_ok=True)
    from layers import build_agentic, build_inference, build_infra
    builders = {"stack-overview": build_overview, "level-0-infrastructure": build_infra,
                "level-1-inference": build_inference, "level-2-agentic": build_agentic}
    only = sys.argv[1:] or list(builders)
    for name in only:
        for theme in ("light", "dark"):
            path = os.path.join(OUT, f"{name}-{theme}.svg")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(builders[name](theme))
            print(path)


if __name__ == "__main__":
    main()
