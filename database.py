import sqlite3
import random
from datetime import datetime

DB_NAME = "email_agent.db"


def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS emails (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sender TEXT,
        receiver TEXT,
        subject TEXT,
        body TEXT,
        timestamp TEXT,
        status TEXT,       -- 'inbox', 'sent', 'draft'
        label TEXT,        -- 'Normal', 'Important', 'Critical'
        summary_cache TEXT -- To store generated summaries so we don't re-query
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS prompts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE,
        user_text TEXT,    -- What appears in the chat text box
        is_core BOOLEAN    -- To tag the 3 mandatory buttons
    )''')

    conn.commit()
    conn.close()
    seed_data()


def get_connection():
    return sqlite3.connect(DB_NAME)


def seed_data():
    conn = get_connection()
    c = conn.cursor()

    c.execute("SELECT count(*) FROM emails")
    if c.fetchone()[0] == 0:
        mock_emails = [
            ("boss@corp.com", "me@corp.com", "Urgent: Q4 Report",
             "We need the Q4 financial figures by EOD. This is critical for the board meeting.", "inbox", "Critical"),
            ("newsletter@tech.com", "me@corp.com", "Weekly AI News", "Here are the updates on LLMs...", "inbox",
             "Normal"),
            ("client@sales.com", "me@corp.com", "Meeting Request", "Can we schedule a call for next Tuesday?", "inbox",
             "Important"),
            ("me@corp.com", "team@corp.com", "Project Update", "The deployment was successful.", "sent", "Normal"),
        ]
        for s, r, sub, b, stat, lbl in mock_emails:
            c.execute(
                "INSERT INTO emails (sender, receiver, subject, body, timestamp, status, label) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (s, r, sub, b, datetime.now().strftime("%Y-%m-%d %H:%M"), stat, lbl))

        prompts = [
            ("Summary", "Summarize this email.", 1),
            ("Reply", "Draft a professional reply to this email.", 1),
            ("Categorize", "Analyze the content and categorize this email.", 1)
        ]
        for name, text, core in prompts:
            c.execute("INSERT OR IGNORE INTO prompts (name, user_text, is_core) VALUES (?, ?, ?)", (name, text, core))

        print("Database Seeded.")
        conn.commit()
    conn.close()


def get_emails_by_status(status):
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM emails WHERE status = ? ORDER BY id DESC", (status,))
    rows = c.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_email_by_id(email_id):
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM emails WHERE id = ?", (email_id,))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None


def update_email_label(email_id, new_label):
    conn = get_connection()
    c = conn.cursor()
    c.execute("UPDATE emails SET label = ? WHERE id = ?", (new_label, email_id))
    conn.commit()
    conn.close()


def save_summary_cache(email_id, summary_text):
    conn = get_connection()
    c = conn.cursor()
    c.execute("UPDATE emails SET summary_cache = ? WHERE id = ?", (summary_text, email_id))
    conn.commit()
    conn.close()


def create_draft(original_sender, subject, body):
    conn = get_connection()
    c = conn.cursor()
    c.execute(
        "INSERT INTO emails (sender, receiver, subject, body, timestamp, status, label) VALUES (?, ?, ?, ?, ?, ?, ?)",
        ("me@corp.com", original_sender, subject, body, datetime.now().strftime("%Y-%m-%d %H:%M"), "draft", "Normal"))
    conn.commit()
    conn.close()


def update_draft_body(draft_id, new_body):
    conn = get_connection()
    c = conn.cursor()
    c.execute("UPDATE emails SET body = ? WHERE id = ?", (new_body, draft_id))
    conn.commit()
    conn.close()


def send_draft(draft_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("UPDATE emails SET status = 'sent' WHERE id = ?", (draft_id,))
    conn.commit()
    conn.close()


def get_prompts():
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM prompts")
    rows = c.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def create_custom_prompt(name, user_text):
    conn = get_connection()
    c = conn.cursor()
    c.execute("INSERT INTO prompts (name, user_text, is_core) VALUES (?, ?, 0)", (name, user_text))
    conn.commit()
    conn.close()