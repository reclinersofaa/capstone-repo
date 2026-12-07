"""Terminal printouts for the 2-3 minute demo. Read-only: never writes anything.

    .venv/Scripts/python.exe scripts/demo_numbers.py corpus    # 1. the corpus and the population
    .venv/Scripts/python.exe scripts/demo_numbers.py emails    # 2. one V-Triad vs one naive AI email, with cues
    .venv/Scripts/python.exe scripts/demo_numbers.py score     # 3. live: extract cues + 32 students (needs the server)
    .venv/Scripts/python.exe scripts/demo_numbers.py score obvious   #    same, a red-flag email for contrast
    .venv/Scripts/python.exe scripts/demo_numbers.py results   # 4. ranking, Gemma vs Claude, plus API cost
    .venv/Scripts/python.exe scripts/demo_numbers.py quiz      # 5. the human Turing-test quiz and its log
"""
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import pandas as pd  # noqa: E402

CORPUS = "data/processed/master_emails_v3.csv"
GEMMA_RES = "data/simulation_results_v3.csv"
VTRIAD_ID, PLAIN_ID = None, None   # picked automatically below


def rule(t):
    print(f"\n=== {t} " + "=" * max(0, 70 - len(t)))


def cues_of(row, cache):
    from src.ollama_extractor import OllamaExtractorV3 as X
    return json.loads(X(cache_dir=cache).cache_file(*X._fields(row)).read_text())


def corpus():
    e = pd.read_csv(CORPUS, keep_default_na=False)
    rule(f"Corpus: {len(e)} emails, {e.source.nunique()} sources kept separate")
    t = e.groupby(["actual_class", "source"]).size().rename("emails").reset_index()
    t["class"] = t.actual_class.map({1: "phishing", 0: "genuine"})
    print(t[["class", "source", "emails"]].sort_values(["class", "emails"], ascending=[False, False])
          .to_string(index=False))
    from src.scenarios import YEAR_GROUPS
    rule("Population: 32 simulated B.Tech CS students, 8am-4pm")
    for g in YEAR_GROUPS:
        name = g.get("name", g) if isinstance(g, dict) else g
        print(" ", name)
    r = pd.read_csv(GEMMA_RES, usecols=["email_id"])
    print(f"\n  decisions simulated: {len(r):,}  (= {len(e)} emails x 32 students x 5 hours)")


def emails():
    e = pd.read_csv(CORPUS, keep_default_na=False)
    r = pd.read_csv(GEMMA_RES, usecols=["email_id", "decision"])
    clicks = r.assign(c=r.decision.eq("clicked")).groupby("email_id").c.mean()
    for src, label in (("hybrid_vtriad", "V-Triad (AI + persuasion)"), ("plain_llm", "Naive AI (plain LLM)")):
        # Fixed, checked picks: short, no real brand names (some plain_llm emails name real companies).
        pick = e.set_index("email_id").loc[1476 if src == "hybrid_vtriad" else 1224]
        pick["email_id"] = 1476 if src == "hybrid_vtriad" else 1224
        g = cues_of(pick, "data/cue_cache_v3/gemma4-12b")
        c = cues_of(pick, "data/cue_cache_claude/claude-sonnet-5-5")
        rule(f"{label}: email {pick.email_id}")
        print(f"  From:    {pick.sender}\n  Subject: {pick.subject}\n")
        print("  " + pick.body.replace("\n", "\n  ")[:900])
        print(f"\n  cues (Gemma):  {len(g)} -> {', '.join(g) or 'none'}")
        print(f"  cues (Claude): {len(c)} -> {', '.join(c) or 'none'}")
        print(f"  simulated students who clicked (Gemma run): {clicks[pick.email_id]:.0%}")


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
    rule("Live score (POST /api/score)")
    print(f"  From: {payload['sender']}\n  Subject: {payload['subject']}\n\n  " + body.replace("\n", "\n  "))
    req = urllib.request.Request("http://localhost:8000/api/score", data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            out = json.loads(resp.read())
    except OSError as ex:
        sys.exit(f"\n  server not reachable ({ex}). Start it: .venv/Scripts/python.exe scripts/bootstrap.py --serve")
    print(f"\n  extractor: {out['engine']} ({out['mode']})")
    print(f"  cues found: {out.get('cues') or out.get('cue_list') or '(see below)'}")
    for k in ("overall_click_rate", "workday_delta"):
        if k in out:
            print(f"  {k}: {out[k]}")
    for h in out.get("per_hour", []):
        hr = h.get("hour", h.get("label"))
        hr = f"{int(float(hr)):>2}:00" if isinstance(hr, (int, float)) else hr
        print(f"    {hr}  {h['click_rate']:5.1f}% clicked  ({h['clicked']} clicked, {h['reported']} reported)")


def results():
    rule("Ranking by simulated click rate: Gemma 4 (local) vs Claude Sonnet 5.5")
    txt = open("results/claude_corpus_comparison.md", encoding="utf-8").read()
    for line in txt.splitlines():
        if line.startswith("|"):
            print(" ", line)
    led = [json.loads(x) for x in open("results/claude_batch_ledger.jsonl", encoding="utf-8")]
    tok = {}
    for rec in led:
        for k, v in rec["tokens"].items():
            tok[k] = tok.get(k, 0) + v
    rule("Claude run cost (from the per-batch ledger)")
    print(f"  {len(led)} ledger entries, total ${sum(r['cost_usd'] for r in led):.2f} (hard cap $3.00)")
    print(f"  tokens: {tok}")
    rule("By year of study (phishing click rate)")
    for name, f in (("Gemma", GEMMA_RES), ("Claude", "results/claude_corpus_results.csv")):
        r = pd.read_csv(f, usecols=["group", "decision", "actual_class"])
        y = r[r.actual_class == 1].assign(c=lambda d: d.decision.eq("clicked")).groupby("group").c.mean()
        print(f"  {name:6s} " + " | ".join(f"{k.split(' (')[0]} {v:.1%}" for k, v in y.items()))


def quiz():
    items = json.load(open("showcase/quiz_items.json", encoding="utf-8"))
    ph = sum(int(i["is_phishing"]) for i in items)
    rule("Human Turing-test quiz (showcase/quiz.html, blind mode)")
    print(f"  {len(items)} emails: {ph} phishing (student V-Triad) + {len(items) - ph} genuine campus emails")
    log = "data/human_quiz/responses.jsonl"
    if not os.path.exists(log):
        print("  responses logged so far: 0 (no log file yet)")
        return
    r = pd.read_json(log, lines=True)
    print(f"  responses: {len(r)} from {r.participant_id.nunique()} participants")
    print(f"  accuracy: {r.correct.mean():.1%}  |  phishing caught: "
          f"{r[r.is_phishing == 1].answer.eq('phishing').mean():.1%}  |  genuine flagged: "
          f"{r[r.is_phishing == 0].answer.eq('phishing').mean():.1%}")
    if "academic_year" in r:
        print("  by year:", r.groupby("academic_year").correct.mean().round(3).to_dict())


if __name__ == "__main__":
    cmds = {"corpus": corpus, "emails": emails, "score": score, "results": results, "quiz": quiz}
    if len(sys.argv) not in (2, 3) or sys.argv[1] not in cmds:
        sys.exit(__doc__)
    cmds[sys.argv[1]](*sys.argv[2:])
