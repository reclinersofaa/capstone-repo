"""v3.1 cue extraction with Claude (Anthropic API) — a robustness check on the gemma4:12b extractor.

Same prompt (cue_rules_v3.format_prompt), same parser (parse_cues + apply_absent_field_rules), same
content-hash cache key as OllamaExtractorV3; only the model behind the call changes. Its cache must be a
separate folder (e.g. data/cue_cache_student_trials/claude-sonnet-5-5) — cue counts are comparable only
within one extractor.

Failure handling follows the project rule that a failed call must never become "no cues":
  * refusal, max_tokens or an empty answer RAISES after retries (never cached);
  * no server-side fallback model is configured on purpose: a fallback would silently mix a second
    extractor into the cache.
The key is read from ANTHROPIC_API_KEY in .env (server-side only).

    .venv/Scripts/python.exe -m src.claude_extractor --test     # one cue-rich + one benign email, raw output
"""
import json
import time

from dotenv import load_dotenv

from .ollama_extractor import OllamaExtractorV3

load_dotenv()

DEFAULT_CLAUDE = "claude-sonnet-5-5"


class ClaudeExtractorV3(OllamaExtractorV3):
    def __init__(self, model: str = DEFAULT_CLAUDE, cache_dir: str = "data/cue_cache_student_trials/claude-sonnet-5-5",
                 effort: str = "high", **kw):
        super().__init__(model=model, cache_dir=cache_dir, **kw)
        import anthropic
        self._anthropic = anthropic
        self.client = anthropic.Anthropic(max_retries=4)
        self.effort = effort

    def is_available(self) -> bool:
        try:
            self.client.models.retrieve(self.model)
            return True
        except self._anthropic.APIError:
            return False

    def call_v3(self, subject, sender, body, urls, attachments, retries: int = 3, raw: bool = False):
        from .cue_rules_v3 import apply_absent_field_rules, format_prompt, parse_cues
        prompt = format_prompt(subject, sender, body, urls, attachments)
        last = None
        for attempt in range(retries):
            try:
                r = self.client.messages.create(
                    model=self.model, max_tokens=16000,
                    output_config={"effort": self.effort},
                    messages=[{"role": "user", "content": prompt}],
                )
                if r.stop_reason == "refusal":
                    cat = getattr(r.stop_details, "category", None) if r.stop_details else None
                    raise RuntimeError(f"refusal (category={cat})")
                if r.stop_reason == "max_tokens":
                    raise RuntimeError("hit max_tokens before the answer finished")
                text = "".join(b.text for b in r.content if b.type == "text").strip()
                if not text:
                    raise RuntimeError(f"empty text (stop_reason={r.stop_reason})")
                cues = apply_absent_field_rules(parse_cues(text), sender, attachments)
                return (cues, text, r) if raw else cues
            except (self._anthropic.AuthenticationError, self._anthropic.NotFoundError,
                    self._anthropic.PermissionDeniedError):
                raise   # configuration problem: retrying cannot help
            except Exception as ex:  # refusal / truncation / parse / transient API error: retry, then fail loudly
                last = ex
                time.sleep(2 * (attempt + 1))
        raise RuntimeError(f"Claude v3 extraction failed after {retries} attempts: {type(last).__name__}: {last}")

    def extract_batch(self, emails_df, batch_size: int = 1) -> dict:
        """Cache-first; emails that fail are reported, not cached, and do not stop the run."""
        results, failed = {}, []
        todo = [row for _, row in emails_df.iterrows() if not self.cache_file(*self._fields(row)).exists()]
        print(f"  [claude v3] {len(emails_df) - len(todo)} cached, {len(todo)} to extract (model={self.model})", flush=True)
        t0 = time.time()
        for i, row in enumerate(todo, 1):
            f = self._fields(row)
            try:
                cues = self.call_v3(*f)
            except Exception as ex:
                failed.append((row["email_id"], str(ex)[:160]))
                print(f"  [claude v3] FAILED {row['email_id']}: {str(ex)[:160]}", flush=True)
                continue
            self.cache_file(*f).write_text(json.dumps(cues))
            if i % 25 == 0 or i == len(todo):
                el = time.time() - t0
                print(f"  [claude v3] {i}/{len(todo)}  {el/60:.1f} min elapsed", flush=True)
        for _, row in emails_df.iterrows():
            cp = self.cache_file(*self._fields(row))
            if cp.exists():
                results[row["email_id"]] = json.loads(cp.read_text())
        self.failed = failed
        return results


# ---------------------------------------------------------------------------------------------------------
# Budget-capped batch extraction (Message Batches API) for the full corpus.
#
# Differences from ClaudeExtractorV3 above, all for cost:
#   * Message Batches API (50% price on every token class).
#   * The fixed rule block (everything before "Email:") is the system prompt with a 1-hour cache_control
#     marker; the email itself is the user message. Same text as format_prompt(), split in two.
#   * Thinking off ({"type": "between_tools"}), structured JSON output ({"cues": [...]} with an enum of the
#     10 cue names), max_tokens 300.
#   * Hard budget: MAX_BUDGET_USD. Every chunk is sized so that even if EVERY request in it missed the
#     cache, the running total could not pass the cap; after each chunk the projected total (spent +
#     remaining x observed cost per email) is checked and the run stops cleanly if it reaches 95% of the cap.
#   * Every request's exact usage is billed into a ledger (results/claude_batch_ledger.jsonl), which is
#     re-read on start so the cap holds across re-runs.
# ---------------------------------------------------------------------------------------------------------
MAX_BUDGET_USD = 3.00
BATCH_MAX_TOKENS = 300
LEDGER = "results/claude_batch_ledger.jsonl"
# USD per million tokens, Claude Sonnet 5.5. Batch = 50% of standard on every token class.
PRICE = {
    "standard": {"input": 2.00, "output": 10.00, "write_5m": 2.50, "write_1h": 4.00, "read": 0.10},
    "batch":    {"input": 1.00, "output": 5.00,  "write_5m": 1.25, "write_1h": 2.00, "read": 0.05},
}
EMAIL_SPLIT = "\n\nEmail:\nSubject: "


def split_prompt(subject, sender, body, urls, attachments):
    """(static rule block, email part) — together exactly format_prompt()'s text."""
    from .cue_rules_v3 import format_prompt
    p = format_prompt(subject, sender, body, urls, attachments)
    i = p.index(EMAIL_SPLIT)
    return p[:i], p[i + 2:]


def _schema():
    from .cue_rules_v3 import VALID_CUES_V3
    return {"type": "json_schema", "schema": {
        "type": "object",
        "properties": {"cues": {"type": "array", "items": {"type": "string", "enum": VALID_CUES_V3}}},
        "required": ["cues"], "additionalProperties": False}}


def batch_params(model, system_text, email_text):
    return {
        "model": model, "max_tokens": BATCH_MAX_TOKENS,
        "thinking": {"type": "between_tools"},
        "output_config": {"format": _schema()},
        "system": [{"type": "text", "text": system_text, "cache_control": {"type": "ephemeral", "ttl": "1h"}}],
        "messages": [{"role": "user", "content": email_text}],
    }


def usage_cost(u, tier):
    p = PRICE[tier]
    cc = getattr(u, "cache_creation", None)
    if cc is not None:
        w1h = getattr(cc, "ephemeral_1h_input_tokens", 0) or 0
        w5m = getattr(cc, "ephemeral_5m_input_tokens", 0) or 0
    else:   # no TTL breakdown: bill every write at the dearer 1-hour rate
        w1h, w5m = u.cache_creation_input_tokens or 0, 0
    toks = {"input": u.input_tokens or 0, "output": u.output_tokens or 0, "write_1h": w1h, "write_5m": w5m,
            "read": u.cache_read_input_tokens or 0}
    return toks, sum(toks[k] * p[k] for k in toks) / 1e6


class ClaudeBatchExtractor:
    def __init__(self, model: str = DEFAULT_CLAUDE, cache_dir: str = f"data/cue_cache_claude/{DEFAULT_CLAUDE}",
                 cap: float = MAX_BUDGET_USD, ledger: str = LEDGER):
        import anthropic
        from pathlib import Path
        self.model, self.cap, self.ledger = model, cap, Path(ledger)
        self.cache = OllamaExtractorV3(cache_dir=cache_dir)   # only for cache_file()/_fields(): same key
        self.client = anthropic.Anthropic(max_retries=4)

    # -- ledger -------------------------------------------------------------------------------------
    def spent(self):
        if not self.ledger.exists():
            return 0.0
        return sum(json.loads(line)["cost_usd"] for line in self.ledger.open(encoding="utf-8"))

    def _log(self, rec):
        self.ledger.parent.mkdir(parents=True, exist_ok=True)
        with self.ledger.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
        print(f"  [ledger] {rec['kind']} n={rec.get('n', 1)} tokens={rec['tokens']} cost=${rec['cost_usd']:.4f} "
              f"total=${self.spent():.4f} / cap ${self.cap:.2f}", flush=True)

    # -- estimate -----------------------------------------------------------------------------------
    def estimate(self, emails_df, workers: int = 6):
        """Exact input tokens via the free count_tokens endpoint, and the cost under three cache scenarios."""
        from concurrent.futures import ThreadPoolExecutor
        rows = [self.cache._fields(r) for _, r in emails_df.iterrows()]
        system_text = split_prompt(*rows[0])[0]

        def count(f):
            s, e = split_prompt(*f)
            p = batch_params(self.model, s, e)
            return self.client.messages.count_tokens(model=self.model, system=p["system"], messages=p["messages"],
                                                     thinking=p["thinking"], output_config=p["output_config"]
                                                     ).input_tokens
        with ThreadPoolExecutor(workers) as ex:
            totals = list(ex.map(count, rows))
        sys_only = self.client.messages.count_tokens(
            model=self.model, system=[{"type": "text", "text": system_text}],
            messages=[{"role": "user", "content": "x"}]).input_tokens
        n, tot = len(rows), sum(totals)
        email_part = tot - n * sys_only   # tokens that are never cached
        out = n * 40                      # observed: a JSON cue list is 10-60 tokens
        b = PRICE["batch"]
        hit = (n * sys_only * b["read"] + email_part * b["input"] + out * b["output"]) / 1e6
        miss_write = (n * sys_only * b["write_1h"] + email_part * b["input"] + out * b["output"]) / 1e6
        return {"emails": n, "total_input_tokens": tot, "system_tokens": sys_only, "email_tokens": email_part,
                "est_output_tokens": out,
                "usd_all_cache_hits": round(hit, 3), "usd_all_misses_1h_writes": round(miss_write, 3),
                "worst_usd_per_email": (sys_only * b["write_1h"] + (email_part / n) * 2 * b["input"]
                                        + BATCH_MAX_TOKENS * b["output"]) / 1e6}

    # -- run ----------------------------------------------------------------------------------------
    def prewarm(self, system_text):
        """One standard (non-batch) request with the identical system block writes the 1-hour cache entry."""
        r = self.client.messages.create(**batch_params(self.model, system_text, "Email:\nSubject: (none)\nFrom: "
                                                       "(sender not recorded)\nAttachments: none\nURLs found: none\nBody:\n"))
        toks, cost = usage_cost(r.usage, "standard")
        self._log({"kind": "prewarm", "tokens": toks, "cost_usd": cost, "t": time.strftime("%H:%M:%S")})

    def run(self, emails_df, worst_per_email: float, first_chunk: int = 60, poll_s: int = 20):
        from .cue_rules_v3 import VALID_CUES_V3, apply_absent_field_rules
        todo = [r for _, r in emails_df.iterrows() if not self.cache.cache_file(*self.cache._fields(r)).exists()]
        print(f"  [claude batch] {len(emails_df) - len(todo)} cached, {len(todo)} to extract; "
              f"spent so far ${self.spent():.4f}", flush=True)
        if not todo:
            return {"done": True, "failed": []}
        system_text = split_prompt(*self.cache._fields(todo[0]))[0]
        if self.spent() + worst_per_email * 2 > self.cap:
            return {"done": False, "stopped": "budget", "failed": []}
        self.prewarm(system_text)
        failed, chunk_i, retried = [], 0, set()
        batch_cost, batch_n = 0.0, 0
        while todo:
            room = self.cap - self.spent() - 0.05                          # 5-cent safety margin
            n_max = int(room // worst_per_email)
            if batch_n:                                                      # projection on observed cost
                per = batch_cost / batch_n
                proj = self.spent() + len(todo) * per
                print(f"  [budget] observed ${per:.5f}/email -> projected total ${proj:.3f}", flush=True)
                if proj >= 0.95 * self.cap:
                    return {"done": False, "stopped": f"projected ${proj:.2f} >= 95% of cap", "failed": failed}
            n = min(len(todo), n_max, first_chunk if chunk_i == 0 else len(todo))
            if n <= 0:
                return {"done": False, "stopped": "budget: no room for another worst-case chunk", "failed": failed}
            chunk, todo = todo[:n], todo[n:]
            ids = {}
            reqs = []
            for r in chunk:
                f = self.cache._fields(r)
                cid = f"e{int(r['email_id'])}"
                ids[cid] = (r, f)
                reqs.append({"custom_id": cid, "params": batch_params(self.model, system_text, split_prompt(*f)[1])})
            b = self.client.messages.batches.create(requests=reqs)
            print(f"  [claude batch] chunk {chunk_i}: {n} requests, batch {b.id}", flush=True)
            while True:
                b = self.client.messages.batches.retrieve(b.id)
                if b.processing_status == "ended":
                    break
                time.sleep(poll_s)
            toks_sum, cost_sum, ok = {}, 0.0, 0
            for res in self.client.messages.batches.results(b.id):
                r, f = ids[res.custom_id]
                if res.result.type != "succeeded":   # errored/expired/canceled: not billed; retry once
                    if res.custom_id in retried:
                        failed.append((res.custom_id, res.result.type))
                    else:
                        retried.add(res.custom_id)
                        todo.append(r)
                    continue
                m = res.result.message
                t, c = usage_cost(m.usage, "batch")
                cost_sum += c
                for k, v in t.items():
                    toks_sum[k] = toks_sum.get(k, 0) + v
                text = "".join(x.text for x in m.content if x.type == "text").strip()
                if m.stop_reason != "end_turn" or not text:
                    failed.append((res.custom_id, f"stop_reason={m.stop_reason}"))
                    continue
                try:
                    cues = [c for c in dict.fromkeys(json.loads(text)["cues"]) if c in VALID_CUES_V3]
                except (ValueError, KeyError, TypeError):
                    failed.append((res.custom_id, f"unparseable: {text[:80]!r}"))
                    continue
                cues = apply_absent_field_rules(cues, f[1], f[4])
                self.cache.cache_file(*f).write_text(json.dumps(cues))
                ok += 1
            self._log({"kind": "batch", "batch_id": b.id, "n": n, "ok": ok, "tokens": toks_sum,
                       "cost_usd": cost_sum, "t": time.strftime("%H:%M:%S")})
            batch_cost, batch_n = batch_cost + cost_sum, batch_n + n
            chunk_i += 1
        return {"done": not failed, "failed": failed}


if __name__ == "__main__":
    import sys
    if "--test" in sys.argv:
        x = ClaudeExtractorV3(cache_dir="data/_claude_test_unused")
        rich = ("URGENT: Your account will be SUSPENDED in 24 hours", "security-alert@paypa1-verify.xyz",
                "Dear Customer, We detected unusual activity. Verify your password and card number within 24 hours "
                "or your account will be permanently closed and legal action taken. You have also WON a $500 gift card! "
                "Click http://192.0.2.7/login now. Open the attached invoice.", "http://192.0.2.7/login",
                "Invoice_2291.pdf.exe|application/octet-stream|420")
        benign = ("Library extended hours during exam weeks", "library@halvorixtech.ac.in",
                  "Dear students,\n\nThe central library will stay open until 11 pm from 1 to 20 December. "
                  "Please carry your ID card.\n\nRegards,\nLibrary Office", "", "")
        for name, e in (("cue-rich", rich), ("benign", benign)):
            cues, text, r = x.call_v3(*e, raw=True)
            print(f"{name}: stop={r.stop_reason} out_tokens={r.usage.output_tokens} raw={text!r}\n  -> {cues}")
