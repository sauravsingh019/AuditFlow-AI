from __future__ import annotations

import html
import os
import re
import urllib.error
import urllib.parse
import urllib.request
import json
from typing import List

from models import EnrichedCompanyProfile, LeadSubmission

# Optional OpenAI integration for real AI generation
try:
    import openai
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False

KEYWORD_MAP = {
    "finance": ["finance", "fintech", "banking", "wealth", "insurance", "payments"],
    "consulting": ["consulting", "advisory", "strategy", "transformation"],
    "saas": ["software", "platform", "saas", "workflow", "automation", "cloud"],
    "b2b services": ["enterprise", "b2b", "outsourcing", "operations", "services"],
    "healthcare": ["health", "clinic", "medical", "patient", "care"],
    "ecommerce": ["store", "shop", "commerce", "cart", "retail"],
}

def normalize_website(website: str) -> str:
    website = website.strip()
    if not website.startswith(("http://", "https://")):
        website = f"https://{website}"
    return website

def fetch_public_page(website: str) -> str:
    request = urllib.request.Request(
        website,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
            )
        },
    )
    with urllib.request.urlopen(request, timeout=8) as response:
        content_type = response.headers.get("Content-Type", "")
        if "text/html" not in content_type:
            return ""
        return response.read(200_000).decode("utf-8", errors="ignore")

def extract_title(page_html: str) -> str:
    match = re.search(r"<title[^>]*>(.*?)</title>", page_html, re.IGNORECASE | re.DOTALL)
    return html.unescape(match.group(1).strip()) if match else ""

def extract_meta_description(page_html: str) -> str:
    patterns = [
        r'<meta[^>]+name=["\']description["\'][^>]+content=["\'](.*?)["\']',
        r'<meta[^>]+content=["\'](.*?)["\'][^>]+name=["\']description["\']',
    ]
    for pattern in patterns:
        match = re.search(pattern, page_html, re.IGNORECASE | re.DOTALL)
        if match:
            return html.unescape(match.group(1).strip())
    return ""

def tokenize(text: str) -> List[str]:
    return re.findall(r"[a-zA-Z][a-zA-Z0-9\-\+]+", text.lower())

def infer_industries(source_text: str) -> List[str]:
    tokens = set(tokenize(source_text))
    industries = []
    for label, words in KEYWORD_MAP.items():
        if tokens.intersection(words):
            industries.append(label)
    return industries or ["B2B Technology"]

def top_keywords(source_text: str, limit: int = 6) -> List[str]:
    stop_words = {
        "with", "from", "that", "your", "their", "this", "have", "will",
        "more", "into", "about", "than", "they", "them", "team", "company",
        "platform", "services", "solutions", "software", "business"
    }
    freq: dict[str, int] = {}
    for token in tokenize(source_text):
        if len(token) < 4 or token in stop_words:
            continue
        freq[token] = freq.get(token, 0) + 1
    return [word.title() for word, _ in sorted(freq.items(), key=lambda item: (-item[1], item[0]))[:limit]]

def generate_ai_insights(lead: LeadSubmission, text_context: str, industries: List[str]) -> dict:
    openai_key = os.environ.get("OPENAI_API_KEY")
    gemini_key = os.environ.get("GEMINI_API_KEY")
    
    if HAS_OPENAI and (openai_key or gemini_key):
        model_name = "gpt-4o-mini"
        try:
            if gemini_key:
                client = openai.OpenAI(
                    api_key=gemini_key,
                    base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
                )
                model_name = "gemini-1.5-flash"
            else:
                client = openai.OpenAI(api_key=openai_key)
                model_name = "gpt-4o-mini"

            system_prompt = """You are an AI business analyst and solutions consultant.

Your task is to generate a highly personalized, professional, and insight-driven company audit report based on limited publicly available information.

You must:
- Avoid generic statements
- Infer intelligently but clearly mention assumptions
- Focus on practical, actionable insights
- Maintain a formal, polished, consulting-style tone
- Tailor all outputs to the company’s domain, size, and digital presence

The output must feel like it was prepared manually by a human consultant within a top-tier firm.

Structure your responses with clarity, strong reasoning, and real-world applicability."""

            prompt = f"""Perform a multi-step business enrichment and audit report generation for the following prospect.

INPUTS:
Company Name: {lead.company_name}
Prospect Name: {lead.full_name}
Work Email: {lead.email}
Use Case: {lead.use_case}
Pain Points: {lead.pain_points}
Website Scraped Content: {text_context[:4000]}

---

STEP 1: DATA ENRICHMENT (Extract and infer structured business information)
- Industry
- Core offerings (products/services)
- Target customers
- Business model (B2B/B2C/SaaS/etc.)
- Geographic focus (if inferable)
- Digital maturity level (low/medium/high)
- Key observable strengths
- Potential gaps or weaknesses

Rules:
- If data is missing or incomplete, infer cautiously and clearly separate facts vs assumptions. Avoid hallucination.

---

STEP 2: MAIN REPORT GENERATION
Generate a highly personalized business audit report for the company.
Include:
1. Executive Summary: Brief overview of the company & key observations.
2. Business Understanding: What the company does, target audience, positioning.
3. Digital Presence Analysis: Website quality (UX, messaging clarity), branding consistency, online visibility (inferred).
4. Key Gaps & Opportunities: Specific, non-generic issues, missed opportunities, inefficiencies.
5. Strategic Recommendations: Actionable improvements, prioritized with high impact first.
6. Quick Wins: 3–5 immediate improvements.
7. Growth Opportunities: Scalable ideas based on business model.

---

STEP 3: EMAIL GENERATION
Write a professional, personalized outreach email to the potential client.
- A business audit report has been generated for their company.
- The tone should be helpful, not salesy.
- Include: Personalized opening, mention of their company, what the report contains, why it is valuable, soft call-to-action.
- Tone: Professional, friendly, concise, no aggressive selling. Must feel like a real human wrote it.

---

OUTPUT FORMAT:
You MUST return strictly a valid JSON object. Do not include any markdown formatting wrappers (like ```json) in the raw response, just return the raw JSON string. Use the following keys:
{{
  "industry": "...",
  "core_offerings": "...",
  "target_customers": "...",
  "business_model": "...",
  "digital_maturity": "...",
  "executive_summary": "...",
  "business_understanding": "...",
  "digital_presence": "...",
  "key_gaps_opportunities": "...",
  "opportunities": ["opportunity 1", "opportunity 2", "opportunity 3"],
  "risks": ["risk 1", "risk 2"],
  "strategic_recommendations": ["recommendation 1", "recommendation 2", "recommendation 3"],
  "quick_wins": ["quick win 1", "quick win 2", "quick win 3"],
  "growth_opportunities": ["growth opp 1", "growth opp 2"],
  "email_subject": "...",
  "email_body": "..."
}}"""

            response = client.chat.completions.create(
                model=model_name,
                messages=[{
                    "role": "system",
                    "content": system_prompt
                }, {
                    "role": "user",
                    "content": prompt
                }],
                response_format={ "type": "json_object" }
            )
            
            content = response.choices[0].message.content.strip()
            if content.startswith("```"):
                content = re.sub(r"^```(?:json)?\n", "", content)
                content = re.sub(r"\n```$", "", content)
            return json.loads(content)
        except Exception as e:
            print(f"AI API failed ({model_name}): {e}")
            # Fall back to heuristic generation below
    
    # Heuristic Fallback with High Personalization (Edge Case Handling)
    industry = industries[0] if industries else "their sector"
    return {
        "industry": industry.title(),
        "core_offerings": f"Tailored services in {industry} with a focus on modern client delivery.",
        "target_customers": "Mid-market enterprises and specialized businesses.",
        "business_model": "B2B Services / Digital Solutions",
        "digital_maturity": "Medium",
        "executive_summary": f"Based on public signals, {lead.company_name} is actively operating in the {industry} space. Given their stated focus on '{lead.use_case}' and current bottlenecks around '{lead.pain_points}', there is a prime opportunity to deploy automated workflows to reduce friction and accelerate their core metrics.",
        "business_understanding": f"{lead.company_name} focuses on delivering value in the {industry} sector. Their primary objective is optimizing operations for '{lead.use_case}' while serving customers who demand reliable, premium service.",
        "digital_presence": f"The website for {lead.company_name} shows clear intent but has room for modern UX refinements. Enhancing clear value propositions on the homepage and automating lead-intake forms would improve lead-conversion rates.",
        "key_gaps_opportunities": f"Manual lead management and tracking for '{lead.use_case}' creates bottlenecks. Implementing a unified tracking sheet and automatic PDF reporting would recover hours of manual labor daily.",
        "opportunities": [
            f"Implement AI-driven data extraction to directly address the '{lead.pain_points}' bottleneck.",
            f"Deploy automated first-touch outreach tailored for {industry} prospects to increase conversion rates.",
            f"Integrate CRM analytics to track the performance of the '{lead.use_case}' initiative in real-time."
        ],
        "risks": [
            "Heavy reliance on manual processes could lead to scaling issues as volume increases.",
            "Inconsistent follow-ups might result in lost revenue opportunities in a competitive market."
        ],
        "strategic_recommendations": [
            f"Phase 1: Automated Intake - Replace manual form data entry with an automated system.",
            f"Phase 2: CRM Syncing - Connect lead submissions directly to your CRM or internal storage.",
            f"Phase 3: Automated Follow-Up - Trigger high-context personalized emails within 5 minutes of intake."
        ],
        "quick_wins": [
            "Add a prominent Call-To-Action (CTA) on your homepage hero section.",
            "Set up automatic auto-responders for all prospect submissions.",
            "Reduce form fields to only essential details to boost conversion rate by 20%."
        ],
        "growth_opportunities": [
            f"Create a self-service client dashboard to scale the '{lead.use_case}' offering.",
            "Establish recurring digital packages to secure predictable monthly recurring revenue (MRR)."
        ],
        "email_subject": f"Personalized Growth Audit for {lead.company_name}",
        "email_body": f"Hi {lead.full_name},\n\nI reviewed {lead.company_name} and put together a personalized growth audit based on your use case: '{lead.use_case}'.\n\nI've attached the full PDF report highlighting immediate quick wins and automated workflow opportunities to help solve the '{lead.pain_points}' bottleneck.\n\nLet me know if you'd like to schedule a brief 10-minute call to discuss these ideas!\n\nBest,\nAuditFlow AI Team"
    }


def enrich_company(lead: LeadSubmission) -> EnrichedCompanyProfile:
    website = normalize_website(lead.website)
    parsed = urllib.parse.urlparse(website)
    domain = parsed.netloc.replace("www.", "")

    source_status = "inferred_from_submission"
    title = ""
    description = ""
    source_text = f"{lead.company_name} {lead.use_case} {lead.pain_points}"

    try:
        page_html = fetch_public_page(website)
        if page_html:
            title = extract_title(page_html)
            description = extract_meta_description(page_html)
            page_text = re.sub(r"<[^>]+>", " ", page_html)
            source_text = " ".join([lead.company_name, title, description, page_text[:5000]])
            source_status = "live_public_site"
    except (urllib.error.URLError, TimeoutError, ValueError):
        pass

    industries = infer_industries(source_text)
    keywords = top_keywords(source_text)
    
    ai_insights = generate_ai_insights(lead, source_text, industries)
    
    # Store custom generated email in ai_insights for workflow access
    lead.email_subject_custom = ai_insights.get("email_subject", "")
    lead.email_body_custom = ai_insights.get("email_body", "")

    return EnrichedCompanyProfile(
        normalized_website=website,
        domain=domain,
        page_title=title or lead.company_name,
        meta_description=description or f"A prominent player in {industries[0]}.",
        observed_keywords=keywords,
        inferred_industries=[ai_insights.get("industry", industries[0])],
        summary=ai_insights.get("executive_summary", "Summary unavailable."),
        opportunities=ai_insights.get("opportunities", []),
        risks=ai_insights.get("risks", []),
        source_status="ai_enriched" if HAS_OPENAI and (os.environ.get("OPENAI_API_KEY") or os.environ.get("GEMINI_API_KEY")) else source_status,
        executive_summary=ai_insights.get("executive_summary", ""),
        business_understanding=ai_insights.get("business_understanding", ""),
        digital_presence=ai_insights.get("digital_presence", ""),
        strategic_recommendations=ai_insights.get("strategic_recommendations", []),
        quick_wins=ai_insights.get("quick_wins", []),
        growth_opportunities=ai_insights.get("growth_opportunities", []),
    )
