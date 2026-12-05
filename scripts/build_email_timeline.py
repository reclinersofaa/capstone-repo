"""Build showcase/email_timeline.json: per-email click rate through the workday,
and which simulated employees clicked and why.

For each phishing source the email chosen is the one whose overall click rate is
the median of that source, so the demo does not cherry-pick the most dramatic case.
"""
import json
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.scenarios import YEAR_GROUPS  # noqa: E402

RESULTS = ROOT / "data" / "simulation_results_v3.csv"
EVIDENCE = ROOT / "showcase" / "evidence_items.json"
OUT = ROOT / "showcase" / "email_timeline.json"
PHISHING_SOURCES = ["ceas08", "phishbowl", "hybrid_vtriad", "nazario",
                    "nigerian_fraud", "multi_llm", "plain_llm"]

# agent_id "stu_<year><student>" -- see src/scenarios.py build_student_agents(). YEAR_GROUPS is
# insertion-ordered Year 1..4, so the first digit maps straight to a group name. ("dept" in the
# JSON keys is kept for page compatibility; it now holds the year group.)
DEPT_NAMES = list(YEAR_GROUPS.keys())

# Not shown on a public page: adult/pharmacy spam (CEAS-08 is mostly this).
EXPLICIT = re.compile(r"f\W*u\W*c\W*k|\bsex|penis|viagra|cialis|erect|manhood|enlarg|love (?:muscle|wand)|"
                      r"porn|nude|horny|bedroom|intimate|\bmeds?\b|medication|pharmac|pills", re.I)


# Not shown either: the link names a second (fictional) company that conflicts with the sender's
# domain while suspicious_sender did not fire -- a glaring mismatch the cue list never mentions.
BRAND_CONFLICT = {1553, 1538, 1476, 1017, 814}


def _text(ev) -> str:
    return "" if ev is None else f"{ev.get('subject', '')} {ev.get('body', '')}"


def department_of(agent_id: str) -> str:
    digits = agent_id.split("_", 1)[1]  # "11" -> dept 1, within-dept 1
    d_idx = int(digits[0]) - 1
    return DEPT_NAMES[d_idx] if 0 <= d_idx < len(DEPT_NAMES) else "unknown"


def main():
    if not RESULTS.exists():
        sys.exit(f"missing {RESULTS}")
    if not EVIDENCE.exists():
        sys.exit(f"missing {EVIDENCE}; run scripts/build_evidence_items.py first")

    df = pd.read_csv(RESULTS)
    df = df[df["actual_class"] == 1].copy()
    HOURS = sorted(float(h) for h in df["workday_hour"].unique())   # 9am-5pm for the student cohort
    df["clicked"] = (df["decision"] == "clicked").astype(int)
    evidence = {str(e.get("email_id")): e for e in json.loads(EVIDENCE.read_text(encoding="utf-8"))}

    # Email-level click rate, per source, to choose the median email.
    per_email = df.groupby(["source", "email_id"])["clicked"].mean().reset_index()

    emails = []
    for src in PHISHING_SOURCES:
        rows = per_email[per_email["source"] == src].sort_values("clicked").reset_index(drop=True)
        if rows.empty:
            sys.exit(f"no phishing rows for source {src}")
        # The median click rate decides; among emails at (or nearest) that rate, take the first
        # (by id) that is not sexually explicit spam -- many CEAS-08 rows tie at the median.
        med = rows["clicked"].iloc[len(rows) // 2]
        rows = rows.assign(gap=(rows["clicked"] - med).abs()).sort_values(["gap", "email_id"])
        mid = next((r for _, r in rows.iterrows()
                    if int(r["email_id"]) not in BRAND_CONFLICT
                    and not EXPLICIT.search(_text(evidence.get(str(r["email_id"]))))), rows.iloc[0])
        eid = mid["email_id"]
        sub = df[(df["source"] == src) & (df["email_id"] == eid)]
        ev = evidence.get(str(eid))
        if ev is None:
            # Email has no cues in evidence_items; fall back to the subject/body from the corpus.
            sys.exit(f"email {eid} ({src}) not in evidence_items.json")

        hourly = []
        for h in HOURS:
            hs = sub[sub["workday_hour"] == h]
            hourly.append(round(100 * hs["clicked"].mean(), 1))

        agents = []
        for aid, grp in sub.groupby("agent_id"):
            grp = grp.sort_values("workday_hour")
            steps = []
            for _, r in grp.iterrows():
                cues = r["cues_perceived"]
                cues = [] if pd.isna(cues) else re.findall(r"[a-z_]+", str(cues))
                steps.append({
                    "h": float(r["workday_hour"]),
                    "d": r["decision"],
                    "cues": cues,
                    "s": int(r["suspicion_counter"]),
                    "t": round(float(r["suspicion_threshold"]), 2),
                })
            agents.append({"id": aid, "dept": department_of(aid), "steps": steps})

        # Per-year-group click rate at each hour (8 students per year x 4 years = 32).
        dept_hourly = {d: [] for d in DEPT_NAMES}
        for h in HOURS:
            hs = sub[sub["workday_hour"] == h].copy()
            hs["dept"] = hs["agent_id"].map(department_of)
            for d in DEPT_NAMES:
                rows_d = hs[hs["dept"] == d]
                dept_hourly[d].append(round(100 * rows_d["clicked"].mean(), 1) if len(rows_d) else None)

        emails.append({
            "source": src,
            "email_id": str(eid),
            "overall_click_pct": round(100 * float(mid["clicked"]), 1),
            "subject": ev.get("subject", ""),
            "sender": ev.get("sender", ""),
            "body": ev.get("body", ""),
            "attachments": ev.get("attachments", ""),
            "cues": ev.get("cues", []),
            "hours": HOURS,
            "hourly_click_pct": hourly,
            "dept_hourly": dept_hourly,
            "agents": agents,
        })

    OUT.write_text(json.dumps({"emails": emails}, ensure_ascii=False), encoding="utf-8")
    for e in emails:
        print(f"{e['source']:16s} email {e['email_id']:>6s}  overall {e['overall_click_pct']:5.1f}%  "
              f"hourly {e['hourly_click_pct']}")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
