import os
import time
from datetime import date, datetime, timedelta

import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE = "http://localhost/LOST_AND_FOUND_PROJEC_Testing"
LOGIN_URL = f"{BASE}/views/login.php"
REPORT_URL = f"{BASE}/views/owners_view/owners_report.php"

SLOW = float(os.environ.get("SLOW", "1"))
YESTERDAY = (date.today() - timedelta(days=1)).isoformat()
TOMORROW = (date.today() + timedelta(days=1)).isoformat()

# ============ YOUR OWNER ACCOUNT (direct login, no registration) ============
MY_EMAIL = "jaman@gmail.com"
MY_PASSWORD = "Jaman@123"

# ============ EDIT YOUR TEST DATA HERE ============
DEFAULT = dict(title="Black Wallet", category="Wallet", color="Black",
               lost_date=YESTERDAY, location="Central Library",
               description="Black leather wallet with student ID inside",
               unique_mark="Name sticker inside")

# (description, changes to DEFAULT, field to check / "general" / "success", expected message)
REPORT_CASES = [
    ("empty title",         dict(title=""),                 "title",       "Item name is required"),
    ("short title",         dict(title="A"),                "title",       "Item name is too short"),
    ("no category",         dict(category=""),              "category",    "Category is required"),
    ("no date",             dict(lost_date=""),             "lost_date",   "Lost date is required"),
    ("future date",         dict(lost_date=TOMORROW),       "lost_date",   "Lost date cannot be in the future"),
    ("empty location",      dict(location=""),              "location",    "Location is required"),
    ("short location",      dict(location="A"),             "location",    "Location is too short"),
    ("empty description",   dict(description=""),           "description", "Description is required"),
    ("short description",   dict(description="too short"),  "description", "Description must be at least 10 characters"),
    ("short color",         dict(color="ab"),               "general",     "Color is too short (optional field)"),
    ("success all fields",  dict(),                         "success",     "Lost report submitted successfully!"),
    ("success no optional", dict(color="", unique_mark=""), "success",    "Lost report submitted successfully!"),
    # add your own row here
]
# ==================================================


# ---------------- helpers ----------------
def new_chrome():
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    browser = webdriver.Chrome(options=options)
    browser.implicitly_wait(3)
    return browser


def safe_click(driver, element):
    """Scroll to the middle so the footer can't cover the element, then click."""
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
    time.sleep(0.5)
    try:
        element.click()
    except Exception:
        driver.execute_script("arguments[0].click();", element)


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


def set_date(driver, iso):
    """Put the date in the field, fire the page events, return what the field now holds."""
    el = driver.find_element(By.ID, "lost_date")
    driver.execute_script(
        "arguments[0].value = arguments[1];"
        "arguments[0].dispatchEvent(new Event('input', {bubbles: true}));"
        "arguments[0].dispatchEvent(new Event('change', {bubbles: true}));",
        el, iso)
    return el.get_attribute("value")


def messages(driver):
    """Every red error / green success text on the page."""
    xp = "//span[contains(@style,'red')] | //p[contains(@style,'red') or contains(@style,'green')]"
    return [e.text for e in driver.find_elements(By.XPATH, xp) if e.text.strip()]


def error_after(driver, field):
    xpath = f"//*[@name='{field}']/following-sibling::span[1]"
    return driver.find_element(By.XPATH, xpath).text.strip()


def do_login(driver, email, password):
    driver.get(LOGIN_URL)
    driver.find_element(By.ID, "email").send_keys(email)
    driver.find_element(By.ID, "password").send_keys(password)
    btn = driver.find_element(By.CSS_SELECTOR, "input.btn")
    btn.click()
    WebDriverWait(driver, 10).until(EC.staleness_of(btn))


def fill_report(driver, data):
    driver.get(REPORT_URL)
    driver.find_element(By.ID, "title").send_keys(data["title"])
    if data["category"]:
        Select(driver.find_element(By.ID, "category")).select_by_value(data["category"])
    driver.find_element(By.ID, "color").send_keys(data["color"])
    if data["lost_date"]:
        shown = set_date(driver, to_iso(data["lost_date"]))
        print(f"  Date field now holds: {shown!r}")
    driver.find_element(By.ID, "location").send_keys(data["location"])
    driver.find_element(By.ID, "description").send_keys(data["description"])
    driver.find_element(By.ID, "unique_mark").send_keys(data["unique_mark"])
    btn = driver.find_element(By.CSS_SELECTOR, "input.btn-primary")
    safe_click(driver, btn)
    WebDriverWait(driver, 10).until(EC.staleness_of(btn))


# ---------------- ONE direct login for the whole file ----------------
@pytest.fixture(scope="module")
def owner_browser():
    browser = new_chrome()
    do_login(browser, MY_EMAIL, MY_PASSWORD)          # once, no registration
    assert "owners_report.php" in browser.current_url, \
        f"Login failed or {MY_EMAIL} is not an OWNER account. URL: {browser.current_url}"
    yield browser
    time.sleep(SLOW * 2)
    browser.quit()


@pytest.fixture
def owner(owner_browser, log):
    """Every test gets the same logged-in browser, starting on the report page."""
    log(f"Using the logged-in owner: {MY_EMAIL}")
    owner_browser.get(REPORT_URL)
    return owner_browser


# ---------------- page content ----------------
def test_report_page_loads(owner, log):
    heading = owner.find_element(By.CLASS_NAME, "page-title").text
    greeting = owner.find_element(By.CLASS_NAME, "user").text
    log(f"Title: {owner.title}   Heading: {heading}   Greeting: {greeting}")
    assert owner.title == "Report Lost"
    assert heading == "Report Lost Item"
    assert "Hi," in greeting


def test_category_options(owner, log):
    options = [o.text for o in Select(owner.find_element(By.ID, "category")).options]
    log(f"Category options: {options}")
    assert options == ["-- Select Category --", "Mobile", "Wallet", "Documents",
                       "ID Card", "Keys", "Bag", "Other"]


# ---------------- form cases (from the list above) ----------------
@pytest.mark.parametrize("desc,changes,field,expected", REPORT_CASES,
                         ids=[c[0].replace(" ", "_") for c in REPORT_CASES])
def test_report_cases(owner, log, desc, changes, field, expected):
    data = {**DEFAULT, **changes}
    fill_report(owner, data)

    log(f"Typed    : {data}")
    log(f"Expected : {expected}")
    log(f"Page says: {messages(owner)}")

    if field in ("success", "general"):
        assert expected in messages(owner)
    else:
        assert error_after(owner, field) == expected


# ---------------- navigation ----------------
def test_nav_found_items(owner, log):
    owner.find_element(By.LINK_TEXT, "Found Items").click()
    WebDriverWait(owner, 10).until(EC.url_contains("owners_found_item.php"))
    log(f"Opened: {owner.current_url}")


def test_nav_my_claims(owner, log):
    owner.find_element(By.LINK_TEXT, "My Claims").click()
    WebDriverWait(owner, 10).until(EC.url_contains("owner_my_claim.php"))
    log(f"Opened: {owner.current_url}")


def test_cancel_link_works(owner, log):
    """Cancel goes to owner_dashboard.php. Fails until you fix that link in owners_report.php."""
    safe_click(owner, owner.find_element(By.LINK_TEXT, "Cancel"))
    body = owner.find_element(By.TAG_NAME, "body").text
    log(f"Opened: {owner.current_url}")
    log(f"Page shows: {body[:80]!r}")
    assert "Not Found" not in body and "404" not in owner.title


# ---------------- access control (not logged in) ----------------
def test_report_page_needs_login(driver, log):
    driver.get(REPORT_URL)
    WebDriverWait(driver, 10).until(EC.url_contains("login.php"))
    log(f"Opened owners_report.php without login -> {driver.current_url}")
    assert "owners_view" not in driver.current_url


# ---------------- type your own values (run with -s) ----------------
def test_report_custom_input(owner, log, request):
    if request.config.getoption("capture") != "no":
        pytest.skip("Run with -s to type your own data")
    data = dict(
        title=input("\nItem name: "),
        category=input("Category (Mobile/Wallet/Documents/ID Card/Keys/Bag/Other): "),
        color=input("Color (optional): "),
        lost_date=input("Date lost (e.g. 15/11/2026, 2026-11-15, yesterday): "),
        location=input("Last seen location: "),
        description=input("Description: "),
        unique_mark=input("Unique mark (optional): "),
    )
    fill_report(owner, data)
    log(f"Typed    : {data}")
    log(f"URL now  : {owner.current_url}")
    log(f"Page says: {messages(owner) or 'no messages'}")
    input("Press Enter to close the browser...")


# ---------------- logout MUST stay last: it ends the shared session ----------------
def test_logout_then_page_is_protected(owner, log):
    safe_click(owner, owner.find_element(By.LINK_TEXT, "Logout"))
    log(f"After logout: {owner.current_url}")
    owner.get(REPORT_URL)
    WebDriverWait(owner, 10).until(EC.url_contains("login.php"))
    log(f"Opened owner page again -> {owner.current_url}")
    assert "owners_view" not in owner.current_url