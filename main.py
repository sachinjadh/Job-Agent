# pip install crewai crewai-tools pandas openpyxl requests beautifulsoup4 fpdf2
from dotenv import load_dotenv
import os
import re
import pandas as pd
from pathlib import Path

import requests
from bs4 import BeautifulSoup

from fpdf import FPDF

from crewai import LLM, Agent, Task, Crew, Process
from crewai.tools import tool


load_dotenv() 

# ─────────────────────────────────────────────
# CONSTANTS
# ─────────────────────────────────────────────

EXCEL_FILE = "job_tracker.xlsx"          # Input tracking sheet
MASTER_RESUME = "master_resume.md"       # Source resume (markdown)
OUTPUT_DIR = "output"                    # Root folder for all generated resumes

# ─────────────────────────────────────────────
# EXCEL HELPERS
# ─────────────────────────────────────────────

# Groq LLM — fastest and cheapest model on the platform
groq_llm = LLM(
    model="groq/openai/gpt-oss-20b",
    temperature=0.3,          # low temp = consistent, structured output
    max_tokens=4096,
)


def load_new_rows(filepath: str) -> pd.DataFrame:
    """
    Reads job_tracker.xlsx and returns only rows where Status == 'New'.
    Expected columns: Job Title, Company, Job URL, Status
    """
    df = pd.read_excel(filepath, engine="openpyxl")
    return df[df["Status"].str.strip() == "New"].copy()


def mark_row_completed(filepath: str, index: int, jd_summary: str, skills: str) -> None:
    """
    Updates a single row in the Excel file:
      - Writes extracted JD Summary and Skills back into the sheet
      - Sets Status = 'Completed'
    Uses the original DataFrame index to locate the right row.
    """
    df = pd.read_excel(filepath, engine="openpyxl")
    df.at[index, "JD Summary"] = jd_summary
    df.at[index, "Extracted Skills"] = skills
    df.at[index, "Status"] = "Completed"
    df.to_excel(filepath, index=False, engine="openpyxl")


# ─────────────────────────────────────────────
# CUSTOM CREWAI TOOLS
# ─────────────────────────────────────────────

@tool("Scrape Job URL Tool")
def scrape_job_url_tool(url: str) -> str:
    """
    Input:  A job posting URL string.
    Output: Raw visible text extracted from the page body.
    Uses requests + BeautifulSoup; returns an error message on failure
    so the pipeline can continue with other rows.
    """
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(url.strip(), headers=headers, timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")

        # Remove script/style noise
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()

        text = soup.get_text(separator="\n")
        # Collapse blank lines
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        return "\n".join(lines)

    except Exception as e:
        return f"ERROR scraping URL '{url}': {e}"


@tool("Save Tailored Resume Tool")
def save_tailored_resume_tool(role: str, company: str, markdown_content: str) -> str:
    """
    Input:  role (str), company (str), markdown_content (str) — the full tailored resume.
    Output: Absolute path to the saved resume.md file.
    Creates output/{role}_{company}/ directory (sanitized), writes resume.md.
    """
    try:
        # Sanitize: lowercase, replace spaces/special chars with underscores
        def sanitize(s: str) -> str:
            s = s.lower().strip()
            s = re.sub(r"[^a-z0-9]+", "_", s)
            return s.strip("_")

        folder_name = f"{sanitize(role)}_{sanitize(company)}"
        output_path = Path(OUTPUT_DIR) / folder_name
        output_path.mkdir(parents=True, exist_ok=True)

        resume_path = output_path / "resume.md"
        resume_path.write_text(markdown_content, encoding="utf-8")

        return str(resume_path.resolve())

    except Exception as e:
        return f"ERROR saving resume for '{role}' at '{company}': {e}"


@tool("Save JD Tool")
def save_jd_tool(role: str, company: str, jd_content: str) -> str:
    """
    Input:  role (str), company (str), jd_content (str) — the extracted JD text.
    Output: Absolute path to the saved jd.txt file.
    Writes into the same output/{role}_{company}/ folder used by the resume tool,
    creating the directory if it doesn't exist yet.
    """
    try:
        def sanitize(s: str) -> str:
            s = s.lower().strip()
            s = re.sub(r"[^a-z0-9]+", "_", s)
            return s.strip("_")

        folder_name = f"{sanitize(role)}_{sanitize(company)}"
        output_path = Path(OUTPUT_DIR) / folder_name
        output_path.mkdir(parents=True, exist_ok=True)

        jd_path = output_path / "jd.txt"
        jd_path.write_text(jd_content, encoding="utf-8")

        return str(jd_path.resolve())

    except Exception as e:
        return f"ERROR saving JD for '{role}' at '{company}': {e}"


@tool("Convert Markdown to PDF Tool")
def convert_md_to_pdf_tool(md_file_path: str) -> str:
    """
    Input:  Absolute path to a resume.md file (string).
    Output: Absolute path to the generated resume.pdf in the same directory,
            or an error string on failure.
    Uses fpdf2 to render the markdown as clean plain text in a PDF.
    """
    try:
        md_path = Path(md_file_path.strip())
        if not md_path.exists():
            return f"ERROR: Markdown file not found at '{md_file_path}'"

        pdf_path = md_path.parent / "resume.pdf"
        content = md_path.read_text(encoding="utf-8")

        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()
        pdf.set_margins(left=20, top=20, right=20)

        for line in content.splitlines():
            # Render headings larger/bold, bullets indented, rest as body
            stripped = line.strip()

            if stripped.startswith("# "):
                pdf.set_font("Helvetica", "B", 16)
                pdf.cell(0, 10, stripped[2:], ln=True)
                pdf.ln(1)

            elif stripped.startswith("## "):
                pdf.set_font("Helvetica", "B", 13)
                pdf.cell(0, 8, stripped[3:], ln=True)
                pdf.ln(1)

            elif stripped.startswith("### "):
                pdf.set_font("Helvetica", "B", 11)
                pdf.cell(0, 7, stripped[4:], ln=True)

            elif stripped.startswith(("- ", "* ", "• ")):
                pdf.set_font("Helvetica", "", 10)
                bullet_text = stripped[2:]
                pdf.cell(5)                                   # indent
                pdf.multi_cell(0, 6, f"\u2022  {bullet_text}")

            elif stripped == "":
                pdf.ln(3)                                     # blank line spacer

            else:
                pdf.set_font("Helvetica", "", 10)
                pdf.multi_cell(0, 6, stripped)

        pdf.output(str(pdf_path))
        return str(pdf_path.resolve())

    except Exception as e:
        return f"ERROR converting markdown to PDF: {e}"


# ─────────────────────────────────────────────
# AGENTS
# ─────────────────────────────────────────────

scraper_agent = Agent(
    role="Job Requirements Extractor",
    goal=(
        "Scrape the provided job posting URL. Extract ONLY content from these sections: "
        "'Preferred Skills', 'Capabilities and Experiences', 'Preferred Qualifications', "
        "and 'What You Bring to the Table'. Ignore everything else including company overview, "
        "benefits, perks, equal opportunity statements, and about-us copy. "
        "Save the extracted content as jd.txt using the save JD tool, then return a "
        "structured block with [JD Summary] and [Skills List] sections."
    ),
    backstory=(
        "You are a precise analyst trained to cut through job posting noise. You read "
        "only the sections that reveal what the employer actually wants from a candidate — "
        "preferred skills, qualifications, and experience requirements. You skip benefits, "
        "company marketing, and boilerplate entirely. Your output is always clean, "
        "structured, and ready for a resume tailoring agent to act on."
    ),
    tools=[scrape_job_url_tool, save_jd_tool],
    llm=groq_llm,  
    verbose=True,
    allow_delegation=False,
)

tailor_agent = Agent(
    role="Executive Resume Customizer",
    goal=(
        "Read the master_resume.md file. Using the skills from Agent 1, rewrite exactly "
        "5 bullet points in the experience section to naturally highlight matching skills. "
        "Save the tailored resume using the save tool and return the file path."
    ),
    backstory=(
        "You are a senior career coach who specialises in ATS-optimised resumes for "
        "tech roles. You know how to weave keywords into achievement-driven bullets "
        "without making them sound robotic. You NEVER alter contact info or section headers."
    ),
    tools=[save_tailored_resume_tool],
    llm=groq_llm,  
    verbose=True,
    allow_delegation=False,
)

publisher_agent = Agent(
    role="Document Compilation Specialist",
    goal=(
        "Take the markdown file path returned by the previous agent and pass it "
        "directly to the PDF conversion tool to produce a final resume.pdf."
    ),
    backstory=(
        "You are a meticulous document engineer. You receive a file path, run the "
        "PDF conversion tool, and confirm the output path. Nothing more."
    ),
    tools=[convert_md_to_pdf_tool],
    llm=groq_llm,             
    verbose=True,
    allow_delegation=False,
)


# ─────────────────────────────────────────────
# PIPELINE: build and run crew for one job row
# ─────────────────────────────────────────────

def process_job_row(job_url: str, job_title: str, company: str) -> dict:
    """
    Builds a 3-task sequential Crew for one job row and kicks it off.
    Returns a dict with keys: jd_summary, skills, md_path, pdf_path.
    """
    # Read master resume once per row so Agent 2 has it in context
    master_content = Path(MASTER_RESUME).read_text(encoding="utf-8")

    # ── Task 1: Scrape & extract ──────────────────────────────────────────
    task_scrape = Task(
        description=(
            f"Use the scrape_job_url_tool on this URL: {job_url}\n\n"
            "From the raw scraped text, follow these rules STRICTLY:\n\n"
            "INCLUDE — extract content ONLY from sections whose headings match or closely "
            "resemble any of these (case-insensitive):\n"
            "  - Preferred Skills\n"
            "  - Capabilities and Experiences\n"
            "  - Preferred Qualifications\n"
            "  - What You Bring to the Table\n\n"
            "EXCLUDE — completely ignore any content from sections such as:\n"
            "  - About Us / About the Company / Who We Are\n"
            "  - Benefits / Perks / What We Offer / Compensation\n"
            "  - Equal Opportunity / Diversity Statements\n"
            "  - Application instructions, legal disclaimers, or footer text\n\n"
            "From the included sections only, produce:\n"
            "1. A 3–5 sentence role-focused summary (label it [JD Summary])\n"
            "2. A clean bulleted list of every distinct Technical Skill, Soft Skill, "
            "tool, technology, or qualification found (label it [Skills List])\n\n"
            "Then call save_jd_tool with:\n"
            f"  - role = '{job_title}'\n"
            f"  - company = '{company}'\n"
            "  - jd_content = the full [JD Summary] + [Skills List] text\n\n"
            "Finally return the complete [JD Summary] and [Skills List] block as your output."
        ),
        expected_output=(
            "A structured block with [JD Summary] and [Skills List] sections, "
            "containing only role-relevant content from the target sections. "
            "jd.txt must also be saved before returning."
        ),
        agent=scraper_agent,
    )

    # ── Task 2: Tailor & save resume ─────────────────────────────────────
    task_tailor = Task(
        description=(
            "Below is the master resume content:\n\n"
            f"```\n{master_content}\n```\n\n"
            "Using the [Skills List] from the previous task:\n"
            "1. Identify 5 bullet points inside the EXPERIENCE section.\n"
            "2. Rewrite only those 5 bullets to naturally incorporate the matching skills.\n"
            "3. Keep ALL headers, contact info, and non-experience content exactly as-is.\n"
            "4. Call save_tailored_resume_tool with:\n"
            f"   - role = '{job_title}'\n"
            f"   - company = '{company}'\n"
            "   - markdown_content = the full rewritten resume markdown\n"
            "5. Return ONLY the file path string that the tool outputs."
        ),
        expected_output=(
            "The absolute file path string to the saved resume.md — nothing else."
        ),
        agent=tailor_agent,
        context=[task_scrape],
    )

    # ── Task 3: Convert to PDF ────────────────────────────────────────────
    task_publish = Task(
        description=(
            "Take the markdown file path string from the previous task output "
            "and pass it directly as the argument to convert_md_to_pdf_tool. "
            "Return the resulting PDF file path string."
        ),
        expected_output=(
            "The absolute file path string to the generated resume.pdf."
        ),
        agent=publisher_agent,
        context=[task_tailor],
    )

    # ── Assemble and run ──────────────────────────────────────────────────
    crew = Crew(
        agents=[scraper_agent, tailor_agent, publisher_agent],
        tasks=[task_scrape, task_tailor, task_publish],
        process=Process.sequential,
        verbose=True,
    )

    result = crew.kickoff()

    # Pull per-task outputs for Excel write-back
    scrape_output = task_scrape.output.raw if task_scrape.output else ""
    tailor_output = task_tailor.output.raw if task_tailor.output else ""
    publish_output = task_publish.output.raw if task_publish.output else ""

    # Parse JD summary and skills from scrape output (best-effort)
    jd_summary = ""
    skills = ""
    if "[JD Summary]" in scrape_output:
        parts = scrape_output.split("[Skills List]")
        jd_summary = parts[0].replace("[JD Summary]", "").strip()
        skills = parts[1].strip() if len(parts) > 1 else ""
    else:
        jd_summary = scrape_output[:500]   # fallback: first 500 chars

    return {
        "jd_summary": jd_summary,
        "skills": skills,
        "md_path": tailor_output.strip(),
        "pdf_path": publish_output.strip(),
    }


# ─────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────

if __name__ == "__main__":

    # Guard: ensure the Excel file exists
    if not Path(EXCEL_FILE).exists():
        print(f"[ERROR] '{EXCEL_FILE}' not found. Please create it with columns: "
              "Job Title, Company, Job URL, Status")
        exit(1)

    # Guard: ensure master resume exists
    if not Path(MASTER_RESUME).exists():
        print(f"[ERROR] '{MASTER_RESUME}' not found. Please add your resume in markdown format.")
        exit(1)

    # Load only "New" rows
    new_rows = load_new_rows(EXCEL_FILE)

    if new_rows.empty:
        print("[INFO] No rows with Status = 'New' found in job_tracker.xlsx. Nothing to do.")
        exit(0)

    print(f"[INFO] Found {len(new_rows)} new job(s) to process.\n")

    # Process each row sequentially
    for original_index, row in new_rows.iterrows():
        job_title = str(row.get("Job Title", "role")).strip()
        company   = str(row.get("Company", "company")).strip()
        job_url   = str(row.get("Job URL", "")).strip()

        print(f"\n{'='*60}")
        print(f"[PROCESSING] {job_title} @ {company}")
        print(f"[URL] {job_url}")
        print(f"{'='*60}\n")

        if not job_url:
            print(f"[SKIP] Row {original_index} has no Job URL — skipping.")
            continue

        try:
            result = process_job_row(
                job_url=job_url,
                job_title=job_title,
                company=company,
            )

            # Write results back to Excel and mark completed
            mark_row_completed(
                filepath=EXCEL_FILE,
                index=original_index,
                jd_summary=result["jd_summary"],
                skills=result["skills"],
            )

            print(f"\n[DONE] Resume saved:")
            print(f"  Markdown → {result['md_path']}")
            print(f"  PDF      → {result['pdf_path']}")

        except Exception as e:
            # A single bad row should not abort the rest of the run
            print(f"[ERROR] Failed to process row {original_index} ({job_title} @ {company}): {e}")
            continue

    print("\n[ALL DONE] Job tracker run complete.")