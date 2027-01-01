"""Flat figures: flow diagrams, timelines and measurement charts.

Every number drawn here is quoted from a dated chapter in notebook/; the page that embeds a figure names it.
Marks follow one set of rules: thin bars from a single baseline, one value label per bar in the text colour,
a legend whenever there is more than one series, and no second axis.
"""

from __future__ import annotations

from iso import THEMES, Scene, mix, text_width

# categorical slots (light, dark), fixed order: blue, orange, aqua; validated on both surfaces
SERIES = {"light": ["#257de0", "#f47230", "#00b894", "#6a4ce2"], "dark": ["#338ced", "#e76624", "#00a888", "#9887ef"]}
NEUTRAL = {"light": "#9aa4af", "dark": "#6e7b88"}
GRID = {"light": "#d5dce5", "dark": "#243040"}


class Fig(Scene):
    def __init__(self, theme: str, w: int, h: int, title: str, desc: str, head: str, sub: str):
        super().__init__(THEMES[theme], w, h, 1.0, 0.0, 0.0, title, desc)
        self.mode = theme
        self.c = SERIES[theme]
        self.neutral = NEUTRAL[theme]
        self.grid = GRID[theme]
        self.text("labels", (40, 50), head, size=24, weight=750, anchor="start", halo=False)
        self.text("labels", (40, 76), sub, size=14.5, weight=450, anchor="start", color=self.t["muted"], halo=False)

    # primitives
    def rect(self, x, y, w, h, fill, rx=6, stroke=None, sw=1.2, dash=None, op=1.0, layer="mid"):
        st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(layer, f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}" '
                        f'fill-opacity="{op:.2f}"{st}{d}/>')

    def bar_h(self, x, y, w, h, fill):
        """Horizontal bar: square at the baseline (left), 4px rounded at the data end."""
        w = max(w, 5)
        r = min(4, h / 2, w / 2)
        self.add("mid", f'<path d="M{x:.1f},{y:.1f} h{w - r:.1f} a{r},{r} 0 0 1 {r},{r} v{h - 2 * r:.1f} a{r},{r} 0 0 1 '
                        f'{-r},{r} h{-(w - r):.1f} z" fill="{fill}"/>')

    def bar_v(self, x, y0, w, h, fill):
        h = max(h, 5)
        r = min(4, w / 2, h / 2)
        self.add("mid", f'<path d="M{x:.1f},{y0:.1f} v{-(h - r):.1f} a{r},{r} 0 0 1 {r},{-r} h{w - 2 * r:.1f} a{r},{r} 0 0 1 '
                        f'{r},{r} v{h - r:.1f} z" fill="{fill}"/>')

    def t_(self, xy, txt, size=14, weight=500, anchor="start", color=None, muted=False):
        self.text("labels", xy, txt, size=size, weight=weight, anchor=anchor,
                  color=color or (self.t["muted"] if muted else self.t["text"]), halo=False)

    def arrow(self, a, b, color=None, sw=2.0, dash=None, marker="arrow"):
        self.line("top", a, b, color or self.t["line"], sw=sw, dash=dash, marker=marker)

    def node(self, x, y, w, h, title, subs=(), color=None, dashed=False, tsize=15):
        """A labelled box for flow diagrams; text is measured, the lint reports anything that does not fit."""
        color = color or self.t["infra"]
        fill = mix(self.t["halo"], color, 0.16 if self.mode == "light" else 0.30)
        self.rect(x, y, w, h, fill, rx=10, stroke=color, sw=1.8, dash="6 4" if dashed else None)
        n = len(subs)
        ty = y + h / 2 - (n * 17) / 2 + 5
        self.t_((x + w / 2, ty), title, size=tsize, weight=750, anchor="middle")
        for i, s in enumerate(subs):
            self.t_((x + w / 2, ty + 19 + i * 17), s, size=12.5, anchor="middle", muted=True)
        for s in (title,) + tuple(subs):
            if text_width(s, tsize if s == title else 12.5, 750 if s == title else 500) > w - 12:
                self.texts.append((-100, -100, -90, -90, f"does not fit its box: {s}"))

    def legend_row(self, x, y, items):
        cx = x
        for color, txt in items:
            self.rect(cx, y - 10, 14, 12, color, rx=3, layer="labels")
            self.t_((cx + 21, y), txt, size=13, muted=True)
            cx += 21 + text_width(txt, 13) + 24

    def hbars(self, x, y, label_w, plot_w, rows, vmax, fmt, color=None, bar_h=18, gap=14, title=None, unit=None,
              highlight=None):
        """rows: (label, value[, colour index]); one value label per bar, at the tip."""
        if title:
            self.t_((x, y - 14), title, size=14, weight=700)
        self.line("base", (x + label_w, y - 4), (x + label_w, y + len(rows) * (bar_h + gap) - gap + 4), self.grid, sw=1)
        for i, row in enumerate(rows):
            lab, val = row[0], row[1]
            col = self.c[row[2]] if len(row) > 2 and row[2] is not None else (color or self.c[0])
            if len(row) > 2 and row[2] == -1:
                col = self.neutral
            yy = y + i * (bar_h + gap)
            bold = highlight is not None and i == highlight
            self.t_((x + label_w - 10, yy + bar_h * 0.72), lab, size=13.5, anchor="end", weight=700 if bold else 500)
            w = plot_w * val / vmax
            self.bar_h(x + label_w, yy, w, bar_h, col)
            self.t_((x + label_w + max(w, 5) + 8, yy + bar_h * 0.74), fmt(val) + (unit or ""), size=13.5,
                    weight=700 if bold else 600)
        return y + len(rows) * (bar_h + gap)


# ============================================================================ flow diagrams
def fig_request_path(theme):
    f = Fig(theme, 1480, 606, "Two paths from an agent: model functions and tools",
            ("Flow diagram with two lanes. Upper lane, a model call: an agent on the M4 Max asks for a function such "
             "as local-main; harness-gateway guards the stream, repairs tool calls and detects loops; the LiteLLM "
             "proxy maps the function to a box; the engine answers: Qwen4 on the RTX 5090 for local-main, Glimmer 1.5 "
             "on the DGX Spark for review and judge functions, the M4 Max for embedders and rerankers. If the box "
             "behind a strict function is down, the caller gets an error, not another model. Lower lane, a tool "
             "call: the agent calls a tool collection; agentgateway, the tool gateway, routes by path and logs the "
             "call; it reaches either an app MCP server in the cluster or the MCP concentrator on the gateway iMac, "
             "which proxies one of the app MCP servers there."),
            "Two paths from an agent", "A model call names a function, a tool call names a collection; neither names a machine")
    t = f.t
    inf, door, tow, ag = t["inference"], t["door"], t["tower"], t["agents"]
    y1, y2, bh = 150, 420, 92
    f.t_((40, y1 - 22), "MODEL CALL", size=12.5, weight=800, color=inf)
    f.t_((40, y2 - 22), "TOOL CALL", size=12.5, weight=800, color=door)
    f.node(40, y1 + 135 - 52, 190, 104, "agent", ("Hermes · Coderplus ·", "Codex · Claude Code ·", "Qwen Code"), ag)
    # model lane
    f.node(300, y1, 230, bh, "harness-gateway", ("stream, tool-call and JSON guards,", "loop rules"), t["gateway"])
    f.node(600, y1, 230, bh, "LiteLLM proxy", ("function → box,", "reasoning level, output budget"), t["gateway"])
    f.node(920, y1 - 62, 250, 62, "RTX 5090 · Qwen4", ("local-main · code · vision",), inf)
    f.node(920, y1 + 15, 250, 62, "DGX Spark · Glimmer 1.5", ("local-review · local-judge",), inf)
    f.node(920, y1 + 92, 250, 62, "M4 Max helpers", ("embedders · rerankers · speech",), inf)
    f.node(1240, y1 + 15, 200, 62, "503, not a stand-in", ("if a strict function is down",), t["net"], dashed=True)
    f.arrow((230, y1 + 160), (296, y1 + 60), inf, sw=2.6, marker="arrow-fn")
    f.arrow((530, y1 + 46), (596, y1 + 46), inf, sw=2.6, marker="arrow-fn")
    for yy in (y1 - 31, y1 + 46, y1 + 123):
        f.arrow((830, y1 + 46), (916, yy), inf, sw=2.2, marker="arrow-fn")
    f.arrow((1170, y1 + 46), (1236, y1 + 46), t["net"], sw=1.8, dash="5 4")
    f.t_((300, y1 - 14), "“local-main”: a function, not a model name", size=13, muted=True)
    # tool lane
    f.node(300, y2, 230, bh, "agentgateway", ("the tool gateway: path routing,", "sessions, access log"), door)
    f.node(600, y2 - 56, 260, 70, "app MCP servers in the cluster", ("dmsLogics · Bookmarks · glossary · …",), t["apps"])
    f.node(600, y2 + 56, 260, 70, "MCP concentrator", ("on the gateway iMac:", "bundles and proxies"), tow)
    f.node(950, y2 + 56, 300, 70, "app MCP servers on the Mac", ("calendar · mail · photos · tasks ·", "notes · Moneystar · …"), tow)
    f.arrow((230, y1 + 200), (296, y2 + 40), door, sw=2.6, marker="arrow-door")
    f.arrow((530, y2 + 34), (596, y2 - 14), door, sw=2.4, marker="arrow-door")
    f.arrow((530, y2 + 58), (596, y2 + 88), door, sw=2.4, marker="arrow-door")
    f.arrow((860, y2 + 91), (946, y2 + 91), door, sw=2.4, marker="arrow-door")
    f.t_((300, y2 - 14), "“/mcp/<collection>”: a path, not a host", size=13, muted=True)
    return f


def fig_backup_chain(theme):
    f = Fig(theme, 1480, 666, "The backup chain: from a volume to an immutable offsite copy",
            ("Flow diagram of the backup chain in three columns. In the cluster: application volumes on Longhorn and "
             "Postgres databases. Local protection on the same machines: Longhorn snapshots daily with three "
             "generations, and a second disk that receives a nightly copy of the offsite backups and an etcd snapshot "
             "with thirty generations. Offsite in object storage (Backblaze B2): Longhorn native backups daily with "
             "fourteen generations; hourly logical database dumps into a bucket with object lock for thirty days; "
             "and for the most important database a three-stage chain: a continuous write-ahead-log stream with a "
             "recovery point of about one minute, an hourly verified dump, and a daily full set whose key cannot "
             "delete and which is locked for thirty days. Outside the cluster a small watchdog asks the object store "
             "how old the newest object is in every bucket; inside, a sentinel checks row counts every fifteen "
             "minutes. Two restore drills are recorded: a volume pilot with matching checksums and a 4 GB database "
             "restored in about nine minutes with matching row counts."),
            "The backup chain", "Every volume with application data gets the full chain; every stage is watched from outside the cluster")
    t = f.t
    cl, gw, ok = t["cluster"], t["gateway"], t["gpu"]
    cols = [(40, "IN THE CLUSTER", cl), (420, "LOCAL, SAME MACHINES", t["infra"]), (830, "OFFSITE · OBJECT STORAGE (BACKBLAZE B2)", gw)]
    for x, name, c in cols:
        f.t_((x, 122), name, size=12.5, weight=800, color=c)
    f.node(40, 150, 300, 70, "application volumes", ("Longhorn, replicated", "across the storage nodes"), cl)
    f.node(40, 320, 300, 70, "Postgres databases", ("one operator,", "several clusters"), cl)
    f.node(40, 450, 300, 84, "the document database", ("the one that must", "never lose a minute"), cl)
    f.node(420, 150, 320, 70, "Longhorn snapshots", ("daily · 3 generations", "(caches: every 8 h)"), t["infra"])
    f.node(420, 236, 320, 68, "second disk", ("nightly copy of offsite backups ·", "etcd snapshot, 30 kept"), t["infra"])
    f.node(830, 150, 300, 70, "volume backups", ("Longhorn native, incremental", "daily · 14 generations"), gw)
    f.node(830, 320, 300, 70, "logical dumps", ("pg_dump, hourly", "object lock 30 days"), gw)
    f.node(830, 410, 300, 50, "WAL stream", ("recovery point ≈ 1 minute",), gw)
    f.node(830, 470, 300, 50, "hourly dump, verified", ("signature · size · row counts",), gw)
    f.node(830, 530, 300, 66, "daily full set", ("key cannot delete ·", "immutable for 30 days"), gw)
    f.arrow((340, 185), (416, 185), cl)
    f.arrow((740, 185), (826, 185), gw)
    f.arrow((340, 355), (826, 355), gw)
    f.arrow((830, 222), (744, 262), t["infra"], dash="5 4")
    for yy in (435, 495, 563):
        f.arrow((340, 492), (826, yy), gw)
    f.node(1200, 150, 240, 100, "outside watchdog", ("a small board outside the cluster", "asks: how old is the newest", "object per bucket?"), ok)
    f.node(1200, 310, 240, 84, "data-loss sentinel", ("every 15 min: row counts;", "an empty database is an alarm"), ok)
    f.node(1200, 450, 240, 146, "restore drills", ("volume pilot: checksums", "identical three times", "4 GB database: restored in", "about 9 minutes, row counts", "match production"), ok)
    f.arrow((1196, 190), (1134, 186), ok, dash="3 4")
    f.arrow((1196, 350), (1134, 354), ok, dash="3 4")
    f.legend_row(40, 640, [(cl, "live data"), (t["infra"], "local copies"), (gw, "offsite"), (ok, "checks that it worked")])
    return f


def fig_timeline(theme):
    f = Fig(theme, 1480, 436, "Which model ran on which box, August 2026 to January 2027",
            ("Timeline with two rows. RTX 5090: Qwen3.8-27B AQUA at 24 GB in August; Qwen3.8 GridBook at 13 GB from "
             "September; LAR-27B GridBook from late October; Inkling 2 Mini as reviewer from 22 November; "
             "Qwen4-35B-A3B from 6 December, the primary model today. DGX Spark: Qwen3.8-27B AQUA with the DFlash2 "
             "drafter in August; Gemma-4-31B from mid-September; Qwen3.8 Flash-Next from late October; Inkling 2 Mini "
             "from 11 December, with the Mistral 5 Nano evaluation at the end of December; Glimmer 1.5 in production "
             "from 1 January 2027. Dates are approximate and taken from the chapters."),
            "Who ran where", "One engine per box at a time; every change is a chapter in the notebook · dates approximate")
    t = f.t
    x0, x1 = 170, 1440
    months = ["Aug", "Sep", "Oct", "Nov", "Dec", "Jan"]
    days = [0, 31, 61, 92, 122, 153, 168]

    def X(d):
        return x0 + (x1 - x0) * d / 168
    for i, m in enumerate(months):
        f.line("base", (X(days[i]), 120), (X(days[i]), 360), f.grid, sw=1)
        f.t_((X(days[i]) + 6, 136), m + (" 2026" if i == 0 else (" 2027" if m == "Jan" else "")), size=12.5, muted=True)
    rows = [
        ("RTX 5090", 170, [(0, 31, "Qwen3.8 AQUA 24 GB", 0), (31, 86, "Qwen3.8 GridBook 13 GB", 0),
                           (86, 113, "LAR-27B GridBook", 0), (113, 127, "Inkling", 1), (127, 168, "Qwen4-35B-A3B", 2)]),
        ("DGX Spark", 260, [(0, 43, "Qwen3.8 AQUA + DFlash2", 0), (43, 82, "Gemma-4-31B", 3), (82, 132, "Qwen3.8 Flash-Next", 0),
                            (132, 153, "Inkling 2 Mini", 1), (153, 168, "Glimmer 1.5", 2)]),
    ]
    for name, y, segs in rows:
        f.t_((40, y + 31), name, size=15, weight=750)
        for (a, b, lab, ci) in segs:
            w = X(b) - X(a) - 3
            col = f.c[ci]
            f.rect(X(a), y, w, 50, mix(t["halo"], col, 0.30 if theme == "light" else 0.42), rx=6, stroke=col, sw=1.6)
            if text_width(lab, 13, 700) < w - 10:
                f.t_((X(a) + w / 2, y + 30), lab, size=13, weight=700, anchor="middle")
            else:
                f.texts.append((-100, -100, -90, -90, f"does not fit its bar: {lab}"))
    f.line("top", (X(146), 318), (X(151), 318), t["text"], sw=3)
    f.t_((X(146) - 8, 340), "Mistral 5 Nano evaluated (25–30 Dec)", size=12.5, anchor="end", muted=True)
    f.legend_row(170, 400, [(f.c[0], "Qwen3.x family"), (f.c[3], "Gemma"), (f.c[1], "Inkling"), (f.c[2], "in production on 2027-01-01")])
    return f


def fig_roadmap(theme):
    f = Fig(theme, 1480, 526, "Roadmap 2027 by quarter",
            ("Roadmap in four columns, one per quarter of 2027, and four rows. Multi-user: Q1 identity chain on "
             "agentgateway and Keycloak on Postgres with the realm as code; Q2 pilot with authentication on the Mac "
             "routes, one proxy per user, routes and agent profiles per person; Q3 inference allowlist per client and "
             "acceptance with negative tests. Message bus: Q1 decision record; Q2 authentication, accounts per "
             "person, streams as code; Q3 bridge to Temporal and first pipeline in shadow mode; Q4 more pipelines. "
             "Autonomy: Q1 and Q2 hardening of the worker sandbox; Q3 deterministic package executor; Q4 orchestrator "
             "as a workflow, role adapters and a release-gate attempt. Apps and inference: Q1 Glimmer follow-ups and "
             "capability suite; Q2 Bookmarks workflow built; Q3 Bookmarks in shadow mode; Q4 switch-over. All items "
             "are plans."),
            "Roadmap 2027", "Order of work: multi-user first, then the bus between agents, then autonomy · all of it plan, none of it result")
    t = f.t
    x0, cw = 210, 305
    for i, q in enumerate(["Q1", "Q2", "Q3", "Q4"]):
        f.t_((x0 + i * cw + 8, 128), q, size=15, weight=800)
        f.line("base", (x0 + i * cw, 110), (x0 + i * cw, 500), f.grid, sw=1)
    rows = [
        ("Multi-user", t["platform"], [(0, 1, "identity chain on the tool gateway", "Keycloak on Postgres, realm as code"),
                                       (1, 1, "pilot: auth on the Mac routes", "proxy, routes, profiles per person"),
                                       (2, 1, "allowlist per client", "acceptance with negative tests")]),
        ("Message bus", t["inference"], [(0, 1, "decision record", "NATS as backbone"),
                                         (1, 1, "auth, accounts per person", "streams as code"),
                                         (2, 1, "bridge to Temporal", "first pipeline in shadow mode"),
                                         (3, 1, "more pipelines", "async HTTP between services retires")]),
        ("Autonomy", t["agents"], [(0, 2, "sandbox hardening: egress allowlist, short-lived credentials,", "lifetime watchdog, approval evidence"),
                                   (2, 1, "package executor", "deterministic, no extra model"),
                                   (3, 1, "orchestrator as a workflow", "role adapters · release gate")]),
        ("Apps, inference", t["apps"], [(0, 1, "capability suite", "Glimmer follow-ups, German drafter"),
                                        (1, 1, "Bookmarks as workflows", "built and versioned"),
                                        (2, 1, "Bookmarks in shadow mode", "at least 14 days of parity"),
                                        (3, 1, "switch-over", "old loop removed after 4 weeks")]),
    ]
    for r, (name, col, items) in enumerate(rows):
        y = 150 + r * 88
        f.t_((40, y + 38), name, size=15, weight=750, color=None)
        f.rect(40, y + 46, 40, 4, col, rx=2)
        for (q, span, a, b) in items:
            f.node(x0 + q * cw + 8, y, span * cw - 16, 70, a, (b,), col, dashed=True, tsize=13.5)
    return f


# ============================================================================ charts
def fig_glimmer_fidelity(theme):
    f = Fig(theme, 1480, 486, "Glimmer 1.5: five builds against the BF16 model",
            ("Two horizontal bar charts for five quantized builds of Glimmer 1.5, measured against the BF16 model on "
             "250 held-out texts. Left, KL divergence over all texts, lower is better: Meta NVFP4 15 GB 0.113; own "
             "build 25 GB 0.107; own build with 16-bit activations 0.051; Rob Tand main 15.3 GB 0.037; Rob Tand "
             "5.00-bit 18 GB 0.021, the carrier in production. Right, top-1 agreement on agent runs, the hardest "
             "group, higher is better: 0.780, 0.793, 0.861, 0.881 and 0.914 in the same order."),
            "The carrier: five builds against BF16",
            "Glimmer 1.5 on the Spark, 250 held-out texts, served, top-200 KL · the weight-only 5.00-bit build is the one in production")
    rows_kl = [("Meta NVFP4, 15 GB", 0.113, -1), ("own build, 25 GB", 0.107, -1), ("own build, 16-bit activations", 0.051, -1),
               ("Rob Tand main, 15.3 GB", 0.037, -1), ("Rob Tand 5.00-bit, 18 GB", 0.021, 0)]
    rows_t1 = [(r[0], v, r[2]) for r, v in zip(rows_kl, [0.780, 0.793, 0.861, 0.881, 0.914])]
    f.hbars(40, 150, 240, 330, rows_kl, 0.125, lambda v: f"{v:.3f}", title="KL to BF16, all texts (lower is better)", highlight=4, bar_h=20, gap=16)
    f.hbars(770, 150, 240, 330, rows_t1, 1.0, lambda v: f"{v:.3f}", title="Top-1 agreement on agent runs (higher is better)", highlight=4, bar_h=20, gap=16)
    f.t_((40, 380), "Fidelity on English, German and code, 100·exp(−KL):", size=14, weight=700)
    f.t_((40, 404), "95.2 %  ·  95.6 %  ·  98.5 %  ·  98.8 %  ·  99.6 %  (same order; 99.56 % with refusal steering on)", size=14, muted=True)
    f.legend_row(40, 448, [(f.c[0], "in production"), (f.neutral, "measured, not used")])
    return f


def fig_drafter(theme):
    f = Fig(theme, 1480, 436, "Glimmer 1.5 with Meta's DFlash-2 drafter: speed by kind of text",
            ("Grouped horizontal bars, tokens per second for one session on the DGX Spark, without and with Meta's "
             "unchanged DFlash-2 drafter. Code: 12.7 without, 49.3 with. English prose: 12.7 and 21.4. German prose: "
             "12.7 and 14.3. Accepted tokens per draft step: about 3.8 on code, 1.4 on English, 0.65 on German. Four "
             "sessions in total: code 49 to 139, English 49 to 68, German 49 to 50."),
            "The drafter: a big win on code, almost none on German",
            "Glimmer 1.5 (5.00-bit carrier) on the Spark, Meta's DFlash-2 unchanged, K = 15, one session, tokens per second")
    y = 150
    data = [("Code", 12.7, 49.3, "3.8 accepted tokens per draft · four sessions: 49 → 139 tok/s"),
            ("English prose", 12.7, 21.4, "1.4 accepted · four sessions: 49 → 68"),
            ("German prose", 12.7, 14.3, "0.65 accepted · four sessions: 49 → 50")]
    x, lw, pw = 40, 150, 620
    f.line("base", (x + lw, y - 6), (x + lw, y + 3 * 78 - 14), f.grid, sw=1)
    for i, (lab, a, b, note) in enumerate(data):
        yy = y + i * 78
        f.t_((x + lw - 10, yy + 28), lab, size=14, weight=700, anchor="end")
        f.bar_h(x + lw, yy, pw * a / 55, 18, f.neutral)
        f.t_((x + lw + pw * a / 55 + 8, yy + 14), f"{a:.1f}", size=13.5, weight=600)
        f.bar_h(x + lw, yy + 20, pw * b / 55, 18, f.c[0])
        f.t_((x + lw + pw * b / 55 + 8, yy + 34), f"{b:.1f}", size=13.5, weight=700)
        f.t_((900, yy + 24), note, size=13.5, muted=True)
    f.legend_row(190, 400, [(f.neutral, "no drafter"), (f.c[0], "with DFlash-2")])
    return f


def fig_long_context(theme):
    f = Fig(theme, 1480, 436, "One million tokens on the Spark: what a cold prefill costs",
            ("Two panels. Left, horizontal bars of cold prefill time on Glimmer 1.5 by prompt length: 255 thousand "
             "tokens 6.4 minutes, 512 thousand about 16 minutes, one million about 49 minutes, measured under load "
             "from other clients. A follow-up question on cached text takes two to five seconds. Right, three "
             "facts: the KV pool holds about 4.2 million tokens, four full-length requests at once; a short request "
             "next to a 256 thousand token prefill gets its first token after four to nine seconds because a long "
             "prefill gets at most 512 tokens of each 8,192-token step while others run; needle tests pass at 256 "
             "thousand, 512 thousand and one million tokens."),
            "1M tokens per request: slow to fill, quick to reuse",
            "Glimmer 1.5 on the DGX Spark, 1,048,576 tokens per request, fair prefill scheduling · measured 2026-12-31")
    rows = [("255K tokens", 6.4, 0), ("512K tokens", 16, 0), ("1M tokens", 49, 0), ("follow-up on cached text", 0.06, 2)]
    f.hbars(40, 150, 200, 420, rows, 52, lambda v: ("2–5 s" if v < 1 else (f"{v:.1f} min" if v < 10 else f"≈ {v:.0f} min")),
            title="Cold prefill, minutes (under load from other clients)", bar_h=20, gap=18)
    x = 860
    facts = [("4.2 million tokens", "in the KV pool: four full-length requests at once"),
             ("4–9 seconds", "to the first token for a short request beside a 256K prefill"),
             ("8 of 8 needles", "found at 256K, 512K and 1M tokens (depth 10, 50, 90 %)")]
    for i, (big, small) in enumerate(facts):
        yy = 150 + i * 84
        f.t_((x, yy + 22), big, size=26, weight=750)
        f.t_((x, yy + 46), small, size=13.5, muted=True)
    f.legend_row(240, 340, [(f.c[0], "cold prefill"), (f.c[2], "prefix cache hit")])
    return f


def fig_harness(theme):
    f = Fig(theme, 1480, 466, "Harness tendency: four coder and auditor pairs on one task",
            ("Dot plot, hidden acceptance tests passed out of 53, two runs per arm. Arm A, coder Qwen4 with auditor "
             "Inkling 2 Mini: 51 and 46. Arm B, Qwen4 with Mistral 5 Nano: 52 and 52. Arm C, Qwen4 with Glimmer 1.5 "
             "as auditor: 51 and 52. Arm D, Glimmer 1.5 as coder with Qwen4 as auditor: 51 and 52. False blockades "
             "among blocking findings: A 4 of 10, B 2 of 10, C 0 of 11, D 4 of 4. One task and two runs per arm: a "
             "tendency, not a result."),
            "Harness tendency (n = 2 per arm: a tendency, not a result)",
            "Coderplus, one task (a small Rust tool, 53 hidden acceptance tests), a coder and an auditor model per arm · 2026-12-30 to 2027-01-01")
    arms = [("A · Qwen4 coder, Inkling 2 Mini auditor", (51, 46), "4 of 10"), ("B · Qwen4 coder, Mistral 5 Nano auditor", (52, 52), "2 of 10"),
            ("C · Qwen4 coder, Glimmer 1.5 auditor", (51, 52), "0 of 11"), ("D · Glimmer 1.5 coder, Qwen4 auditor", (51, 52), "4 of 4")]
    x0, x1, y = 400, 980, 170
    def X(v):
        return x0 + (x1 - x0) * (v - 44) / 9
    for v in range(44, 54):
        f.line("base", (X(v), y - 14), (X(v), y + 4 * 56 - 26), f.grid, sw=1)
        if v % 2 == 0 or v == 53:
            f.t_((X(v), y + 4 * 56 - 6), str(v), size=12.5, anchor="middle", muted=True)
    f.t_((x0, y - 28), "Hidden tests passed, of 53 (each dot one run)", size=14, weight=700)
    f.t_((1130, y - 28), "False blockades / blocking findings", size=14, weight=700)
    for i, (lab, runs, fb) in enumerate(arms):
        yy = y + i * 56
        bold = i == 2
        f.t_((x0 - 16, yy + 5), lab, size=13.5, anchor="end", weight=700 if bold else 500)
        f.line("mid", (X(min(runs)), yy), (X(max(runs)), yy), f.neutral, sw=2)
        same = runs[0] == runs[1]
        for k, v in enumerate(runs):
            off = (-5 if k == 0 else 5) if same else 0
            f.add("top", f'<circle cx="{X(v) + off:.1f}" cy="{yy:.1f}" r="6.5" fill="{f.c[0] if bold else f.neutral}" '
                         f'stroke="{f.t["halo"]}" stroke-width="2"/>')
        f.t_((X(53) + 22, yy + 5), " and ".join(str(v) for v in runs), size=13.5, weight=600)
        f.t_((1130, yy + 5), fb, size=14, weight=700 if bold else 500)
    return f


def fig_rtx_context(theme):
    f = Fig(theme, 1480, 406, "What one 32 GB card holds in its KV cache",
            ("Horizontal bars, tokens of context the RTX 5090 can hold, by milestone. August 2026, Qwen3.8-27B AQUA "
             "with 24 GB weights: 342,604 tokens in the pool. Late August, a 20 GB artifact: 477,569. "
             "October, GridBook 13 GB weights with NVFP4 KV on stock vLLM: 765,668. December, Qwen4-35B-A3B in our own "
             "NVFP4 build: 860,160 tokens per request with vision, and 992 thousand in the text-only maximum round."),
            "One 32 GB card: from 342k to 860k tokens",
            "RTX 5090 · the weights fit either way, the KV cache decides what the card can serve")
    rows = [("Aug · Qwen3.8 AQUA, 24 GB weights", 342604, -1), ("Aug · 20 GB artifact", 477569, -1),
            ("Oct · GridBook 13 GB, NVFP4 KV, stock vLLM", 765668, -1),
            ("Dec · Qwen4, own NVFP4 build, with vision", 860160, 0), ("Dec · Qwen4, text only (max round)", 992000, 2)]
    f.hbars(40, 140, 360, 800, rows, 1000000, lambda v: f"{v:,.0f}".replace(",", " ") if v != 992000 else "≈ 992 000",
            highlight=3, bar_h=22, gap=18)
    f.legend_row(400, 372, [(f.neutral, "KV pool, earlier model lines"), (f.c[0], "per request, in production"), (f.c[2], "per request, measured maximum")])
    return f


def fig_knowledge(theme):
    f = Fig(theme, 1480, 396, "A small model with a local library on SimpleQA",
            ("Two horizontal bar charts for Qwen4-35B-A3B on SimpleQA. Correct answers: closed book 10 percent; with "
             "automatic injection from the library 22.8 percent; with the library as a search tool 58 percent. "
             "Hallucinated answers: closed book 49 percent, with the search tool 4 percent."),
            "A 3B-active model with a local library",
            "Qwen4-35B-A3B on SimpleQA · two offline encyclopedias (about 46 M passages), BM25 + embeddings + reranker · 2026-12-06")
    f.hbars(40, 150, 250, 380, [("closed book", 10.0, -1), ("automatic injection", 22.8, 2), ("library as a search tool", 58.0, 0)],
            65, lambda v: f"{v:g} %", title="Correct answers", highlight=2, bar_h=22, gap=18)
    f.hbars(790, 150, 250, 380, [("closed book", 49.0, -1), ("library as a search tool", 4.0, 0)],
            65, lambda v: f"{v:g} %", title="Hallucinated answers", highlight=1, bar_h=22, gap=18)
    return f


def fig_tool_context(theme):
    f = Fig(theme, 1480, 366, "Context economy: tool schemas in the prompt",
            ("Horizontal bars, tokens of the prompt spent on tool definitions in Hermes on 2027-01-01. All schemas up "
             "front, several hundred tools: roughly a quarter of a million tokens. With tool lookup, three bridge tools plus a listing: "
             "a few thousand tokens. A handful of core tools stay visible; everything else is found by search "
             "and described on demand."),
            "Context economy: hundreds of tools without their schemas in the prompt",
            "Hermes, orders of magnitude from the agent log on 2027-01-01 · tools are found by search and loaded on demand")
    f.hbars(40, 150, 390, 640, [("every schema in the prompt (several hundred tools)", 250000, -1), ("tool lookup: 3 bridge tools + listing", 4000, 0)],
            290000, lambda v: "≈ 250k tokens" if v > 100000 else "a few thousand tokens", highlight=1, bar_h=24, gap=22)
    x = 40
    facts = [("≈ 98 %", "of the tool-schema cost removed"), ("hundreds of skills", "indexed; full text loaded on demand"),
             ("thousands of files", "in the local memory tree, a few thousand tokens active")]
    for i, (big, small) in enumerate(facts):
        f.t_((x + i * 470, 290), big, size=26, weight=750)
        f.t_((x + i * 470, 314), small, size=13.5, muted=True)
    return f


FIGURES = {
    "request-path": ("diagrams", fig_request_path),
    "backup-chain": ("diagrams", fig_backup_chain),
    "inference-timeline": ("diagrams", fig_timeline),
    "roadmap-2027": ("diagrams", fig_roadmap),
    "glimmer-fidelity": ("charts", fig_glimmer_fidelity),
    "drafter-speed": ("charts", fig_drafter),
    "long-context": ("charts", fig_long_context),
    "harness-tendency": ("charts", fig_harness),
    "rtx-context": ("charts", fig_rtx_context),
    "knowledge-library": ("charts", fig_knowledge),
    "tool-context": ("charts", fig_tool_context),
}
