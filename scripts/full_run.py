"""The whole pipeline, run for real and from scratch, for recording:

    corpus checks -> Gemma 4 (local GPU) and Claude Sonnet 5.5 (Message Batches API) each read every email,
    at the same time -> 32 simulated students on each model's red flags -> ranking with bootstrap CIs.

Everything is written to a new folder runs/<timestamp>/. Published caches and results are only READ, to show
that the fresh run reproduces them. Claude uses the same request as the published run (cached rule block,
thinking off, structured JSON, max_tokens 300). Spend is logged silently per batch in
results/claude_rerun_ledger.jsonl and hard-capped: total Claude spend across all ledgers can never pass
TOTAL_CAP_USD. The screen shows progress and elapsed time only.

    .venv/Scripts/python.exe scripts/full_run.py                    # all 1,595 emails, both models
    .venv/Scripts/python.exe scripts/full_run.py --per-source 2     # quick test, 20 emails
    .venv/Scripts/python.exe scripts/full_run.py --gemma-only       # no Claude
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
from rich.progress import BarColumn, MofNCompleteColumn, Progress, TextColumn, TimeElapsedColumn  # noqa: E402
from rich.table import Table  # noqa: E402

TOTAL_CAP_USD = 5.00     # all Claude ledgers together; raised from $3.00 by the project owner (Dec 2026)
MASTER = "data/processed/master_emails_v3.csv"
PUB_GEMMA = "data/cue_cache_v3/gemma4-12b"
PUB_CLAUDE = "data/cue_cache_claude/claude-sonnet-5-5"
EST = "results/claude_corpus_estimate.json"
RERUN_LEDGER = "results/claude_rerun_ledger.jsonl"
OTHER_LEDGERS = ["results/claude_batch_ledger.jsonl", "results/claude_demo_ledger.jsonl"]
GEMMA = "gemma4:12b"
LABEL = {"hybrid_vtriad": "V-Triad AI", "ceas08": "CEAS-08 (real)", "phishbowl": "Phish Bowl (real)",
         "multi_llm": "Multi-LLM AI", "nazario": "Nazario (real)", "plain_llm": "Plain LLM AI",
         "nigerian_fraud": "Nigerian fraud (real)"}
con = Console(file=sys.__stdout__)      # keeps drawing while library prints are silenced


def stage(n, title, note=""):
    con.print()
    con.rule(f"[bold cyan]Stage {n}  {title}[/]" + (f"  [grey62]{note}[/]" if note else ""), style="cyan")


def spent(path):
    return sum(json.loads(l)["cost_usd"] for l in open(path, encoding="utf-8") if l.strip()) if os.path.exists(path) else 0.0


def same_as_published(fresh_file, pub_dir):
    p = os.path.join(pub_dir, os.path.basename(fresh_file))
    if not os.path.exists(p):
        return None
    return set(json.load(open(fresh_file))) == set(json.load(open(p)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-source", type=int, default=0, help="emails per source (0 = all 1,595)")
    ap.add_argument("--gemma-only", action="store_true")
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    out = os.path.join("runs", time.strftime("%Y%m%d_%H%M%S"))
    gem_dir, cla_dir = os.path.join(out, "cue_cache", "gemma4-12b"), os.path.join(out, "cue_cache", "claude-sonnet-5-5")
    os.makedirs(gem_dir)
    os.makedirs(cla_dir)
    con.print(Panel.fit("[bold]AI phishing simulation · full pipeline, from scratch[/]\n"
                        f"Output folder [cyan]{out}[/]; published results are only read.", border_style="cyan"))

    # ---- 0. tools -----------------------------------------------------------------------------------
    stage(0, "Tools")
    from src.ollama_extractor import OllamaExtractorV3
    gem = OllamaExtractorV3(model=GEMMA, cache_dir=gem_dir)
    if not gem.is_available():
        sys.exit("Gemma not reachable: start Ollama, then re-run.")
    con.print("  Gemma 4 (Ollama, local GPU) ........ [green]ready[/]")
    use_claude = not a.gemma_only
    if use_claude:
        import src.claude_extractor as ce
        try:
            cx = ce.ClaudeBatchExtractor(cache_dir=cla_dir, cap=TOTAL_CAP_USD - sum(spent(p) for p in OTHER_LEDGERS),
                                         ledger=RERUN_LEDGER)
            cx.client.models.retrieve(ce.DEFAULT_CLAUDE)
            con.print("  Claude Sonnet 5.5 (Anthropic API) .. [green]ready[/]")
        except Exception as ex:
            con.print(f"  Claude Sonnet 5.5 .................. [red]not available ({str(ex)[:80]})[/]")
            use_claude = False

    # ---- 1. corpus ----------------------------------------------------------------------------------
    stage(1, "Corpus", "validate the dataset, then load the emails")
    report = "results/validate_v3_report.json"    # the validator rewrites this; keep the committed full report
    saved = open(report, "rb").read() if os.path.exists(report) else None
    r = subprocess.run([sys.executable, "scripts/validate_dataset.py"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    if saved is not None:
        open(report, "wb").write(saved)
    for l in [l for l in r.stdout.splitlines() if l.strip()][-8:]:
        con.print("  " + l)
    if r.returncode != 0:
        sys.exit("Corpus validation failed; see above.")
    e = pd.read_csv(MASTER)
    if a.per_source:
        idx = [i for _, g in e.groupby("source") for i in g.sample(min(a.per_source, len(g)), random_state=a.seed).index]
        e = e.loc[sorted(idx)].reset_index(drop=True)
    csv = os.path.join(out, "emails.csv")
    e.to_csv(csv, index=False)
    e = pd.read_csv(csv)    # read back exactly as the simulation will
    if use_claude:
        need = json.load(open(EST))["usd_all_cache_hits"] * len(e) / 1595
        if cx.spent() + need >= cx.cap:
            con.print("  [yellow]Claude budget cap reached; running Gemma only.[/]")
            use_claude = False
    con.print(f"\n  [bold]{len(e):,}[/] emails from {e.source.nunique()} sources "
              f"({int(e.actual_class.sum())} phishing, {int((e.actual_class == 0).sum())} genuine)")

    # ---- 2. extraction, both models at once ------------------------------------------------------------
    stage(2, "Red-flag extraction", "both models read every email, at the same time")
    st = {"g_same": 0, "g_cmp": 0, "g_fail": 0, "c_same": 0, "c_cmp": 0, "c_done": False, "c_err": None, "c_res": None}

    prog = Progress(TextColumn("  {task.description:<30}"), BarColumn(bar_width=36), MofNCompleteColumn(),
                    TextColumn("[grey62]{task.fields[info]}"), TimeElapsedColumn(), console=con, refresh_per_second=4)

    def run_gemma(task):
        for _, row in e.iterrows():
            f = OllamaExtractorV3._fields(row)
            try:
                cues = gem.call_v3(*f)
            except Exception:
                st["g_fail"] += 1
                prog.advance(task)
                continue
            cf = gem.cache_file(*f)
            cf.write_text(json.dumps(cues))
            m = same_as_published(str(cf), PUB_GEMMA)
            if m is not None:
                st["g_cmp"] += 1
                st["g_same"] += m
            prog.update(task, advance=1, info=f"same as published {st['g_same']}/{st['g_cmp']}")

    def run_claude():
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                st["c_res"] = cx.run(pd.read_csv(csv, keep_default_na=False),
                                     worst_per_email=json.load(open(EST))["worst_usd_per_email"])
        except Exception as ex:
            st["c_err"] = ex
        st["c_done"] = True

    def claude_scan(seen):
        for fe in os.scandir(cla_dir):
            if fe.name not in seen:
                seen.add(fe.name)
                m = same_as_published(fe.path, PUB_CLAUDE)
                if m is not None:
                    st["c_cmp"] += 1
                    st["c_same"] += m

    with prog:
        tg = prog.add_task("[bold]Gemma 4[/] [grey62]local GPU[/]", total=len(e), info="")
        tg_thread = threading.Thread(target=run_gemma, args=(tg,), daemon=True)
        tg_thread.start()
        if use_claude:
            tc = prog.add_task("[bold]Claude Sonnet 5.5[/] [grey62]batch API[/]", total=len(e), info="starting")
            threading.Thread(target=run_claude, daemon=True).start()
            seen, batches = set(), set()
            while not st["c_done"]:
                claude_scan(seen)
                live, info = 0, ""
                try:
                    b = next(iter(cx.client.messages.batches.list(limit=1)), None)
                    if b is not None and b.processing_status != "ended":
                        batches.add(b.id)
                        live = b.request_counts.succeeded + b.request_counts.errored
                        info = f"batch {len(batches)} in progress · "
                except Exception:
                    pass
                prog.update(tc, completed=min(len(e), len(seen) + live),
                            info=info + f"same as published {st['c_same']}/{st['c_cmp']}")
                time.sleep(2)
            claude_scan(seen)
            prog.update(tc, completed=len(seen), info=f"same as published {st['c_same']}/{st['c_cmp']}")
        tg_thread.join()

    con.print(f"  Gemma: [green]{st['g_same']}/{st['g_cmp']}[/] emails got exactly the same red flags as the published run")
    if use_claude:
        if st["c_err"] is not None:
            con.print(f"  [red]Claude stopped: {str(st['c_err'])[:120]}[/]")
        con.print(f"  Claude: [green]{st['c_same']}/{st['c_cmp']}[/] emails got exactly the same red flags as the published run")
    claude_complete = use_claude and len(os.listdir(cla_dir)) >= e.email_id.nunique()
    if use_claude and not claude_complete:
        con.print("  [yellow]Claude did not finish every email; its results are left out below.[/]")

    # ---- 3. simulation -------------------------------------------------------------------------------
    stage(3, "Simulation", "32 students x 5 times of day x every email, once per model")
    from src.agent_v2 import run_simulation_v2
    runs = {}
    with con.status("[cyan]simulating…[/]", spinner="dots"), contextlib.redirect_stdout(io.StringIO()):
        runs["Gemma 4"] = run_simulation_v2(emails_csv=csv, seed=42, population="students", cache_dir=gem_dir,
                                            extractor="ollama_v3", ollama_model=GEMMA)
        if claude_complete:     # every email cached, so no model is called here
            runs["Claude Sonnet 5.5"] = run_simulation_v2(emails_csv=csv, seed=42, population="students",
                                                          cache_dir=cla_dir, extractor="ollama_v3", ollama_model=GEMMA)
    for name, d in runs.items():
        d.to_csv(os.path.join(out, f"simulation_results_{name.split()[0].lower()}.csv"), index=False)
        con.print(f"  {name}: [bold]{len(d):,}[/] decisions = {d.agent_id.nunique()} students x "
                  f"{d.workday_hour.nunique()} times of day x {d.email_id.nunique()} emails")

    # ---- 4. results ----------------------------------------------------------------------------------
    stage(4, "Results", "phishing click rate by source; P(1st) from 2,000 email bootstrap resamples")
    from run_claude_corpus import per_email_clicks, ranking
    phish = sorted(e[e.actual_class == 1].source.unique())
    rk = {name: ranking(per_email_clicks(d), phish) for name, d in runs.items()}
    order_by = "Claude Sonnet 5.5" if "Claude Sonnet 5.5" in rk else "Gemma 4"
    T = Table(box=box.ROUNDED, header_style="bold")
    T.add_column("Phishing source")
    for name in rk:
        T.add_column(f"{name}\nclick rate (rank)", justify="right")
        T.add_column("P(1st)", justify="right")
    for s in sorted(phish, key=lambda s: rk[order_by][s][1]):
        hl = s == "hybrid_vtriad"
        cells = [f"[bold magenta]{LABEL[s]}[/]" if hl else LABEL[s]]
        for name in rk:
            v = rk[name][s]
            cells += [f"[bold magenta]{v[0]:.1%} ({v[1]})[/]" if hl else f"{v[0]:.1%} ({v[1]})", f"{v[2]:.1%}"]
        T.add_row(*cells)
    con.print(T)
    for name, d in runs.items():
        ben = d[d.actual_class == 0]
        yr = d[d.actual_class == 1].assign(c=lambda z: z.decision.eq("clicked")).groupby("group").c.mean()
        con.print(f"  {name}: genuine emails reported [green]{(ben.decision == 'reported').mean():.1%}[/] · by year "
                  + " · ".join(f"{k.split(' (')[0]} {v:.1%}" for k, v in yr.items()))
    if a.per_source:
        con.print(f"  [grey62]Sample of {len(e)} emails; the full run uses all 1,595.[/]")

    lines = [f"Gemma: {st['g_same']}/{st['g_cmp']} emails identical to the published red flags"]
    if use_claude:
        lines.append(f"Claude: {st['c_same']}/{st['c_cmp']} emails identical to the published red flags")
    lines.append(f"Output: {out}")
    con.print()
    con.print(Panel.fit("[bold]Done[/]\n" + "\n".join(lines), border_style="green"))


if __name__ == "__main__":
    main()
