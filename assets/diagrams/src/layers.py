"""Per-level diagrams: ground floor (infrastructure), level 1 (inference), level 2 (agentic)."""

from __future__ import annotations

from iso import THEMES, Scene, mix
from build import header, legend, network_ground, rect_outline, level_badge, tower

F1, F2 = 17, 15


def callout(sc: Scene, target, at, title, sub=None, color=None, anchor="start", elbow=True, tsize=F1):
    """Label with an underline shelf; the leader runs from the target to the nearer end of the shelf.

    sub may be a string or a list of strings (one per line)."""
    t = sc.t
    color = color or t["text"]
    subs = [sub] if isinstance(sub, str) else list(sub or [])
    lx, ly = at
    sc.text("labels", (lx, ly), title, size=tsize, weight=750, anchor=anchor, color=color)
    for i, ln in enumerate(subs):
        sc.text("labels", (lx, ly + tsize + 4 + i * 19), ln, size=F2, weight=500, anchor=anchor, color=t["muted"])
    width = max([len(title) * tsize * 0.56] + [len(x) * F2 * 0.5 for x in subs])
    shelf_y = ly + (tsize + 4 + (len(subs) - 1) * 19 if subs else 0) + 9
    x0, x1 = (lx, lx + width) if anchor == "start" else (lx - width, lx)
    tx, ty = target
    near = x0 if abs(tx - x0) < abs(tx - x1) else x1
    sc.line("labels", (x0, shelf_y), (x1, shelf_y), t["line"], sw=1.2, op=0.7)
    sc.path("labels", f"M{tx:.1f},{ty:.1f} L{near:.1f},{shelf_y:.1f}", stroke=t["line"], sw=1.3, op=0.9)
    sc.add("labels", f'<circle cx="{tx:.1f}" cy="{ty:.1f}" r="3" fill="{t["line"]}"/>')


# =============================================================================== ground floor
def build_infra(theme: str) -> str:
    t = THEMES[theme]
    W, H = 1600, 1060
    sc = Scene(t, W, H, s=22, ox=560, oy=420,
               title="local-ai-lab, ground floor: infrastructure",
               desc=("Isometric view of the lab's ground floor. Everything sits in one isolated network: from the "
                     "Internet through an outer router and firewall into a transfer zone, through an inner router and "
                     "firewall into the lab zone. In the lab zone a Kubernetes cluster (Talos Linux, Flux GitOps, "
                     "Longhorn, Traefik, external-secrets) with three nodes: node-a with the RTX 5090 as GPU node and "
                     "control plane, node-b and node-c as storage workers. Beside the cluster, on the same switch: the "
                     "DGX Spark (not a cluster node, explicit memory budgets), the M4 Max Mac as agent host and helper "
                     "inference box, and the gateway iMac that hosts the MCP concentrator and the app MCP servers."))
    P = sc.P
    header(sc, "Ground floor · infrastructure",
           "One isolated lab network behind two router and firewall pairs; Kubernetes for the services, the Spark "
           "and two Macs beside it")

    network_ground(sc, -2, -2, 31, 16.5, inset=1.7)
    # gates + internet
    cl = P(37.5, -1.0, 0)
    sc.cloud("top", (cl[0], cl[1] - 50), 34, t["net"], "Internet")
    g1 = sc.box("mid", 29.8, 0.2, 0, 1.4, 2.0, 1.5, mix(t["net"], t["infra"], 0.55))
    g2 = sc.box("mid", 28.1, 5.2, 0, 1.4, 2.0, 1.5, mix(t["net"], t["infra"], 0.55))
    sc.shield("top", (g1[0], g1[1] - 8), 13, t["net"])
    sc.shield("top", (g2[0], g2[1] - 8), 13, t["net"])
    sc.path("base", f"M{cl[0] - 34:.1f},{cl[1] - 32:.1f} L{g1[0]:.1f},{g1[1] + 8:.1f}", stroke=t["net"], sw=2.4)
    sc.path("base", f"M{g1[0]:.1f},{g1[1] + 10:.1f} L{g2[0]:.1f},{g2[1] + 10:.1f}", stroke=t["net"], sw=2.4)

    # switch + LAN
    swc = sc.box("mid", 21.6, 9.6, 0, 3.2, 1.6, 0.8, t["infra"])
    hub = (23.2, 10.4)
    for (bx, by) in [(6.5, 11.6), (11.5, 11.4), (11.5, 4.4), (19.5, 4.0), (20.6, 11.2), (24.0, 5.4), (28.1, 6.6)]:
        sc.line("base", P(hub[0], hub[1], 0.04), P(bx, by, 0.04), t["line"], sw=1.6, op=0.8)

    # cluster
    rect_outline(sc, "base", 0.5, 0.5, 13.2, 15.2, 0.02, t["cluster"], dash="8 5", sw=2, fill_op=0.08)
    na = sc.box("mid", 1.5, 9.0, 0, 5.0, 5.2, 3.6, t["cluster"])
    gpu = sc.box("mid", 2.6, 10.2, 3.6, 2.8, 2.6, 0.5, t["gpu"], shadow=False)
    for i in range(4):  # cooling fins
        sc.line("mid", P(2.9 + i * 0.6, 12.8, 4.1), P(2.9 + i * 0.6, 12.8, 3.65), mix(t["gpu"], t["shade_dark"], 0.4), sw=1.4)
    nc = sc.box("mid", 8.2, 2.4, 0, 3.6, 3.6, 2.8, t["cluster"])
    nb = sc.box("mid", 8.2, 9.6, 0, 3.6, 3.6, 2.8, t["cluster"])
    for (x, y) in [(8.2, 2.4), (8.2, 9.6)]:  # disk bays on the front face
        for k in range(3):
            a = P(x + 0.6 + k * 1.0, y + 3.6, 1.0)
            b = P(x + 1.3 + k * 1.0, y + 3.6, 1.0)
            sc.line("mid", a, b, mix(t["cluster"], t["shade_light"], 0.45), sw=3)
    # spark
    sp = sc.box("mid", 15.2, 2.0, 0, 4.4, 4.2, 2.4, t["spark"])
    # M4 Max laptop: base + lid
    mac = sc.box("mid", 15.4, 10.0, 0, 5.2, 3.4, 0.5, t["mac"])
    sc.box("mid", 15.4, 9.7, 0.5, 5.2, 0.3, 3.0, mix(t["mac"], t["shade_dark"], 0.15), shadow=False)
    # gateway iMac with its tower stub
    im = sc.box("mid", 22.6, 3.4, 0, 3.0, 3.0, 1.0, t["tower"])
    sc.box("mid", 22.85, 3.65, 1.1, 2.5, 2.5, 0.9, mix(t["tower"], t["shade_light"], 0.12), shadow=False)
    sc.box("mid", 22.85, 3.65, 2.1, 2.5, 2.5, 0.9, mix(t["tower"], t["shade_light"], 0.16), shadow=False)
    cap = sc.box("mid", 22.5, 3.3, 3.1, 3.2, 3.2, 0.9, mix(t["tower"], t["door"], 0.4), shadow=False)

    # labels
    callout(sc, (na[0] - 40, na[1] + 20), (60, 640), "node-a · RTX 5090 (32 GB)", "GPU node · Kubernetes control plane",
            anchor="start")
    callout(sc, (nb[0] - 20, nb[1] + 40), (300, 870), "node-b · node-c", "storage workers · replicated Longhorn volumes")
    callout(sc, P(0.5, 6.0, 0), (60, 420), "Kubernetes cluster", "Talos Linux · Flux GitOps · Longhorn",
            color=t["cluster"])
    sc.text("labels", (60, 462), "Traefik · external-secrets", size=F2, weight=500, anchor="start", color=t["muted"])
    callout(sc, (sp[0] + 10, sp[1] - 10), (sp[0] + 40, 250), "DGX Spark · GB10, 128 GB",
            "not a node: pinned memory budgets", anchor="start")
    callout(sc, (mac[0] + 30, mac[1] + 20), (mac[0] + 80, 900), "M4 Max Mac",
            "agent host · embedders, rerankers, speech", anchor="start")
    callout(sc, (cap[0] + 20, cap[1] - 6), (cap[0] + 60, 330), "gateway iMac (macOS)",
            "MCP concentrator + app MCP servers", color=t["tower"])
    sc.text("labels", (swc[0], swc[1] + 34), "switch · lab LAN", size=F2, weight=650, color=t["muted"])
    sc.text("labels", (g1[0] + 30, g1[1] - 44), "router + firewall · outer", size=F2, weight=750, color=t["net"],
            anchor="start")
    sc.text("labels", (g2[0] + 30, g2[1] + 34), "router + firewall · inner", size=F2, weight=750, color=t["net"],
            anchor="start")
    tz = P(31, 11.0, 0)
    sc.text("labels", (tz[0] + 16, tz[1] + 4), "transfer zone", size=F2, weight=700, color=t["net"], anchor="start")
    sc.text("labels", (60, 770), "lab zone · isolated, no inbound path", size=F2, weight=750, color=t["net"],
            anchor="start")
    legend(sc, 48, H - 30, [
        ("solid", t["cluster"], "cluster node"),
        ("solid", t["gpu"], "GPU"),
        ("solid", t["spark"], "DGX Spark"),
        ("solid", t["mac"], "M4 Max"),
        ("solid", t["tower"], "gateway iMac"),
        ("dline", t["net"], "outer and inner boundary"),
    ])
    return sc.svg()


# =============================================================================== level 1
def build_inference(theme: str) -> str:
    t = THEMES[theme]
    W, H = 1600, 1010
    sc = Scene(t, W, H, s=20, ox=600, oy=560,
               title="local-ai-lab, level 1: inference",
               desc=("Isometric view of the inference level, standing on the hardware of the ground floor. Qwen4-35B-A3B "
                     "in our own NVFP4 build runs under vLLM on the RTX 5090 in node-a; the DGX Spark carries a rotating "
                     "second model (Inkling 2 Mini, Mistral 5 Nano, Glimmer 1.5) under SGLang or vLLM; the M4 Max runs "
                     "embedders, rerankers and speech models on demand; olah and olah-local supply model files. On top, "
                     "LiteLLM maps functions such as local-main, local-review and local-judge to boxes, and "
                     "harness-gateway adds stream, tool-call and loop guards. Drawn dashed: an llm-d pilot, a vision "
                     "only, with prefill on the Spark and decode on the RTX, extensible to further GPUs."))
    P = sc.P
    header(sc, "Level 1 · inference",
           "Engines bolted onto the cluster's hardware; one gateway turns boxes into functions")
    Z1, TH = 9.0, 0.9
    # ghost ground hardware
    gh = t["planned"]
    for (x, y, w, d, h) in [(1.5, 9.0, 5.0, 5.0, 3.0), (8.2, 9.6, 3.6, 3.4, 2.4), (8.2, 2.6, 3.6, 3.4, 2.4),
                            (15.2, 2.4, 4.4, 4.0, 2.2), (15.4, 10.0, 5.2, 3.4, 0.6)]:
        sc.ghost_box("base", x, y, 0, w, d, h, gh, dash="4 4", sw=1.2, fill_op=0.05)
    for (px, py, z0, pc) in [(1.9, 13.6, 3.0, t["gpu"]), (6.1, 13.6, 3.0, t["gpu"]), (6.1, 9.4, 3.0, t["gpu"]),
                             (8.6, 12.6, 2.4, t["cluster"]), (11.4, 12.6, 2.4, t["cluster"]),
                             (15.6, 6.0, 2.2, t["spark"]), (19.2, 6.0, 2.2, t["spark"]), (19.2, 2.8, 2.2, t["spark"]),
                             (15.8, 13.0, 0.6, t["mac"]), (20.2, 13.0, 0.6, t["mac"])]:
        sc.line("base", P(px, py, z0), P(px, py, Z1), pc, sw=3.6, op=0.75)
    sc.text("labels", (P(1.5, 14.0, 0)[0] - 18, P(1.5, 14.0, 0)[1] + 4), "node-a · RTX 5090", size=F2, weight=650,
            color=t["muted"], anchor="end")
    sc.text("labels", (P(20.6, 13.4, 0)[0] + 16, P(20.6, 13.4, 0)[1] + 8), "M4 Max", size=F2, weight=650,
            color=t["muted"], anchor="start")
    sc.text("labels", (P(19.6, 6.4, 0)[0] + 16, P(19.6, 6.4, 0)[1] + 8), "DGX Spark", size=F2, weight=650,
            color=t["muted"], anchor="start")

    sc.slab("mid", -1.0, -1.0, Z1, 23.0, 16.5, TH, t["inference"])
    z1 = Z1 + TH
    # gateway bands at the back
    ll = sc.box("mid", 0.5, 0.2, z1, 21.0, 1.9, 1.3, t["gateway"])
    hg = sc.box("mid", 0.5, 0.2, z1 + 1.3, 21.0, 1.9, 1.0, mix(t["gateway"], t["agentic"], 0.35), shadow=False)
    # engines
    e_sp = sc.box("mid", 15.2, 3.0, z1, 4.4, 3.6, 1.8, t["inference"])
    gpu_more = sc.ghost_box("mid", 8.2, 4.6, z1 + 0.02, 3.6, 2.8, 1.6, gh, dash="7 5", sw=1.6, fill_op=0.06)
    c1 = sc.cylinder("mid", 9.2, 11.4, z1, 1.0, 1.4, mix(t["inference"], t["infra"], 0.5))
    c2 = sc.cylinder("mid", 10.9, 11.4, z1, 1.0, 1.4, mix(t["inference"], t["infra"], 0.65))
    e_rtx = sc.box("mid", 1.5, 9.0, z1, 5.0, 5.0, 2.2, t["inference"])
    m_emb = sc.box("mid", 15.4, 10.0, z1, 1.6, 3.2, 1.3, mix(t["inference"], t["mac"], 0.3))
    m_rr = sc.box("mid", 17.2, 10.0, z1, 1.6, 3.2, 1.1, mix(t["inference"], t["mac"], 0.4))
    m_sp = sc.box("mid", 19.0, 10.0, z1, 1.6, 3.2, 0.9, mix(t["inference"], t["mac"], 0.5))
    # llm-d pilot
    a, b = P(15.2, 6.4, z1 + 1.2), P(6.5, 10.8, z1 + 1.6)
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 26
    sc.path("top", f"M{a[0]:.1f},{a[1]:.1f} Q{mx:.1f},{my:.1f} {b[0]:.1f},{b[1]:.1f}", stroke=gh, sw=2.6,
            dash="8 6", marker="arrow")
    # face labels on the bands
    sc.face_text("labels", P(1.2, 2.1, z1 + 0.28), "LITELLM · FUNCTIONS, NOT MODELS", 13, "#ffffff", axis="x",
                 weight=750, letter="0.8")
    sc.face_text("labels", P(1.2, 2.1, z1 + 1.52), "HARNESS-GATEWAY · GUARDS", 13, "#ffffff", axis="x",
                 weight=750, letter="0.8")

    # labels
    L = lambda xy, txt, **kw: sc.text("labels", xy, txt, **kw)  # noqa: E731
    L((e_rtx[0], e_rtx[1] - 4), "RTX: Qwen4-35B-A3B", size=F1, weight=800, bg=True)
    L((e_rtx[0], e_rtx[1] + 16), "NVFP4 · vLLM", size=F2, weight=650, bg=True)
    L((e_sp[0], e_sp[1] + 14), "Spark", size=F1, weight=800, bg=True)
    L((e_sp[0], e_sp[1] + 34), "Glimmer · Mistral · Inkling", size=F2, weight=650, bg=True)
    L(((c1[0] + c2[0]) / 2 + 14, c1[1] + 60), "olah · olah-local", size=F2, weight=700)
    L((gpu_more[0], gpu_more[1] - 2), "more GPUs?", size=F2, weight=650, color=t["muted"])
    callout(sc, (mx, my + 14), (60, 236), "llm-d pilot · a vision",
            ["prefill on the Spark → decode on the RTX,", "more GPUs later"], color=t["muted"], anchor="start")
    callout(sc, (m_emb[0], m_emb[1] - 6), (P(23, 10, z1)[0] + 40, P(23, 10, z1)[1] - 40), "Mac helpers",
            "4 embedders · 2 rerankers · speech on demand", anchor="start")
    callout(sc, (e_sp[0] + 40, e_sp[1] - 16), (P(23, 0, z1)[0] + 40, P(23, 0, z1)[1] - 40),
            "rotating slot on the Spark", ["Inkling 2 Mini · Mistral 5 Nano · Glimmer 1.5", "SGLang / vLLM"],
            anchor="start")
    callout(sc, P(1.5, 12.0, z1 + 1.0), (60, 470), "base model on the RTX",
            "860k tokens per request · vision · own build", anchor="start")
    callout(sc, (c1[0] - 14, c1[1] + 30), (60, 760), "model supply",
            "olah: HF cache · olah-local: own builds, checksummed", anchor="start")
    # function map panel
    px, py = 1100, 150
    rows = [("local-main · local-code", "RTX · Qwen4", t["inference"]),
            ("local-review · local-judge", "Spark · rotating slot", t["inference"]),
            ("embed · rerank", "Mac helpers", mix(t["inference"], t["mac"], 0.35)),
            ("box being swapped", "honest 503, no stand-in", t["net"])]
    sc.text("labels", (px, py), "functions → boxes", size=F1, weight=800, anchor="start", halo=False)
    for i, (f, box, c) in enumerate(rows):
        y = py + 32 + i * 30
        sc.add("labels", f'<rect x="{px}" y="{y - 14}" width="8" height="18" rx="2" fill="{c}"/>')
        sc.text("labels", (px + 18, y), f, size=F2, weight=650, anchor="start", halo=False, family=None)
        sc.text("labels", (px + 260, y), box, size=F2, weight=500, anchor="start", color=t["muted"], halo=False)
    legend(sc, 48, H - 30, [
        ("solid", t["inference"], "engine"),
        ("solid", t["gateway"], "LLM gateway"),
        ("dashed", gh, "dashed: llm-d pilot, a vision"),
        ("dline", gh, "ground-floor hardware"),
    ])
    return sc.svg()


# =============================================================================== level 2
def build_agentic(theme: str) -> str:
    t = THEMES[theme]
    W, H = 1600, 1060
    A = t["agentic"]
    sc = Scene(t, W, H, s=20, ox=600, oy=520,
               title="local-ai-lab, level 2: agentic",
               desc=("Isometric view of the agentic level with the gateway iMac as a tower beside it. agentgateway is the "
                     "only door for all agents. The agents (Codex, Claude Code, Hermes, Qwen Code, Coderplus) run on the "
                     "M4 Max Mac and call the inference functions of level 1. Cluster applications on the level: Temporal "
                     "flows, dmsLogics with post, fax and scan channels (e-mail in development), a synchronized Twenty CRM, n8n with an "
                     "own single sign-on hook, Keycloak, bookmarks, knowledge adapters, the legal-source adapter with a "
                     "unified data model (NeuRIS, OpenLegalData, state portals, own documents), and cluster MCP servers. "
                     "NATS is drawn dashed as the 2027 inter-agent backbone. A bridge joins agentgateway to the MCP "
                     "concentrator on top of the gateway iMac; below it the app MCP servers: Calendar and Reminders, "
                     "Mail, Messages, Photos, iCloud Drive, OmniFocus, DEVONthink, bookkeeping, link feed."))
    P = sc.P
    header(sc, "Level 2 · agentic",
           "One door for every agent; the cluster's applications on the level, the gateway iMac as a tower beside it")
    Z, TH = 12.0, 0.9
    gh = t["planned"]
    for zz, c in [(0.0, t["cluster"]), (6.0, t["inference"])]:
        rect_outline(sc, "base", -1.0, -1.0, 22.0, 15.5, zz, c, dash="5 6", sw=1.2, fill_op=0.04)
    sc.text("labels", (P(22, 15.5, 6.0)[0] + 14, P(22, 15.5, 6.0)[1] + 4), "level 1 · inference", size=F2,
            weight=650, color=t["inference"], anchor="start")
    sc.text("labels", (P(22, 15.5, 0)[0] + 14, P(22, 15.5, 0)[1] + 4), "ground · infrastructure", size=F2,
            weight=650, color=t["cluster"], anchor="start")

    sc.slab("mid", -1.0, -1.0, Z, 23.0, 16.5, TH, A)
    z = Z + TH
    blk = {}
    spec = [
        ("temporal", 0.5, 0.5, 4.6, 3.0, 1.8, A),
        ("dms", 5.9, 0.5, 4.6, 3.0, 2.5, A),
        ("crm", 11.3, 0.5, 3.0, 3.0, 1.4, A),
        ("kc", 15.1, 0.5, 3.0, 3.0, 1.6, A),
        ("n8n", 18.9, 0.5, 2.6, 3.0, 1.3, A),
        ("legal", 0.5, 5.0, 4.6, 3.4, 1.9, A),
        ("know", 5.9, 5.0, 4.6, 3.4, 1.4, A),
        ("bm", 0.5, 10.0, 4.6, 3.0, 1.2, A),
        ("mcp", 5.9, 10.0, 4.6, 3.0, 1.3, mix(A, t["shade_light"], 0.08)),
    ]
    for k, x, y, w, d, h, c in spec:
        blk[k] = sc.box("top", x, y, z, w, d, h, c)
    door = sc.box("top", 12.4, 4.6, z, 5.2, 3.8, 3.2, t["door"])
    host = sc.box("top", 11.6, 9.8, z, 9.6, 3.6, 1.0, mix(A, t["mac"], 0.3))
    for i in range(5):
        sc.box("top", 12.0 + i * 1.86, 10.4, z + 1.0, 1.4, 2.4, 0.9 + (0.5 if i == 2 else 0), mix(A, t["mac"], 0.15),
               shadow=False)
    sc.ghost_box("top", 0.3, 14.0, z + 0.02, 21.4, 1.1, 0.5, gh, dash="8 6", sw=1.8, fill_op=0.07)
    sc.line("top", P(5.1, 2.0, z + 1.0), P(5.8, 2.0, z + 1.0), t["line"], sw=2, marker="arrow")
    sc.line("top", P(10.5, 2.0, z + 1.0), P(11.2, 2.0, z + 1.0), t["line"], sw=2, marker="arrow")
    for (x2, y2) in [(10.5, 6.7), (10.5, 11.5), (8.2, 3.5)]:
        sc.line("top", P(12.4, 6.5, z + 0.8), P(x2, y2, z + 0.8), t["door"], sw=1.8, marker="arrow-door", op=0.85)
    sc.line("top", P(15.0, 9.8, z + 0.9), P(15.0, 8.5, z + 0.9), t["door"], sw=2.2, marker="arrow-door")
    sc.line("top", P(20.0, 13.4, z), P(20.0, 13.4, 6.0 + 0.2), t["inference"], sw=2.2, dash="4 5", marker="arrow")

    tx, ty, tw, td = 27.0, 4.0, 4.2, 4.0
    base, ptops, cap = tower(sc, tx, ty, tw, td, z - 0.3, plates=9)
    bx0, bx1, zb = 17.0, tx - 0.25, z + 1.5
    sc.poly("top", [P(bx0, 5.4, zb), P(bx1, 5.4, zb), P(bx1, 7.6, zb), P(bx0, 7.6, zb)],
            fill=t["door"], op=0.28, stroke=t["door"], sw=1.6)
    for xx in range(int(bx0) + 2, int(bx1), 2):
        sc.line("top", P(xx, 5.4, zb), P(xx, 5.4, zb - 0.7), t["door"], sw=1.2, op=0.6)
    sc.line("top", P(bx0 + 0.4, 6.5, zb + 0.05), P(bx1 - 0.3, 6.5, zb + 0.05), t["door"], sw=3, marker="arrow-door")

    # labels
    L = lambda xy, txt, **kw: sc.text("labels", xy, txt, **kw)  # noqa: E731
    L((door[0] + 10, door[1] - 8), "agentgateway", size=20, weight=800, bg=True)
    L((door[0] + 10, door[1] + 14), "the only door", size=F2, weight=650, color=t["muted"], bg=True)
    L((blk["know"][0] - 34, blk["know"][1] + 8), "knowledge", size=F1, weight=800, bg=True)
    L((blk["know"][0] - 34, blk["know"][1] + 26), "adapters", size=F2, weight=650, color=t["muted"], bg=True)
    br = P((bx0 + bx1) / 2, 5.4, zb)
    L((br[0] + 4, br[1] - 18), "bridge · MCP", size=F1, weight=800, color=t["door"])

    def left(k, title, sub, dy=0):
        bx, by = blk[k]
        lp = P(spec_xy[k][0], spec_xy[k][1] + spec_xy[k][2], z + 0.6)
        callout(sc, lp, (40, by + dy), title, sub, color=A, elbow=False)

    spec_xy = {k: (x, y, d) for k, x, y, w, d, h, c in spec}
    left("temporal", "Temporal", "durable flows, the document pipeline", dy=-12)
    left("legal", "legal sources · unified data model",
         ["NeuRIS · OpenLegalData · state portals ·", "own documents · ECLI identifiers"], dy=4)
    left("bm", "bookmarks", "link feed, archive, tags", dy=34)
    callout(sc, (blk["dms"][0], blk["dms"][1] - 10), (blk["dms"][0] - 30, 168), "dmsLogics",
            "post · fax · scans; e-mail in development", color=A, anchor="end")
    callout(sc, (blk["crm"][0], blk["crm"][1] - 8), (blk["crm"][0] + 30, 168), "Twenty CRM", "kept in sync",
            color=A, anchor="start")
    callout(sc, (blk["kc"][0], blk["kc"][1] - 8), (blk["kc"][0] + 70, 228), "Keycloak", "one identity provider",
            color=A, anchor="start")
    callout(sc, (blk["n8n"][0], blk["n8n"][1] - 6), (blk["n8n"][0] + 80, 292), "n8n", "glue · own SSO hook",
            color=A, anchor="start")
    callout(sc, (blk["mcp"][0] - 30, blk["mcp"][1] + 26), (blk["mcp"][0] - 120, blk["mcp"][1] + 120),
            "cluster MCP servers", "glossary · tool discovery · geo · FPGA", color=A, anchor="end")
    callout(sc, (host[0] - 60, host[1] + 30), (host[0] - 140, host[1] + 150), "agents on the M4 Max",
            "Codex · Claude Code · Hermes · Qwen Code · Coderplus", color=t["text"], anchor="end")
    ia = P(20.0, 13.4, 8.6)
    L((ia[0] + 12, ia[1] + 10), "calls level 1", size=F2, weight=700, color=t["inference"], anchor="start")
    pn = P(6.0, 15.1, z)
    L((pn[0] - 10, pn[1] + 30), "NATS · 2027 backbone", size=F2, weight=750, color=t["muted"], anchor="middle")
    # tower labels
    tt = P(tx + tw + 0.25, ty - 0.25, z + 1.3)
    L((tt[0] + 18, tt[1] - 22), "gateway iMac (macOS)", size=20, weight=800, anchor="start", color=t["tower"])
    L((tt[0] + 18, tt[1] - 2), "MCP concentrator: bundles and proxies", size=F2, weight=600, anchor="start",
      color=t["muted"])
    apps = ["Calendar & Reminders", "Mail", "Messages", "Photos", "iCloud Drive", "OmniFocus", "DEVONthink",
            "bookkeeping", "link feed"]
    px = P(tx + tw - 0.35, ty + 0.35, 0)[0]
    for i, name in enumerate(apps):
        top = ptops[i]
        y = top[1] + 36
        sc.line("labels", (px + 4, y - 4), (px + 30, y - 4), t["line"], sw=1.1, op=0.8)
        L((px + 36, y + 1), name, size=F2, weight=600, anchor="start")
    bp = P(tx + tw / 2, ty + td, 0)
    L((bp[0] - 20, bp[1] + 40), "app MCP servers, one per app", size=F2, weight=700, color=t["tower"])
    legend(sc, 48, H - 30, [
        ("solid", A, "cluster application"),
        ("solid", t["door"], "agentgateway and MCP paths"),
        ("solid", t["tower"], "gateway iMac"),
        ("dashed", gh, "dashed: 2027 plan"),
    ])
    return sc.svg()
