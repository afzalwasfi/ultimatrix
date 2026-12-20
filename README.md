<div align="center">

# Ultimatrix

**Find local prospects, manage deals and track payments in one Windows workspace.**

by **Afzal**

[![Release](https://img.shields.io/github/v/release/afzalwasfi/ultimatrix?color=006c52)](https://github.com/afzalwasfi/ultimatrix/releases/latest)
![Platform](https://img.shields.io/badge/Windows-x64-102623)
![Downloads](https://img.shields.io/github/downloads/afzalwasfi/ultimatrix/total)

### [Download Ultimatrix.exe for Windows](https://github.com/afzalwasfi/ultimatrix/releases/latest/download/Ultimatrix.exe)

![Sales dashboard with sample records](docs/dashboard.png)

</div>

## Quick start

Download the standalone EXE and double-click it. Keep the console open while using the dashboard in your default browser. Close the console to stop the local server. The unsigned build includes Python and needs no API keys.

1. Set up your business name, service, target city and currency before adding leads.
2. Look up businesses by category or import a CSV. Check contact details and record a relevant observation.
3. Review your introduction in your mail app. Log the outcome and set the next follow-up date.

## What's included

| Tool | What you can do |
| --- | --- |
| Lead finder | Search nearby businesses through OpenStreetMap and skip duplicate CSV records |
| CRM | Prioritize leads, record conversations and move deals through seven stages |
| Website audit | Check HTTPS and six homepage HTML signals, or paste source for offline review |
| Research | Save sources, meeting questions and observations for outreach drafts |
| Proposals | Personalize the scope, price and terms, then print or save a PDF |
| Invoices | Convert quotes or proposals, track overdue invoices and record payments manually |
| Social planner | Draft content and see reminders while the app is open |

Email and social publishing are manual. Verify listing details and homepage findings before relying on them. The app does not process payments.

## Data and privacy

Records are stored as plain JSON under `%LOCALAPPDATA%\Ultimatrix`. Keep backups private. Use one instance at a time. See [the user guide](README.txt) for backup and restore steps.

Location searches send queries to Nominatim. Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Website checks request the selected public URL. Results reflect initial HTML and may miss dynamically rendered content.

## Run from source

On Windows with Python 3.10 or later, run `py -3 app.py` from the project folder. No third-party runtime packages are required.

## Build the Windows executable

The release was built with 64-bit Python 3.15.3.

```powershell
py -3 -m pip install pyinstaller==6.22.3
py -3 -m PyInstaller --onefile --name Ultimatrix --icon icon.ico --add-data "index.html:." app.py
```

The resulting executable is in `dist`. Run with `--test` to start the server without opening a browser. Set `ULTIMATRIX_DATA` to a temporary folder for isolated tests.
