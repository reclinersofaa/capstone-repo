import { useEffect, useState, useCallback } from "react";
import { CheckCircle, X } from "lucide-react";

const API = "http://127.0.0.1:8001";

function App() {
  const [roundData, setRoundData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedDecision, setSelectedDecision] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [openedAt, setOpenedAt] = useState(null);
  const [justSubmitted, setJustSubmitted] = useState(false);

  const params = new URLSearchParams(window.location.search);
  const token = params.get("token");

  const loadRound = useCallback(async () => {
    if (!token) {
      setError("No access token provided. Please use the link from your email.");
      setLoading(false);
      return;
    }
    try {
      setLoading(true);
      setError("");
      const res = await fetch(`${API}/api/round?token=${encodeURIComponent(token)}`);
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        throw new Error(data.detail || "Failed to load round");
      }
      const data = await res.json();
      setRoundData(data);
      if (data.next_email) {
        setOpenedAt(data.next_email.opened_at);
      }
      setSelectedDecision(null);
      setJustSubmitted(false);
    } catch (err) {
      console.error(err);
      setError(err.message || "Couldn't load this round.");
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    loadRound();
  }, [loadRound]);

  async function handleDecision(decision) {
    if (submitting || !openedAt || !roundData?.next_email) return;
    setSelectedDecision(decision);
    setSubmitting(true);
    try {
      const answeredAt = new Date().toISOString();
      const res = await fetch(`${API}/api/response`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          token,
          email_id: roundData.next_email.email_id,
          decision,
          opened_at: openedAt,
          answered_at: answeredAt,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Failed to record response");
      setJustSubmitted(true);
      setTimeout(() => loadRound(), 1400);
    } catch (err) {
      console.error(err);
      setSelectedDecision(null);
      setError(err.message || "Couldn't record your response.");
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) {
    return (
      <div className="page">
        <Mountains />
        <div className="card center-card">
          <div className="spinner" />
          <p className="loading-text">Loading...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="page">
        <Mountains />
        <div className="card center-card">
          <p className="error-text">{error}</p>
        </div>
      </div>
    );
  }

  if (!roundData) return null;

  const { completed, total, all_done, next_email, round } = roundData;

  if (all_done) {
    return (
      <div className="page">
        <Mountains />
        <div className="card center-card done-card">
          <CheckCircle size={44} className="done-icon" />
          <h2>Round complete</h2>
          <p>You classified all {total} emails. Thank you for participating.</p>
        </div>
      </div>
    );
  }

  const email = next_email;

  return (
    <div className="page">
      <Mountains />
      <div className="card email-card">

        {/* Card header */}
        <div className="card-top">
          <span className="card-title">Email {completed + 1} of {total}</span>
          <div className="dots">
            {Array.from({ length: total }, (_, i) => (
              <span key={i} className={`dot ${i < completed ? "filled" : ""} ${i === completed ? "current" : ""}`} />
            ))}
          </div>
        </div>

        {/* From */}
        <div className="field-row">
          <span className="field-label">From</span>
          <div className="field-value from-value">
            {email.sender ? (
              <>
                <span className="from-avatar">{getSenderInitial(email.sender)}</span>
                <span>{getSenderName(email.sender)}</span>
                <span className="from-email">{getSenderEmail(email.sender)}</span>
              </>
            ) : (
              <span className="from-unknown">Unknown sender</span>
            )}
          </div>
        </div>

        {/* Subject */}
        <div className="field-row">
          <span className="field-label">Subject</span>
          <span className="field-value subject-value">{email.subject || "(No subject)"}</span>
        </div>

        <div className="divider" />

        {/* Body — scrolls inside the card */}
        <div className="body-scroll">
          <FormattedBody text={email.body} />
        </div>

        {/* Bottom actions */}
        <div className="card-bottom">
          {justSubmitted ? (
            <div className="recorded-bar">
              <CheckCircle size={18} />
              <span>Recorded — loading next...</span>
            </div>
          ) : (
            <div className="action-row">
              <button
                className={`btn btn-benign ${selectedDecision === "benign" ? "selected" : ""}`}
                onClick={() => handleDecision("benign")}
                disabled={submitting}
              >
                Benign
              </button>
              <button
                className={`btn btn-phishing ${selectedDecision === "phishing" ? "selected" : ""}`}
                onClick={() => handleDecision("phishing")}
                disabled={submitting}
              >
                Phishing
              </button>
            </div>
          )}
        </div>

      </div>
    </div>
  );
}


/* =========================================================
   MOUNTAIN BACKGROUND
========================================================= */

function Mountains() {
  return (
    <div className="mountains">
      <svg viewBox="0 0 1440 900" preserveAspectRatio="xMidYMax slice">
        {/* Layer 5 — farthest, pale blue-grey */}
        <path d="M0 520 C100 480,250 500,400 460 C550 430,700 470,900 420 C1050 390,1200 440,1440 410 L1440 900 L0 900Z" fill="#bcc9c3"/>

        {/* Layer 4 — blue-grey mist, wide dome right of center */}
        <path d="M200 500 C350 420,500 450,700 400 C850 370,1000 410,1150 380 C1280 360,1380 400,1440 390 L1440 900 L0 900 L0 560 C80 530,140 510,200 500Z" fill="#a8b8b2"/>

        {/* Layer 3 — muted sage, sweeping from left */}
        <path d="M0 540 C80 460,180 490,300 440 C420 400,520 450,650 420 C750 400,850 440,1000 460 C1150 480,1300 450,1440 470 L1440 900 L0 900Z" fill="#8da48e"/>

        {/* Layer 2 — medium green, prominent ridges */}
        <path d="M0 600 C60 520,150 560,260 500 C370 450,450 510,580 480 C680 458,780 500,900 520 C1020 540,1120 490,1250 510 C1350 525,1400 540,1440 530 L1440 900 L0 900Z" fill="#748e72"/>

        {/* Layer 1 — darkest foreground, sharp angular */}
        <path d="M0 680 C50 600,120 640,200 580 C280 530,350 590,450 560 C530 540,600 580,700 600 C800 620,880 580,1000 610 C1100 630,1180 590,1300 620 C1380 640,1420 660,1440 650 L1440 900 L0 900Z" fill="#5e7a5c"/>

        {/* Layer 0 — bottom edge, very dark */}
        <path d="M0 780 C100 720,200 750,350 700 C480 660,580 720,700 710 C820 700,920 740,1050 720 C1180 700,1300 740,1440 730 L1440 900 L0 900Z" fill="#4d6a4e"/>
      </svg>
    </div>
  );
}


/* =========================================================
   EMAIL BODY FORMATTER
========================================================= */

const URL_REGEX = /https?:\/\/[^\s<>"')\]},;]+/gi;

function restructureBody(text) {
  if (!text) return "";
  let s = text.replace(/\xa0/g, " ").replace(/\r\n/g, "\n").replace(/\r/g, "\n");
  if (s.includes("\n")) return s;

  s = s.replace(/(-{3,}\s*Original Message\s*-{3,})/gi, "\n\n$1\n");
  s = s.replace(/(-{3,}\s*Forwarded by .+?-{3,})/gi, "\n\n$1\n");
  s = s.replace(/(_{5,})/g, "\n\n$1\n");
  s = s.replace(
    /\s(From:\s+.+?)(\s+(?:Sent|Date):\s+.+?)(\s+To:\s+.+?)(\s+(?:Subject|Cc):\s+.+?)(?=\s)/gi,
    "\n$1\n$2\n$3\n$4\n\n"
  );
  s = s.replace(/\s(On\s+(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)[^,]*,\s+\d{1,2}\s+\w{3}\s+\d{4},?\s+.+?\s+wrote:)\s/gi, "\n\n$1\n");
  s = s.replace(/\s(On\s+\w+day,?\s+.{10,60}\s+wrote:)\s/gi, "\n\n$1\n");
  s = s.replace(/ (>{1,3}\s)/g, "\n$1");
  s = s.replace(/ (Regards,?|Sincerely,?|Thanks,?|Thank you,?|Cheers,?|Best,?)\s/g, "\n\n$1\n");
  s = s.replace(/ (Dear\s+\w+)/g, "\n\n$1");
  s = s.replace(/ (Hello,?|Hi,?|Hey,?)\s/g, "\n$1\n");
  s = s.replace(/ (Copyright\s+\d{4}|©\s*\d{4}|All rights reserved|This (?:email|message|sf\.net email) is)/gi, "\n\n$1");
  s = s.replace(/ (={5,}) /g, "\n$1\n");
  s = s.replace(/\n{3,}/g, "\n\n");
  return s.trim();
}

function tokenizeLine(line) {
  const parts = [];
  let lastIndex = 0;
  const regex = new RegExp(URL_REGEX.source, "gi");
  let match;
  while ((match = regex.exec(line)) !== null) {
    if (match.index > lastIndex)
      parts.push({ type: "text", value: line.slice(lastIndex, match.index) });
    let url = match[0];
    while (url.length > 0 && /[.),:;!?]$/.test(url)) url = url.slice(0, -1);
    parts.push({ type: "url", value: url });
    lastIndex = match.index + url.length;
    regex.lastIndex = lastIndex;
  }
  if (lastIndex < line.length)
    parts.push({ type: "text", value: line.slice(lastIndex) });
  return parts;
}

function FormattedBody({ text }) {
  const structured = restructureBody(text);
  const paragraphs = structured.split(/\n{2,}/);

  return paragraphs.map((para, pi) => {
    const lines = para.split("\n");
    const isQuoted = lines.every((l) => /^\s*>/.test(l) || l.trim() === "");
    const isSeparator = /^-{3,}|^={3,}|^_{3,}/.test(para.trim());

    if (isSeparator) return <hr key={pi} className="body-sep" />;

    return (
      <div key={pi} className={`body-para ${isQuoted ? "body-quoted" : ""}`}>
        {lines.map((line, li) => {
          const qm = line.match(/^(\s*>{1,3}\s?)(.*)/);
          const render = (content) =>
            tokenizeLine(content).map((tok, ti) =>
              tok.type === "url" ? (
                <a key={ti} href={tok.value} className="body-link" target="_blank" rel="noopener noreferrer">{tok.value}</a>
              ) : (
                <span key={ti}>{tok.value}</span>
              )
            );
          return (
            <span key={li}>
              {li > 0 && <br />}
              {qm ? (<><span className="quote-mark">{qm[1]}</span>{render(qm[2])}</>) : render(line)}
            </span>
          );
        })}
      </div>
    );
  });
}


function getSenderInitial(sender) {
  if (!sender) return "?";
  return getSenderName(sender).charAt(0).toUpperCase();
}

function getSenderName(sender) {
  if (!sender) return "Unknown sender";
  const m = sender.match(/^"?([^"<]+)"?\s*</);
  if (m) return m[1].trim();
  if (sender.includes("@")) return sender.split("@")[0];
  return sender;
}

function getSenderEmail(sender) {
  if (!sender) return "";
  const m = sender.match(/<([^>]+)>/);
  if (m) return m[1];
  if (sender.includes("@")) return sender;
  return "";
}

export default App;
