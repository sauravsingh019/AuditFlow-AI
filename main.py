from __future__ import annotations

import html
import json
import re
import traceback
import urllib.parse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from models import LeadSubmission
from storage import init_storage, list_recent_leads
from workflow import process_submission


BASE_DIR = Path(__file__).resolve().parent
HOST = "127.0.0.1"
PORT = 8000
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def render_page(content: str, title: str = "AuditFlow AI - Lead Intake") -> bytes:
    page = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{title}</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
  <style>
    :root {{
      --bg-color: #030712;
      --surface-color: rgba(17, 24, 39, 0.65);
      --border-color: rgba(255, 255, 255, 0.09);
      --text-primary: #f8fafc;
      --text-secondary: #cbd5e1;
      --brand-primary: #3b82f6;
      --brand-accent: #6366f1;
      --shadow-sm: 0 1px 2px rgba(0,0,0,0.5);
      --shadow-md: 0 4px 20px rgba(0,0,0,0.6);
      --shadow-lg: 0 12px 40px rgba(0,0,0,0.8);
      --radius-lg: 18px;
      --radius-md: 12px;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Inter', sans-serif; }}
    
    body {{
      background-color: var(--bg-color);
      color: var(--text-primary);
      height: 100vh;
      width: 100vw;
      margin: 0;
      padding: 0;
      overflow: hidden;
      -webkit-font-smoothing: antialiased;
      display: flex;
      flex-direction: column;
      position: relative;
    }}
    
    .bg-glow-1 {{
      position: absolute;
      top: -15%;
      left: 10%;
      width: 45vw;
      height: 45vw;
      border-radius: 50%;
      background: radial-gradient(circle, rgba(59, 130, 246, 0.12) 0%, transparent 70%);
      filter: blur(100px);
      z-index: -1;
      pointer-events: none;
    }}
    .bg-glow-2 {{
      position: absolute;
      bottom: -15%;
      right: 10%;
      width: 45vw;
      height: 45vw;
      border-radius: 50%;
      background: radial-gradient(circle, rgba(139, 92, 246, 0.12) 0%, transparent 70%);
      filter: blur(100px);
      z-index: -1;
      pointer-events: none;
    }}
    
    .app-header {{
      height: 60px;
      padding: 0 24px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      border-bottom: 1px solid var(--border-color);
      background: rgba(3, 7, 18, 0.8);
      backdrop-filter: blur(12px);
      z-index: 10;
    }}
    .logo-container {{
      display: flex;
      align-items: center;
      gap: 10px;
    }}
    .logo {{
      filter: drop-shadow(0 0 8px rgba(99, 102, 241, 0.5));
    }}
    .brand-name {{
      font-size: 21px;
      font-weight: 700;
      letter-spacing: -0.03em;
    }}
    .brand-name .accent-text {{
      color: var(--brand-accent);
      background: linear-gradient(135deg, #3b82f6, #8b5cf6);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
    }}
    .badge {{
      display: inline-flex;
      align-items: center;
      padding: 6px 14px;
      background: rgba(255, 255, 255, 0.05);
      border: 1px solid var(--border-color);
      border-radius: 9999px;
      font-size: 13px;
      font-weight: 600;
      color: var(--text-secondary);
      letter-spacing: 0.02em;
    }}
    .status-live {{
      background: rgba(16, 185, 129, 0.1);
      color: #10b981;
      border-color: rgba(16, 185, 129, 0.2);
    }}
    
    .workspace {{
      display: grid;
      grid-template-columns: 380px 1fr;
      gap: 18px;
      padding: 18px;
      height: calc(100vh - 60px);
      box-sizing: border-box;
    }}
    
    .left-panel {{
      height: 100%;
      overflow: hidden;
    }}
    
    .main-panel {{
      height: 100%;
      display: grid;
      grid-template-columns: 1fr 320px;
      gap: 18px;
      overflow: hidden;
    }}
    
    .card {{
      background: var(--surface-color);
      border: 1px solid var(--border-color);
      border-radius: var(--radius-lg);
      backdrop-filter: blur(16px);
      box-shadow: var(--shadow-md);
      transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }}
    .card:hover {{
      border-color: rgba(255, 255, 255, 0.15);
      box-shadow: var(--shadow-lg);
    }}
    
    h3 {{
      font-size: 18.5px;
      font-weight: 700;
      color: var(--text-primary);
      letter-spacing: -0.02em;
    }}
    
    label {{
      display: block;
      font-size: 13px;
      font-weight: 600;
      color: var(--text-secondary);
      margin-bottom: 8px;
      text-transform: uppercase;
      letter-spacing: 0.05em;
    }}
    
    input, textarea {{
      width: 100%;
      border: 1px solid var(--border-color);
      border-radius: var(--radius-md);
      padding: 13px 15px;
      margin-bottom: 18px;
      font-size: 15.5px;
      background: rgba(255, 255, 255, 0.02);
      color: var(--text-primary);
      transition: all 0.2s ease;
    }}
    input:focus, textarea:focus {{
      outline: none;
      border-color: var(--brand-primary);
      background: rgba(255, 255, 255, 0.04);
      box-shadow: 0 0 0 3px rgba(59,130,246,0.25);
    }}
    textarea {{ min-height: 84px; max-height: 124px; resize: none; }}
    
    button {{
      width: 100%;
      border: none;
      border-radius: var(--radius-md);
      padding: 15px;
      background: linear-gradient(135deg, var(--brand-primary), var(--brand-accent));
      color: white;
      font-size: 16px;
      font-weight: 650;
      cursor: pointer;
      box-shadow: 0 4px 12px rgba(99,102,241,0.3);
      transition: all 0.2s ease;
    }}
    button:hover {{
      transform: translateY(-1px);
      box-shadow: 0 6px 16px rgba(99,102,241,0.4);
    }}
    button:active {{
      transform: translateY(1px);
    }}
    
    .custom-scroll {{
      scrollbar-width: thin;
      scrollbar-color: rgba(255, 255, 255, 0.1) transparent;
    }}
    .custom-scroll::-webkit-scrollbar {{
      width: 4px;
      height: 4px;
    }}
    .custom-scroll::-webkit-scrollbar-track {{
      background: transparent;
    }}
    .custom-scroll::-webkit-scrollbar-thumb {{
      background: rgba(255, 255, 255, 0.1);
      border-radius: 99px;
    }}
    
    .empty-state {{
      height: 100%;
      display: flex;
      flex-direction: column;
      justify-content: center;
      align-items: center;
      text-align: center;
      padding: 40px;
      background: var(--surface-color);
      border: 1px dashed rgba(255, 255, 255, 0.1);
      border-radius: var(--radius-lg);
      position: relative;
      overflow: hidden;
      backdrop-filter: blur(16px);
    }}
    .empty-state-glow {{
      position: absolute;
      width: 200px;
      height: 200px;
      border-radius: 50%;
      background: rgba(99, 102, 241, 0.1);
      filter: blur(50px);
      z-index: 1;
    }}
    .empty-icon {{
      margin-bottom: 20px;
      filter: drop-shadow(0 0 12px rgba(59, 130, 246, 0.3));
      animation: pulse 4s infinite alternate;
      z-index: 2;
    }}
    @keyframes pulse {{
      0% {{ transform: scale(1); filter: drop-shadow(0 0 8px rgba(59, 130, 246, 0.2)); }}
      100% {{ transform: scale(1.05); filter: drop-shadow(0 0 16px rgba(99, 102, 241, 0.4)); }}
    }}
    .empty-state h3 {{ font-size: 20px; margin-bottom: 8px; z-index: 2; }}
    .empty-state p {{ font-size: 14.5px; color: var(--text-secondary); max-width: 450px; line-height: 1.6; z-index: 2; }}
    
    .audit-preview-container {{
      height: 100%;
      overflow-y: auto;
      padding-right: 4px;
    }}
    
    .side-container {{
      height: 100%;
      display: flex;
      flex-direction: column;
      gap: 16px;
      overflow: hidden;
    }}
    
    .success {{
      background: rgba(16, 185, 129, 0.1);
      color: #34d399;
      border: 1px solid rgba(16, 185, 129, 0.2);
      padding: 12px 14px;
      border-radius: var(--radius-md);
      margin-bottom: 14px;
      font-weight: 500;
      font-size: 13.5px;
      animation: fadeIn 0.4s ease-out;
    }}
    .error {{
      background: rgba(239, 68, 68, 0.1);
      color: #f87171;
      border: 1px solid rgba(239, 68, 68, 0.2);
      padding: 12px 14px;
      border-radius: var(--radius-md);
      margin-bottom: 14px;
      font-weight: 500;
      font-size: 13.5px;
      animation: fadeIn 0.4s ease-out;
    }}
    @keyframes fadeIn {{ from {{ opacity: 0; transform: translateY(8px); }} to {{ opacity: 1; transform: translateY(0); }} }}
    
    table {{ width: 100%; border-collapse: collapse; font-size: 13.5px; }}
    th, td {{ padding: 12px 10px; text-align: left; border-bottom: 1px solid var(--border-color); }}
    th {{ font-weight: 700; color: var(--text-secondary); text-transform: uppercase; font-size: 11px; letter-spacing: 0.06em; }}
    td {{ color: var(--text-primary); font-weight: 500; }}
    
    .clickable-row:hover {{
      background: rgba(255, 255, 255, 0.04);
    }}
    
    .download-link {{
      transition: all 0.2s ease;
    }}
    .download-link:hover {{
      opacity: 0.95;
      transform: translateY(-1px);
    }}
    
    @keyframes spin {{
      0% {{ transform: rotate(0deg); }}
      100% {{ transform: rotate(360deg); }}
    }}
    
    @media (max-width: 900px) {{
      .workspace {{ grid-template-columns: 1fr; height: auto; overflow: auto; }}
      body {{ overflow: auto; height: auto; }}
      .main-panel {{ grid-template-columns: 1fr; height: auto; }}
      .side-container {{ height: auto; }}
    }}
  </style>
  <script>
    function triggerWorkflowLoader(event) {{
      // Show screen overlay loader
      const overlay = document.getElementById('workflowLoaderOverlay');
      if (overlay) {{
        overlay.style.display = 'flex';
      }}
      
      const steps = [
        "🔍 Extracting public brand positioning signals...",
        "🧠 Running business diagnostic model...",
        "📊 Generating gap analysis & audit metrics...",
        "📧 Formatting outreach personalization paths...",
        "📄 Compiling custom ReportLab growth PDF..."
      ];
      
      let stepIdx = 0;
      const labelEl = document.getElementById('loaderProgressMsg');
      if (labelEl) {{
        setInterval(() => {{
          if (stepIdx < steps.length - 1) {{
            stepIdx++;
            labelEl.innerText = steps[stepIdx];
          }}
        }}, 1800);
      }}
    }}
    
    function viewLead(leadId) {{
      window.location.href = "/?result_id=" + leadId;
    }}
  </script>
</head>
<body>
  <!-- Fullscreen Blur Consulting Loader -->
  <div id="workflowLoaderOverlay" style="display: none; position: fixed; top: 0; left: 0; width: 100vw; height: 100vh; background: rgba(3, 7, 18, 0.85); backdrop-filter: blur(16px); z-index: 99999; flex-direction: column; justify-content: center; align-items: center; transition: all 0.3s ease;">
    <div style="position: relative; width: 84px; height: 84px; margin-bottom: 24px;">
      <div style="position: absolute; width: 100%; height: 100%; border: 4px solid rgba(99, 102, 241, 0.1); border-radius: 50%;"></div>
      <div style="position: absolute; width: 100%; height: 100%; border: 4px solid transparent; border-top-color: #6366f1; border-radius: 50%; animation: spin 1s linear infinite; filter: drop-shadow(0 0 10px rgba(99,102,241,0.5));"></div>
    </div>
    <h3 style="font-size: 20px; font-weight: 700; color: #f9fafb; margin-bottom: 8px; letter-spacing: -0.02em;">Pipeline Engine Processing...</h3>
    <p id="loaderProgressMsg" style="font-size: 14.5px; color: #9ca3af; height: 24px; transition: all 0.3s ease;">🔍 Initializing prospect research engine...</p>
  </div>

  {content}
</body>
</html>"""
    return page.encode("utf-8")


def validate_form(form_data: dict[str, str]) -> list[str]:
    errors = []
    if len(form_data.get("full_name", "").strip()) < 2:
        errors.append("Please enter a valid prospect name.")
    if not EMAIL_RE.match(form_data.get("email", "").strip()):
        errors.append("Please enter a valid email address.")
    if len(form_data.get("company_name", "").strip()) < 2:
        errors.append("Please enter a valid company name.")
    website = form_data.get("website", "").strip()
    if "." not in website:
        errors.append("Please enter a valid website or domain.")
    return errors


def intake_view(message: str = "", error: str = "", result: dict | None = None) -> bytes:
    leads = list_recent_leads()
    rows = "".join(
        f'<tr class="clickable-row" onclick="viewLead({lead["id"]})" style="cursor: pointer; transition: background 0.2s;">'
        f'<td>{html.escape(lead["company_name"] or "")}</td>'
        f'<td>{html.escape(lead["email"] or "")}</td>'
        f'<td style="display: flex; align-items: center; justify-content: space-between; gap: 8px;">'
        f'<span class="badge status-live" style="font-size: 10px; padding: 3px 8px;">{html.escape(lead["email_status"] or "sent")}</span>'
        f'<form method="post" action="/delete" style="margin: 0; padding: 0; display: inline;" onclick="event.stopPropagation();">'
        f'<input type="hidden" name="lead_id" value="{lead["id"]}" />'
        f'<button type="submit" style="background: transparent; border: none; padding: 4px; box-shadow: none; width: auto; cursor: pointer; color: #ef4444; font-size: 14px;" title="Delete Lead">🗑️</button>'
        f'</form></td>'
        f'</tr>'
        for lead in leads
    )
    status_block = ""
    if message:
        status_block = f"<div class='success'>{html.escape(message)}</div>"
    elif error:
        status_block = f"<div class='error'>{html.escape(error)}</div>"

    empty_state_block = """
    <div class="empty-state">
      <div class="empty-state-glow"></div>
      <svg class="empty-icon" width="64" height="64" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
        <circle cx="32" cy="32" r="30" stroke="rgba(99, 102, 241, 0.2)" stroke-width="2" stroke-dasharray="6 6" />
        <path d="M22 32L29 39L42 26" stroke="url(#emptyGrad)" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" />
        <defs>
          <linearGradient id="emptyGrad" x1="22" y1="26" x2="42" y2="39" gradientUnits="userSpaceOnUse">
            <stop stop-color="#3b82f6" />
            <stop offset="1" stop-color="#8b5cf6" />
          </linearGradient>
        </defs>
      </svg>
      <h3>Ready for Deep Analysis</h3>
      <p>Submit prospect details in the left panel to scrape website data, run custom business diagnostics, generate premium PDFs, and trigger automatic outreach.</p>
    </div>
    """

    result_block = ""
    if result:
        opportunities_html = "".join(f"<li style='margin-bottom: 6px;'>{html.escape(o)}</li>" for o in result.get("opportunities", []))
        risks_html = "".join(f"<li style='margin-bottom: 6px;'>{html.escape(r)}</li>" for r in result.get("risks", []))
        recs_html = "".join(f"<li style='margin-bottom: 6px;'>{html.escape(rec)}</li>" for rec in result.get("strategic_recommendations", []))
        quick_wins_html = "".join(f"<li style='margin-bottom: 6px;'>{html.escape(qw)}</li>" for qw in result.get("quick_wins", []))
        growth_opps_html = "".join(f"<li style='margin-bottom: 6px;'>{html.escape(go)}</li>" for go in result.get("growth_opportunities", []))

        result_block = f"""
        <div class="card result-card" style="border: 1px solid rgba(99, 102, 241, 0.25); background: rgba(17, 24, 39, 0.85); box-shadow: 0 0 30px rgba(99, 102, 241, 0.1); padding: 24px;">
          <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border-color); padding-bottom: 14px; margin-bottom: 18px;">
            <h3 style="margin: 0; color: #8b5cf6; font-weight: 700; font-size: 19px;">✨ Deep AI Business Audit</h3>
            <span class="badge status-live" style="margin: 0; font-size: 11px; padding: 4px 10px;">ID: #{result['lead_id']}</span>
          </div>
          
          <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-bottom: 18px; font-size: 13.5px;">
            <div><span style="color: var(--text-secondary);">Enrichment:</span> <span style="color: #10b981; font-weight: 600;">{html.escape(result['source_status'])}</span></div>
            <div><span style="color: var(--text-secondary);">Outreach Email:</span> <span style="color: #3b82f6; font-weight: 600;">{html.escape(result['email_status'])}</span></div>
          </div>
          
          <a class="download-link" href="/files/{urllib.parse.quote(result['report_name'])}" style="display: block; text-align: center; background: linear-gradient(135deg, #3b82f6, #8b5cf6); color: white; padding: 14px; border-radius: var(--radius-md); text-decoration: none; font-weight: 600; font-size: 15px; margin-bottom: 24px; transition: opacity 0.2s; box-shadow: 0 4px 15px rgba(99, 102, 241, 0.3);">
            📥 Download Branded Audit PDF
          </a>

          <div style="border-top: 1px solid var(--border-color); padding-top: 20px; text-align: left;">
            <h4 style="font-size: 14.5px; margin-bottom: 8px; color: var(--text-primary); font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em;">1. Executive Summary</h4>
            <p style="font-size: 14.5px; color: var(--text-secondary); line-height: 1.6; background: rgba(255,255,255,0.02); padding: 14px; border-radius: 8px; border-left: 3px solid #8b5cf6; margin-bottom: 18px;">
              {html.escape(result.get('executive_summary') or result.get('summary') or '')}
            </p>

            {f'''<h4 style="font-size: 14.5px; margin-bottom: 8px; color: var(--text-primary); font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em;">2. Business Understanding</h4>
            <p style="font-size: 14.5px; color: var(--text-secondary); line-height: 1.6; margin-bottom: 18px;">
              {html.escape(result.get('business_understanding', ''))}
            </p>''' if result.get('business_understanding') else ''}

            {f'''<h4 style="font-size: 14.5px; margin-bottom: 8px; color: var(--text-primary); font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em;">3. Digital Presence Analysis</h4>
            <p style="font-size: 14.5px; color: var(--text-secondary); line-height: 1.6; margin-bottom: 18px;">
              {html.escape(result.get('digital_presence', ''))}
            </p>''' if result.get('digital_presence') else ''}

            {f'''<h4 style="font-size: 14.5px; margin-bottom: 8px; color: var(--text-primary); font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em;">4. Key Gaps & Opportunities</h4>
            <ul style="font-size: 14.5px; color: var(--text-secondary); padding-left: 20px; margin-bottom: 18px; line-height: 1.6;">
              {opportunities_html}
            </ul>''' if opportunities_html else ''}

            {f'''<h4 style="font-size: 14.5px; margin-bottom: 8px; color: #f87171; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em;">Observed Risks & Bottlenecks</h4>
            <ul style="font-size: 14.5px; color: var(--text-secondary); padding-left: 20px; margin-bottom: 18px; line-height: 1.6;">
              {risks_html}
            </ul>''' if risks_html else ''}

            {f'''<h4 style="font-size: 14.5px; margin-bottom: 8px; color: var(--text-primary); font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em;">5. Strategic Recommendations</h4>
            <ul style="font-size: 14.5px; color: var(--text-secondary); padding-left: 20px; margin-bottom: 18px; line-height: 1.6;">
              {recs_html}
            </ul>''' if recs_html else ''}

            {f'''<h4 style="font-size: 14.5px; margin-bottom: 8px; color: var(--text-primary); font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em;">6. Quick Wins</h4>
            <ul style="font-size: 14.5px; color: var(--text-secondary); padding-left: 20px; margin-bottom: 18px; line-height: 1.6;">
              {quick_wins_html}
            </ul>''' if quick_wins_html else ''}

            {f'''<h4 style="font-size: 14.5px; margin-bottom: 8px; color: var(--text-primary); font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em;">7. Long-Term Growth Opportunities</h4>
            <ul style="font-size: 14.5px; color: var(--text-secondary); padding-left: 20px; margin-bottom: 18px; line-height: 1.6;">
              {growth_opps_html}
            </ul>''' if growth_opps_html else ''}
          </div>
        </div>
        """

    content = f"""
    <div class="bg-glow-1"></div>
    <div class="bg-glow-2"></div>
    <header class="app-header">
      <div class="logo-container">
        <svg class="logo" width="28" height="28" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
          <path d="M16 2L2 9L16 16L30 9L16 2Z" fill="url(#logoGrad)" />
          <path d="M2 23L16 30L30 23" stroke="url(#logoGrad)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" />
          <path d="M2 16L16 23L30 16" stroke="url(#logoGrad)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" />
          <defs>
            <linearGradient id="logoGrad" x1="2" y1="2" x2="30" y2="30" gradientUnits="userSpaceOnUse">
              <stop stop-color="#3b82f6" />
              <stop offset="1" stop-color="#8b5cf6" />
            </linearGradient>
          </defs>
        </svg>
        <span class="brand-name">AuditFlow <span class="accent-text">AI</span></span>
      </div>
      <div style="display: flex; gap: 12px; align-items: center;">
        <span class="badge status-live">Gemini Active</span>
        <span class="badge">SimplifIQ Assessment</span>
      </div>
    </header>

    <div class="workspace">
      <!-- Left Column: Intake Form -->
      <div class="left-panel">
        <div class="card" style="height: 100%; display: flex; flex-direction: column; overflow: hidden; padding: 20px;">
          <h3 style="margin-bottom: 12px; display: flex; align-items: center; gap: 8px;">
            📝 Prospect Intake
          </h3>
          {status_block}
          <div style="flex: 1; overflow-y: auto; padding-right: 4px;" class="custom-scroll">
            <form method="post" action="/submit" onsubmit="triggerWorkflowLoader(event)">
              <label>Full Name</label>
              <input name="full_name" placeholder="e.g. Ava Sharma" required />
              <label>Work Email</label>
              <input name="email" placeholder="e.g. ava@company.com" required />
              <label>Company Name</label>
              <input name="company_name" placeholder="e.g. Northwind Advisory" required />
              <label>Website URL</label>
              <input name="website" placeholder="e.g. northwindadvisory.com" required />
              <label>Primary Use Case</label>
              <textarea name="use_case" placeholder="Briefly describe what you're trying to achieve." required></textarea>
              <label>Known Pain Points</label>
              <textarea name="pain_points" placeholder="What are the biggest bottlenecks in your current workflow?" required></textarea>
              <button type="submit" style="margin-top: 10px;">Run Automated Workflow</button>
            </form>
          </div>
        </div>
      </div>

      <!-- Right Dashboard Workspace -->
      <div class="main-panel">
        <!-- Live Audit Report Scroll Container -->
        <div class="audit-preview-container custom-scroll">
          {result_block if result else empty_state_block}
        </div>

        <!-- Tracker & Status Sidebars -->
        <div class="side-container">
          <div class="card" style="flex: 1.2; display: flex; flex-direction: column; overflow: hidden; padding: 22px;">
            <h3 style="margin-bottom: 14px; font-size: 16.5px; display: flex; align-items: center; gap: 8px;">
              📊 Recent Tracker
            </h3>
            <div style="flex: 1; overflow-y: auto;" class="custom-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Company</th>
                    <th>Email</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {rows or "<tr><td colspan='3' style='color: var(--text-secondary); text-align: center; padding: 24px 0;'>No leads processed yet.</td></tr>"}
                </tbody>
              </table>
            </div>
          </div>

          <div class="card" style="flex: 0.8; padding: 22px; display: flex; flex-direction: column; justify-content: space-between;">
            <h3 style="margin-bottom: 12px; font-size: 16.5px; display: flex; align-items: center; gap: 8px;">
              ⚡ Engine Health
            </h3>
            <div style="font-size: 14.5px; line-height: 1.8;">
              <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
                <span style="color: var(--text-secondary);">LLM Node:</span>
                <span style="color: #10b981; font-weight: 600;">Operational</span>
              </div>
              <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
                <span style="color: var(--text-secondary);">Sheets Hook:</span>
                <span style="color: #6366f1; font-weight: 600;">Active</span>
              </div>
              <div style="display: flex; justify-content: space-between;">
                <span style="color: var(--text-secondary);">Drive Node:</span>
                <span style="color: #3b82f6; font-weight: 600;">Standby</span>
              </div>
            </div>
            <div style="border-top: 1px solid var(--border-color); padding-top: 10px; margin-top: 10px; font-size: 12px; color: var(--text-secondary); text-align: center;">
              AuditFlow AI v1.0.0 Stable
            </div>
          </div>
        </div>
      </div>
    </div>
    """
    return render_page(content)


class LeadIntakeHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path == "/" or self.path.startswith("/?"):
            # check if there's a result_id in query params
            query_components = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            result_id_list = query_components.get("result_id")
            result_payload = None
            message = ""
            if result_id_list:
                try:
                    lead_id = int(result_id_list[0])
                    from storage import get_lead_by_id
                    lead_data = get_lead_by_id(lead_id)
                    if lead_data:
                        # parse JSON list columns
                        import json
                        opportunities = []
                        risks = []
                        strategic_recommendations = []
                        quick_wins = []
                        growth_opportunities = []
                        
                        try:
                            opportunities = json.loads(lead_data.get("opportunities") or "[]")
                        except Exception:
                            pass
                        try:
                            risks = json.loads(lead_data.get("risks") or "[]")
                        except Exception:
                            pass
                        try:
                            strategic_recommendations = json.loads(lead_data.get("strategic_recommendations") or "[]")
                        except Exception:
                            pass
                        try:
                            quick_wins = json.loads(lead_data.get("quick_wins") or "[]")
                        except Exception:
                            pass
                        try:
                            growth_opportunities = json.loads(lead_data.get("growth_opportunities") or "[]")
                        except Exception:
                            pass
                            
                        result_payload = {
                            "lead_id": lead_data["id"],
                            "report_name": Path(lead_data["report_path"]).name if lead_data.get("report_path") else "",
                            "email_status": lead_data.get("email_status") or "sent",
                            "source_status": lead_data.get("enrichment_status") or "complete",
                            "summary": lead_data.get("summary") or "",
                            "executive_summary": lead_data.get("executive_summary") or "",
                            "business_understanding": lead_data.get("business_understanding") or "",
                            "digital_presence": lead_data.get("digital_presence") or "",
                            "opportunities": opportunities,
                            "risks": risks,
                            "strategic_recommendations": strategic_recommendations,
                            "quick_wins": quick_wins,
                            "growth_opportunities": growth_opportunities
                        }
                        message = f"Loaded historical audit for {lead_data['company_name']}"
                except Exception as e:
                    print(f"Error loading historical result: {e}")
                    
            self.respond(HTTPStatus.OK, intake_view(message=message, result=result_payload))
            return
        if self.path.startswith("/api/lead?"):
            query_components = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            lead_id_list = query_components.get("id")
            if lead_id_list:
                try:
                    lead_id = int(lead_id_list[0])
                    from storage import get_lead_by_id
                    lead_data = get_lead_by_id(lead_id)
                    if lead_data:
                        self.respond_json(lead_data)
                        return
                except Exception as e:
                    self.respond_json({"error": str(e)}, HTTPStatus.BAD_REQUEST)
                    return
            self.respond_json({"error": "Lead not found"}, HTTPStatus.NOT_FOUND)
            return
        if self.path == "/health":
            self.respond_json({"status": "ok"})
            return
        if self.path == "/api/leads":
            self.respond_json({"items": list_recent_leads()})
            return
        if self.path.startswith("/files/"):
            self.serve_file(self.path.replace("/files/", "", 1))
            return
        self.respond(HTTPStatus.NOT_FOUND, render_page("<div class='card'><h3>Not found</h3></div>", "Not found"))

    def do_POST(self) -> None:
        if self.path == "/delete":
            content_length = int(self.headers.get("Content-Length", "0"))
            form_body = self.rfile.read(content_length).decode("utf-8")
            params = urllib.parse.parse_qs(form_body)
            lead_id_str = params.get("lead_id", [None])[0]
            if lead_id_str:
                try:
                    lead_id = int(lead_id_str)
                    from storage import delete_lead
                    delete_lead(lead_id)
                except Exception as e:
                    print(f"Error deleting lead: {e}")
            self.send_response(HTTPStatus.SEE_OTHER)
            self.send_header("Location", "/")
            self.end_headers()
            return

        if self.path != "/submit":
            self.respond(HTTPStatus.NOT_FOUND, render_page("<div class='card'><h3>Not found</h3></div>", "Not found"))
            return

        content_length = int(self.headers.get("Content-Length", "0"))
        form_body = self.rfile.read(content_length).decode("utf-8")
        form_data = {k: v[0] for k, v in urllib.parse.parse_qs(form_body).items()}
        errors = validate_form(form_data)
        if errors:
            self.respond(HTTPStatus.BAD_REQUEST, intake_view(error=" ".join(errors)))
            return

        lead = LeadSubmission(
            full_name=form_data["full_name"].strip(),
            email=form_data["email"].strip(),
            company_name=form_data["company_name"].strip(),
            website=form_data["website"].strip(),
            use_case=form_data.get("use_case", "").strip(),
            pain_points=form_data.get("pain_points", "").strip(),
        )

        try:
            result = process_submission(lead)
        except Exception:
            traceback.print_exc()
            self.respond(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                intake_view(error="Workflow failed. Please check the terminal logs for details."),
            )
            return

        payload = {
            "lead_id": result.lead_id,
            "report_name": Path(result.report_path).name,
            "email_status": result.email_status,
            "source_status": result.profile.source_status,
            "summary": result.profile.summary,
            "executive_summary": result.profile.executive_summary,
            "business_understanding": result.profile.business_understanding,
            "digital_presence": result.profile.digital_presence,
            "opportunities": result.profile.opportunities,
            "risks": result.profile.risks,
            "strategic_recommendations": result.profile.strategic_recommendations,
            "quick_wins": result.profile.quick_wins,
            "growth_opportunities": result.profile.growth_opportunities,
        }
        self.respond(
            HTTPStatus.OK,
            intake_view(message="Workflow completed successfully.", result=payload),
        )

    def serve_file(self, filename: str) -> None:
        file_path = BASE_DIR / "generated_reports" / Path(filename).name
        if not file_path.exists():
            self.respond(HTTPStatus.NOT_FOUND, render_page("<div class='card'><h3>File not found</h3></div>", "Missing file"))
            return
        data = file_path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/pdf")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Content-Disposition", f"inline; filename={file_path.name}")
        self.end_headers()
        self.wfile.write(data)

    def respond(self, status: HTTPStatus, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def respond_json(self, payload: dict) -> None:
        body = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args) -> None:
        return


def load_env() -> None:
    import os
    env_path = BASE_DIR / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, val = line.split("=", 1)
                key = key.strip()
                val = val.strip().strip("'\"")
                os.environ[key] = val


def run() -> None:
    load_env()
    init_storage()
    server = ThreadingHTTPServer((HOST, PORT), LeadIntakeHandler)
    print(f"Serving AuditFlow AI prototype at http://{HOST}:{PORT}")
    server.serve_forever()


if __name__ == "__main__":
    run()
