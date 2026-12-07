"""Styled terminal demo (same numbers as scripts/demo_numbers.py, drawn with `rich`). Read-only.

    .venv/Scripts/python.exe scripts/demo.py corpus
    .venv/Scripts/python.exe scripts/demo.py emails
    .venv/Scripts/python.exe scripts/demo.py score            # live, needs the server
    .venv/Scripts/python.exe scripts/demo.py score obvious
    .venv/Scripts/python.exe scripts/demo.py results
    .venv/Scripts/python.exe scripts/demo.py quiz
"""
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
os.chdir(ROOT)

import pandas as pd  # noqa: E402
from rich import box  # noqa: E402
from rich.columns import Columns  # noqa: E402
from rich.console import Console, Group  # noqa: E402
from rich.panel import Panel  # noqa: E402
from rich.table import Table  # noqa: E402
from rich.text import Text  # noqa: E402

import demo_numbers as dn  # noqa: E402

con = Console()
SRC_LABEL = {
    "hybrid_vtriad": "V-Triad AI (persuasion)", "ceas08": "CEAS-08 (real)", "phishbowl": "Phish Bowl (real)",
    "multi_llm": "Multi-LLM AI", "nazario": "Nazario (real)", "plain_llm": "Plain LLM AI",
    "nigerian_fraud": "Nigerian fraud (real)", "spamassassin_ham": "SpamAssassin ham",
    "enron_clean": "Enron", "trec07_ham": "TREC-07 ham",
}


def bar(p, width=24, color="red"):
    n = round(p * width)
    return Text("█" * n, style=color) + Text("░" * (width - n), style="grey35")


def title(t, sub=""):
    con.print()
    con.rule(f"[bold cyan]{t}[/]" + (f"  [grey62]{sub}[/]" if sub else ""), style="cyan")
    con.print()


def cue_text(cues):
    if not cues:
        return Text("none", style="green")
    t = Text()
    for i, c in enumerate(cues):
        t.append(f" {c} ", style="bold white on red3")
        if i < len(cues) - 1:
            t.append(" ")
    return t


def corpus():
    e = pd.read_csv(dn.CORPUS, keep_default_na=False)
    title("The corpus", f"{len(e):,} emails · {e.source.nunique()} sources, never mixed")
    t = Table(box=box.SIMPLE_HEAVY, header_style="bold")
    t.add_column("Source")
    t.add_column("Type")
    t.add_column("Emails", justify="right")
    t.add_column("")
    mx = e.source.value_counts().max()
    for cls, colr in ((1, "red"), (0, "green")):
        sub = e[e.actual_class == cls].source.value_counts()
        for s, n in sub.items():
            kind = "phishing" if cls else "genuine"
            t.add_row(SRC_LABEL.get(s, s), Text(kind, style=colr), f"{n}", bar(n / mx, 30, colr))
    from src.scenarios import YEAR_GROUPS
    years = Table(box=box.ROUNDED, title="32 simulated B.Tech CS students", title_style="bold")
    years.add_column("Year")
    years.add_column("Students", justify="right")
    for g in YEAR_GROUPS:
        years.add_row(g.get("name", str(g)) if isinstance(g, dict) else str(g), "8")
    n = 255_200
    con.print(Columns([t, Group(years, Text(), Panel(
        f"[bold]{n:,}[/] decisions\n[grey62]{len(e):,} emails × 32 students × 5 hours\n(8am, 10am, 12pm, 2pm, 4pm)[/]",
        border_style="cyan", expand=False))], padding=(0, 4)))


def emails():
    e = pd.read_csv(dn.CORPUS, keep_default_na=False).set_index("email_id")
    r = pd.read_csv(dn.GEMMA_RES, usecols=["email_id", "decision"])
    clicks = r.assign(c=r.decision.eq("clicked")).groupby("email_id").c.mean()
    title("Same AI, two styles", "what the model flags, and what the students do")
    panels = []
    for eid, label, colr in ((1476, "V-Triad AI (persuasion)", "magenta"), (1224, "Plain LLM AI (naive)", "yellow")):
        row = e.loc[eid].copy()
        row["email_id"] = eid
        g = dn.cues_of(row, "data/cue_cache_v3/gemma4-12b")
        c = dn.cues_of(row, "data/cue_cache_claude/claude-sonnet-5-5")
        body = row.body if len(row.body) <= 520 else row.body[:520].rsplit(" ", 1)[0] + " …"
        p = clicks[eid]
        content = Group(
            Text.from_markup(f"[grey62]From[/]    {row.sender}\n[grey62]Subject[/] [bold]{row.subject}[/]\n"),
            Text(body, style="grey85"),
            Text(),
            Text.assemble(("Red flags (Gemma)  ", "grey62"), cue_text(g)),
            Text.assemble(("Red flags (Claude) ", "grey62"), cue_text(c)),
            Text(),
            Text.assemble(("Students who clicked  ", "bold"), bar(p, 20), (f"  {p:.0%}", "bold red" if p > .5 else "bold green")),
        )
        panels.append(Panel(content, title=f"[bold {colr}]{label}[/]", border_style=colr, width=62, padding=(1, 2)))
    con.print(Columns(panels, padding=(0, 2)))


def score(variant="subtle"):
    if variant == "obvious":
        body = ("Dear Student,\n\nURGENT: your scholarship acount will be SUSPENDED today. You have also been selected "
                "for a $500 grant! Verify your bank account number and password within 2 hours or lose access "
                "permanently.\n\nhttp://192.0.2.44/halvorix/verify?id=88\n\nStudent Grant Board")
        payload = {"subject": "FINAL NOTICE: Scholarship suspended - act now", "sender": "grants@halvorix-aid.xyz",
                   "body": body, "attachments": "Grant_Form.pdf.exe|application/octet-stream|412", "n_agents": 32}
    else:
        body = ("Dear students,\n\nThe placement cell has shortlisted you for the Corvane Systems pre-placement "
                "interview. Confirm your slot on the student portal before 6 pm today; unconfirmed slots go to the "
                "waitlist.\n\nhttps://placements.halvorix-careers-portal.co/confirm?id=4471\n\nRegards,\nPlacement Office")
        payload = {"subject": "Shortlisted: Corvane Systems interview slot",
                   "sender": "placements@halvorixtech-edu.co", "body": body, "attachments": "", "n_agents": 32}
    title("Live scoring", "a model reads the email now, then 32 students decide")
    head = f"[grey62]From[/]    {payload['sender']}\n[grey62]Subject[/] [bold]{payload['subject']}[/]"
    if payload["attachments"]:
        head += f"\n[grey62]Attach[/]  {payload['attachments'].split('|')[0]}"
    con.print(Panel(Group(Text.from_markup(head + "\n"), Text(body, style="grey85")),
                    title="[bold]Incoming email[/]", border_style="blue", width=90, padding=(1, 2)))
    req = urllib.request.Request("http://localhost:8000/api/score", data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with con.status("[cyan]Extracting red flags with the local model…[/]", spinner="dots"):
            with urllib.request.urlopen(req, timeout=180) as resp:
                out = json.loads(resp.read())
    except OSError as ex:
        con.print(f"[red]Server not reachable ({ex}).[/] Start it: .venv/Scripts/python.exe scripts/bootstrap.py --serve")
        sys.exit(1)
    cues = out.get("cues") or []
    con.print(Text.assemble((f"Red flags found ({len(cues)}): ", "bold"), cue_text(cues),
                            (f"     via {out['engine']} ({out['mode']})", "grey50")))
    con.print(Text("A student reports only after noticing 4 red flags.", style="grey62"))
    con.print()
    t = Table(box=box.SIMPLE_HEAD, header_style="bold")
    t.add_column("Time")
    t.add_column("Clicked", justify="right")
    t.add_column("")
    t.add_column("Reported", justify="right")
    for h in out.get("per_hour", []):
        hr = h.get("hour", h.get("label"))
        hr = f"{int(float(hr)):>2}:00" if isinstance(hr, (int, float)) else str(hr)
        p = h["click_rate"] / 100
        t.add_row(hr, f"{h['clicked']}/32", bar(p, 32), Text(f"{h['reported']}/32", style="green"))
    con.print(t)
    rate = out.get("overall_click_rate", 0)
    style = "bold white on red3" if rate >= 50 else "bold white on green4"
    con.print(Text(f"  {rate:.0f}% of simulated students clicked  ", style=style))


def results():
    lines = [l for l in open("results/claude_corpus_comparison.md", encoding="utf-8").read().splitlines()
             if l.startswith("|") and not l.startswith("|---")]
    rows = [[c.strip() for c in l.strip("|").split("|")] for l in lines]
    phish = [r for r in rows if len(r) == 9 and r[0] != "source"]
    ham = [r for r in rows if len(r) == 6 and r[0] != "source"]
    title("Which phishing works best?", "simulated click rate, two independent red-flag readers")
    t = Table(box=box.ROUNDED, header_style="bold")
    t.add_column("Phishing source")
    t.add_column("Gemma 4 (local)", justify="right")
    t.add_column("")
    t.add_column("Claude Sonnet 5.5", justify="right")
    t.add_column("")
    t.add_column("P(ranked 1st)\nClaude", justify="right")
    for r in phish:
        s, gem, cla, p1 = r[0], r[4], r[5], r[7]
        g, gr = gem.split(" (")
        c, cr = cla.split(" (")
        hl = s == "hybrid_vtriad"
        name = Text(SRC_LABEL.get(s, s), style="bold magenta" if hl else "")
        t.add_row(name, f"{g}  #{gr.rstrip(')')}", bar(float(g.rstrip('%')) / 100, 18, "magenta" if hl else "red"),
                  f"{c}  #{cr.rstrip(')')}", bar(float(c.rstrip('%')) / 100, 18, "magenta" if hl else "red"),
                  Text(p1, style="bold magenta" if hl else "grey62"))
    con.print(t)
    n_ham = sum(int(r[1]) for r in ham)
    fp = max(max(float(r[4].rstrip('%')), float(r[5].rstrip('%'))) for r in ham)
    led = [json.loads(x) for x in open("results/claude_batch_ledger.jsonl", encoding="utf-8")]
    cost = sum(r["cost_usd"] for r in led)
    years = Table(box=box.SIMPLE_HEAD, header_style="bold", title="Phishing click rate by year", title_style="bold")
    years.add_column("Extractor")
    yr_data = {}
    for name, f in (("Gemma", dn.GEMMA_RES), ("Claude", "results/claude_corpus_results.csv")):
        r = pd.read_csv(f, usecols=["group", "decision", "actual_class"])
        yr_data[name] = (r[r.actual_class == 1].assign(c=lambda d: d.decision.eq("clicked"))
                         .groupby("group").c.mean())
    for g in yr_data["Gemma"].index:
        years.add_column(g.split(" (")[0], justify="right")
    for name, y in yr_data.items():
        years.add_row(name, *[f"{v:.1%}" for v in y.values])
    con.print(Columns([
        Panel(f"[bold green]{fp:.0f}%[/] false positives\n[grey62]on {n_ham} genuine emails[/]",
              border_style="green", expand=False, padding=(0, 2)),
        Panel(f"[bold]${cost:.2f}[/] Claude API cost\n[grey62]all 1,595 emails · hard cap $3.00[/]",
              border_style="cyan", expand=False, padding=(0, 2)),
        years,
    ], padding=(0, 3)))


def quiz():
    items = json.load(open("showcase/quiz_items.json", encoding="utf-8"))
    ph = sum(int(i["is_phishing"]) for i in items)
    title("Next: real students", "blind Turing-test quiz")
    log = "data/human_quiz/responses.jsonl"
    n = sum(1 for l in open(log, encoding="utf-8") if l.strip()) if os.path.exists(log) else 0
    con.print(Panel(
        f"[bold]{len(items)}[/] emails  ·  [red]{ph} phishing[/] (student-targeted V-Triad)  ·  "
        f"[green]{len(items) - ph} genuine[/] campus emails\n"
        f"Simulated students click [bold red]99%[/] of these phishing emails.\n"
        f"Real answers so far: [bold]{n}[/]  →  used to calibrate each year's threshold",
        border_style="magenta", expand=False, padding=(1, 3)))


if __name__ == "__main__":
    cmds = {"corpus": corpus, "emails": emails, "score": score, "results": results, "quiz": quiz}
    if len(sys.argv) not in (2, 3) or sys.argv[1] not in cmds:
        sys.exit(__doc__)
    cmds[sys.argv[1]](*sys.argv[2:])
