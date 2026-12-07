"""Bake showcase/demo_data.json for showcase/demo.html (the guided demo page).

Reads only committed results; writes one small JSON file. Re-run after any results change:
    .venv/Scripts/python.exe scripts/build_demo_data.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
os.chdir(ROOT)

import pandas as pd  # noqa: E402

import demo_numbers as dn  # noqa: E402

LABEL = {
    "hybrid_vtriad": "V-Triad AI (persuasion)", "ceas08": "CEAS-08", "phishbowl": "Phish Bowl",
    "multi_llm": "Multi-LLM AI", "nazario": "Nazario", "plain_llm": "Plain LLM AI",
    "nigerian_fraud": "Nigerian fraud", "spamassassin_ham": "SpamAssassin ham",
    "enron_clean": "Enron", "trec07_ham": "TREC-07 ham",
}
KIND = {"hybrid_vtriad": "ai", "multi_llm": "ai", "plain_llm": "ai"}
SHOW_EMAILS = ((1476, "V-Triad AI (persuasion)"), (1224, "Plain LLM AI (naive)"))


def pct(s):
    return float(s.strip().rstrip("%"))


def main():
    e = pd.read_csv(dn.CORPUS, keep_default_na=False)
    corpus = [{"source": s, "label": LABEL.get(s, s), "phishing": int(c),
               "kind": "genuine" if c == 0 else KIND.get(s, "real"), "n": int(n)}
              for (c, s), n in e.groupby(["actual_class", "source"]).size().items()]
    corpus.sort(key=lambda r: (-r["phishing"], -r["n"]))

    from src.scenarios import YEAR_GROUPS
    years = [g["name"] if isinstance(g, dict) else str(g) for g in YEAR_GROUPS]

    r = pd.read_csv(dn.GEMMA_RES, usecols=["email_id", "decision"])
    clicks = r.assign(c=r.decision.eq("clicked")).groupby("email_id").c.mean()
    emails = []
    for eid, label in SHOW_EMAILS:
        row = e.set_index("email_id").loc[eid].copy()
        row["email_id"] = eid
        emails.append({
            "id": eid, "label": label, "sender": row.sender, "subject": row.subject, "body": row.body,
            "cues_gemma": dn.cues_of(row, "data/cue_cache_v3/gemma4-12b"),
            "cues_claude": dn.cues_of(row, "data/cue_cache_claude/claude-sonnet-5-5"),
            "click": round(float(clicks[eid]) * 100, 1),
        })

    lines = [l for l in open("results/claude_corpus_comparison.md", encoding="utf-8").read().splitlines()
             if l.startswith("|") and not l.startswith("|---")]
    rows = [[c.strip() for c in l.strip("|").split("|")] for l in lines]
    ranking = []
    for x in rows:
        if len(x) == 9 and x[0] != "source":
            g, gr = x[4].split(" (")
            c, cr = x[5].split(" (")
            ranking.append({"source": x[0], "label": LABEL.get(x[0], x[0]), "kind": KIND.get(x[0], "real"),
                            "n": int(x[1]), "cues_gemma": float(x[2]), "cues_claude": float(x[3]),
                            "click_gemma": pct(g), "rank_gemma": int(gr.rstrip(")")),
                            "click_claude": pct(c), "rank_claude": int(cr.rstrip(")")),
                            "p1_gemma": pct(x[6]), "p1_claude": pct(x[7])})
    ham = [x for x in rows if len(x) == 6 and x[0] != "source"]
    genuine = {"n": sum(int(x[1]) for x in ham),
               "fp_max": max(max(pct(x[4]), pct(x[5])) for x in ham)}

    led = [json.loads(x) for x in open("results/claude_batch_ledger.jsonl", encoding="utf-8")]
    by_year = {}
    for name, f in (("gemma", dn.GEMMA_RES), ("claude", "results/claude_corpus_results.csv")):
        d = pd.read_csv(f, usecols=["group", "decision", "actual_class"])
        y = d[d.actual_class == 1].assign(c=lambda z: z.decision.eq("clicked")).groupby("group").c.mean()
        by_year[name] = {k: round(v * 100, 1) for k, v in y.items()}

    items = json.load(open("showcase/quiz_items.json", encoding="utf-8"))
    tr = pd.read_csv("results/turing_eval_results.csv", usecols=["actual_class", "decision"])
    quiz = {"n": len(items), "phishing": sum(int(i["is_phishing"]) for i in items),
            "sim_click": round(tr[tr.actual_class == 1].decision.eq("clicked").mean() * 100, 1)}

    out = {"corpus": corpus, "n_emails": len(e), "years": years, "decisions": len(e) * 32 * 5,
           "emails": emails, "ranking": ranking, "genuine": genuine,
           "claude_cost": round(sum(x["cost_usd"] for x in led), 2), "cost_cap": 3.0,
           "by_year": by_year, "quiz": quiz}
    with open("showcase/demo_data.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("wrote showcase/demo_data.json")


if __name__ == "__main__":
    main()
