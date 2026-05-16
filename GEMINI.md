# Siya's International — Digital Repair Management System

## Project Overview

Full-stack digital repair management system for a computer/laptop repair shop. Django 5.x backend with HTMX + Alpine.js frontend, deployed on Railway/Render.

**Developer:** Prateek

## GSD Workflow

This project uses the GSD (Get Shit Done) workflow for planning and execution.

### Current State
- See `.planning/STATE.md` for current phase and progress
- See `.planning/ROADMAP.md` for full phase breakdown
- See `.planning/REQUIREMENTS.md` for all v1 requirements

### Commands
- `/gsd-discuss-phase N` — gather context before planning phase N
- `/gsd-plan-phase N` — create detailed execution plan for phase N
- `/gsd-execute-phase N` — execute all plans in phase N
- `/gsd-verify-work N` — verify phase N deliverables
- `/gsd-progress` — check overall progress

### Project Rules
1. Always check `.planning/STATE.md` before starting work
2. Follow the roadmap phase order (dependencies matter)
3. Commit working code at each phase completion
4. Update REPORT.md with details at each phase transition
5. Every requirement has a REQ-ID — reference them in commits

## Tech Stack

- **Backend:** Django 5.x (Python)
- **Database:** SQLite (dev) / PostgreSQL (prod)
- **Frontend:** Django Templates + HTMX + Alpine.js
- **CSS:** Bootstrap 5
- **PDF:** WeasyPrint
- **QR:** python-qrcode
- **Deploy:** Railway/Render + Gunicorn + WhiteNoise
