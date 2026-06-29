# Role: Expert Technical Architect & System Designer

# Objective
Generate a clean, simple, and lightweight markdown file named `requirements.md` for a local, unhosted Python multi-agent system. This system will be built using CrewAI to automate job requirement scraping and resume tailoring based on a manually populated Excel sheet. 

Keep the scope ultra-basic: no cloud hosting, no testing frameworks, no monitoring, and 100% free/local execution.

# Project Overview & Workflow
The system runs entirely on a local machine. The user manually drops job URLs, roles, and sets a status of 'New' into a local Excel file (`job_tracker.xlsx`). The CrewAI pipeline then executes sequentially through the following 3 Agents:

1. **Agent 1 (Deep Dive Scraper):** Reads rows marked 'New' from `job_tracker.xlsx`. Uses a free local web-scraping python script to read the page, extracts the Job Description (JD) and key skills, updates the Excel row with this data, and flips the status to 'Scraped'.
2. **Agent 2 (Resume Tailor):** Reads a local `master_resume.md` file. Looks at 'Scraped' rows in the Excel sheet, adapts exactly 5 key bullet points in the experience section to match the job skills, creates a local folder named `role_company`, and saves the new markdown file there. Status is changed to 'Tailored'.
3. **Agent 3 (PDF Publisher):** Detects the newly created tailored `.md` file path from Agent 2, executes a local, free Python-based conversion tool (like `fpdf2`, `md2pdf`, or a lightweight library), and saves a beautifully styled `.pdf` version right next to the `.md` file. Status is updated to 'Completed'.

# Structure of requirements.md to Generate
Please generate the contents of `requirements.md` using the following exact structure:

1. **System Architecture Overview:** A brief description of the sequential workflow.
2. **Local Environment & Prerequisites:** Basic local setup requirements (Python 3.10+, pip, virtual environment).
3. **Core Dependencies (Free & Open Source):**
   - `crewai` (for the multi-agent framework)
   - `pandas` and `openpyxl` (for Excel sheet reading/writing)
   - `requests` / `beautifulsoup4` (for basic web parsing)
   - A free, local markdown-to-pdf python library (e.g., `fpdf2` or `markdown` + `weasyprint`).
4. **Data Schemas:**
   - **Excel Columns:** `Role`, `Link`, `Status`, `Skills`, `JD`.
   - **Local File Directory Structure:** How the input and generated outputs look on disk.
5. **Agent & Task Specifications:** Short definitions of the 3 agents (Scraper, Tailor, Publisher) and their respective simple tasks.
6. **Out of Scope (Explicitly Excluded):** Explicitly list that Cloud deployment, API Gateway, Docker/Containers, Unit/Integration tests, Logging/Monitoring tools (Datadog/LangSmith), and Paid scraping APIs are strictly out of scope.

Keep the output crisp, professional, scannable, and developer-friendly. Avoid unnecessary fluff.
