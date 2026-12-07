from pathlib import Path
import pandas as pd

Input_dir = Path("Input")
Output_dir = Path("Output")
Output_dir.mkdir(exist_ok=True)

LOGIN_URL = "https://medismarts.net:1911/main/index"
CLAIMS_URL = "https://medismarts.net:1911/provider/pryclaims"
USERNAME = os.environ.get("PORTAL_USER")
PASSWORD = os.environ.get("PORTAL_PASS")

def load_csv():
    files = list(Input_dir.glob("*.csv"))
    if not files:
        raise FileNotFoundError("No CSV found in the input folder")
    csv_path = files[0]
    print(f'Reading {csv_path}')
    df = pd.read_csv(csv_path, dtype =str)
    return df

def get_unique_codes(df):
    if "EnrolleeCode" not in df.columns:
        raise KeyError(f' EnrolleeCode column not found. Columns are: {list(df.columns)}')

    codes = (
        df["EnrolleeCode"]
        .dropna()
        .str.strip(" '\"")                 # remove stray spaces
        .loc[lambda s: s != ""]      # drop empty cells
        .drop_duplicates()           # keep the first time each code appears
        .tolist()
    )
    return codes

def login(page):
    if not USERNAME or not PASSWORD:
        raise RuntimeError("Set PORTAL_USER and PORTAL_PASS environment variables first")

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