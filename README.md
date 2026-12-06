# WAYSAATHI — Smart Hospital Indoor Navigation & Accessibility Platform

Modern full-stack hospital indoor navigation & accessibility platform built with **Python**, **Django**, **Django REST Framework**, **HTML5**, **CSS3**, **Vanilla JavaScript**, and **interactive SVG maps**.

## Key Features Implemented

- **Graph & Dijkstra Navigation Engine (`apps/navigation/engine/`)**:
  - Normal shortest-distance routing
  - Wheelchair-accessible routing (excludes stairs & non-accessible corridors; prefers ramps & elevators)
  - Multi-floor routing across elevators, ramps, and staircases
  - Dedicated Emergency Department routing with safety notices
  - Coalesced turn-by-turn & voice-ready instruction generation
- **Interactive SVG Multi-Floor Maps (`/navigate/`)**:
  - Floor switching tabs with active-route indicators
  - Clickable & keyboard-accessible location markers
  - Color-coded route overlays (blue normal, green accessible, red emergency)
  - QR-code location identification (`?qr=WS-DEMO-MAIN`)
  - Web Speech API (`SpeechSynthesis`) voice guidance with play/pause/replay & speed controls
- **Department Directory (`/directory/`)**: Search & filter by floor and category across all 10 initial departments (`OPD`, `ICU`, `Pharmacy`, `Emergency`, `Laboratory`, `X-ray`, `Billing`, `Reception`, `Cafeteria`, `Washroom`).
- **Accounts & Engagement (`/accounts/`, `/saved/`, `/feedback/`)**: Visitor registration/login, accessibility preferences, favourite departments, session/user route history, and feedback submission.
- **Hospital Administrator Dashboard (`/dashboard/`)**: Role-protected layout management to add departments, pick SVG coordinates interactively, connect locations, inspect QR tokens, triage feedback, toggle `DEMO` vs `VERIFIED` layout status, and run graph connectivity health checks.

## Local Development Setup (Windows PowerShell)

```powershell
.\.venv\Scripts\Activate.ps1
python manage.py migrate
python manage.py seed_demo_hospital
python manage.py createsuperuser
python manage.py test
python manage.py runserver
```

## Deploy on Render

1. Push the repository, including `render.yaml`, to GitHub.
2. In Render, choose **New → Blueprint**, connect `bandagaddeshashank-cmd/WAYSAATHI`, and deploy the blueprint.
3. Render will create the Django web service and PostgreSQL database. The first start applies migrations and seeds the demo hospital.
4. To use the administrator dashboard, open the service's Shell and run `python manage.py createsuperuser`.

The blueprint uses Render's free database plan where available; check Render's current pricing and database-retention limits before deploying. The seeded hospital is demonstration data only. Replace it with a verified real-world layout before using the site for public or clinical wayfinding.

## Safety & Data Integrity Notice

Demonstration layouts are explicitly tagged `DEMO`. Verified real-world hospital layouts are required before clinical or public deployment. Emergency navigation assists indoor wayfinding only and never replaces official hospital emergency procedures, signage, or medical staff instructions.
