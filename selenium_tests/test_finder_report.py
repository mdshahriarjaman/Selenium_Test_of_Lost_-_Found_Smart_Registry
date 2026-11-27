import base64
import os
import tempfile
import time
from datetime import date, datetime, timedelta

import pytest
from selenium import webdriver
from selenium.common.exceptions import NoAlertPresentException, UnexpectedAlertPresentException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE = "http://localhost/LOST_AND_FOUND_PROJEC_Testing"
LOGIN_URL = f"{BASE}/views/login.php"
REPORT_URL = f"{BASE}/views/finders_view/reportFoundItem.php"

SLOW = float(os.environ.get("SLOW", "1"))
YESTERDAY = (date.today() - timedelta(days=1)).isoformat()

# ============ YOUR FINDER ACCOUNT ============
EMAIL = "nijhum@gmail.com"
PASSWORD = "Nijhum@123"

# tiny test files, created automatically
_TMP = tempfile.mkdtemp()
PNG = os.path.join(_TMP, "photo.png")
TXT = os.path.join(_TMP, "note.txt")
open(PNG, "wb").write(base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="))
open(TXT, "w").write("not an image")

# ============ EDIT YOUR TEST DATA HERE ============
DEFAULT = dict(item="Wallet", item_other="", location="Library", location_other="",
               found_date=YESTERDAY, description="Black wallet with ID card inside", photo="")

# (description, changes to DEFAULT, expected alert text or "success")
CASES = [
    ("no item",            dict(item=""),                              "Item is required"),
    ("no location",        dict(location=""),                          "Location is required"),
    ("no date",            dict(found_date=""),                        "Found date is required"),
    ("short description",  dict(description="abcd"),                   "Description is required (min 5 chars)"),
    ("other item empty",   dict(item="Others"),                        "Please enter other item"),
    ("other item numeric", dict(item="Others", item_other="123"),      "Invalid other item"),
    ("other place empty",  dict(location="Others"),                    "Please enter other location"),
    ("invalid image",      dict(photo=TXT),                            "Invalid image type"),
    ("success no photo",   dict(),                                     "success"),
    ("success with photo", dict(photo=PNG),                            "success"),
    # add your own row here
]
# ==================================================


# ---------------- helpers ----------------
def safe_click(d, el):
    d.execute_script("arguments[0].scrollIntoView({block: 'center'});", el)
    time.sleep(0.5)
    try:
        el.click()
    except Exception:
        d.execute_script("arguments[0].click();", el)


def to_iso(text):
    """Accepts 2026-11-16, 16/11/2026, 16-11-2026, today, yesterday, tomorrow."""
    text = text.strip().lower()
    if text in ("", "none"):
        return ""
    if text == "today":
        return date.today().isoformat()
    if text == "yesterday":
        return (date.today() - timedelta(days=1)).isoformat()
    if text == "tomorrow":
        return (date.today() + timedelta(days=1)).isoformat()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            pass
    raise ValueError(f"Cannot read the date {text!r}. "
                     "Use YYYY-MM-DD, DD/MM/YYYY, today, yesterday or tomorrow.")


def do_login(d, email, password):
    d.get(LOGIN_URL)
    d.find_element(By.ID, "email").send_keys(email)
    d.find_element(By.ID, "password").send_keys(password)
    btn = d.find_element(By.CSS_SELECTOR, "input.btn")
    btn.click()
    WebDriverWait(d, 10).until(EC.staleness_of(btn))


def wait_result(d, timeout=10):
    """Returns ('alert', text) or ('success', url) or ('none', url)."""
    end = time.time() + timeout
    while time.time() < end:
        try:
            a = d.switch_to.alert
            text = a.text
            a.accept()
            return "alert", text
        except NoAlertPresentException:
            pass
        try:
            if "viewMyReportedItem.php" in d.current_url:
                return "success", d.current_url
        except UnexpectedAlertPresentException:
            continue
        time.sleep(0.3)
    return "none", d.current_url


def fill_form(d, data, remove_required=True):
    d.get(REPORT_URL)
    if remove_required:
        # remove HTML 'required' so the PHP checks are what we test
        d.execute_script("document.querySelectorAll('[required]').forEach(e => e.removeAttribute('required'));")
    if data["item"]:
        Select(d.find_element(By.ID, "itemSelect")).select_by_value(data["item"])
    if data["item"] == "Others":
        d.find_element(By.ID, "itemOther").send_keys(data["item_other"])
    if data["location"]:
        Select(d.find_element(By.ID, "locationSelect")).select_by_value(data["location"])
    if data["location"] == "Others":
        d.find_element(By.ID, "locationOther").send_keys(data["location_other"])
    if data["found_date"]:
        iso = to_iso(data["found_date"])
        date_input = d.find_element(By.NAME, "foundDate")
        d.execute_script(
            "arguments[0].value = arguments[1];"
            "arguments[0].dispatchEvent(new Event('input', {bubbles: true}));"
            "arguments[0].dispatchEvent(new Event('change', {bubbles: true}));",
            date_input, iso)
        print(f"  Date field now holds: {date_input.get_attribute('value')!r}")
    d.find_element(By.NAME, "description").send_keys(data["description"])
    if data["photo"]:
        d.find_element(By.NAME, "photo").send_keys(data["photo"])
    safe_click(d, d.find_element(By.CSS_SELECTOR, "button.submit-btn"))


# ---------------- one login for the whole file ----------------
@pytest.fixture(scope="module")
def finder_browser():
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    browser = webdriver.Chrome(options=options)
    browser.implicitly_wait(3)
    do_login(browser, EMAIL, PASSWORD)
    assert "finders_view/reportFoundItem.php" in browser.current_url, \
        f"Login failed or {EMAIL} is not a FINDER. URL: {browser.current_url}"
    yield browser
    time.sleep(SLOW * 2)
    browser.quit()


@pytest.fixture
def finder(finder_browser, log):
    log(f"Using the logged-in finder: {EMAIL}")
    finder_browser.get(REPORT_URL)
    return finder_browser


# ---------------- tests ----------------
def test_page_loads(finder, log):
    log(f"Title: {finder.title}")
    assert finder.title == "Report Found Item"
    assert finder.find_element(By.LINK_TEXT, "Logout").is_displayed()


def test_other_boxes_show_and_hide(finder, log):
    box = finder.find_element(By.ID, "itemOther")
    assert not box.is_displayed()
    Select(finder.find_element(By.ID, "itemSelect")).select_by_value("Others")
    log(f"After choosing Others: box visible = {box.is_displayed()}")
    assert box.is_displayed()


def test_browser_blocks_empty_date(finder, log):
    Select(finder.find_element(By.ID, "itemSelect")).select_by_value("Wallet")
    Select(finder.find_element(By.ID, "locationSelect")).select_by_value("Library")
    finder.find_element(By.NAME, "description").send_keys("Black wallet with ID card")
    safe_click(finder, finder.find_element(By.CSS_SELECTOR, "button.submit-btn"))
    msg = finder.execute_script("return arguments[0].validationMessage;",
                                finder.find_element(By.NAME, "foundDate"))
    log(f"Chrome says: {msg!r}")
    assert msg != "" and "reportFoundItem.php" in finder.current_url


@pytest.mark.parametrize("desc,changes,expected", CASES, ids=[c[0].replace(" ", "_") for c in CASES])
def test_cases(finder, log, desc, changes, expected):
    data = {**DEFAULT, **changes}
    fill_form(finder, data)
    kind, text = wait_result(finder)
    log(f"Typed    : {data}")
    log(f"Expected : {expected}")
    log(f"Page says: {kind} -> {text}")
    if expected == "success":
        assert kind == "success"
    else:
        assert kind == "alert" and text == expected


def test_nav_my_reported_items(finder, log):
    safe_click(finder, finder.find_element(By.LINK_TEXT, "My Reported Items"))
    WebDriverWait(finder, 10).until(EC.url_contains("viewMyReportedItem.php"))
    log(f"Opened: {finder.current_url}")


def test_page_needs_login(driver, log):
    driver.get(REPORT_URL)
    WebDriverWait(driver, 10).until(EC.url_contains("login.php"))
    log(f"Without login -> {driver.current_url}")
    assert "finders_view" not in driver.current_url


# ---------------- type your own values (run with -s) ----------------
def test_finder_custom_input(finder, log, request):
    if request.config.getoption("capture") != "no":
        pytest.skip("Run with -s to type your own data")

    print("\n--- Type your own values (press Enter to leave a field empty) ---")
    item = input("Item (Wallet/Phone/ID Card/Bag/Keys/Others): ").strip()
    item_other = input("Other item (only if Others): ").strip() if item == "Others" else ""
    location = input("Location (Library/Cafeteria/Gate/Others): ").strip()
    location_other = input("Other location (only if Others): ").strip() if location == "Others" else ""
    found_date = input("Found date (e.g. 15/11/2026, 2026-11-15, yesterday): ")
    description = input("Description: ")
    photo = input("Photo (png / txt / full file path / Enter for none): ").strip()
    photo = {"png": PNG, "txt": TXT}.get(photo.lower(), photo)
    strip = input("Skip the browser's 'required' check to test PHP? (y/n): ").strip().lower() == "y"

    data = dict(item=item, item_other=item_other, location=location,
                location_other=location_other, found_date=found_date,
                description=description, photo=photo)
    fill_form(finder, data, remove_required=strip)
    kind, text = wait_result(finder)

    log(f"Typed    : {data}")
    log(f"Page says: {kind} -> {text}")
    print(f"\nResult: {kind} -> {text}")
    input("Press Enter to close the browser...")


# ---- logout MUST stay last: it ends the shared session ----
def test_logout_then_protected(finder, log):
    safe_click(finder, finder.find_element(By.LINK_TEXT, "Logout"))
    finder.get(REPORT_URL)
    WebDriverWait(finder, 10).until(EC.url_contains("login.php"))
    log(f"After logout -> {finder.current_url}")
    assert "finders_view" not in finder.current_url