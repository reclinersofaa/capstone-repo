"""Live end-to-end pipeline run for the guided demo (showcase/demo.html, step "Full run").

Takes a small sample of corpus emails (one per source), extracts red flags with BOTH extractors live
(no cache reads, no cache writes), runs the 32 students on each set of flags, and streams every step as
NDJSON so the page can show it happening. It then compares each fresh extraction against the committed
cache for that email (read-only), which shows how reproducible the published run is.

    gemma4:12b via local Ollama   -> OllamaExtractorV3.call_v3 (same prompt, parser and rules as the corpus run)
    claude-sonnet-5-5 via the API -> same request shape as the $1.48 batch run (thinking off, JSON schema,
                                     max_tokens 300, cached rule block), on the standard (non-batch) API

Claude spend is capped twice: DEMO_CAP_USD for all demo runs together (ledger:
results/claude_demo_ledger.jsonl) and the project-wide MAX_BUDGET_USD across both ledgers.
"""
import json
import queue
import threading
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CORPUS = ROOT / "data" / "processed" / "master_emails_v3.csv"
GEMMA_CACHE = ROOT / "data" / "cue_cache_v3" / "gemma4-12b"
CLAUDE_CACHE = ROOT / "data" / "cue_cache_claude" / "claude-sonnet-5-5"
DEMO_LEDGER = ROOT / "results" / "claude_demo_ledger.jsonl"
DEMO_CAP_USD = 0.50
WORST_PER_EMAIL = 0.03     # standard price, rule block written fresh every time: far above the real ~$0.003
ORDER = ["hybrid_vtriad", "ceas08", "phishbowl", "multi_llm", "nazario", "plain_llm", "nigerian_fraud",
         "spamassassin_ham"]
LABEL = {"hybrid_vtriad": "V-Triad AI", "ceas08": "CEAS-08", "phishbowl": "Phish Bowl", "multi_llm": "Multi-LLM AI",
         "nazario": "Nazario", "plain_llm": "Plain LLM AI", "nigerian_fraud": "Nigerian fraud",
         "spamassassin_ham": "Genuine (SpamAssassin)"}

_LOCK = threading.Lock()   # one pipeline run at a time (one GPU, one budget)


def _spent(path):
    if not path.exists():
        return 0.0
    return sum(json.loads(l)["cost_usd"] for l in path.read_text(encoding="utf-8").splitlines() if l.strip())


def budget():
    from src.claude_extractor import LEDGER, MAX_BUDGET_USD
    demo, corpus = _spent(DEMO_LEDGER), _spent(ROOT / LEDGER)
    return {"demo_spent": round(demo, 4), "demo_cap": DEMO_CAP_USD, "total_spent": round(demo + corpus, 4),
            "total_cap": MAX_BUDGET_USD}


def sample(seed: int):
    """One email per source, short enough to read on screen; `seed` picks a different set each run."""
    e = pd.read_csv(CORPUS, keep_default_na=False)
    e = e[e.source.isin(ORDER) & e.body.str.len().between(150, 1200)]
    picks = [e[e.source == s].sample(1, random_state=seed + i).iloc[0] for i, s in enumerate(ORDER)]
    return picks


def _cached(cache_dir, fields):
    from src.cue_rules_v3 import cache_key_v3
    f = cache_dir / f"cue_{cache_key_v3(*fields)}.json"
    return json.loads(f.read_text()) if f.exists() else None


def _claude_call(client, fields):
    from src.claude_extractor import DEFAULT_CLAUDE, batch_params, split_prompt, usage_cost
    from src.cue_rules_v3 import VALID_CUES_V3, apply_absent_field_rules
    system_text, email_text = split_prompt(*fields)
    p = batch_params(DEFAULT_CLAUDE, system_text, email_text)
    p["system"][0]["cache_control"] = {"type": "ephemeral"}      # 5-minute cache: cheaper write for a short demo
    r = client.messages.create(**p)
    toks, cost = usage_cost(r.usage, "standard")
    with DEMO_LEDGER.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "id": r.id, "tokens": toks,
                            "cost_usd": round(cost, 6)}) + "\n")
    if r.stop_reason != "end_turn":
        raise RuntimeError(f"stop_reason={r.stop_reason}")
    text = "".join(b.text for b in r.content if b.type == "text")
    # same post-processing as the batch run (claude_extractor.ClaudeBatchExtractor.run)
    cues = [c for c in dict.fromkeys(json.loads(text)["cues"]) if c in VALID_CUES_V3]
    cues = apply_absent_field_rules(cues, fields[1], fields[4])
    return cues, cost, toks


def run(seed: int = 7):
    """Generator of event dicts. Gemma and Claude run in parallel threads; students are simulated here."""
    from server.scorer import OLLAMA_MODEL, score_email
    from src.ollama_extractor import OllamaExtractorV3

    if not _LOCK.acquire(blocking=False):
        yield {"type": "error", "message": "A full run is already in progress."}
        return
    try:
        b = budget()
        rows = sample(seed)
        if b["demo_spent"] + len(rows) * WORST_PER_EMAIL > b["demo_cap"] or \
                b["total_spent"] + len(rows) * WORST_PER_EMAIL > b["total_cap"]:
            yield {"type": "error", "message": f"Claude demo budget reached (${b['demo_spent']:.2f} of ${b['demo_cap']:.2f})."}
            return
        gemma = OllamaExtractorV3(model=OLLAMA_MODEL, cache_dir=str(ROOT / "data" / "cue_cache_live_v3"))
        if not gemma.is_available():
            yield {"type": "error", "message": "Local Ollama (gemma4:12b) is not reachable."}
            return
        import anthropic
        import src.claude_extractor  # noqa: F401  (loads ANTHROPIC_API_KEY from .env)
        client = anthropic.Anthropic(max_retries=2)

        items = []
        for r in rows:
            f = OllamaExtractorV3._fields(r)
            items.append({"id": int(r.email_id), "source": r.source, "label": LABEL[r.source],
                          "phishing": int(r.actual_class), "subject": r.subject, "sender": r.sender,
                          "fields": f})
        yield {"type": "start", "budget": b, "engines": {"gemma": OLLAMA_MODEL, "claude": "claude-sonnet-5-5"},
               "emails": [{k: v for k, v in it.items() if k != "fields"} for it in items]}

        q = queue.Queue()

        def worker(name, fn):
            for it in items:
                q.put({"type": "working", "engine": name, "id": it["id"]})
                t0 = time.time()
                try:
                    out = fn(it["fields"])
                    cues, extra = (out[0], {"cost_usd": round(out[1], 5)}) if name == "claude" else (out, {})
                    q.put({"type": "cues", "engine": name, "id": it["id"], "cues": cues,
                           "ms": int((time.time() - t0) * 1000), **extra})
                except Exception as ex:
                    q.put({"type": "fail", "engine": name, "id": it["id"], "message": str(ex)[:200]})
            q.put({"type": "_end", "engine": name})

        threads = [threading.Thread(target=worker, args=("gemma", lambda f: gemma.call_v3(*f)), daemon=True),
                   threading.Thread(target=worker, args=("claude", lambda f: _claude_call(client, f)), daemon=True)]
        t_start = time.time()
        for t in threads:
            t.start()

        by_id = {it["id"]: it for it in items}
        live = {"gemma": {}, "claude": {}}
        cost, ended = 0.0, 0
        while ended < 2:
            ev = q.get()
            if ev["type"] == "_end":
                ended += 1
                yield {"type": "engine_done", "engine": ev["engine"], "seconds": round(time.time() - t_start, 1)}
                continue
            if ev["type"] == "cues":
                it = by_id[ev["id"]]
                cache = GEMMA_CACHE if ev["engine"] == "gemma" else CLAUDE_CACHE
                ev["committed"] = _cached(cache, it["fields"])
                ev["click_rate"] = score_email(ev["cues"])["overall_click_rate"]
                live[ev["engine"]][ev["id"]] = ev
                cost += ev.get("cost_usd", 0)
            yield ev

        summary = {}
        for eng, got in live.items():
            ph = [v["click_rate"] for k, v in got.items() if by_id[k]["phishing"]]
            same = [set(v["cues"]) == set(v["committed"]) for v in got.values() if v["committed"] is not None]
            jac = [len(set(v["cues"]) & set(v["committed"])) / len(set(v["cues"]) | set(v["committed"]))
                   if set(v["cues"]) | set(v["committed"]) else 1.0
                   for v in got.values() if v["committed"] is not None]
            summary[eng] = {"done": len(got), "phish_click": round(sum(ph) / len(ph), 1) if ph else None,
                            "exact_match": sum(same), "compared": len(same),
                            "jaccard": round(sum(jac) / len(jac), 2) if jac else None}
        yield {"type": "done", "summary": summary, "claude_cost": round(cost, 4),
               "seconds": round(time.time() - t_start, 1), "budget": budget()}
    finally:
        _LOCK.release()
