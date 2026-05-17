# 🌟 AuditFlow AI: Automated Lead Intake & Business Audit Platform

AuditFlow AI is an end-to-end automation platform that transforms raw prospect submissions into structured business insights and professionally generated audit reports. It is designed for consultants, agencies, and B2B teams to streamline lead qualification, research, and first-touch engagement.

The system captures lead data, enriches company information using public sources, generates tailored audit reports using LLMs, and delivers them via email—without any manual intervention.

---

## 📐 System Workflow

```mermaid
graph TD
    A[Prospect Intake UI] -->|Submit Form| B[Workflow Engine]
    B -->|Data Enrichment| C[LLM Processing Layer]
    C -->|Generate Report| D[PDF Builder]
    C -->|Generate Email| E[Email Service]
    D -->|Store Output| F[Database]
    D -->|Optional Sync| G[Google Drive / Sheets]
    F -->|Fetch History| H[Dashboard Tracker]
```

---

## ⚙️ Core Features

### 1. Lead Intake & Validation
A lightweight intake interface captures prospect details (name, email, company). Inputs are validated to ensure completeness and correctness before processing.

### 2. Automated Data Enrichment
The system extracts and infers company-level insights using website scraping and AI-based analysis. It handles incomplete or missing data through fallback logic and controlled assumptions.

### 3. AI-Driven Audit Generation
A structured LLM pipeline generates a consulting-style report including:
* Business overview
* Digital presence analysis
* Key Gaps and Opportunities
* Actionable recommendations
The output is tailored to the company’s domain and avoids generic responses.

### 4. PDF Report Generation
Reports are converted into clean, professional PDF documents using ReportLab. The layout emphasizes clarity, structured sections, and readability suitable for client delivery.

### 5. Automated Email Delivery
Each report is automatically sent to the prospect via email, ensuring immediate and personalized follow-up communication.

### 6. Lead Tracking & Retrieval
All processed leads are stored in a local database. The dashboard allows users to view past entries and retrieve generated reports dynamically.

### 7. Data Management
Leads and associated reports can be deleted securely, ensuring both database records and stored files remain consistent.

### 8. Optional Integrations (Bonus)
* Google Sheets: Append lead data for tracking and analytics
* Google Drive: Archive generated PDF reports

---

## 🛠️ Setup Instructions

### Prerequisites
* Python 3.9 or higher

### Installation
Install required dependencies:
```bash
pip install -r requirements.txt
```

If a requirements file is unavailable:
```bash
pip install openai reportlab
```

---

### Environment Configuration
Create a `.env` file in the root directory:
```env
GEMINI_API_KEY=your_api_key_here
```

Optional (for bonus integrations):
```env
GOOGLE_SHEET_ID=your_sheet_id
GOOGLE_DRIVE_FOLDER_ID=your_drive_folder_id
```

If using Google integrations, include a valid `credentials.json` service account file.

---

## 🚀 Running the Application
Start the backend server:
```bash
python main.py
```

Access the application at:
[http://127.0.0.1:8000](http://127.0.0.1:8000)

---

## 📁 File Structure & Responsibilities

* `main.py`
  Handles routing, request processing, and frontend integration.

* `workflow.py`
  Orchestrates the full pipeline: lead intake → enrichment → report generation → delivery.

* `enrichment.py`
  Manages company data extraction and AI-based enrichment logic.

* `report_generator.py`
  Responsible for generating structured PDF reports and formatting outputs.

* `storage.py`
  Handles database operations, CSV logging, and optional Google integrations.

* `models.py`
  Defines data structures and schemas used across the application.

---

## 🧠 Design Considerations
* **End-to-End Automation**: The system is designed to operate without manual intervention once a lead is submitted.
* **Resilience**: Handles missing or partial data using fallback strategies.
* **Clarity Over Complexity**: Prioritizes readable code and maintainable architecture over unnecessary abstractions.
* **Practical Output Quality**: Focuses on generating reports that are genuinely useful, not just well-formatted.

---

## ⚠️ Limitations
* Data accuracy depends on publicly available information.
* Scraping may fail for heavily protected or dynamic websites.
* AI-generated insights may require refinement for high-stakes use cases.

---

## 📌 Summary
AuditFlow AI demonstrates a complete, production-style workflow for automated lead processing and personalized B2B growth analysis. It emphasizes practical problem-solving, system reliability, and delivering meaningful first-touch engagement at scale.
