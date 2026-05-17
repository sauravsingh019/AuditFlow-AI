from __future__ import annotations

import csv
import sqlite3
from pathlib import Path
from typing import Dict, Iterable


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "leads.db"
CSV_LOG_PATH = BASE_DIR / "lead_log.csv"


def init_storage() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            submitted_at TEXT NOT NULL,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL,
            company_name TEXT NOT NULL,
            website TEXT NOT NULL,
            use_case TEXT NOT NULL,
            pain_points TEXT NOT NULL,
            report_path TEXT,
            email_status TEXT,
            archive_status TEXT,
            enrichment_status TEXT NOT NULL,
            generated_outreach TEXT,
            summary TEXT
        )
        """
    )
    
    # Alter table dynamically to add advanced audit columns if they are missing
    cursor = conn.cursor()
    cursor.execute("PRAGMA table_info(leads)")
    columns = [col[1] for col in cursor.fetchall()]
    
    new_cols = {
        "executive_summary": "TEXT",
        "business_understanding": "TEXT",
        "digital_presence": "TEXT",
        "opportunities": "TEXT",
        "risks": "TEXT",
        "strategic_recommendations": "TEXT",
        "quick_wins": "TEXT",
        "growth_opportunities": "TEXT"
    }
    
    for col_name, col_type in new_cols.items():
        if col_name not in columns:
            cursor.execute(f"ALTER TABLE leads ADD COLUMN {col_name} {col_type}")
            
    conn.commit()
    conn.close()

    if not CSV_LOG_PATH.exists():
        with CSV_LOG_PATH.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(
                [
                    "lead_id",
                    "submitted_at",
                    "full_name",
                    "email",
                    "company_name",
                    "website",
                    "report_status",
                    "email_status",
                    "archive_status",
                ]
            )


def create_lead(payload: Dict[str, str]) -> int:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.execute(
        """
        INSERT INTO leads (
            submitted_at, full_name, email, company_name, website, use_case, pain_points,
            enrichment_status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            payload["submitted_at"],
            payload["full_name"],
            payload["email"],
            payload["company_name"],
            payload["website"],
            payload["use_case"],
            payload["pain_points"],
            "pending",
        ),
    )
    conn.commit()
    lead_id = int(cursor.lastrowid)
    conn.close()
    return lead_id


def update_lead_result(lead_id: int, result: Dict[str, str]) -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        UPDATE leads
        SET report_path = ?, email_status = ?, archive_status = ?, enrichment_status = ?,
            generated_outreach = ?, summary = ?,
            executive_summary = ?, business_understanding = ?, digital_presence = ?,
            opportunities = ?, risks = ?, strategic_recommendations = ?,
            quick_wins = ?, growth_opportunities = ?
        WHERE id = ?
        """,
        (
            result["report_path"],
            result["email_status"],
            result["archive_status"],
            result["enrichment_status"],
            result["generated_outreach"],
            result["summary"],
            result.get("executive_summary", ""),
            result.get("business_understanding", ""),
            result.get("digital_presence", ""),
            result.get("opportunities", ""),
            result.get("risks", ""),
            result.get("strategic_recommendations", ""),
            result.get("quick_wins", ""),
            result.get("growth_opportunities", ""),
            lead_id,
        ),
    )
    conn.commit()
    conn.close()


def delete_lead(lead_id: int) -> None:
    # First get lead details to find report_path
    lead_data = get_lead_by_id(lead_id)
    if lead_data and lead_data.get("report_path"):
        try:
            p = Path(lead_data["report_path"])
            if p.exists():
                p.unlink(missing_ok=True)
        except Exception as e:
            print(f"Error removing PDF file: {e}")
            
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM leads WHERE id = ?", (lead_id,))
    conn.commit()
    conn.close()


def get_lead_by_id(lead_id: int) -> dict | None:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    row = conn.execute(
        """
        SELECT * FROM leads WHERE id = ?
        """,
        (lead_id,),
    ).fetchone()
    conn.close()
    if row:
        return dict(row)
    return None


def append_csv_log(row: Iterable[str]) -> None:
    # Local CSV Fallback
    with CSV_LOG_PATH.open("a", newline="", encoding="utf-8") as handle:
        csv.writer(handle).writerow(list(row))
        
    # BONUS: Google Sheets Integration
    try:
        from google.oauth2.service_account import Credentials
        from googleapiclient.discovery import build
        
        creds_path = BASE_DIR / "credentials.json"
        if creds_path.exists():
            scopes = ["https://www.googleapis.com/auth/spreadsheets"]
            creds = Credentials.from_service_account_file(str(creds_path), scopes=scopes)
            service = build("sheets", "v4", credentials=creds)
            
            # Read from environment or use a placeholder ID
            import os
            sheet_id = os.environ.get("GOOGLE_SHEET_ID", "your-google-sheet-id-here")
            
            if sheet_id != "your-google-sheet-id-here":
                body = {"values": [list(row)]}
                service.spreadsheets().values().append(
                    spreadsheetId=sheet_id,
                    range="Sheet1!A:I",
                    valueInputOption="USER_ENTERED",
                    body=body
                ).execute()
                print("Successfully logged to Google Sheets.")
    except ImportError:
        pass
    except Exception as e:
        print(f"Failed to log to Google Sheets: {e}")


def list_recent_leads(limit: int = 20) -> list[dict]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """
        SELECT id, submitted_at, full_name, email, company_name, website,
               report_path, email_status, archive_status
        FROM leads
        ORDER BY id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]
