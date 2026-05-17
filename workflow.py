from __future__ import annotations

import os
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from emailer import send_report_email
from enrichment import enrich_company
from models import LeadSubmission, WorkflowResult
from report_generator import build_pdf_report
from storage import append_csv_log, create_lead, update_lead_result


def archive_to_drive(report_path: str) -> str:
    """BONUS: Save generated PDF to Google Drive if configured."""
    try:
        from google.oauth2.service_account import Credentials
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload
        
        creds_path = Path(__file__).resolve().parent / "credentials.json"
        if creds_path.exists():
            scopes = ["https://www.googleapis.com/auth/drive.file"]
            creds = Credentials.from_service_account_file(str(creds_path), scopes=scopes)
            service = build("drive", "v3", credentials=creds)
            
            folder_id = os.environ.get("GOOGLE_DRIVE_FOLDER_ID")
            file_metadata = {"name": Path(report_path).name}
            if folder_id:
                file_metadata["parents"] = [folder_id]
                
            media = MediaFileUpload(report_path, mimetype="application/pdf", resumable=True)
            
            file = service.files().create(body=file_metadata, media_body=media, fields="id").execute()
            print(f"Successfully archived to Google Drive (ID: {file.get('id')})")
            return "archived_to_drive"
    except ImportError:
        pass
    except Exception as e:
        print(f"Failed to archive to Google Drive: {e}")
        
    return "archived_locally"


def process_submission(lead: LeadSubmission) -> WorkflowResult:
    lead_id = create_lead(
        {
            "submitted_at": lead.submitted_at.isoformat(),
            "full_name": lead.full_name,
            "email": lead.email,
            "company_name": lead.company_name,
            "website": lead.website,
            "use_case": lead.use_case,
            "pain_points": lead.pain_points,
        }
    )

    profile = enrich_company(lead)
    report_path, outreach_email = build_pdf_report(lead_id, lead, profile)
    email_status = send_report_email(lead, report_path, outreach_email)
    
    # BONUS: Google Drive Archiving
    archive_status = archive_to_drive(report_path)

    import json
    update_lead_result(
        lead_id,
        {
            "report_path": report_path,
            "email_status": email_status,
            "archive_status": archive_status,
            "enrichment_status": profile.source_status,
            "generated_outreach": outreach_email,
            "summary": profile.summary,
            "executive_summary": profile.executive_summary,
            "business_understanding": profile.business_understanding,
            "digital_presence": profile.digital_presence,
            "opportunities": json.dumps(profile.opportunities),
            "risks": json.dumps(profile.risks),
            "strategic_recommendations": json.dumps(profile.strategic_recommendations),
            "quick_wins": json.dumps(profile.quick_wins),
            "growth_opportunities": json.dumps(profile.growth_opportunities),
        },
    )
    append_csv_log(
        [
            str(lead_id),
            datetime.now(UTC).isoformat(),
            lead.full_name,
            lead.email,
            lead.company_name,
            lead.website,
            "generated",
            email_status,
            archive_status,
        ]
    )

    return WorkflowResult(
        lead_id=lead_id,
        report_path=report_path,
        email_status=email_status,
        archive_status=archive_status,
        profile=profile,
        generated_outreach=outreach_email,
        notes=f"Observed keywords: {', '.join(profile.observed_keywords[:4]) or 'n/a'}",
    )
