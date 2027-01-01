"""Builds the static OpenCode '26 dashboard (site/index.html).
Runs in GitHub Actions every 15 minutes; reads PRs with the gh CLI and drafts from drafts.json.
"""
import json, re, subprocess, html, pathlib, datetime
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

# January points count PRs from 28 December. Earlier PRs are frozen in archive.json.
USER, ORG, SINCE = "iampranshusethi", "opencodeiiita", "2026-12-28"
HERE = pathlib.Path(__file__).parent


def gh(*args):
    r = subprocess.run(["gh", *args], capture_output=True, text=True, timeout=90)
    return json.loads(r.stdout) if r.stdout.strip() else None


def pr_rows():
    found = gh("search", "prs", "--author", USER, "--owner", ORG, "--created", f">={SINCE}",
               "--limit", "200", "--json", "repository,number,url") or []
    rows = []
    for p in found:
        repo, num = p["repository"]["name"], p["number"]
        d = gh("pr", "view", str(num), "-R", f"{ORG}/{repo}", "--json",
               "title,body,state,mergedAt,comments,createdAt") or {}
        bot = [c["body"] for c in d.get("comments", []) if c["author"]["login"] == "OpenCode26Bot"]
        issue = re.search(r"Issue\W*:\W*#\s*(\d+)", d.get("body") or "", re.I)
        # bot check = the bot's latest verdict on the template
        verdicts = [b for b in bot if "mentor will review" in b or "does not follow" in b]
        if not verdicts:
            check = ("wait", "Waiting for bot")
        elif "does not follow" in verdicts[-1]:
            check = ("bad", "Template issue")
        else:
            check = ("ok", "Passed")
        earned = None
        for b in bot:
            m = re.search(r"earned \*\*(\d+) points?\*\*", b)
            if m:
                earned = int(m.group(1))
        # A mentor's placement comment ("2nd Place (20 Points)") overrides the bot's label value.
        for c in d.get("comments", []):
            if c["author"]["login"] != "OpenCode26Bot":
                m = re.search(r"Place \((\d+) Points?\)", c["body"])
                if m:
                    earned = int(m.group(1))
        if earned is not None:
            pts = ("ok", f"{earned} pts awarded")
        elif d.get("state") == "MERGED":
            pts = ("wait", "Merged, points pending")
        elif d.get("state") == "CLOSED":
            pts = ("bad", "Closed, no points")
        else:
            pts = ("wait", "In review")
        worth = None
        if issue:
            iss = gh("issue", "view", issue.group(1), "-R", f"{ORG}/{repo}", "--json", "labels") or {}
            for lab in iss.get("labels", []):
                m = re.match(r"points?\W*(\d+)", lab["name"], re.I)
                if m:
                    worth = int(m.group(1))
        if earned is not None:
            worth = earned
        rows.append({"repo": repo, "issue": issue.group(1) if issue else "?", "num": num, "url": p["url"],
                     "title": d.get("title", ""), "created": d.get("createdAt", ""), "check": check, "pts": pts,
                     "earned": earned or 0, "worth": worth,
                     "pending": earned is None and d.get("state") != "CLOSED"})
    rows.sort(key=lambda r: r["created"])
    return rows


def esc(s):
    return html.escape(str(s))


def table_rows(rows):
    return "\n".join(
        f"<tr data-k='{esc(r['repo'])}#{r['num']}'><td>{esc(r['repo'])} <span class=m>#{esc(r['issue'])}</span></td>"
        f"<td class=n>{r['worth'] if r['worth'] is not None else '?'}</td>"
        f"<td><a href='{esc(r['url'])}' target=_blank>#{r['num']}</a></td>"
        f"<td><span class='b {r['check'][0]}'>{esc(r['check'][1])}</span></td>"
        f"<td><span class='b pt {r['pts'][0]}'>{esc(r['pts'][1])}</span></td></tr>" for r in rows)


def render():
    rows = pr_rows()
    drafts = json.loads((HERE / "drafts.json").read_text(encoding="utf-8"))
    earned = sum(r["earned"] for r in rows)
    passed = sum(r["check"][0] == "ok" for r in rows)
    in_review = sum(r["pts"][1] == "In review" for r in rows)
    draft_pts = sum(d["pts"] for d in drafts)
    pending_pts = sum(r["worth"] or 0 for r in rows if r["pending"])
    now = datetime.datetime.now(IST).strftime("%d %b, %H:%M IST")
    pr_html = table_rows(rows) or "<tr class=none><td colspan=5 class=m>No January PRs yet</td></tr>"
    old = json.loads((HERE / "archive.json").read_text(encoding="utf-8"))
    old_pts = sum(r["earned"] for r in old["prs"])
    dr_html = "\n".join(
        f"<tr><td>{esc(d['item'])}</td><td class=n>{d['pts']}</td><td>{esc(d['what'])}</td>"
        f"<td class=m>{esc(d['status'])}</td></tr>" for d in drafts) or \
        "<tr><td colspan=4 class=m>Nothing drafted</td></tr>"
    return f"""<!doctype html><html lang=en><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1"><meta http-equiv=refresh content=300>
<title>My OpenCode '26</title><style>
body{{font:15px/1.5 system-ui,Segoe UI,sans-serif;max-width:960px;margin:32px auto;padding:0 16px;color:#1d1d1f;background:#fafafa}}
h1{{font-size:26px;margin:0}} h2{{font-size:18px;margin:32px 0 8px}}
.sum{{color:#555;margin:6px 0 0}} .sum b{{color:#1d1d1f}}
table{{width:100%;border-collapse:collapse;background:#fff;border:1px solid #e5e5e5;border-radius:8px;overflow:hidden}}
th,td{{text-align:left;padding:9px 12px;border-bottom:1px solid #eee}} th{{font-size:12px;color:#777;font-weight:600;background:#f5f5f5}}
tr:last-child td{{border-bottom:0}} a{{color:#0969da;text-decoration:none}} a:hover{{text-decoration:underline}}
.m{{color:#888}} .n{{text-align:right;font-variant-numeric:tabular-nums}}
.b{{display:inline-block;padding:1px 9px;border-radius:99px;font-size:13px;white-space:nowrap}}
.ok{{background:#dafbe1;color:#116329}} .wait{{background:#fff3c4;color:#7a5a00}} .bad{{background:#ffe0e0;color:#a40e26}}
.top{{display:flex;justify-content:space-between;align-items:baseline;gap:12px;flex-wrap:wrap}}
.top a{{font-size:13px}}
details{{margin:32px 0}} summary{{font-size:18px;font-weight:600;cursor:pointer}} details .sum{{margin:8px 0}}
.tw{{overflow-x:auto;-webkit-overflow-scrolling:touch;border-radius:8px}}
@media (max-width:600px){{body{{margin:16px auto;padding:0 10px;font-size:14px}} th,td{{padding:7px 6px}} th{{font-size:11px}}
.b{{font-size:11.5px;padding:1px 7px}} .cv{{font-size:26px}} .card{{padding:10px 12px}} h1{{font-size:22px}}}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin:18px 0 4px}}
.card{{background:#fff;border:1px solid #e5e5e5;border-radius:8px;padding:14px 16px}}
.cl{{font-size:13px;color:#777}} .cv{{font-size:30px;font-weight:600;font-variant-numeric:tabular-nums}}
@media (prefers-color-scheme:dark){{.card{{background:#1b1b1b;border-color:#333}} .cl{{color:#aaa}}}}
@media (prefers-color-scheme:dark){{body{{background:#111;color:#eee}} table{{background:#1b1b1b;border-color:#333}}
th{{background:#222;color:#aaa}} td{{border-color:#2a2a2a}} .sum b{{color:#fff}} a{{color:#58a6ff}}
.ok{{background:#12361f;color:#7ee2a0}} .wait{{background:#3a3110;color:#f2d16b}} .bad{{background:#3d1418;color:#ff9aa4}}}}
</style></head><body>
<div class=top><h1>My OpenCode '26</h1><span class=m id=upd>Built {now} · checking GitHub live…</span></div>
<div class=cards>
<div class=card><div class=cl>January pts approved</div><div class=cv id=ca>{earned}</div></div>
<div class=card><div class=cl>January pts pending</div><div class=cv id=cp>{pending_pts}</div></div>
</div>
<p class=sum><b id=cn>{len(rows)}</b> PRs opened · <b>{passed}</b> passed the bot check · <b id=cr>{in_review}</b> in review · <b>{draft_pts}</b> pts in drafts</p>
<h2>January PRs</h2>
<div class=tw><table><tr><th>Repo / issue</th><th class=n>Pts</th><th>PR</th><th>Bot</th><th>Points</th></tr>
{pr_html}</table></div>
<h2>Drafted, not opened yet</h2>
<div class=tw><table><tr><th>Issue</th><th class=n>Pts</th><th>What</th><th>Status</th></tr>
{dr_html}</table></div>
<details><summary>{esc(old["name"])} archive</summary>
<p class=sum>Final score <b>{old["score"]:,}</b>, {esc(old["rank"])} · {len(old["prs"])} PRs, <b>{old_pts}</b> pts from PRs</p>
<div class=tw><table><tr><th>Repo / issue</th><th class=n>Pts</th><th>PR</th><th>Bot</th><th>Points</th></tr>
{table_rows(old["prs"])}</table></div></details>
<script>
const ROWS = {json.dumps([{"k": f"{r['repo']}#{r['num']}", "worth": r["worth"], "earned": r["earned"]} for r in rows])};
const Q = "author:{USER} org:{ORG} type:pr created:>={SINCE}";
fetch("https://api.github.com/search/issues?per_page=100&q=" + encodeURIComponent(Q))
  .then(r => {{ if (!r.ok) throw new Error(r.status); return r.json(); }})
  .then(async d => {{
    const live = {{}};
    for (const it of d.items) live[it.repository_url.split("/").pop() + "#" + it.number] = it;
    // PRs opened since the last build: add a row and read the issue's points label.
    const known = new Set(ROWS.map(r => r.k)), table = document.querySelector(".tw table");
    const fresh = d.items.filter(it => !known.has(it.repository_url.split("/").pop() + "#" + it.number));
    await Promise.all(fresh.map(async it => {{
      const repo = it.repository_url.split("/").pop(), k = repo + "#" + it.number;
      const m = (it.body || "").match(/Issue\\s*:\\s*#(\\d+)/i), issue = m ? m[1] : "?";
      let worth = null;
      if (m) try {{
        const iss = await (await fetch(it.repository_url + "/issues/" + issue)).json();
        for (const l of iss.labels || []) {{ const p = /points?\\W*(\\d+)/i.exec(l.name); if (p) worth = +p[1]; }}
      }} catch (e) {{}}
      // Same rule as the build: the bot's latest verdict on the PR template.
      let check = ["wait", "Waiting for bot"];
      try {{
        const cs = await (await fetch(it.comments_url)).json();
        const v = cs.filter(c => c.user.login === "OpenCode26Bot" && /mentor will review|does not follow/.test(c.body)).pop();
        if (v) check = v.body.includes("does not follow") ? ["bad", "Template issue"] : ["ok", "Passed"];
      }} catch (e) {{}}
      ROWS.push({{k, worth, earned: 0}});
      const tr = document.createElement("tr");
      tr.dataset.k = k;
      tr.innerHTML = "<td>" + repo + " <span class=m>#" + issue + "</span></td><td class=n>" + (worth ?? "?") +
        "</td><td><a target=_blank></a></td><td><span class='b " + check[0] + "'>" + check[1] + "</span></td><td><span class='b pt wait'></span></td>";
      const a = tr.querySelector("a"); a.href = it.html_url; a.textContent = "#" + it.number;
      table.querySelector(".none")?.remove();
      table.rows[0].after(tr);
    }}));
    document.getElementById("cn").textContent = d.items.length;
    let approved = 0, pending = 0, review = 0;
    for (const row of ROWS) {{
      const it = live[row.k], tr = document.querySelector('tr[data-k="' + row.k + '"]');
      if (!it || !tr) continue;
      const cell = tr.querySelector(".pt"), w = row.worth || 0;
      let cls = "wait", txt = "In review";
      if (it.pull_request && it.pull_request.merged_at) {{
        const pts = row.earned || w; approved += pts; cls = "ok";
        txt = row.earned ? pts + " pts awarded" : "Merged · +" + pts + " pts";
      }} else if (it.state === "closed") {{ cls = "bad"; txt = "Closed, no points"; }}
      else {{ pending += w; review += 1; }}
      cell.className = "b pt " + cls; cell.textContent = txt;
    }}
    document.getElementById("ca").textContent = approved;
    document.getElementById("cp").textContent = pending;
    document.getElementById("cr").textContent = review;
    const t = new Date().toLocaleTimeString("en-IN", {{hour: "2-digit", minute: "2-digit"}});
    document.getElementById("upd").textContent = "Live from GitHub at " + t + " · reload to refresh";
  }})
  .catch(() => {{ document.getElementById("upd").textContent = "Built {now} · live check unavailable (GitHub rate limit), showing last build"; }});
</script>
</body></html>"""



if __name__ == "__main__":
    out = HERE / "site"
    out.mkdir(exist_ok=True)
    (out / "index.html").write_text(render(), encoding="utf-8")
    print("wrote", out / "index.html")
