# Livestock Management System

A Windows desktop farm-management application written in Python 3.11 with Tkinter, SQLite, ReportLab, OpenPyXL, and HarfBuzz-backed Tamil PDF shaping. The interface is available in English and Tamil; it is a native desktop application and does not use web technologies.

## Features

- First-run administrator account setup, PBKDF2-SHA256 password hashes, sign-in, and password changes.
- English/Tamil interface language selection, saved in the SQLite settings table.
- Dashboard cards, animal-category statistics, recent changes, reminders, and quick actions.
- Animal records for goats, cattle, horses, cats, and dogs, with automatically assigned IDs, optional photo paths, and category filters.
- Add, search, update, and delete screens for breeds, feeding, health, vaccinations, breeding, expenses, and feed inventory.
- Create newborn animal records directly from a breeding result, with duplicate-generation protection.
- Automatic reminders for upcoming vaccination and medical checkups, animals without a feeding record today, expected deliveries, sick animals, and low feed stock.
- Date-filtered report previews, PDF and Excel exports, Windows print handoff, and database backups.
- Five example animals and starter breed choices are added the first time the database is created.

## Requirements

- Windows 10 or Windows 11
- Python 3.11 (64-bit recommended), including Tk/Tcl
- Packages in `requirements.txt` (including `uharfbuzz` for shaped Tamil PDF text)

The application targets Python 3.11. Python 3.12+ may also work but is not the certified project runtime.

## Setup and run (VS Code)

1. Open this project folder in VS Code.
2. Install Python 3.11 and the VS Code Python extension. In VS Code, choose **Python: Select Interpreter** and select Python 3.11.
3. Open **Terminal → New Terminal** and run:

   ```powershell
   py -3.11 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt
   python main.py
   ```

4. On first launch, create the administrator username and password. Passwords must contain at least eight characters. The app does not ship with a shared default password.
5. To start the project later, open the folder, activate `.venv`, and run `python main.py`.

If PowerShell prevents virtual-environment activation, use the interpreter directly:

```powershell
py -3.11 -m pip install --user -r requirements.txt
py -3.11 main.py
```

## Setup and run (Antigravity)

1. Open the `Livestock_Management_System` project folder in Antigravity.
2. Select the Python 3.11 interpreter installed on the computer.
3. Open the integrated PowerShell terminal and run the same virtual-environment, install, and launch commands listed above.
4. Create the administrator account on the first launch.

## Tamil display and PDF font

Tkinter uses the Windows **Nirmala UI** font for Tamil-capable widgets. Install **Noto Sans Tamil** in Windows if Tamil glyphs are missing. For Tamil PDF exports, the app uses HarfBuzz shaping and looks for `fonts\NotoSansTamil-Regular.ttf` in the project or `Nirmala.ttf` / `NirmalaUI.ttf` in the Windows Fonts folder. Add a Tamil Unicode TrueType font to `fonts\` if neither system font is present. English PDF exports use ReportLab's built-in font.

## Data, backups, and exports

- `livestock.db` is created automatically beside `main.py` at first launch.
- The database enables SQLite foreign-key checks. Animal deletion is blocked while related records still refer to that animal.
- Database copies are written into `backups\`; exported PDFs and workbooks are written into `reports\`.
- Use **Settings → Create database backup** before moving or archiving the project.
- Animal photos are referenced by file path; image files are not copied into the database.
- Low-stock notifications use the quantity and threshold in **Feed inventory**. Set a positive threshold for items you want monitored.

## Validation and conventions

- Dates use the unambiguous `YYYY-MM-DD` format.
- Amounts, weights, and quantities must be non-negative; feeding quantity must be greater than zero.
- Foreign-key selectors list existing animals. An animal with feeding, health, vaccination, breeding, or expense history cannot be deleted until its dependent records are removed.
- A new breeding record requires the same animal category for both parents, with the selected male and female animals marked accordingly.

## Project layout

```text
main.py                 Application shell and entry point
database.py             SQLite schema, authentication, queries, backups
language.py             English and Tamil interface translations
login.py                Administrator setup and sign-in
dashboard.py            Dashboard and category chart
app_ui.py               Shared validated CRUD, notification, settings pages
animal_management.py    Five animal-category screens and field definitions
breed_management.py     Breed screen definition
feeding.py              Feeding screen definition
health.py               Health screen definition
vaccination.py          Vaccination screen definition
breeding.py             Breeding screen definition
expenses.py             Expense and feed-inventory screen definitions
notifications.py        Notification module definition
reports.py              Report preview, PDF, Excel, and print
settings.py             Settings module definition
requirements.txt        PDF and Excel dependencies
assets/ images/ fonts/ reports/ backups/
```

## Troubleshooting

- **`py -3.11` is unavailable:** install Python 3.11 from python.org, enable the Python launcher, and retry. A different installed version can be checked with `py -0p`.
- **Tkinter import fails:** rerun the Windows Python installer and enable Tcl/Tk support.
- **PDF or Excel export reports a missing package:** activate the project virtual environment and run `python -m pip install -r requirements.txt`.
- **Tamil PDF font warning:** install Noto Sans Tamil or place a Unicode Tamil `.ttf` font at `fonts\NotoSansTamil-Regular.ttf`, then restart the app.
