from pathlib import Path
import pandas as pd
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout
import configparser

BASE_DIR = Path(__file__).parent
Input_dir = BASE_DIR / "Input"
Output_dir = BASE_DIR / "Output"
Output_dir.mkdir(exist_ok=True)

LOGIN_URL = "https://medismarts.net:1911/main/index"
CLAIMS_URL = "https://medismarts.net:1911/provider/pryclaims"

def load_csv():
    files = list(Input_dir.glob("*.csv"))
    if not files:
        raise FileNotFoundError("No CSV found in the input folder")
    csv_path = files[0]
    print(f'Reading {csv_path}')
    df = pd.read_csv(csv_path, dtype =str)
    return df

def clean_codes(df):
    if "EnrolleeCode" not in df.columns:
        raise KeyError(f"EnrolleeCode column not found. Columns are: {list(df.columns)}")
    return (
        df["EnrolleeCode"]
        .dropna()
        .str.strip(" '\"")           # trim spaces and quotes
        .loc[lambda s: s != ""]      # drop empty cells
    )

def get_code_counts(df):
    """How many times each unique code appears in the CSV, in first-seen order."""
    codes = clean_codes(df)
    return codes.value_counts(sort=False)

CONFIG_FILE = Path(__file__).parent / "config.ini"

def load_config():
    if not CONFIG_FILE.exists():
        raise FileNotFoundError(f"Settings file not found: {CONFIG_FILE}")

    config = configparser.ConfigParser()
    config.read(CONFIG_FILE, encoding="utf-8")

    try:
        settings = {
            "username": config["login"]["username"].strip(),
            "password": config["login"]["password"].strip(),
            "batch": config["run"]["batch"].strip(),
            "show_browser": config["run"].getboolean("show_browser", fallback=True),
        }
    except KeyError as e:
        raise KeyError(f"config.ini is missing the setting {e}")

    for key in ("username", "password", "batch"):
        if not settings[key] or settings[key].startswith("your_"):
            raise ValueError(f"Please fill in '{key}' in config.ini")

    return settings
SETTINGS = load_config()
USERNAME = SETTINGS["username"]
PASSWORD = SETTINGS["password"]
BATCH_NAME = SETTINGS["batch"]
SHOW_BROWSER = SETTINGS["show_browser"]


def login(page):
    if not USERNAME or not PASSWORD:
        raise RuntimeError("Fill in username and password in config.ini")

    print("Opening login page...")
    page.goto(LOGIN_URL)

    page.get_by_placeholder("Username").fill(USERNAME)
    page.get_by_placeholder("Password").fill(PASSWORD)
    page.get_by_role("button", name="Login").click()

    try:
        page.get_by_role("button", name="Login").wait_for(state="hidden", timeout=15000)
        page.wait_for_load_state("networkidle")
        print(f"Logged in. Now on: {page.url}")
    except PWTimeout:
        page.screenshot(path=str(Output_dir / "login_failed.png"))
        raise RuntimeError("Login failed - check credentials, see Output/login_failed.png")

def go_to_search(page):
    print("Opening claims page...")
    page.goto(CLAIMS_URL)
    page.wait_for_load_state("networkidle")

    # If the session didn't stick, the site will bounce us back to login
    if page.get_by_role("button", name="Login").is_visible():
        page.screenshot(path=str(Output_dir / "claims_redirect.png"))
        raise RuntimeError("Got sent back to login - session not kept")

    print(f"On claims page: {page.url}")

def select_batch(page, batch_name):
    print(f"Selecting batch: {batch_name}")

    # The <select> on the page that has a "Select Batch" option
    dropdown = page.locator("select").filter(
        has=page.locator("option", has_text="Select Batch")
    )
    dropdown.wait_for(timeout=10000)

    # Read every option and tidy the text (spaces, upper/lower case)
    options = [t.strip() for t in dropdown.locator("option").all_inner_texts()]
    wanted = batch_name.strip().upper()
    matches = [i for i, t in enumerate(options) if t.upper() == wanted]

    if not matches:
        available = [t for t in options if t != "Select Batch"]
        raise ValueError(f"Batch '{batch_name}' not found. Available batches: {available}")

    dropdown.select_option(index=matches[0])

    # Confirm the dropdown now shows the batch we picked
    chosen = dropdown.locator("option:checked").inner_text().strip()
    print(f"Batch selected: {chosen}")

def open_services_modal(page):
    print("Opening Primary Care Services...")
    page.get_by_text("CLICK HERE TO VIEW PRIMARY CARE SERVICES", exact=False).click()

    # Wait for the modal itself; this covers the loading popup too
    modal = page.locator(".modal").filter(has_text="Primary Care Services")
    try:
        modal.get_by_text("Procedure Code").wait_for(timeout=60000)
    except PWTimeout:
        page.screenshot(path=str(Output_dir / "services_modal_failed.png"))
        raise RuntimeError("Services popup didn't load - see Output/services_modal_failed.png")

    print("Services popup is open")
    return modal

def close_services_modal(page, modal):
    print("Closing services popup...")
    close_btn = modal.locator(".close, [data-dismiss='modal'], [data-bs-dismiss='modal']").first
    if close_btn.count() > 0:
        close_btn.click()
    else:
        page.keyboard.press("Escape")
    modal.wait_for(state="hidden", timeout=10000)
    print("Popup closed")



def find_batch_table(page):
    table = page.locator("table").filter(
        has=page.locator("th", has_text="Enrollee Name")
    ).first
    table.wait_for(timeout=30000)
    table.scroll_into_view_if_needed()
    wrapper = page.locator(".dataTables_wrapper").filter(has=table).first
    return table, wrapper


def count_in_batch(page, table, wrapper, code, col_idx):
    """Search one code and count rows where Enrollee Number is exactly that code."""
    wrapper.locator(".dataTables_filter input").fill(code)

    # Wait until the table has updated for THIS code
    page.wait_for_function(
        """([t, code]) => {
            const rows = Array.from(t.tBodies[0].rows);
            if (rows.length === 1 && rows[0].cells.length === 1) return true;  // "No matching records"
            return rows.length > 0 && rows.every(r => r.innerText.includes(code));
        }""",
        arg=[table.element_handle(), code],
        timeout=15000,
    )

    count = 0
    while True:
        rows = table.locator("tbody tr").evaluate_all(
            "rows => rows.map(r => Array.from(r.cells).map(c => c.innerText.trim()))"
        )
        count += sum(1 for r in rows if len(r) > col_idx and r[col_idx] == code)

        next_btn = wrapper.locator(".paginate_button.next")
        if next_btn.count() == 0 or "disabled" in (next_btn.get_attribute("class") or ""):
            break
        next_btn.click()
        page.wait_for_timeout(500)

    return count

def check_codes(page, code_counts):
    table, wrapper = find_batch_table(page)

    headers = [" ".join(h.split()) for h in table.locator("thead th").all_inner_texts()]
    col_idx = headers.index("Enrollee Number")

    results = []
    total = len(code_counts)
    print(f"Checking {total} codes against the batch...")

    for i, (code, csv_count) in enumerate(code_counts.items(), start=1):
        try:
            batch_count = count_in_batch(page, table, wrapper, code, col_idx)
            if batch_count == 0:
                status = "Not in batch"
            elif batch_count < csv_count:
                status = "Fewer in batch"
            else:
                status = "OK"
        except PWTimeout:
            batch_count, status = None, "Error - search timed out"

        print(f"[{i}/{total}] {code}: CSV={csv_count}  Batch={batch_count}  -> {status}")
        results.append({
            "EnrolleeCode": code,
            "CsvCount": csv_count,
            "BatchCount": batch_count,
            "Status": status,
        })

    wrapper.locator(".dataTables_filter input").fill("")   # clear the search box

    report = pd.DataFrame(results)

    ok = report[report["Status"] == "OK"]
    issues = report[report["Status"] != "OK"]

    ok.to_csv(Output_dir / "codes_ok.csv", index=False)
    issues.to_csv(Output_dir / "codes_with_issues.csv", index=False)

    print(f"\nDone. {len(ok)} codes OK -> Output/codes_ok.csv")
    print(f"      {len(issues)} codes with issues -> Output/codes_with_issues.csv")
    return report

def main():
    df = load_csv()
    code_counts = get_code_counts(df)
    print(f"Found {len(code_counts)} unique codes in {code_counts.sum()} rows")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=not SHOW_BROWSER, slow_mo=300 if SHOW_BROWSER else 0)
        page = browser.new_page()
        try:
            login(page)
            go_to_search(page)
            select_batch(page, BATCH_NAME)

            modal = open_services_modal(page)
            close_services_modal(page, modal)

            check_codes(page, code_counts)
            if SHOW_BROWSER:
                input("Check the browser, then press Enter to close...")
        finally:
            browser.close()


if __name__ == "__main__":
    main()