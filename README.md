# Discord Screenshot Relay

This script:
- Finds the Discord desktop window
- Scrolls to the latest message
- Screenshots the window
- Emails the PNG to you

## Setup
1. Clone this repo
2. Create a Python venv: `python -m venv .venv`
3. Activate venv: `.\.venv\Scripts\Activate.ps1`
4. Install deps: `pip install -r requirements.txt`
5. Copy `.env.example` → `.env` and fill in your values

## Run
```powershell
python discord_shot_and_email.py
