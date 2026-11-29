from pathlib import Path
from datetime import datetime, timezone
import uuid
import random
import threading
import time
import os
import smtplib
from email.message import EmailMessage

import pandas as pd
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

load_dotenv()

GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")

EMAILS_PER_ROUND = 3
ROUNDS = ["T01", "T02", "T03", "T04", "T05"]

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "human_experiment" / "data"

EMAILS_FILE = DATA / "human_emails.csv"
PARTICIPANTS_FILE = DATA / "participants.csv"
TOKENS_FILE = DATA / "tokens.csv"
ASSIGNMENTS_FILE = DATA / "assignments.csv"
RESULTS_FILE = DATA / "experiment_results.csv"
DELIVERIES_FILE = DATA / "experiment_deliveries.csv"

emails = pd.read_csv(EMAILS_FILE, keep_default_na=False)
participants = pd.read_csv(PARTICIPANTS_FILE, keep_default_na=False)

print(f"Loaded {len(emails)} emails, {len(participants)} participants")


# ---------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------

class ResponseRequest(BaseModel):
    token: str
    email_id: int
    decision: str
    opened_at: str
    answered_at: str


# ---------------------------------------------------------
# CSV helpers
# ---------------------------------------------------------

def _load_csv(path, columns):
    if not path.exists():
        df = pd.DataFrame(columns=columns)
        df.to_csv(path, index=False)
        return df
    return pd.read_csv(path, keep_default_na=False)


def load_tokens():
    return _load_csv(TOKENS_FILE, ["token", "participant_id", "round", "created_at"])

def save_tokens(df):
    df.to_csv(TOKENS_FILE, index=False)

def load_assignments():
    return _load_csv(ASSIGNMENTS_FILE, [
        "participant_id", "round", "position", "email_id", "assigned_at",
    ])

def save_assignments(df):
    df.to_csv(ASSIGNMENTS_FILE, index=False)

def load_results():
    return _load_csv(RESULTS_FILE, [
        "participant_id", "round", "position", "email_id",
        "opened_at", "answered_at", "reaction_time_ms",
        "decision", "actual_class", "correct",
    ])

def save_results(df):
    df.to_csv(RESULTS_FILE, index=False)

def load_deliveries():
    return _load_csv(DELIVERIES_FILE, [
        "participant_id", "round", "scheduled_at", "sent_at",
    ])

def save_deliveries(df):
    df.to_csv(DELIVERIES_FILE, index=False)


# ---------------------------------------------------------
# Core logic
# ---------------------------------------------------------

def validate_token(token: str):
    """Return (participant_id, round) or raise 403."""
    tokens = load_tokens()
    match = tokens[tokens["token"] == token]
    if len(match) == 0:
        raise HTTPException(status_code=403, detail="Invalid or expired token")
    row = match.iloc[0]
    return str(row["participant_id"]), str(row["round"])


def get_all_used_email_ids():
    """Return the set of every email_id assigned to any participant."""
    assignments = load_assignments()
    if len(assignments) == 0:
        return set()
    return set(assignments["email_id"].astype(int).tolist())


def assign_emails_for_round(participant_id: str, round_id: str):
    """Assign EMAILS_PER_ROUND unique emails to this participant+round.
    No email is reused across any participant."""
    assignments = load_assignments()

    existing = assignments[
        (assignments["participant_id"].astype(str) == participant_id)
        & (assignments["round"].astype(str) == round_id)
    ]
    if len(existing) == EMAILS_PER_ROUND:
        return existing

    if len(existing) > 0:
        assignments = assignments[~(
            (assignments["participant_id"].astype(str) == participant_id)
            & (assignments["round"].astype(str) == round_id)
        )]

    used_ids = get_all_used_email_ids()
    this_participant_ids = set(
        assignments[assignments["participant_id"].astype(str) == participant_id]["email_id"]
        .astype(int).tolist()
    )
    used_ids = used_ids | this_participant_ids

    available = emails[~emails["email_id"].astype(int).isin(used_ids)]
    if len(available) < EMAILS_PER_ROUND:
        raise HTTPException(
            status_code=500,
            detail="Not enough unused emails remaining",
        )

    chosen = available.sample(
        n=EMAILS_PER_ROUND,
        random_state=random.randint(0, 2**32 - 1),
    )

    now = datetime.now(timezone.utc).isoformat()
    new_rows = []
    for pos, (_, row) in enumerate(chosen.iterrows(), start=1):
        new_rows.append({
            "participant_id": participant_id,
            "round": round_id,
            "position": pos,
            "email_id": int(row["email_id"]),
            "assigned_at": now,
        })

    assignments = pd.concat(
        [assignments, pd.DataFrame(new_rows)],
        ignore_index=True,
    )
    save_assignments(assignments)

    return pd.DataFrame(new_rows)


def generate_token(participant_id: str, round_id: str):
    """Create a unique token for a participant+round. Returns existing if already created."""
    tokens = load_tokens()
    existing = tokens[
        (tokens["participant_id"].astype(str) == participant_id)
        & (tokens["round"].astype(str) == round_id)
    ]
    if len(existing) > 0:
        return str(existing.iloc[0]["token"])

    token = uuid.uuid4().hex
    new_row = pd.DataFrame([{
        "token": token,
        "participant_id": participant_id,
        "round": round_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }])
    tokens = pd.concat([tokens, new_row], ignore_index=True)
    save_tokens(tokens)
    return token


def parse_timestamp(value):
    try:
        ts = pd.to_datetime(value, utc=True)
        if pd.isna(ts):
            raise ValueError
        return ts
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid timestamp")


# ---------------------------------------------------------
# API
# ---------------------------------------------------------

@app.get("/api/round")
def get_round(token: str):
    """Return the round's 3 emails + progress for this token."""
    participant_id, round_id = validate_token(token)

    round_assignments = assign_emails_for_round(participant_id, round_id)

    results = load_results()
    participant_results = results[
        (results["participant_id"].astype(str) == participant_id)
        & (results["round"].astype(str) == round_id)
    ]
    answered_email_ids = set(participant_results["email_id"].astype(int).tolist())

    email_list = []
    next_email = None

    for _, assignment in round_assignments.iterrows():
        eid = int(assignment["email_id"])
        pos = int(assignment["position"])
        done = eid in answered_email_ids

        email_list.append({
            "position": pos,
            "email_id": eid,
            "completed": done,
        })

        if not done and next_email is None:
            match = emails[emails["email_id"].astype(int) == eid]
            if len(match) > 0:
                row = match.iloc[0]
                next_email = {
                    "email_id": eid,
                    "position": pos,
                    "subject": str(row["subject"]),
                    "sender": str(row["sender"]),
                    "body": str(row["body"]),
                    "extracted_urls": str(row["extracted_urls"]),
                    "opened_at": datetime.now(timezone.utc).isoformat(),
                }

    completed_count = sum(1 for e in email_list if e["completed"])

    return {
        "participant_id": participant_id,
        "round": round_id,
        "total": EMAILS_PER_ROUND,
        "completed": completed_count,
        "all_done": completed_count == EMAILS_PER_ROUND,
        "emails": email_list,
        "next_email": next_email,
    }


@app.post("/api/response")
def record_response(payload: ResponseRequest):
    participant_id, round_id = validate_token(payload.token)

    if payload.decision not in {"benign", "phishing"}:
        raise HTTPException(status_code=400, detail="Decision must be benign or phishing")

    assignments = load_assignments()
    assignment = assignments[
        (assignments["participant_id"].astype(str) == participant_id)
        & (assignments["round"].astype(str) == round_id)
        & (assignments["email_id"].astype(int) == payload.email_id)
    ]
    if len(assignment) == 0:
        raise HTTPException(status_code=403, detail="This email is not assigned to you")

    position = int(assignment.iloc[0]["position"])

    results = load_results()
    already = results[
        (results["participant_id"].astype(str) == participant_id)
        & (results["round"].astype(str) == round_id)
        & (results["email_id"].astype(int) == payload.email_id)
    ]
    if len(already) > 0:
        raise HTTPException(status_code=409, detail="Already answered this email")

    expected_pos = 1
    for _, r in results[
        (results["participant_id"].astype(str) == participant_id)
        & (results["round"].astype(str) == round_id)
    ].iterrows():
        if int(r["position"]) >= expected_pos:
            expected_pos = int(r["position"]) + 1

    if position != expected_pos:
        raise HTTPException(status_code=400, detail="Must answer emails in order")

    opened = parse_timestamp(payload.opened_at)
    answered = parse_timestamp(payload.answered_at)
    reaction_time_ms = int((answered - opened).total_seconds() * 1000)
    if reaction_time_ms < 0:
        raise HTTPException(status_code=400, detail="Invalid response timing")

    match = emails[emails["email_id"].astype(int) == payload.email_id]
    if len(match) == 0:
        raise HTTPException(status_code=404, detail="Email not found")

    row = match.iloc[0]
    actual_class = int(row["actual_class"])
    predicted_class = 0 if payload.decision == "benign" else 1
    correct = int(predicted_class == actual_class)

    new_result = pd.DataFrame([{
        "participant_id": participant_id,
        "round": round_id,
        "position": position,
        "email_id": payload.email_id,
        "opened_at": opened.isoformat(),
        "answered_at": answered.isoformat(),
        "reaction_time_ms": reaction_time_ms,
        "decision": payload.decision,
        "actual_class": actual_class,
        "correct": correct,
    }])

    results = pd.concat([results, new_result], ignore_index=True)
    save_results(results)

    completed_in_round = len(results[
        (results["participant_id"].astype(str) == participant_id)
        & (results["round"].astype(str) == round_id)
    ])

    return {
        "status": "recorded",
        "reaction_time_ms": reaction_time_ms,
        "completed": completed_in_round,
        "all_done": completed_in_round == EMAILS_PER_ROUND,
    }


@app.get("/api/health")
def health():
    return {"status": "ok", "emails": len(emails)}


# ---------------------------------------------------------
# Admin: generate tokens for a round (call manually or via scheduler)
# ---------------------------------------------------------

@app.post("/api/admin/generate-round")
def admin_generate_round(round_id: str):
    """Generate tokens and assign emails for all participants in a round."""
    if round_id not in ROUNDS:
        raise HTTPException(status_code=400, detail=f"Invalid round. Must be one of {ROUNDS}")

    generated = []
    for _, p in participants.iterrows():
        pid = str(p["participant_id"])
        token = generate_token(pid, round_id)
        assign_emails_for_round(pid, round_id)
        generated.append({"participant_id": pid, "token": token, "round": round_id})

    return {"generated": generated}


# ---------------------------------------------------------
# Email notification
# ---------------------------------------------------------

def send_email(to_address, subject, body):
    if not GMAIL_ADDRESS or not GMAIL_APP_PASSWORD:
        raise RuntimeError("Gmail credentials are not configured")
    message = EmailMessage()
    message["From"] = GMAIL_ADDRESS
    message["To"] = to_address
    message["Subject"] = subject
    message.set_content(body)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
        smtp.send_message(message)


def build_experiment_link(token):
    return f"http://localhost:5173/?token={token}"


def build_notification_body(participant_id, round_id, token):
    link = build_experiment_link(token)
    return f"""Hello,

Thank you for taking part in this email classification experiment.

Instructions:
Please open the link below. You will be shown 3 emails one at a time.
For each email, classify it as either Benign or Malicious.
Please review each email carefully before making your decision.

Experiment link:
{link}

Please complete all 3 classifications when you are ready.

Thank you.

Participant ID: {participant_id}
Round: {round_id}
"""


# ---------------------------------------------------------
# Scheduler
# ---------------------------------------------------------

def run_scheduler():
    schedule = {
        "08:00": "T01",
        "10:00": "T02",
        "12:00": "T03",
        "14:00": "T04",
        "16:00": "T05",
    }

    while True:
        now = datetime.now().strftime("%H:%M")

        if now in schedule:
            round_id = schedule[now]

            for _, participant in participants.iterrows():
                pid = str(participant["participant_id"])
                recipient = str(participant["email"])

                deliveries = load_deliveries()
                already_sent = deliveries[
                    (deliveries["participant_id"].astype(str) == pid)
                    & (deliveries["round"].astype(str) == round_id)
                ]
                if len(already_sent) > 0:
                    continue

                token = generate_token(pid, round_id)
                assign_emails_for_round(pid, round_id)

                body = build_notification_body(pid, round_id, token)

                try:
                    send_email(recipient, "Email Classification Experiment", body)
                except Exception as e:
                    print(f"Failed to send to {recipient}: {e}")
                    continue

                new_delivery = pd.DataFrame([{
                    "participant_id": pid,
                    "round": round_id,
                    "scheduled_at": now,
                    "sent_at": datetime.now(timezone.utc).isoformat(),
                }])
                deliveries = pd.concat([deliveries, new_delivery], ignore_index=True)
                save_deliveries(deliveries)

        time.sleep(60)


scheduler_thread = threading.Thread(target=run_scheduler, daemon=True)
scheduler_thread.start()
