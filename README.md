# Job Resume Agent

A local, fully offline AI pipeline that reads job postings, tailors your resume, and exports a PDF — automatically. Built with CrewAI, Gemini (free tier), and Python.

---

## What it does

For every row marked `"New"` in `job_tracker.xlsx`, the pipeline:

1. Scrapes the job URL and extracts only the relevant requirements (skills, qualifications, experience)
2. Rewrites 5 bullet points in your resume to match those requirements
3. Saves a tailored `resume.md` and compiles a `resume.pdf`
4. Saves the extracted job description as `jd.txt`
5. Marks the row as `"Completed"` in the tracker

---

## Project structure

```
job-resume-agent/
├── main.py                  # pipeline entrypoint
├── master_resume.md         # your base resume in markdown
├── job_tracker.xlsx         # job list (add rows here)
├── .env                     # API key (never commit this)
├── requirements.txt
└── output/
    └── {role}_{company}/
        ├── jd.txt           # extracted job description
        ├── resume.md        # tailored resume
        └── resume.pdf       # compiled PDF
```

---

## Prerequisites

- Python 3.10+
- A free Gemini API key — get one at https://aistudio.google.com/apikey (no credit card required)

---

## Setup

**1. Clone and create a virtual environment**
```bash
git clone <your-repo-url>
cd job-resume-agent

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
```

**2. Install dependencies**
```bash
pip install crewai crewai-tools pandas openpyxl requests beautifulsoup4 fpdf2 python-dotenv google-generativeai
```

**3. Add your API key**

Create a `.env` file in the project root:
```
GOOGLE_API_KEY=AIza...
```

**4. Add your resume**

Save your resume as `master_resume.md` in the project root. Use standard markdown with an `## Experience` section containing bullet points.

**5. Populate the job tracker**

Open `job_tracker.xlsx` and add rows with these columns:

| Column | Description |
|---|---|
| Job Title | e.g. `Senior Software Engineer` |
| Company | e.g. `Humana` |
| Job URL | Full URL to the job posting |
| Status | Set to `New` to process, `Completed` to skip |
| JD Summary | Auto-filled after processing |
| Extracted Skills | Auto-filled after processing |

---

## Run

```bash
python main.py
```

Output is written to `output/{role}_{company}/` for each processed job.

---

## Smoke test

Before running the full pipeline, verify your API key and CrewAI integration:

```bash
python test_gemini.py
# Expected output: GEMINI OK
```

---

## Agents

| Agent | Role | Tools used |
|---|---|---|
| Scraper | Extracts JD and skills from the job URL | `scrape_job_url_tool`, `save_jd_tool` |
| Tailor | Rewrites 5 resume bullets to match the JD | `save_tailored_resume_tool` |
| Publisher | Converts the markdown resume to PDF | `convert_md_to_pdf_tool` |

---

## Troubleshooting

**`No module named 'fastapi'`**
```bash
pip install fastapi uvicorn
```

**`Fallback to LiteLLM is not available`**
```bash
pip install --upgrade crewai litellm
```

**Rate limit errors (429)**

Add a delay between rows by setting `time.sleep(5)` inside the main loop in `main.py`.

**Empty API key**

Make sure `.env` exists in the project root and `load_dotenv()` is called at the top of `main.py`.

---

## Notes

- The free Gemini tier does not require a credit card and does not expire
- Free tier prompts may be used by Google to improve their models — do not send sensitive personal data
- All output is saved locally; nothing is uploaded to any cloud service
