# Phishing link detection: a researched rule set

Written in response to the panel question "how are these links being flagged, and
what is the actual rule." This replaces the one-line prompt rule
(`src/ollama_extractor.py:58`: *"URL shorteners, odd TLDs, or brand-mismatch
domains"*) with a fully cited, categorized rule set, and is explicit about which
categories this project's LLM-based, text-only extractor can and cannot apply.

## Scope: what this project's extractor can actually see

The cue extractor (`server/scorer.py: extract_cues`, `src/ollama_extractor.py`,
`src/groq_client.py`) is an LLM reading the email's subject/sender/body/URL text.
It makes **no live network calls** — no DNS resolution, no WHOIS lookup, no TLS
handshake, no traffic-rank query. This is a deliberate, disclosed constraint, not
an oversight: the whole simulation is offline and reproducible from a committed
cache (see CLAUDE.md), and resolving or visiting corpus phishing URLs live would
be both unsafe and inconsistent with the reserved-domain (`example.com`) design.

That means the research below splits into two groups:

- **Lexical / structural features** — judged from the URL *string itself*. These
  are the only features this project's extractor can apply, and they're what the
  improved rule set below is built from.
- **Host / network features** — require live lookups (domain age, DNS record,
  SSL certificate state, traffic rank, WHOIS). Listed here for completeness and
  because a panel member may ask "why don't you check domain age" — the honest
  answer is it's out of scope by design, not unknown to us.

## 1. Lexical / structural URL features (applicable here)

Drawn from the canonical academic feature set for URL-based phishing detection
(Mohammad, Thabtah & McCluskey, *Phishing Websites Dataset*, UCI Machine Learning
Repository, 2015 — 30 rule-based features, among the most cited baselines in the
field) plus more recent lexical-analysis literature.

| Feature | Rule | Why it's a signal |
|---|---|---|
| **IP address instead of a domain** | The host part is a raw IP (`http://192.168.1.1/login`) rather than a name | Legitimate services almost never link by bare IP; it skips domain registration entirely |
| **URL length** | < 54 chars → not suspicious on length alone; 54–75 chars → mildly suspicious; ≥ 75 chars → suspicious | Phishers pad URLs to bury the real (malicious) host deep in a long string, so the address bar shows something plausible-looking up front |
| **URL shortening service** | Domain is a known shortener (bit.ly, tinyurl, t.co, goo.gl, ...) | Hides the real destination completely; reputable shorteners screen destinations, unscreened ones don't — the format itself isn't proof, but it is a cue worth flagging |
| **`@` symbol in the URL** | Any `@` appears before the path | Per RFC 3986, everything before `@` is "userinfo" and browsers ignore it — `https://your-bank.com@evil.ru/login` *looks* like your-bank.com but goes to evil.ru. This is a real, still-active 2022+ phishing technique (Malwarebytes), not a theoretical one |
| **Redirecting `//`** | A `//` appears anywhere past the protocol's own `//` (e.g. `http://legit.com//evil.com`) | Some parsers treat text after a second `//` as the effective destination |
| **Prefix/suffix with a hyphen in the domain** | Domain contains a hyphen joining two tokens (`paypal-secure-login.com`) | Legitimate brand domains essentially never use a hyphen this way; it's almost always an attempt to append trust words to an attacker-controlled base domain |
| **Subdomain depth / count** | > 2–3 subdomain levels, or a subdomain that itself contains a brand name (`paypal.login.secure-verify.net`) | Legitimate orgs rarely nest subdomains this deep; stacking brand words into a subdomain, where only the LAST label is the real registrable domain, is a classic technique to make the address bar "read" as trustworthy at a glance |
| **HTTPS token used as a decoy in the domain itself** | The literal string `https` or `secure` appears inside the hostname, not as the actual protocol (`https-paypal-login.com`) | Relies on a user skimming "https" and assuming the connection is secure, when it's just a hostname substring |
| **Typosquatting / character substitution** | Domain is one edit-distance from a known brand, using digit-for-letter swaps or doubled characters (`paypa1.com`, `micros0ft-login.net`, `amazn-services.net`) | Exploits visual similarity at a glance; this is already partially captured by this project's `suspicious_sender` cue definition, and should be cross-referenced for links too |
| **Combosquatting** | Brand name is appended to unrelated words rather than substituted (`secure-paypal-login.net`, `microsoft-account-verify.com`, `dhl-freight-portal.info`) | Doesn't need any character trickery — just concatenation — so it's cheap for an attacker and easy to miss if you're only checking for misspellings |
| **IDN homograph / punycode attack** | Domain decodes from `xn--...` punycode, or otherwise mixes Unicode scripts (Cyrillic `а` U+0430 vs. Latin `a` U+0061) | A domain that is *visually identical* to a real brand can be a completely different, attacker-registered string under the hood. A 2017 proof-of-concept (`xn--80ak6aa92e.com` decoding to what displayed as apple.com) passed Chrome/Firefox/Opera's checks at the time and even held a valid Let's Encrypt certificate — this is a real, documented bypass, not a hypothetical |
| **Real brand domain demoted to a path or subdomain segment** | The recognizable brand name appears, but NOT as the actual registrable domain (`paypal.com.secure-check.xyz` — the real domain is `secure-check.xyz`) | The most common real-world "looks legitimate at a glance" trick; only the rightmost two labels before the TLD are the actual domain, everything else is attacker-controlled and can say anything |
| **Odd or free-tier TLD** | `.tk`, `.xyz`, `.ml`, `.ga`, `.cf`, `.top`, and similar free/cheap TLDs | APWG's own Global Phishing Survey found .tk and the now-defunct co.cc subdomain service alone accounted for ~11% of all phishing attacks in the period studied — not a vague stereotype, a measured abuse rate from the industry's own tracking body |
| **Abused subdomain-hosting services** | Link sits on a shared subdomain-hosting platform rather than a registered domain | APWG: malicious use of subdomain services nearly doubled in 2H2010 specifically because these sites can't be taken down by a domain registrar — campaigns on subdomain services had a measured average uptime of 73 hours, the longest on record at the time |
| **URL entropy / consonant-vowel ratio** | Unusually high character-level randomness in the domain label | Machine-generated or algorithmically-generated malicious domains tend to look less "word-like" than organically registered ones; used as a soft signal in recent lexical-analysis literature, not a hard rule |

## 2. Host / network features (out of scope for this project, by design)

These require a live request and are **not** available to a static, offline,
reproducible text-only extractor. Listed so the gap is visible and intentional:

| Feature | Rule (as used in the literature) | Why it's out of scope here |
|---|---|---|
| Domain age | Domains younger than ~6 months are disproportionately phishing | Needs a live WHOIS query |
| DNS record presence | A missing or empty DNS record is itself a phishing indicator | Needs live DNS resolution |
| SSL/TLS certificate state | Certificate issuer, validity, and match to the claimed domain | Needs a live TLS handshake; also a homograph domain can hold a perfectly valid certificate (see the Apple-lookalike example above), so this signal is weaker than it sounds |
| Website traffic / rank | Legitimate sites cluster at high traffic rank; phishing sites are typically unranked or very low | Needs a live third-party ranking query (historically Alexa, now mostly deprecated as a data source industry-wide) |
| Compromised legitimate hosting | ~18% of phishing in 2H2013 (APWG) ran on hacked shared-hosting accounts under an otherwise-legitimate domain | Undetectable from the URL string alone even in principle — this is the strongest argument that lexical rules are a floor, not a ceiling, on detection |

## 3. Proposed replacement for the extractor's `suspicious_link` rule

Current (`src/ollama_extractor.py:58`, `src/groq_client.py:113`, `src/cue_extractor.py:40`):

> `suspicious_link: URL shorteners, odd TLDs (.tk, .xyz), or brand-mismatch domains`

Proposed, still a single prompt line (LLMs work better with a few concrete
anchors than an exhaustive list, so this stays compact but names the specific
mechanisms rather than a vague "brand-mismatch"):

> `suspicious_link: a link that (a) uses a URL shortener, (b) sits on a free/odd
> TLD (.tk, .xyz, .ml, .ga, .top) or a shared subdomain-hosting service, (c)
> contains an "@" before the real host, (d) buries the real domain behind a
> brand name used only as a subdomain or path segment (e.g. paypal.com.secure-
> login.xyz, where the real domain is secure-login.xyz, not paypal.com), or (e)
> has a domain/subdomain label that doesn't match what the email is actually
> about or who it claims to be from.`

This keeps the three original hooks (shortener / odd TLD / mismatch) but makes
"brand-mismatch" concrete — spelling out the `brand.com.evil.tld` pattern and
the "doesn't match the email's own claimed topic" pattern specifically, both of
which are the two mechanisms that actually explain why this corpus's inert
`example.com` links get flagged (see `PANEL_QA.md` §6 for the live-tested
walkthrough of exactly this).

**Status (Nov 2026): applied, then superseded.** The one-line rule above was applied in v2 (commit 9ef5dab); the v3 extractor (`src/cue_rules_v3.py`, rule 9) goes further and encodes this document's lexical features as 19 sub-rules (a–s), with do-not-flag cases. The paragraph below is kept as the original record.

~~This is a prompt change, not yet applied.~~ Changing it would, strictly
speaking, invalidate the committed cue cache for any email whose `suspicious_link`
call sits near this boundary, so re-running it against the full 1,595-email
corpus should be a deliberate decision, not a silent side effect. Say the word
and I will: (1) apply the prompt change, (2) re-extract only the emails whose
extracted URLs look different enough to be at risk of changing (not a blind
full-corpus re-run), (3) diff the before/after cue sets, and (4) report exactly
how many emails changed and in which direction, honestly, before it touches any
headline number.

## Sources

- [Machine learning-based phishing detection using URL features: a comprehensive review](https://mountainscholar.org/items/60c9901a-d25e-473d-a67d-4aa909419785/full)
- [A Review of Human and Computer Facing URL Phishing Features](https://www.research.ed.ac.uk/en/publications/a-review-of-human-and-computer-facing-url-phishing-features/)
- [UCI Machine Learning Repository: Phishing Websites Dataset (Mohammad, Thabtah & McCluskey)](https://archive.ics.uci.edu/dataset/327/phishing+websites)
- [Phishing URL Detection Techniques: A Practical Guide](https://ipthreat.net/blog/phishing-url-detection-techniques-a-practical-guide-for-cybersecurity-professionals-in-2026-6)
- [APWG Global Phishing Survey, 2H2010](https://docs.apwg.org//reports/APWG_GlobalPhishingSurvey_2H2010.pdf)
- [APWG Global Phishing Survey, 2H2013](https://docs.apwg.org//reports/APWG_GlobalPhishingSurvey_2H2013.pdf)
- [SecurityWeek: Use of Subdomains Leads to Increased Uptime for Phishing Attacks](https://www.securityweek.com/use-subdomains-leads-increased-uptime-phishing-attacks/)
- [Malwarebytes: Long lost @ symbol gets new life obscuring malicious URLs](https://www.malwarebytes.com/blog/news/2022/05/long-lost-symbol-gets-new-life-obscuring-malicious-urls)
- [IDN homograph attack — punycoder.com](https://www.punycoder.com/idn-homograph-attack/)
- [cside.com: Homoglyph attacks](https://cside.com/blog/homoglyph-attacks)
- [Google: Social engineering (phishing and deceptive sites) policy](https://developers.google.com/search/docs/advanced/security/social-engineering)
- [inventivehq.com: Shortened URL red flags](https://inventivehq.com/blog/shortened-url-red-flags-identification)
