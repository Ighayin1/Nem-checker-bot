NEM Checker Bot

A lightweight Windows automation tool that verifies whether enrollee codes from a CSV file have been successfully included in a claims batch on the MediSmarts Provider Portal (medismarts.net).

The bot logs into the portal, opens the specified provider claims batch, searches for every enrollee code from your CSV, compares the number of occurrences found in the batch against the CSV, and generates reports showing which codes are valid and which require attention.

Features

✅ Reads enrollee codes from a CSV file

✅ Counts duplicate enrollee codes automatically

✅ Logs into the MediSmarts Provider Portal using Playwright

✅ Selects the claims batch specified in config.ini

✅ Searches the batch for every enrollee code

✅ Compares CSV counts against batch counts

✅ Generates separate reports for successful and problematic records

✅ Saves troubleshooting screenshots when portal errors occur

How It Works

The bot performs the following steps:

Reads the first .csv file found in the Input folder.
Extracts values from the EnrolleeCode column.
Cleans the data by removing:
Leading/trailing spaces
Quotes
Empty cells
Counts how many times each unique enrollee code appears in the CSV.
Opens Chromium using Playwright.
Logs into the MediSmarts Provider Portal using credentials from config.ini.
Navigates to the Provider Claims page.
Selects the batch specified in the configuration file.
Opens and closes the Primary Care Services popup to ensure the batch table loads completely.
For each enrollee code:
Searches the batch table.
Moves through all result pages.
Counts rows where Enrollee Number exactly matches the code.
Compares:
CSV occurrences
Batch occurrences
Generates CSV reports in the Output folder.
Requirements
Windows
Python 3.10 or newer
Valid MediSmarts Provider Portal credentials
Internet connection

The following dependencies are installed automatically on first run:

pandas
playwright
Chromium browser
Quick Start (Recommended)
1. Download the Project

Clone or download this repository.

git clone <repository-url>
2. Configure Login Details

Open config.ini and update it with your portal credentials and batch name:

[login]
username = your_portal_username
password = your_portal_password
 
[run]
batch = NOVEMBER PC IX
show_browser = yes
Settings
Setting	Description
username	MediSmarts portal username
password	MediSmarts portal password
batch	Batch name to search
show_browser	yes to watch the automation, no to run silently
3. Add Your CSV File

Place your CSV file inside the Input folder.

If the folder does not exist, create it.

The CSV must contain a column named:

EnrolleeCode
4. Run the Bot

Double-click:

run_bot.bat
First Run Setup

During the first run the launcher will:

Create a private virtual environment (.venv)
Install required Python packages
Download Playwright Chromium

This may take several minutes.

Subsequent runs start immediately.

When processing finishes, the Output folder opens automatically.

Running Manually

If you prefer using a terminal:

python -m venv .venv
 
.venv\Scripts\activate
 
pip install -r requirements.txt
 
python -m playwright install chromium
 
python Nem-bot.py
Configuration
config.ini
[login]
username = your_portal_username
password = your_portal_password
 
[run]
batch = NOVEMBER PC IX
show_browser = yes
Behavior
Batch name matching is case-insensitive.
If the specified batch cannot be found, the bot displays the available batch names and exits.
When show_browser = yes:
Browser actions are visible.
Execution is slightly slower.
The browser remains open until you press Enter after completion.
Input File Requirements

Place one CSV file in the Input folder.

If multiple CSV files are present, only the first one found is used.

Required Column
Column
EnrolleeCode

All other columns are ignored.

Duplicate Codes

If a code appears multiple times in the CSV, the bot expects it to appear at least the same number of times in the selected batch.

Output Files

The following files are generated inside the Output folder:

File	Description
codes_ok.csv	Codes found in the batch at least as many times as in the CSV
codes_with_issues.csv	Codes requiring investigation
Report Columns

Each output file contains:

Column	Meaning
EnrolleeCode	The enrollee code
CsvCount	Number of times the code appears in the CSV
BatchCount	Number of times the code appears in the batch
Status	Validation result
Possible Status Values
Status	Meaning
OK	Batch count is equal to or greater than CSV count
Not in batch	No matching records found
Fewer in batch	Batch count is lower than CSV count
Error - search timed out	Search operation did not complete

For timeout errors, BatchCount may be blank.

Error Screenshots

When portal-related issues occur, the bot automatically saves screenshots to help with troubleshooting.

Screenshot	Purpose
login_failed.png	Login was unsuccessful
claims_redirect.png	Portal redirected back to login page
services_modal_failed.png	Primary Care Services popup did not load within 60 seconds
Troubleshooting
"Please fill in 'username' in config.ini"

One or more required settings are:

Empty
Still using the default your_... value
"No CSV found in the Input folder"

Place a .csv file inside the Input folder.

"EnrolleeCode column not found"

Ensure your CSV includes the exact column name:

EnrolleeCode

The error message shows the column names that were detected.

"Batch '...' not found"

The bot will display all available batch names.

Copy one of the displayed names into:

batch = YOUR_BATCH_NAME

and run again.

Frequent "Error - search timed out" Results

The MediSmarts portal may be responding slowly.

Try:

Running the bot again
Setting:
show_browser = yes

to observe the process and identify where delays occur

"Something went wrong" in the Launcher Window

Take a screenshot of the window and send it to the person who set up or maintains the bot.

Project Structure
File	Purpose
Nem-bot.py	Main automation script
run_bot.bat	One-click Windows launcher
config.ini	Login credentials and runtime settings
requirements.txt	Python package dependencies
Folder Structure
NEM-Checker-Bot/
│
├── Input/
│   └── enrollee_data.csv
│
├── Output/
│   ├── codes_ok.csv
│   ├── codes_with_issues.csv
│   └── screenshots...
│
├── Nem-bot.py
├── run_bot.bat
├── config.ini
├── requirements.txt
└── README.md
Summary

The NEM Checker Bot automates the otherwise time-consuming task of verifying enrollee codes against MediSmarts claims batches. It compares expected records from a CSV against actual records in the selected batch and produces clear reports highlighting both successful matches and discrepancies.
