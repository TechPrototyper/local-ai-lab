"""Isometric scenes: the overview and one drawing per level (layer model: four heights, five areas).

Height 0  infrastructure (hardware, network, cluster foundations)
Height 1  inference (two thirds of the floor) beside platform services (one third)
Height 2  apps and data
Height 3  agents and tools
Beside    the gateway iMac as a tower; identity and access as lock markers, not as a body of its own.

All labels stand in gutters left and right of the scene, so no label can lie on geometry or be cut off;
`Scene.lint` fails the build when one does.
"""

from __future__ import annotations

from iso import THEMES, Scene, mix

STATE = "state 2027-01-01"


def fitted(gutter_left: float, gutter_right: float, top: float = 130, bottom: float = 80):
    """Build a scene twice: once to measure what it projects, once scaled into the space between the gutters."""
    def deco(fn):
        def build(theme: str) -> Scene:
            probe = fn(theme, (10.0, 0.0, 0.0))
            view = probe.fit_view(gutter_left, top, probe.w - gutter_right, probe.h - bottom)
            sc = fn(theme, view)
            sc.gutters = (gutter_left, gutter_right)
            return sc
        return build
    return deco


# --------------------------------------------------------------------------- shared pieces
def header(sc: Scene, title: str, sub: str, x: float = 48, y: float = 62):
    t = sc.t
    sc.text("labels", (x, y), title, size=30, weight=750, anchor="start", halo=False)
    sc.text("labels", (x, y + 32), sub, size=16, weight=450, anchor="start", color=t["muted"], halo=False)


def legend(sc: Scene, x: float, y: float, items, gap: float = 26):
    """items: (kind, color, text); kind in solid | dashed | off | line | dline | lock."""
    from iso import text_width
    t = sc.t
    cx = x
    for kind, color, txt in items:
        if kind == "solid":
            sc.add("labels", f'<rect x="{cx}" y="{y - 11}" width="22" height="14" rx="3" fill="{color}"/>')
        elif kind in ("dashed", "off"):
            dash = "5 3" if kind == "dashed" else "2 3"
            sc.add("labels", f'<rect x="{cx}" y="{y - 11}" width="22" height="14" rx="3" fill="{color}" '
                             f'fill-opacity="0.12" stroke="{color}" stroke-width="1.6" stroke-dasharray="{dash}"/>')
        elif kind == "line":
            sc.add("labels", f'<line x1="{cx}" y1="{y - 4}" x2="{cx + 22}" y2="{y - 4}" stroke="{color}" '
                             f'stroke-width="3"/>')
        elif kind == "dline":
            sc.add("labels", f'<line x1="{cx}" y1="{y - 4}" x2="{cx + 22}" y2="{y - 4}" stroke="{color}" '
                             f'stroke-width="2" stroke-dasharray="5 4"/>')
        elif kind == "lock":
            sc.lock("labels", (cx + 11, y - 4), 6.5, color)
        sc.text("labels", (cx + 30, y), txt, size=14, weight=500, anchor="start", color=t["muted"], halo=False)
        cx += 30 + text_width(txt, 14) + gap


def plane(sc: Scene, x0, y0, x1, y1, z=0.0, thick=0.6):
    t = sc.t
    P = sc.P
    sc.shadow("bg", x0, y0, z - thick, x1 - x0, y1 - y0, spread=1.2, op=t["shadow_op"] * 0.8)
    edge = t["plane_edge"]
    sc.poly("bg", [P(x0, y1, z), P(x1, y1, z), P(x1, y1, z - thick), P(x0, y1, z - thick)],
            fill=mix(edge, t["shade_dark"], 0.05), stroke=edge, sw=1)
    sc.poly("bg", [P(x1, y0, z), P(x1, y1, z), P(x1, y1, z - thick), P(x1, y0, z - thick)],
            fill=mix(edge, t["shade_dark"], 0.18), stroke=edge, sw=1)
    sc.poly("bg", [P(x0, y0, z), P(x1, y0, z), P(x1, y1, z), P(x0, y1, z)], fill=t["plane"], stroke=edge, sw=1.2)


def outline(sc: Scene, layer, x0, y0, x1, y1, z, color, dash="9 6", sw=1.8, fill_op=0.0):
    P = sc.P
    sc.poly(layer, [P(x0, y0, z), P(x1, y0, z), P(x1, y1, z), P(x0, y1, z)], fill=color, op=fill_op,
            stroke=color, sw=sw, dash=dash)


def pipe(sc: Scene, layer, pts, color, sw=5.0, dash=None, marker=None, op=0.95):
    """A poly-line in world coordinates (a riser or a tool line)."""
    d = "M" + " L".join(f"{sc.P(*p)[0]:.1f},{sc.P(*p)[1]:.1f}" for p in pts)
    sc.path(layer, d, stroke=sc.t["halo"], sw=sw + 3, op=0.9)
    sc.path(layer, d, stroke=color, sw=sw, dash=dash, marker=marker, op=op)


def tower(sc: Scene, tx, ty, tw, td, ztop, plates, layer="top"):
    """The gateway iMac: base, a column of app-server plates, the concentrator cap at ztop."""
    t = sc.t
    sc.box(layer, tx, ty, 0, tw, td, 1.2, t["tower"])
    step = (ztop - 1.4) / plates
    tops = []
    for i in range(plates):
        z = 1.3 + i * step
        c = mix(t["tower"], t["shade_light"], 0.10 + 0.05 * (i % 2))
        tops.append(sc.box(layer, tx + 0.3, ty + 0.3, z, tw - 0.6, td - 0.6, step - 0.28, c, shadow=False))
    cap = sc.box(layer, tx - 0.25, ty - 0.25, ztop, tw + 0.5, td + 0.5, 1.4, mix(t["tower"], t["door"], 0.45))
    return tops, cap


def ground(sc: Scene, with_net=True):
    """The ground floor as used by the overview: boxes from left to right, the cluster on a plinth."""
    t, P = sc.t, sc.P
    plane(sc, -3, -3, 47, 18)
    net = t["net"]
    outline(sc, "bg", -2.4, -2.4, 46.4, 17.4, 0.01, net, dash="10 6", sw=1.5, fill_op=0.03)
    outline(sc, "bg", -1.2, -1.2, 41.0, 16.2, 0.01, net, dash="3 5", sw=2.0, fill_op=0.04)
    r = {}
    r["spark"] = sc.box("mid", 0.5, 5.0, 0, 4.6, 4.4, 2.4, t["spark"])
    r["mac"] = sc.box("mid", 7.0, 6.2, 0, 5.4, 3.6, 0.7, t["mac"])
    # cluster plinth ("cluster foundations") with the three nodes on it
    r["plinth"] = sc.box("mid", 14.0, 1.5, 0, 16.5, 12.5, 0.9, mix(t["cluster"], t["infra"], 0.55))
    r["node_a"] = sc.box("mid", 14.8, 6.6, 0.9, 4.8, 5.0, 3.0, t["cluster"])
    sc.box("mid", 16.0, 7.9, 3.9, 2.4, 2.4, 0.45, t["gpu"], shadow=False)
    r["node_b"] = sc.box("mid", 22.0, 8.4, 0.9, 3.4, 3.4, 2.4, t["cluster"])
    r["node_c"] = sc.box("mid", 26.2, 8.4, 0.9, 3.4, 3.4, 2.4, t["cluster"])
    r["jetson"] = sc.box("mid", 8.6, 12.6, 0, 1.6, 1.4, 0.6, mix(t["gpu"], t["infra"], 0.5))
    # gates and the Internet
    r["g_in"] = sc.box("mid", 40.2, 6.4, 0, 1.4, 1.8, 1.3, mix(net, t["infra"], 0.55))
    r["g_out"] = sc.box("mid", 45.6, 6.4, 0, 1.4, 1.8, 1.3, mix(net, t["infra"], 0.55))
    sc.shield("top", (r["g_in"][0], r["g_in"][1] - 6), 10, net)
    sc.shield("top", (r["g_out"][0], r["g_out"][1] - 6), 10, net)
    a, b = P(41.6, 7.3, 0.5), P(45.6, 7.3, 0.5)
    sc.line("base", a, b, net, sw=2.2)
    return r


# =============================================================================== overview
@fitted(330, 350, top=130, bottom=90)
def build_overview(theme: str, view) -> Scene:
    t = THEMES[theme]
    GL, GR = 330, 350
    W, H = 1720, 1360
    sc = Scene(t, W, H, *view,
               title="local-ai-lab: the stack as a building (overview)",
               desc=("Isometric overview of the private lab in four heights. Height 0, infrastructure: an isolated "
                     "network behind two router and firewall pairs; from left to right the DGX Spark, the M4 Max, a "
                     "three-node Kubernetes cluster on a plinth of cluster foundations (node-a carries the RTX 5090), "
                     "a small Jetson test box and the gateway iMac. Height 1 is shared by two siblings: inference on "
                     "two thirds of the floor (Qwen4 on the RTX, Glimmer 1.5 on the Spark, helpers on the M4 Max, "
                     "model supply, and the LLM gateway that turns boxes into functions) and platform services on one "
                     "third (tool gateway, identity, durable execution, message bus, automation, shared stores). "
                     "Height 2: apps and data, with dmsLogics, the document system, as a labelled block of its own. Height 3: agents and tools, with memory and context. A teal riser "
                     "carries model functions from the LLM gateway up to apps and agents; an orange line carries tool "
                     "calls from the agents down to the tool gateway and across a bridge to the gateway iMac, a tower "
                     "with the MCP concentrator on top and the app MCP servers below. Lock markers show where "
                     "identity is checked."))
    P = sc.P
    header(sc, "The stack as a building",
           f"Private homelab, {STATE} · four heights on one isolated network · the gateway iMac stands beside the stack")
    Z1, Z2, Z3, TH = 13.0, 25.0, 36.0, 0.8
    g = ground(sc)

    # ---- pillars (colour = what it runs on)
    for (px, py, z0, pc) in [(1.0, 9.0, 2.4, t["spark"]), (4.6, 9.0, 2.4, t["spark"]), (4.6, 5.4, 2.4, t["spark"]),
                             (7.4, 9.4, 0.7, t["mac"]), (12.0, 9.4, 0.7, t["mac"]),
                             (15.2, 11.2, 3.9, t["gpu"]), (19.2, 11.2, 3.9, t["gpu"]),
                             (22.4, 11.4, 3.3, t["cluster"]), (25.0, 11.4, 3.3, t["cluster"]),
                             (26.6, 11.4, 3.3, t["cluster"]), (29.2, 11.4, 3.3, t["cluster"])]:
        sc.line("mid", P(px, py, z0), P(px, py, Z1), pc, sw=3.2, op=0.7)

    # ---- height 1: inference (two thirds) and platform services (one third)
    sc.slab("mid", -0.5, 0.5, Z1, 20.5, 13.5, TH, t["inference"])
    sc.slab("mid", 20.8, 0.5, Z1, 10.2, 13.5, TH, t["platform"])
    z1 = Z1 + TH
    e_sp = sc.box("mid", 0.5, 5.0, z1, 4.6, 4.4, 1.6, t["inference"])
    e_mac = sc.box("mid", 7.0, 6.2, z1, 5.4, 3.6, 1.0, mix(t["inference"], t["mac"], 0.4))
    e_rtx = sc.box("mid", 14.4, 6.2, z1, 5.0, 5.0, 1.8, t["inference"])
    supply = sc.box("mid", 7.6, 1.6, z1, 6.0, 2.4, 0.8, mix(t["inference"], t["infra"], 0.5))
    llmgw = sc.box("mid", 0.2, 11.6, z1, 19.2, 1.8, 1.3, t["gateway"])
    tg = sc.box("mid", 26.4, 5.4, z1, 3.8, 3.6, 2.6, t["door"])
    ident = sc.box("mid", 21.8, 1.6, z1, 3.0, 2.8, 1.5, t["platform"])
    dura = sc.box("mid", 21.8, 6.0, z1, 3.4, 3.0, 1.2, t["platform"])
    stores = sc.cylinder("mid", 24.0, 11.8, z1, 1.1, 1.2, mix(t["platform"], t["infra"], 0.35))
    sc.cylinder("mid", 27.4, 11.8, z1, 1.1, 1.2, mix(t["platform"], t["infra"], 0.35))

    # ---- height 2: apps and data (smaller, set back)
    for (px, py) in [(9.6, 12.2), (29.4, 12.2), (29.4, 1.8)]:
        sc.line("mid", P(px, py, z1), P(px, py, Z2), t["line"], sw=2.2, op=0.55)
    sc.slab("mid", 9.0, 1.0, Z2, 21.0, 11.8, TH, t["apps"])
    z2 = Z2 + TH
    a_dms = sc.box("top", 10.2, 2.2, z2, 4.6, 4.0, 1.8, t["apps"])
    a_bm = sc.box("top", 16.0, 2.2, z2, 3.4, 3.2, 1.2, t["apps"])
    a_ms = sc.box("top", 20.6, 2.2, z2, 3.4, 3.2, 1.4, t["apps"])
    a_kn = sc.box("top", 10.2, 7.8, z2, 6.4, 3.4, 1.0, mix(t["apps"], t["shade_light"], 0.12))
    a_lg = sc.box("top", 18.0, 7.8, z2, 4.6, 3.4, 1.3, t["apps"])

    # ---- height 3: agents and tools
    for (px, py) in [(11.6, 11.0), (27.6, 11.0), (27.6, 2.4)]:
        sc.line("top", P(px, py, z2), P(px, py, Z3), t["line"], sw=2.2, op=0.55)
    sc.slab("top", 11.0, 1.8, Z3, 17.2, 9.8, TH, t["agents"])
    z3 = Z3 + TH
    ag = [sc.box("top", 12.0 + i * 2.5, 3.0, z3, 2.0, 2.2, 1.5 + 0.3 * (i % 2), t["agents"]) for i in range(5)]
    mem = sc.box("top", 12.0, 7.4, z3, 7.0, 2.8, 0.9, mix(t["agents"], t["shade_light"], 0.18))
    tools = sc.box("top", 20.4, 7.4, z3, 6.4, 2.8, 0.7, mix(t["agents"], t["door"], 0.45))

    # ---- the two lines: model functions (teal riser), tools via MCP (orange)
    rx, ry = 8.2, 12.5
    pipe(sc, "top", [(rx, ry, z1 + 1.3), (rx, ry, z3 + 0.2), (12.6, ry - 3.4, z3 + 0.2)], t["inference"], sw=5,
         marker="arrow-fn")
    pipe(sc, "top", [(rx, ry, z2 + 0.2), (11.0, ry - 2.4, z2 + 0.2)], t["inference"], sw=4, marker="arrow-fn")
    tx_, ty_ = 28.9, 7.2
    pipe(sc, "top", [(25.6, 8.8, z3 + 0.7), (tx_, ty_, z3 + 0.7), (tx_, ty_, z1 + 2.7)], t["door"], sw=5,
         marker="arrow-door")
    pipe(sc, "top", [(tx_, ty_, z2 + 0.4), (24.2, 3.8, z2 + 0.4)], t["door"], sw=4, marker="arrow-door")

    # ---- tower and bridge
    ptops, cap = tower(sc, 34.0, 5.2, 4.0, 4.0, z1 + 0.4, plates=10)
    bz = z1 + 1.9
    sc.poly("top", [P(30.2, 6.2, bz), P(33.8, 6.2, bz), P(33.8, 8.2, bz), P(30.2, 8.2, bz)], fill=t["door"], op=0.30,
            stroke=t["door"], sw=1.6)
    sc.line("top", P(30.4, 7.2, bz + 0.05), P(33.6, 7.2, bz + 0.05), t["door"], sw=3, marker="arrow-door")

    # ---- locks (identity and access)
    sc.lock("labels", (ident[0], ident[1] - 16), 8, t["text"])
    sc.lock("labels", (tg[0] + 2, tg[1] - 18), 8, t["text"])
    sc.lock("labels", (ag[2][0], ag[2][1] - 18), 8, t["text"])
    sc.lock("labels", (cap[0] + 2, cap[1] - 16), 8, t["text"], planned=True)
    sc.lock("labels", (P(18.6, 12.5, z1 + 1.3)[0], P(18.6, 12.5, z1 + 1.3)[1] - 14), 8, t["text"], planned=True)

    # ---- Internet
    cl = P(51.0, 5.0, 0)
    sc.cloud("top", (cl[0] - 10, cl[1] - 40), 26, t["net"])
    sc.line("base", (g["g_out"][0] + 8, g["g_out"][1] + 6), (cl[0] - 30, cl[1] - 28), t["net"], sw=2.2)

    # ---- labels: left gutter = the levels and everything on the left half; right gutter = the rest
    lx, rxg = 300, W - 330
    left = [
        (ag[0], "3 · Agents and tools", ["Codex · Claude Code · Hermes ·", "Qwen Code · Coderplus"], t["agents"]),
        (mem, "memory and context", ["agent memory · skill and tool", "lookup · lesson store"], None),
        (P(rx, ry, Z2 + 6), "model functions", ["local-main, local-review, …", "from the LLM gateway upwards"],
         t["inference"]),
        (P(19.0, 4.6, z2 - 0.4), "2 · Apps and data", ["applications that own content"], t["apps"]),
        (a_dms, "dmsLogics", ["documents and e-file · fax, post,", "e-mail · RAG source · MCP tools"], t["apps"]),
        (a_kn, "knowledge and legal sources", ["adapters with provenance"], None),
        (e_sp, "1 · Inference", ["Spark: Glimmer 1.5 · RTX: Qwen4", "M4 Max: embedders, rerankers"], t["inference"]),
        (P(3.0, 13.4, z1 + 0.6), "LLM gateway", ["harness-gateway → LiteLLM:", "functions, not models"], t["gateway"]),
        (P(0.5, 9.4, 1.2), "DGX Spark", ["outside the cluster"], None),
        (P(7.0, 9.8, 0.4), "M4 Max", ["agent host · helper inference"], None),
        (g["jetson"], "Jetson Orin Nano", ["edge-AI test box, no fixed role"], None),
        (P(14.0, 14.0, 0.5), "0 · Infrastructure", ["cluster foundations: Talos · Flux ·", "Longhorn · Vault · Harbor · backup"],
         t["cluster"]),
    ]
    right = [
        (tools, "tool collections", ["what an agent can reach"], None),
        (P(tx_, ty_, Z3 - 4), "tools via MCP", ["agents → tool gateway → apps", "and the gateway iMac"], t["door"]),
        (a_ms, "Bookmarks · Moneystar · CRM", ["apps with their own data"], None),
        (ident, "1 · Platform services", ["Keycloak · Temporal · NATS ·", "n8n · shared stores"], t["platform"]),
        (tg, "agentgateway", ["the tool gateway"], t["door"]),
        (cap, "gateway iMac (macOS)", ["MCP concentrator on top,", "app MCP servers below"], t["tower"]),
        (P(31.0, 11.0, 1.5), "node-a (RTX 5090) · node-b · node-c", ["three-node Kubernetes cluster"], None),
        (g["g_in"], "inner router + firewall", ["lab zone: no inbound path"], t["net"]),
        (g["g_out"], "outer router + firewall", ["transfer zone between the two"], t["net"]),
        ((cl[0] - 8, cl[1] - 40), "Internet", ["outbound only: model pulls,", "offsite backup"], t["net"]),
    ]
    sc.callouts("left", GL - 30, left, y0=150, y1=H - 90)
    sc.callouts("right", W - GR + 30, right, y0=150, y1=H - 90)
    legend(sc, 48, H - 34, [
        ("solid", t["inference"], "inference"), ("solid", t["platform"], "platform services"),
        ("solid", t["apps"], "apps and data"), ("solid", t["agents"], "agents and tools"),
        ("solid", t["tower"], "gateway iMac"), ("line", t["inference"], "model functions"),
        ("line", t["door"], "tools via MCP"), ("lock", t["text"], "identity checked (dashed: planned)"),
        ("dline", t["net"], "network boundary"),
    ], gap=20)
    return sc


# =============================================================================== height 0
@fitted(350, 350, top=130, bottom=80)
def build_infra(theme: str, view) -> Scene:
    t = THEMES[theme]
    GL, GR = 350, 350
    W, H = 1720, 1000
    sc = Scene(t, W, H, *view,
               title="local-ai-lab, height 0: infrastructure",
               desc=("Isometric view of the ground floor. One isolated lab network: from the Internet through an outer "
                     "router and firewall into a transfer zone, through an inner router and firewall into the lab "
                     "zone, with no inbound path. In the lab zone, from left to right: the DGX Spark (not a cluster "
                     "node), the M4 Max that hosts the agents, a three-node Kubernetes cluster standing on a plinth "
                     "labelled cluster foundations (Talos Linux, Flux, Cilium, Longhorn, Traefik, Vault with "
                     "external-secrets, Harbor, monitoring, backup), with node-a carrying the RTX 5090 and node-b and "
                     "node-c holding replicated volumes, a Jetson Orin Nano as a free edge-AI test box, and the "
                     "gateway iMac. A dashed arrow leaves the cluster through both firewalls to an offsite object "
                     "store: the backup, outbound only."))
    P = sc.P
    header(sc, "Height 0 · infrastructure",
           "One isolated lab network behind two router and firewall pairs; Kubernetes on a plinth of cluster "
           "foundations, the Spark and two Macs beside it")
    g = ground(sc)
    # details
    sw_ = sc.box("mid", 20.5, 15.0, 0, 3.2, 1.4, 0.6, t["infra"])
    for (bx, by) in [(2.8, 9.4), (9.7, 9.8), (17.2, 14.0), (23.7, 14.0), (35.4, 9.4), (40.2, 7.6), (9.4, 14.0)]:
        sc.line("base", P(22.1, 15.7, 0.04), P(bx, by, 0.04), t["line"], sw=1.5, op=0.8)
    im = sc.box("mid", 34.0, 5.4, 0, 3.6, 3.6, 1.0, t["tower"])
    sc.box("mid", 34.3, 5.7, 1.1, 3.0, 3.0, 0.8, mix(t["tower"], t["shade_light"], 0.12), shadow=False)
    cap = sc.box("mid", 33.9, 5.3, 2.0, 3.8, 3.8, 0.8, mix(t["tower"], t["door"], 0.45), shadow=False)
    sc.box("mid", 7.0, 5.9, 0.7, 5.4, 0.3, 3.0, mix(t["mac"], t["shade_dark"], 0.15), shadow=False)  # laptop lid
    for (x, y) in [(22.0, 8.4), (26.2, 8.4)]:  # disk bays
        for k in range(3):
            sc.line("mid", P(x + 0.5 + k * 0.95, y + 3.4, 1.9), P(x + 1.15 + k * 0.95, y + 3.4, 1.9),
                    mix(t["cluster"], t["shade_light"], 0.5), sw=3)
    # second disk for local backup copies, on the plinth behind node-b
    disk2 = sc.cylinder("mid", 24.8, 4.2, 0.9, 1.0, 1.0, mix(t["cluster"], t["infra"], 0.4))
    # Internet and the offsite store
    cl = P(51.5, 4.0, 0)
    sc.cloud("top", (cl[0], cl[1] - 40), 28, t["net"])
    sc.line("base", (g["g_out"][0] + 8, g["g_out"][1] + 6), (cl[0] - 26, cl[1] - 26), t["net"], sw=2.2)
    b2 = sc.cylinder("top", 51.0, 12.0, 0, 1.5, 1.6, t["gateway"])
    a = P(29.8, 12.2, 1.6)
    m1, m2 = P(40.9, 8.6, 1.6), P(46.3, 8.6, 1.6)
    sc.path("top", f"M{a[0]:.1f},{a[1]:.1f} L{m1[0]:.1f},{m1[1]:.1f} L{m2[0]:.1f},{m2[1]:.1f} L{b2[0] - 20:.1f},{b2[1] + 4:.1f}",
            stroke=t["gateway"], sw=2.4, dash="7 5", marker="arrow")
    left = [
        (P(0.5, 9.4, 1.4), "DGX Spark · GB10, 128 GB unified", ["not a cluster node: one engine,", "pinned memory budgets"], None),
        (P(7.0, 9.8, 0.4), "M4 Max", ["agent host · embedders,", "rerankers, speech"], None),
        (g["jetson"], "Jetson Orin Nano", ["edge-AI test box,", "no fixed role in the cluster"], None),
        (P(14.8, 11.6, 2.6), "node-a · RTX 5090 (32 GB)", ["GPU node · control plane", "power-capped at boot"], t["cluster"]),
        (P(14.0, 14.0, 0.5), "cluster foundations", ["Talos Linux · Flux GitOps · Cilium ·", "Longhorn · Traefik · Vault +",
                                                     "external-secrets · Harbor ·", "monitoring · backup"], t["cluster"]),
        (sw_, "switch · lab LAN", [], None),
    ]
    right = [
        (disk2, "second disk", ["nightly copy of the offsite", "backups and of etcd"], None),
        (P(29.6, 10.0, 2.8), "node-b · node-c", ["storage workers ·", "replicated Longhorn volumes"], t["cluster"]),
        (cap, "gateway iMac (macOS)", ["MCP concentrator +", "app MCP servers"], t["tower"]),
        (g["g_in"], "inner router + firewall", ["lab zone: isolated,", "no inbound path"], t["net"]),
        (g["g_out"], "outer router + firewall", ["transfer zone between", "the two pairs"], t["net"]),
        ((cl[0], cl[1] - 40), "Internet", [], t["net"]),
        (b2, "offsite object store", ["daily volume backups, hourly", "database dumps, a WAL stream;",
                                      "one bucket immutable for 30 days"], t["gateway"]),
    ]
    sc.callouts("left", GL - 30, left, y0=170, y1=H - 80)
    sc.callouts("right", W - GR + 30, right, y0=170, y1=H - 80)
    legend(sc, 48, H - 30, [
        ("solid", t["cluster"], "cluster node"), ("solid", t["gpu"], "GPU"), ("solid", t["spark"], "DGX Spark"),
        ("solid", t["mac"], "M4 Max"), ("solid", t["tower"], "gateway iMac"),
        ("dline", t["gateway"], "backup, outbound only"), ("dline", t["net"], "outer and inner boundary"),
    ])
    return sc


# =============================================================================== height 1, inference
@fitted(380, 390, top=130, bottom=80)
def build_inference(theme: str, view) -> Scene:
    t = THEMES[theme]
    GL, GR = 380, 390
    W, H = 1720, 900
    sc = Scene(t, W, H, *view,
               title="local-ai-lab, height 1: inference",
               desc=("Isometric view of the inference floor. Each engine stands on its box: Glimmer 1.5 under vLLM on "
                     "the DGX Spark, the second model in production, with three dashed outlines beside it for the "
                     "standby models Inkling 2 Mini, Mistral 5 Nano and Qwen3.8 Flash-Next; embedders, rerankers and "
                     "speech on the M4 Max; Qwen4-35B-A3B under vLLM on the RTX 5090 in node-a, the primary model. "
                     "Behind them the model supply, olah and olah-local. In front, across the whole floor, the LLM "
                     "gateway: harness-gateway in front of a LiteLLM proxy that maps functions to boxes. A teal "
                     "riser leaves the gateway upwards: model functions for apps and agents. To the right, as an "
                     "outline only, the platform services wing on the same height."))
    P = sc.P
    header(sc, "Height 1 · inference",
           "Engines stand on their boxes; one gateway turns boxes into functions; apps and agents draw from the riser")
    Z = 0.0
    sc.slab("mid", -0.5, 0.5, Z - 0.8, 21.0, 13.5, 0.8, t["inference"])
    outline(sc, "base", 21.2, 0.5, 29.5, 14.0, Z, t["platform"], dash="8 6", sw=1.8, fill_op=0.06)
    e_sp = sc.box("mid", 0.8, 4.6, Z, 4.6, 4.4, 2.0, t["inference"])
    ghosts = [sc.ghost_box("mid", 0.9 + i * 1.6, 1.4, Z, 1.3, 1.6, 1.0, t["planned"]) for i in range(3)]
    e_mac = sc.box("mid", 7.4, 5.6, Z, 5.2, 3.6, 1.1, mix(t["inference"], t["mac"], 0.4))
    e_rtx = sc.box("mid", 14.6, 4.6, Z, 5.0, 5.0, 2.4, t["inference"])
    olah = sc.box("mid", 8.0, 1.2, Z, 2.6, 2.2, 0.9, mix(t["inference"], t["infra"], 0.5))
    olahl = sc.box("mid", 11.0, 1.2, Z, 2.6, 2.2, 0.9, mix(t["inference"], t["infra"], 0.5))
    lite = sc.box("mid", 0.4, 10.2, Z, 19.0, 1.5, 1.0, t["gateway"])
    hg = sc.box("mid", 0.4, 12.0, Z, 19.0, 1.5, 1.4, mix(t["gateway"], t["shade_dark"], 0.18))
    for (x, tgt) in [(3.1, 9.0), (10.0, 9.2), (17.1, 9.6)]:
        sc.line("mid", P(x, 10.2, 0.6), P(x, tgt, 0.6), t["gateway"], sw=2.4, marker="arrow", op=0.9)
    pipe(sc, "top", [(1.4, 12.8, 1.4), (1.4, 12.8, 8.5)], t["inference"], sw=6, marker="arrow-fn")
    sc.lock("labels", (P(18.4, 12.8, 1.4)[0], P(18.4, 12.8, 1.4)[1] - 14), 8, t["text"], planned=True)
    # llm-d concept arc
    a, b = P(5.4, 6.0, 1.6), P(14.6, 6.4, 2.0)
    sc.path("top", f"M{a[0]:.1f},{a[1]:.1f} Q{(a[0] + b[0]) / 2:.1f},{(a[1] + b[1]) / 2 - 70:.1f} {b[0]:.1f},{b[1]:.1f}",
            stroke=t["planned"], sw=2.2, dash="7 6", marker="arrow")
    left = [
        (P(1.4, 12.8, 8.0), "model functions", ["the riser to apps and agents;", "nothing above names a model"],
         t["inference"]),
        (ghosts[0], "standby, not routed", ["Inkling 2 Mini · Mistral 5 Nano ·", "Qwen3.8 Flash-Next"], t["muted"]),
        (e_sp, "DGX Spark · Glimmer 1.5", ["second model: judge, reviewer,", "auditor, text fallback ·",
                                           "1M tokens per request"], t["inference"]),
        (e_mac, "M4 Max helpers", ["four embedders, two rerankers,", "speech models on demand"], None),
        (P(0.4, 11.6, 0.5), "LiteLLM proxy", ["maps functions to boxes:", "local-main, local-review, local-judge, …"],
         t["gateway"]),
        (P(0.4, 13.5, 0.7), "harness-gateway", ["stream, tool-call and loop guards", "in front of the proxy"], t["gateway"]),
    ]
    right = [
        ((P(10, 6.2, 0)[0], (a[1] + b[1]) / 2 - 36), "llm-d concept", ["prefill on the Spark,", "decode on the RTX (not deployed)"],
         t["muted"]),
        (olahl, "model supply", ["olah: Hugging Face mirror ·", "olah-local: own builds, immutable"], None),
        (e_rtx, "RTX 5090 · Qwen4-35B-A3B", ["primary model: agents, code,", "vision · 860,160 tokens per request"],
         t["inference"]),
        (P(25.4, 7.0, 0), "platform services", ["the sibling on the same height", "(own drawing)"], t["platform"]),
        (P(18.4, 13.0, 1.4), "per-client allowlist", ["planned identity check"], None),
    ]
    sc.callouts("left", GL - 30, left, y0=170, y1=H - 80)
    sc.callouts("right", W - GR + 30, right, y0=170, y1=H - 80)
    legend(sc, 48, H - 30, [
        ("solid", t["inference"], "engine"), ("solid", t["gateway"], "LLM gateway"),
        ("line", t["inference"], "model functions"), ("dashed", t["planned"], "standby or concept"),
        ("lock", t["text"], "identity check (dashed: planned)"),
    ])
    return sc


# =============================================================================== height 1, platform services
@fitted(350, 420, top=130, bottom=80)
def build_platform(theme: str, view) -> Scene:
    t = THEMES[theme]
    GL, GR = 350, 420
    W, H = 1720, 1000
    sc = Scene(t, W, H, *view,
               title="local-ai-lab, height 1: platform services",
               desc=("Isometric view of the platform services wing, the sibling of inference on height 1. On the wing: "
                     "agentgateway as the tool gateway, Keycloak as the one identity provider, Temporal for durable "
                     "execution, a NATS JetStream bus that runs today and is planned as the backbone between agents "
                     "in 2027, n8n for glue automation, tool discovery, and shared stores: Postgres, a vector "
                     "database and an object store. From the tool gateway a bridge leads to the gateway iMac, drawn "
                     "as a tower: the MCP concentrator on top and ten app MCP servers below, one plate each: "
                     "Calendar and Reminders, Mail, Messages, Photos, iCloud Drive, OmniFocus, DEVONthink, a "
                     "bookkeeping bridge, Moneystar and a link feed. Three layers reach a tool: tool gateway, "
                     "concentrator, app server."))
    P = sc.P
    header(sc, "Height 1 · platform services",
           "Services without content of their own, used by apps and agents; the tool path runs gateway → concentrator → app server")
    ZB = 6.0
    for (px, py) in [(0.4, 13.6), (14.6, 13.6), (14.6, 0.4)]:
        sc.line("base", P(px, py, 0), P(px, py, ZB - 0.8), t["cluster"], sw=3.2, op=0.6)
    sc.slab("mid", 0, 0, ZB - 0.8, 15.0, 14.0, 0.8, t["platform"])
    kc = sc.box("mid", 1.0, 1.0, ZB, 3.4, 3.0, 2.0, t["platform"])
    tp = sc.box("mid", 5.4, 1.0, ZB, 3.6, 3.0, 1.6, t["platform"])
    n8 = sc.box("mid", 10.0, 1.0, ZB, 3.0, 3.0, 1.2, t["platform"])
    nats = sc.box("mid", 0.6, 11.6, ZB, 13.8, 1.2, 0.6, mix(t["platform"], t["shade_light"], 0.15))
    sc.ghost_box("mid", 0.3, 11.3, ZB, 14.4, 1.8, 1.0, t["planned"], dash="7 5")
    td = sc.box("mid", 1.0, 5.6, ZB, 3.0, 2.6, 1.0, mix(t["platform"], t["shade_light"], 0.12))
    s1 = sc.cylinder("mid", 2.4, 9.6, ZB, 0.9, 1.3, mix(t["platform"], t["infra"], 0.4))
    s2 = sc.cylinder("mid", 5.0, 9.6, ZB, 0.9, 1.3, mix(t["platform"], t["infra"], 0.4))
    s3 = sc.cylinder("mid", 7.6, 9.6, ZB, 0.9, 1.3, mix(t["platform"], t["infra"], 0.4))
    tg = sc.box("mid", 9.6, 5.4, ZB, 4.4, 4.0, 3.2, t["door"])
    sc.lock("labels", (kc[0], kc[1] - 16), 8, t["text"])
    sc.lock("labels", (tg[0], tg[1] - 18), 8, t["text"])
    # tower + bridge
    ptops, cap = tower(sc, 20.0, 5.4, 4.0, 4.0, ZB + 0.6, plates=10, layer="mid")
    sc.lock("labels", (cap[0], cap[1] - 16), 8, t["text"], planned=True)
    bz = ZB + 1.6
    sc.poly("top", [P(14.0, 6.4, bz), P(19.8, 6.4, bz), P(19.8, 8.4, bz), P(14.0, 8.4, bz)], fill=t["door"], op=0.30,
            stroke=t["door"], sw=1.6)
    sc.line("top", P(14.2, 7.4, bz + 0.05), P(19.6, 7.4, bz + 0.05), t["door"], sw=3.2, marker="arrow-door")
    pipe(sc, "top", [(11.8, 7.4, ZB + 7.0), (11.8, 7.4, ZB + 3.3)], t["door"], sw=6, marker="arrow-door")
    names = ["link feed", "Moneystar", "bookkeeping bridge", "DEVONthink", "OmniFocus", "iCloud Drive", "Photos",
             "Messages", "Mail", "Calendar and Reminders"]
    # plate labels: a tidy column right of the tower, one line per plate (bottom plate first in `ptops`)
    col_x = P(24.3, 5.4, 0)[0] + 110
    for i, (pt, nm) in enumerate(zip(ptops, names)):
        edge = P(23.7, 7.4, 1.3 + (i + 0.5) * ((ZB + 0.6 - 1.4) / 10))
        y = cap[1] + 64 + (len(names) - 1 - i) * 25
        sc.path("labels", f"M{edge[0]:.1f},{edge[1]:.1f} L{col_x - 8:.1f},{y - 5:.1f}", stroke=t["line"], sw=1.0, op=0.8)
        sc.text("labels", (col_x, y), nm, size=14, weight=600, anchor="start", halo=False)
    sc.text("labels", (col_x, cap[1] + 64 + len(names) * 25 + 6), "app MCP servers, one per plate", size=13.5,
            weight=500, anchor="start", color=t["tower"], halo=False)
    left = [
        (kc, "Keycloak", ["one identity provider:", "people, services, agent accounts"], t["platform"]),
        (tp, "Temporal", ["durable execution:", "every chain a workflow"], t["platform"]),
        (td, "tool discovery", ["search over tool descriptions"], None),
        (s1, "shared stores", ["Postgres · vector database ·", "object store"], None),
        (P(0.6, 12.8, ZB + 0.3), "NATS JetStream", ["runs today (registry heartbeats);", "dashed: backbone between",
                                               "agents, planned for 2027"], t["platform"]),
    ]
    right = [
        (P(11.8, 7.4, ZB + 6.8), "tools via MCP", ["every agent enters here"], t["door"]),
        (n8, "n8n", ["glue automation ·", "own single-sign-on hook"], t["platform"]),
        (tg, "agentgateway · the tool gateway", ["MCP federation by path, sessions,", "access log with agent and correlation id"],
         t["door"]),
        (cap, "MCP concentrator (gateway iMac)", ["bundles and proxies the Mac's servers"], t["tower"]),
    ]
    sc.callouts("left", GL - 30, left, y0=170, y1=H - 90)
    sc.callouts("right", W - GR + 30, right, y0=150, y1=cap[1] + 20)
    legend(sc, 48, H - 30, [
        ("solid", t["platform"], "platform service"), ("solid", t["door"], "tool gateway and MCP path"),
        ("solid", t["tower"], "gateway iMac"), ("dashed", t["planned"], "2027 plan"),
        ("lock", t["text"], "identity check (dashed: planned)"),
    ])
    return sc


# =============================================================================== height 2
@fitted(390, 410, top=130, bottom=80)
def build_apps(theme: str, view) -> Scene:
    t = THEMES[theme]
    GL, GR = 390, 410
    W, H = 1720, 980
    sc = Scene(t, W, H, *view,
               title="local-ai-lab, height 2: apps and data",
               desc=("Isometric view of the apps and data floor: applications that own content. dmsLogics, the "
                     "document management system, is the largest block: an electronic case file with case notes "
                     "sits on top of it, four channel blocks stand in front of it (fax, post, e-mail, scans), an "
                     "arrow leads to Twenty CRM, which it keeps in sync, a second arrow leads to the knowledge "
                     "adapters because its documents are a retrieval source, and an orange line from the tool "
                     "gateway ends at its MCP server; "
                     "Bookmarks; Moneystar, a money-management tool built agent-first; the legal-source adapter with "
                     "its unified data model; knowledge adapters and corpora; a file cloud. Small orange tabs mark "
                     "the apps that bring their own MCP server. A teal riser delivers model functions for OCR, "
                     "tagging and embedding; a dotted line from the knowledge adapters to the riser marks knowledge "
                     "injection, which is built but switched off."))
    P = sc.P
    header(sc, "Height 2 · apps and data",
           "Applications that own content and data; agents reach them through the tool gateway, they reach models through the riser")
    A = t["apps"]
    sc.slab("mid", 0, 0, -0.8, 21.0, 13.0, 0.8, A)
    dms = sc.box("mid", 1.0, 1.2, 0, 6.0, 4.6, 2.6, A)
    efile = sc.box("top", 1.6, 1.9, 2.6, 3.4, 3.0, 0.7, mix(A, t["shade_light"], 0.3))
    ch = []
    for i, nm in enumerate(["fax", "post", "e-mail", "scans"]):
        ch.append(sc.box("mid", 1.0 + i * 1.6, 6.4, 0, 1.3, 1.3, 0.8, mix(A, t["shade_light"], 0.2)))
    crm = sc.box("mid", 8.4, 1.2, 0, 3.4, 3.2, 1.4, A)
    sc.line("mid", P(7.0, 2.8, 1.0), P(8.4, 2.8, 1.0), t["line"], sw=2.4, marker="arrow")
    bm = sc.box("mid", 13.2, 1.2, 0, 3.4, 3.2, 1.6, A)
    ms = sc.box("mid", 17.0, 1.2, 0, 3.2, 3.2, 1.9, A)
    lg = sc.box("mid", 8.4, 6.0, 0, 5.0, 3.4, 1.7, A)
    kn = sc.box("mid", 1.0, 9.2, 0, 8.6, 3.0, 1.0, mix(A, t["shade_light"], 0.12))
    fc = sc.box("mid", 15.0, 6.0, 0, 3.6, 3.0, 1.0, mix(A, t["infra"], 0.35))
    # MCP tabs on apps that bring a server
    for (x, y, z) in [(6.2, 1.2, 2.6), (15.8, 1.2, 1.6), (19.4, 1.2, 1.9), (12.6, 6.0, 1.7)]:
        sc.box("top", x, y, z, 0.7, 0.7, 0.35, t["door"], shadow=False)
    pipe(sc, "top", [(12.0, 11.4, -4.0), (12.0, 11.4, 0.4), (9.2, 10.4, 0.4)], t["inference"], sw=6, marker="arrow-fn")
    a, b = P(9.6, 11.6, 1.0), P(12.0, 11.4, -2.0)
    sc.path("top", f"M{a[0]:.1f},{a[1]:.1f} Q{b[0] + 60:.1f},{a[1] + 10:.1f} {b[0] + 4:.1f},{b[1]:.1f}", stroke=t["off"],
            sw=2.4, dash="2 5", marker="arrow")
    pipe(sc, "top", [(4.2, 5.8, 1.9), (4.2, 8.4, 1.9), (4.2, 10.2, 1.05)], mix(A, t["text"], 0.45), sw=4, marker="arrow")
    pipe(sc, "top", [(7.6, 0.3, 7.4), (7.6, 0.3, 3.1), (6.9, 1.4, 3.1)], t["door"], sw=6, marker="arrow-door")
    left = [
        (dms, "dmsLogics", ["document management: every document", "goes through one pipeline (OCR,",
                            "entities, embedding, case rules)"], A),
        (efile, "electronic case file", ["cases, matters, deadlines and", "case notes; documents linked to them"], A),
        (ch[0], "channels", ["fax · post · e-mail · scans:", "one pipeline behind all of them"], None),
        (P(4.2, 8.0, 1.9), "retrieval source", ["every document is embedded:", "semantic and hybrid search, RAG"], A),
        (kn, "knowledge adapters and corpora", ["one read-only contract; every hit", "carries source class and provenance"], A),
        ((a[0] + 6, a[1] + 8), "knowledge injection", ["built, switched off, unmeasured"], t["off"]),
        (P(12.0, 11.4, -3.6), "model functions", ["OCR · tagging · embedding", "from the LLM gateway"], t["inference"]),
    ]
    right = [
        (P(7.6, 0.3, 7.0), "dmsLogics over MCP", ["more than seventy tools: agents search,", "file, annotate and send"], t["door"]),
        (crm, "Twenty CRM", ["kept in sync by dmsLogics: documents", "linked to companies and contacts"], A),
        (bm, "Bookmarks", ["link feed → archive → tags →", "embedding; a dated knowledge source"], A),
        (P(20.2, 2.4, 1.9), "Moneystar", ["money management, agent-first:", "OpenAPI · MCP · command line · headless"], A),
        (fc, "file cloud", ["signed in through Keycloak"], None),
        (P(13.4, 9.0, 1.0), "legal sources", ["unified data model: NeuRIS,", "OpenLegalData, state portals,", "own documents"], A),
    ]
    sc.callouts("left", GL - 30, left, y0=170, y1=H - 80)
    sc.callouts("right", W - GR + 30, right, y0=150, y1=H - 80)
    legend(sc, 48, H - 30, [
        ("solid", A, "application with its own data"), ("solid", t["door"], "brings an MCP server"),
        ("line", t["inference"], "model functions"), ("line", t["door"], "tools via MCP"),
        ("off", t["off"], "built, switched off"),
    ])
    return sc


# =============================================================================== height 3
@fitted(400, 400, top=130, bottom=80)
def build_agents(theme: str, view) -> Scene:
    t = THEMES[theme]
    GL, GR = 400, 400
    W, H = 1720, 980
    sc = Scene(t, W, H, *view,
               title="local-ai-lab, height 3: agents and tools",
               desc=("Isometric view of the top floor in three zones. Agents: Codex, Claude Code, Hermes, Qwen Code "
                     "and Coderplus, hosted on the M4 Max, with a small block for the first multi-user cells in the "
                     "cluster. Memory and context: the agent memory, a local curated context tree (ByteRover); skill "
                     "and tool lookup that loads schemas on demand instead of putting hundreds of tools into "
                     "the prompt; and the lesson store of the developer harness. Tool collections: what an agent can "
                     "reach; one of them, highlighted, is dmsLogics, the document system, which is both a tool "
                     "collection and a retrieval source. Two lines leave the floor downwards: a teal one to the LLM gateway for model functions "
                     "and an orange one to the tool gateway for tools via MCP."))
    P = sc.P
    header(sc, "Height 3 · agents and tools",
           "Who acts, what lands in the prompt, what is reachable: agents → memory and context → tool collections")
    A = t["agents"]
    sc.slab("mid", 0, 0, -0.8, 21.0, 13.0, 0.8, A)
    names = ["Codex", "Claude Code", "Hermes", "Qwen Code", "Coderplus"]
    hs = [1.6, 1.8, 2.6, 1.5, 2.1]
    ag = [sc.box("mid", 1.0 + i * 3.1, 1.2, 0, 2.5, 2.8, hs[i], A) for i in range(5)]
    cells = sc.box("mid", 17.2, 1.2, 0, 2.8, 2.8, 0.9, mix(A, t["cluster"], 0.5))
    sc.lock("labels", (ag[2][0], ag[2][1] - 16), 8, t["text"])
    M = mix(A, t["shade_light"], 0.2)
    outline(sc, "base", 0.6, 5.2, 12.8, 9.2, 0.02, A, dash="6 5", sw=1.6, fill_op=0.07)
    mem = sc.box("mid", 1.0, 5.6, 0, 3.4, 3.2, 1.4, M)
    look = sc.box("mid", 5.0, 5.6, 0, 3.4, 3.2, 1.0, M)
    less = sc.box("mid", 9.0, 5.6, 0, 3.4, 3.2, 1.2, M)
    for i in range(3):
        sc.line("mid", P(2.2 + i * 4.0, 4.0, 0.3), P(2.2 + i * 4.0, 5.5, 0.3), t["line"], sw=2, marker="arrow")
    T = mix(A, t["door"], 0.5)
    tc = [sc.box("mid", 14.0 + (i % 3) * 2.2, 5.6 + (i // 3) * 2.0, 0, 1.7, 1.5, 0.9 if i == 0 else 0.6,
                 t["apps"] if i == 0 else T) for i in range(6)]
    sc.line("mid", P(8.4, 7.2, 0.5), P(13.9, 7.2, 0.5), t["door"], sw=2.4, marker="arrow-door")
    pipe(sc, "top", [(4.0, 11.4, 0.4), (4.0, 11.4, -4.2)], t["inference"], sw=6, marker="arrow-fn")
    pipe(sc, "top", [(17.2, 11.4, 0.4), (17.2, 11.4, -4.2)], t["door"], sw=6, marker="arrow-door")
    left = [
        (ag[0], "agents on the M4 Max", ["Codex · Claude Code · Hermes ·", "Qwen Code · Coderplus;",
                                         "each with profile, skills, model functions"], A),
        (mem, "agent memory", ["a local, curated context tree", "(ByteRover): queried before a turn,",
                               "curated after it"], A),
        (look, "skill and tool lookup", ["three bridge tools instead of", "hundreds of schemas: load on demand"], A),
        (P(4.0, 11.4, -3.8), "model functions", ["to the LLM gateway"], t["inference"]),
    ]
    right = [
        (ag[2], "Hermes", ["the general-purpose agent,", "own fork with a carry-patch line"], A),
        (ag[4], "Coderplus", ["the developer harness:", "hard gates, fresh-context auditor"], A),
        (cells, "first multi-user cells", ["in the cluster: one specialist", "acting for one user"], None),
        (less, "lesson store", ["Coderplus: pinned lessons plus", "the best matches in every prompt"], A),
        (tc[2], "tool collections", ["what an agent can reach,", "one collection per path"], t["door"]),
        (tc[0], "dmsLogics", ["the document system as a tool", "collection and a retrieval source"], t["apps"]),
        (P(17.2, 11.4, -3.8), "tools via MCP", ["to the tool gateway"], t["door"]),
    ]
    sc.callouts("left", GL - 30, left, y0=170, y1=H - 80)
    sc.callouts("right", W - GR + 30, right, y0=150, y1=H - 80)
    legend(sc, 48, H - 30, [
        ("solid", A, "agent"), ("solid", M, "memory and context"), ("solid", T, "tool collections"),
        ("line", t["inference"], "model functions"), ("line", t["door"], "tools via MCP"),
        ("lock", t["text"], "profile selected by identity"),
    ])
    return sc


SCENES = {
    "stack-overview": build_overview,
    "level-0-infrastructure": build_infra,
    "level-1-inference": build_inference,
    "level-1-platform-services": build_platform,
    "level-2-apps-and-data": build_apps,
    "level-3-agents-and-tools": build_agents,
}
