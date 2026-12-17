# ResearchFlow AI — User manual

ResearchFlow answers research questions from your own documents and from papers it finds, and every factual sentence
links to the exact page it came from. This manual covers using the app. To install or run it, see `README.md`
("Run with Docker" is the easiest way).

## 1. Get started

1. Open http://localhost:3000 (or the address you were given) and choose **Sign up**: name, email and a password.
   Optional two-factor sign-in is in **Settings**.
2. Go to **Projects** and create a project. A project holds its own documents, questions, reports and notes, and
   nobody else can see it.
3. Inside the project, add sources:
   - **Upload** PDF, Word (DOCX), PowerPoint (PPTX), text/Markdown or source-code files, up to 25 MB each. Scanned
     PDFs are read with OCR.
   - **Add a URL** to import a public web page or PDF.
   Each file shows its status (queued, parsing, embedding, ready). Wait for **ready** before asking about it. The very
   first upload takes a few minutes longer while the search models download.

## 2. Ask a question

Open **New research**, pick the project, type the question and choose a mode. If you're unsure, use **Auto**: it
picks a mode, tells you why, and lets you change it before anything runs.

| Mode | Use it for |
|---|---|
| Quick answer | A fast answer with citations |
| Document research | Answers only from the files you tick |
| Deep research | A bigger question: it proposes sub-questions, you approve or edit the plan, then it searches and checks every claim |
| Academic research | Finds papers (OpenAlex, arXiv, Crossref, Semantic Scholar, PubMed) and answers from them |
| Comparative | Side-by-side comparison of methods, products or studies, with a checked table |
| Fact check | Labels a claim supported, contradicted, mixed or insufficient, with passages for and against |
| Technical | Code and documentation questions; keeps exact names and versions |
| Data research | Opens **Data analysis** for a CSV, Excel or JSON file |

During deep research you see each step live and can **Cancel** at any time. Runs are saved, so you can close the page
and come back.

## 3. Read and check the answer

- Numbers like **[1]** after a sentence are citations. Click one to open the source at the exact page with the
  passage highlighted (figures and tables are marked on the page too).
- Each claim carries a check result. If sources disagree, the answer says so and cites both sides.
- If your sources don't contain the answer, ResearchFlow says there isn't enough evidence instead of guessing.
- Use the thumbs up/down to give feedback; add notes and bookmarks to keep useful passages.

## 4. Reports and exports

From a finished research run, open its report. You can edit it (edited claims are re-checked when you ask), restore
earlier versions, and export to PDF, Word, Markdown, HTML, PowerPoint, Excel/CSV, BibTeX or RIS with APA, IEEE, MLA,
Harvard or Chicago references. **Reports** lists them all.

## 5. Other screens

| Screen | What it does |
|---|---|
| Library | All documents across your projects |
| Literature review | Screen papers (include/exclude with criteria), group them into themes, find gaps, compare papers in a table, check for retractions |
| Citation manager | Every source with formatted references, missing details, duplicates; export BibTeX/RIS |
| Knowledge graph | Entities and relations extracted from your sources, in 3D, 2D or a list; each link goes back to its passage |
| Data analysis | Upload a dataset; summary statistics, tests, trends, charts and read-only SQL, all computed on the server |
| Evaluation | The measured search and answer quality of the system |
| Usage | Today's model calls and your daily limits |
| Settings | Theme and text size, two-factor sign-in, activity log, export or delete your account |

## 6. Privacy and limits

- Documents are read by the local model unless you tick **Allow cloud AI to read my uploaded documents** on the
  project's page. When you do, emails, phone, card and ID numbers are masked before text is sent to Gemini.
- Daily limits per user cap research runs, questions and upload size; **Usage** shows where you are.
- **Settings → Export my data** downloads a JSON file of your projects, sources, chats and runs; **Delete my
  account** removes everything.
- The person running the app can back it up and restore it (`README.md` → "Backups").

## 7. When something goes wrong

| You see | Do this |
|---|---|
| A file stays on "embedding" for a long time | First upload downloads ~3 GB of models; wait a few minutes. Otherwise ask the person running the app to check `docker compose logs backend` |
| "Not enough evidence" | Add sources that cover the question, or allow paper/web search in Deep or Academic mode |
| Answers are slow | The local model on a laptop takes seconds to a minute; cloud mode is faster if allowed |
| A file was refused | Check the type and the 25 MB limit; with virus scanning on, infected files are refused |
| You can't log in after several wrong passwords | After 5 wrong passwords, sign-in is blocked for 15 minutes to stop guessing; wait and try again |
