import os
import time

import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE = "http://localhost/LOST_AND_FOUND_PROJEC_Testing/views"
LOGIN_URL = f"{BASE}/login.php"
DASH_URL = f"{BASE}/admin_view/admin_dashboard.php"
VERIFY_URL = f"{BASE}/admin_view/admin_verify_found.php"
CLAIMS_URL = f"{BASE}/admin_view/admin_claims.php"

SLOW = float(os.environ.get("SLOW", "1"))

ADMIN_EMAIL = "admin@gmail.com"
ADMIN_PASSWORD = "Admin@123"

# (link text, URL part, page title)
NAV = [
    ("All Reports",  "admin_items.php",        "All Reports"),
    ("Verify Found", "admin_verify_found.php", "Verify Found Items"),
    ("Claims",       "admin_claims.php",       "Manage Claims"),
    ("Dashboard",    "admin_dashboard.php",    "Admin Dashboard"),
]

# claim buttons: (button text, word expected in the new status)
CLAIM_BUTTONS = [("Approve", "approv"), ("Reject", "reject"), ("Returned", "return")]


def click(d, el):
    d.execute_script("arguments[0].scrollIntoView({block: 'center'});", el)
    time.sleep(0.5)
    try:
        el.click()
    except Exception:
        d.execute_script("arguments[0].click();", el)


def data_rows(d):
    """Rows of the first table, without the 'No ... found' row."""
    rows = d.find_elements(By.CSS_SELECTOR, "table tbody tr")
    if len(rows) == 1 and rows[0].find_elements(By.CSS_SELECTOR, "td[colspan]"):
        return []
    return rows


def cell(row, i):
    return row.find_elements(By.TAG_NAME, "td")[i].text.strip()


def message(d):
    found = d.find_elements(By.CSS_SELECTOR, "div.msg")
    return found[0].text.strip() if found else ""


# ---------------- ONE admin login for the whole file ----------------
@pytest.fixture(scope="module")
def admin_browser():
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    d = webdriver.Chrome(options=options)
    d.implicitly_wait(3)
    d.get(LOGIN_URL)
    d.find_element(By.ID, "email").send_keys(ADMIN_EMAIL)
    d.find_element(By.ID, "password").send_keys(ADMIN_PASSWORD)
    btn = d.find_element(By.CSS_SELECTOR, "input.btn")
    btn.click()
    WebDriverWait(d, 10).until(EC.staleness_of(btn))
    assert "admin_dashboard.php" in d.current_url, f"Admin login failed. URL: {d.current_url}"
    yield d
    time.sleep(SLOW * 2)
    d.quit()


@pytest.fixture
def admin(admin_browser, log):
    log(f"Admin: {ADMIN_EMAIL}")
    admin_browser.get(DASH_URL)
    return admin_browser


# ---------------- navigation bar ----------------
def test_dashboard_loads(admin, log):
    log(f"Title: {admin.title}")
    assert admin.title == "Admin Dashboard"
    assert "Welcome, ADMIN" in admin.find_element(By.TAG_NAME, "body").text


@pytest.mark.parametrize("link,url_part,title", NAV, ids=[n[0].replace(" ", "_") for n in NAV])
def test_nav_link(admin, log, link, url_part, title):
    click(admin, admin.find_element(By.LINK_TEXT, link))
    WebDriverWait(admin, 10).until(EC.url_contains(url_part))
    log(f"Clicked {link!r} -> {admin.current_url.split('/')[-1]}   Title: {admin.title}")
    assert admin.title == title


# ---------------- Verify Found: the Verify button ----------------
def test_verify_button(admin, log):
    admin.get(VERIFY_URL)
    rows = data_rows(admin)
    if not rows:
        pytest.skip("No pending found items. Report one as a finder first.")
    item_id, item, before = cell(rows[0], 0), cell(rows[0], 2), len(rows)
    link = rows[0].find_element(By.CSS_SELECTOR, "a.btn")
    click(admin, link)
    WebDriverWait(admin, 10).until(EC.staleness_of(link))
    if "admin_verify_found.php" not in admin.current_url:
        admin.get(VERIFY_URL)
    ids_after = [cell(r, 0) for r in data_rows(admin)]
    log(f"Clicked Verify on id={item_id} ({item!r})   Message: {message(admin)!r}")
    log(f"Pending before={before}   after={len(ids_after)}")
    assert item_id not in ids_after


# ---------------- Claims: Approve / Reject / Returned buttons ----------------
@pytest.mark.parametrize("button,word", CLAIM_BUTTONS, ids=[b[0] for b in CLAIM_BUTTONS])
def test_claim_button(admin, log, button, word):
    admin.get(CLAIMS_URL)
    rows = data_rows(admin)
    if not rows:
        pytest.skip("No claims yet. An owner must submit a claim first.")
    claim_id, before = cell(rows[0], 0), cell(rows[0], 5)
    link = rows[0].find_element(By.LINK_TEXT, button)
    click(admin, link)
    WebDriverWait(admin, 10).until(EC.staleness_of(link))
    if "admin_claims.php" not in admin.current_url:
        admin.get(CLAIMS_URL)
    row = [r for r in data_rows(admin) if cell(r, 0) == claim_id][0]
    after = cell(row, 5)
    log(f"Claim {claim_id}: clicked {button!r}   status {before!r} -> {after!r}   Message: {message(admin)!r}")
    assert word in after.lower()


# ---------------- Logout button: MUST stay last ----------------
def test_logout_button(admin, log):
    click(admin, admin.find_element(By.LINK_TEXT, "Logout"))
    log(f"After Logout -> {admin.current_url}")
    assert "admin_view" not in admin.current_url