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
