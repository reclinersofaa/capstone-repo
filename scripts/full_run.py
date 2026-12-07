"""Full pipeline, run for real, for recording: corpus checks -> fresh cue extraction with Gemma 4 (local GPU)
and Claude Sonnet 5.5 (API) side by side -> 32-student simulation -> ranking with bootstrap CIs.

Everything is written to a new folder runs/<timestamp>/ . The published caches and results
(data/cue_cache_v3, data/cue_cache_claude, data/simulation_results_v3.csv) are only READ, to show that the
fresh run reproduces them.

    .venv/Scripts/python.exe scripts/full_run.py --per-source 20      # ~200 emails, about 4-5 minutes
    .venv/Scripts/python.exe scripts/full_run.py --full               # all 1,595 emails, about 35 minutes
    options: --claude N    emails also sent to Claude (default 40; 0 = skip). Costs about $0.002 each plus
                           about $0.015 once for the cached rule block; hard-capped by the demo budget
                           (server/pipeline.py DEMO_CAP_USD, ledger results/claude_demo_ledger.jsonl).
"""
import argparse
import contextlib
import io
import json
import os
import subprocess
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
os.chdir(ROOT)

import pandas as pd  # noqa: E402
from rich import box  # noqa: E402
from rich.console import Console  # noqa: E402
from rich.panel import Panel  # noqa: E402
from rich.progress import (BarColumn, MofNCompleteColumn, Progress, TextColumn, TimeElapsedColumn,  # noqa: E402
                           TimeRemainingColumn)
from rich.table import Table  # noqa: E402

MASTER = "data/processed/master_emails_v3.csv"
PUB_GEMMA = "data/cue_cache_v3/gemma4-12b"
PUB_CLAUDE = "data/cue_cache_claude/claude-sonnet-5-5"
GEMMA = "gemma4:12b"
LABEL = {"hybrid_vtriad": "V-Triad AI", "ceas08": "CEAS-08 (real)", "phishbowl": "Phish Bowl (real)",
         "multi_llm": "Multi-LLM AI", "nazario": "Nazario (real)", "plain_llm": "Plain LLM AI",
         "nigerian_fraud": "Nigerian fraud (real)"}
con = Console()


def stage(n, title, note=""):
    con.print()
    con.rule(f"[bold cyan]Stage {n}  {title}[/]" + (f"  [grey62]{note}[/]" if note else ""), style="cyan")


def published(cache_dir, fields):
    from src.cue_rules_v3 import cache_key_v3
    f = os.path.join(cache_dir, f"cue_{cache_key_v3(*fields)}.json")
    return json.load(open(f)) if os.path.exists(f) else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-source", type=int, default=20)
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--claude", type=int, default=40)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    t_all = time.time()
    out = os.path.join("runs", time.strftime("%Y%m%d_%H%M%S"))
    gem_dir, cla_dir = os.path.join(out, "cue_cache", "gemma4-12b"), os.path.join(out, "cue_cache", "claude-sonnet-5-5")
    os.makedirs(gem_dir)
    os.makedirs(cla_dir)
    timings = {}

    con.print(Panel.fit(f"[bold]Full pipeline run[/]  ·  output folder [cyan]{out}[/]\n"
                        "Fresh extraction, no published cache is written.", border_style="cyan"))

    # ---- 0. tools ---------------------------------------------------------------------------------
    stage(0, "Tools")
    from src.ollama_extractor import OllamaExtractorV3
    gem = OllamaExtractorV3(model=GEMMA, cache_dir=gem_dir)
    ok_g = gem.is_available()
    con.print(f"  Gemma 4 (Ollama, local GPU) ... {'[green]ready[/]' if ok_g else '[red]not reachable[/]'}")
    if not ok_g:
        sys.exit("Start Ollama first (ollama serve), then re-run.")
    client, ok_c = None, False
    if a.claude:
        import anthropic
        import src.claude_extractor  # noqa: F401  loads ANTHROPIC_API_KEY from .env
        from server.pipeline import budget
        try:
            client = anthropic.Anthropic(max_retries=2)
            client.models.retrieve("claude-sonnet-5-5")
            ok_c = True
        except Exception as ex:
            con.print(f"  [red]Claude unavailable: {str(ex)[:120]}[/]")
        b = budget()
        con.print(f"  Claude Sonnet 5.5 (Anthropic API) ... {'[green]ready[/]' if ok_c else '[red]skipped[/]'}"
                  f"   [grey62]demo spend so far ${b['demo_spent']:.3f} of ${b['demo_cap']:.2f}[/]")

    # ---- 1. corpus ---------------------------------------------------------------------------------
    stage(1, "Corpus", "validate, then pick the emails for this run")
    t = time.time()
    report = "results/validate_v3_report.json"    # the validator rewrites this; keep the committed full report
    saved = open(report, "rb").read() if os.path.exists(report) else None
    r = subprocess.run([sys.executable, "scripts/validate_dataset.py"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    if saved is not None:
        open(report, "wb").write(saved)
    lines = [l for l in r.stdout.splitlines() if l.strip()]
    for l in lines[-8:]:
        con.print("  " + l)
    if r.returncode != 0:
        sys.exit("Corpus validation failed; see above.")
    e = pd.read_csv(MASTER)
    if not a.full:
        idx = [i for _, g in e.groupby("source") for i in g.sample(min(a.per_source, len(g)), random_state=a.seed).index]
        e = e.loc[sorted(idx)].reset_index(drop=True)
    sub_csv = os.path.join(out, "emails.csv")
    e.to_csv(sub_csv, index=False)
    e = pd.read_csv(sub_csv)   # read back exactly as the simulation will
    con.print(f"\n  [bold]{len(e):,}[/] emails from {e.source.nunique()} sources "
              f"({int(e.actual_class.sum())} phishing, {int((e.actual_class == 0).sum())} genuine)")
    timings["corpus"] = time.time() - t

    # ---- 2. extraction, both models at once -----------------------------------------------------------
    k = max(1, -(-a.claude // e.source.nunique())) if (a.claude and ok_c) else 0
    cla_rows = e.groupby("source", group_keys=False).head(k) if k else e.iloc[0:0]
    cla_rows = cla_rows.head(a.claude) if k else cla_rows
    stage(2, "Red-flag extraction", f"Gemma: {len(e)} emails · Claude: {len(cla_rows)} emails · in parallel")
    stats = {"gemma": {"done": 0, "same": 0, "cmp": 0, "fail": 0}, "claude": {"done": 0, "same": 0, "cmp": 0, "fail": 0, "cost": 0.0}}

    prog = Progress(TextColumn("  {task.description:<26}"), BarColumn(bar_width=36), MofNCompleteColumn(),
                    TextColumn("[grey62]{task.fields[info]}"), TimeElapsedColumn(), TextColumn("eta"),
                    TimeRemainingColumn(), console=con, refresh_per_second=8)

    def run_gemma(task):
        for _, row in e.iterrows():
            f = OllamaExtractorV3._fields(row)
            try:
                cues = gem.call_v3(*f)
            except Exception:
                stats["gemma"]["fail"] += 1
                prog.advance(task)
                continue
            gem.cache_file(*f).write_text(json.dumps(cues))
            p = published(PUB_GEMMA, f)
            s = stats["gemma"]
            s["done"] += 1
            if p is not None:
                s["cmp"] += 1
                s["same"] += set(p) == set(cues)
            prog.update(task, advance=1, info=f"matches published {s['same']}/{s['cmp']}")

    def run_claude(task):
        from server.pipeline import DEMO_CAP_USD, budget, _claude_call
        start_spent = budget()["demo_spent"]
        for _, row in cla_rows.iterrows():
            s = stats["claude"]
            if start_spent + s["cost"] + 0.03 > DEMO_CAP_USD:      # hard cap: stop before any call that could pass it
                prog.update(task, info="[red]stopped: demo budget cap[/]")
                return
            f = OllamaExtractorV3._fields(row)
            try:
                cues, cost, _ = _claude_call(client, f)
            except Exception:
                s["fail"] += 1
                prog.advance(task)
                continue
            from src.cue_rules_v3 import cache_key_v3
            with open(os.path.join(cla_dir, f"cue_{cache_key_v3(*f)}.json"), "w") as fh:
                json.dump(cues, fh)
            s["done"] += 1
            s["cost"] += cost
            p = published(PUB_CLAUDE, f)
            if p is not None:
                s["cmp"] += 1
                s["same"] += set(p) == set(cues)
            prog.update(task, advance=1, info=f"matches published {s['same']}/{s['cmp']} · ${s['cost']:.3f}")

    t = time.time()
    with prog:
        tg = prog.add_task("[bold]Gemma 4[/] [grey62]local GPU[/]", total=len(e), info="")
        threads = [threading.Thread(target=run_gemma, args=(tg,))]
        if len(cla_rows):
            tc = prog.add_task("[bold]Claude Sonnet 5.5[/] [grey62]API[/]", total=len(cla_rows), info="")
            threads.append(threading.Thread(target=run_claude, args=(tc,)))
        for th in threads:
            th.start()
        for th in threads:
            th.join()
    timings["extraction"] = time.time() - t
    g, c = stats["gemma"], stats["claude"]
    con.print(f"  Gemma: {g['done']} done, {g['fail']} failed, [green]{g['same']}/{g['cmp']}[/] identical to the published run")
    if len(cla_rows):
        con.print(f"  Claude: {c['done']} done, {c['fail']} failed, [green]{c['same']}/{c['cmp']}[/] identical to the published run, "
                  f"cost ${c['cost']:.3f}")
    if g["fail"]:
        con.print("  [yellow]Some Gemma calls failed; those emails are extracted again in stage 3.[/]")

    # ---- 3. simulation -------------------------------------------------------------------------------
    stage(3, "Simulation", "32 students x 5 hours x every email, on the fresh Gemma cues")
    from src.agent_v2 import run_simulation_v2
    t = time.time()
    with con.status("[cyan]simulating…[/]", spinner="dots"):
        with contextlib.redirect_stdout(io.StringIO()):
            res = run_simulation_v2(emails_csv=sub_csv, seed=42, population="students", cache_dir=gem_dir,
                                    extractor="ollama_v3", ollama_model=GEMMA)
    res.to_csv(os.path.join(out, "simulation_results.csv"), index=False)
    timings["simulation"] = time.time() - t
    con.print(f"  [bold]{len(res):,}[/] decisions = {res.agent_id.nunique()} students x {res.workday_hour.nunique()} hours "
              f"x {res.email_id.nunique()} emails, in {timings['simulation']:.1f}s")

    # ---- 4. results ----------------------------------------------------------------------------------
    stage(4, "Results", "click rate by source, 95% CI from 2,000 email bootstrap resamples")
    from run_v3 import bootstrap, per_source
    tab = per_source(res)
    boot, _, _ = bootstrap(res)
    full_pub = None
    if a.full and os.path.exists("data/simulation_results_v3.csv"):
        full_pub = per_source(pd.read_csv("data/simulation_results_v3.csv"))
    T = Table(box=box.ROUNDED, header_style="bold")
    for col, j in (("#", "right"), ("Phishing source", "left"), ("Cues", "right"), ("Click rate", "right"),
                   ("95% CI", "right"), ("P(1st)", "right")):
        T.add_column(col, justify=j)
    if full_pub is not None:
        T.add_column("Published", justify="right")
    for s, row in tab.iterrows():
        hl = "bold magenta" if s == "hybrid_vtriad" else ""
        cells = [str(int(row["rank"])), f"[{hl}]{LABEL.get(s, s)}[/]" if hl else LABEL.get(s, s), f"{row.avg_cues:.2f}",
                 f"{row.click_rate:.1%}", f"{boot[s]['ci_lo']:.1%}–{boot[s]['ci_hi']:.1%}", f"{boot[s]['p_rank1']:.1%}"]
        if full_pub is not None:
            cells.append(f"{full_pub.click_rate.get(s, float('nan')):.1%}")
        T.add_row(*cells)
    con.print(T)
    ben = res[res.actual_class == 0]
    yr = res[res.actual_class == 1].assign(c=lambda d: d.decision.eq("clicked")).groupby("group").c.mean()
    con.print(f"  Genuine emails reported (false positives): [green]{(ben.decision == 'reported').mean():.1%}[/]")
    con.print("  By year: " + " · ".join(f"{k.split(' (')[0]} {v:.1%}" for k, v in yr.items()))
    if not a.full:
        con.print(f"  [grey62]Sample of {len(e)} emails; intervals are wider than in the full run.[/]")

    # ---- 5. Claude on the same emails --------------------------------------------------------------------
    if c["done"]:
        stage(5, "Same emails, two readers", "students re-run on Claude's cues")
        from src.cue_rules_v3 import cache_key_v3
        # only emails Claude actually answered, so the simulation never fills a gap with another model
        ids = [r.email_id for _, r in cla_rows.iterrows()
               if os.path.exists(os.path.join(cla_dir, f"cue_{cache_key_v3(*OllamaExtractorV3._fields(r))}.json"))]
        sub2 = os.path.join(out, "emails_claude_sample.csv")
        e[e.email_id.isin(ids)].to_csv(sub2, index=False)
        rows = {}
        for name, cache in (("Gemma 4", gem_dir), ("Claude Sonnet 5.5", cla_dir)):
            with contextlib.redirect_stdout(io.StringIO()):
                d = _sim_cached(sub2, cache)
            rows[name] = per_source(d)
        T2 = Table(box=box.ROUNDED, header_style="bold")
        T2.add_column("Phishing source")
        for name in rows:
            T2.add_column(f"{name}\ncues", justify="right")
            T2.add_column(f"{name}\nclick", justify="right")
        for s in rows["Gemma 4"].index:
            cells = [LABEL.get(s, s)]
            for name in rows:
                rr = rows[name]
                cells += [f"{rr.avg_cues.get(s, float('nan')):.2f}", f"{rr.click_rate.get(s, float('nan')):.0%}"]
            T2.add_row(*cells)
        con.print(T2)
        con.print(f"  [grey62]{len(ids)} emails; a few per source, so this shows the direction only. "
                  "Full-corpus comparison: results/claude_corpus_comparison.md[/]")

    total = time.time() - t_all
    con.print()
    con.print(Panel.fit(
        f"[bold]Done in {total / 60:.1f} min[/]   corpus {timings['corpus']:.0f}s · extraction {timings['extraction'] / 60:.1f} min · "
        f"simulation {timings['simulation']:.0f}s\nGemma: {g['same']}/{g['cmp']} identical to the published cues"
        + (f"   ·   Claude: {c['same']}/{c['cmp']} identical, ${c['cost']:.3f}" if c["done"] else "")
        + f"\nOutput: {out}", border_style="green"))


def _sim_cached(emails_csv, cache_dir):
    """Simulate with an existing cache only (never calls a model): every email must already be cached."""
    from src.agent_v2 import run_simulation_v2
    return run_simulation_v2(emails_csv=emails_csv, seed=42, population="students", cache_dir=cache_dir,
                             extractor="ollama_v3", ollama_model=GEMMA)


if __name__ == "__main__":
    main()
