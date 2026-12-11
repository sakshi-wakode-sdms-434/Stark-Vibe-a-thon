# memory.md

## Repo
- Git initialized at `c:\Users\stark\Desktop\vibeathon` (`.git` present, inside work tree).
- Branches: `master` and `main` (same code; Render uses `main`).
- Deploy: gunicorn + `render.yaml`; SECRET_KEY env on Render.
- Remote `origin`: `git@github.com:sakshi-wakode-sdms-434/Stark-Vibe-a-thon.git` (SSH).

## Prep (7/7)
- Python, Git, GitHub repo, Flask tested; CMD + project folder workflow confirmed.

## Workflow (user)
- AquaReserve: login, dashboard, reservations, tables, waiting list, customers, reports.
- Login: admin / admin123. Run: `python app.py` → http://127.0.0.1:5000
- After each build chunk: **git add → commit → push** to GitHub without being asked (user override for this project).