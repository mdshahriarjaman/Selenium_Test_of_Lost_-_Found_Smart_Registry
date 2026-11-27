import os
import time

import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE = "http://localhost/LOST_AND_FOUND_PROJEC_Testing"
LOGIN_URL = f"{BASE}/views/login.php"
FOUND_URL = f"{BASE}/views/owners_view/owners_found_item.php"

SLOW = float(os.environ.get("SLOW", "1"))


MY_EMAIL = "jaman@gmail.com"
MY_PASSWORD = "Jaman@123"

EMPTY_TEXT = "No matching found items available. Try adjusting your search."

# ============ EDIT YOUR TEST DATA HERE ============
# (description, keyword, location, found_date "YYYY-MM-DD" or "", expected result)
# expected: "empty" = the empty-state message must show
#           "any"   = any result is fine (the test only logs how many cards appeared)
SEARCH_CASES = [
    ("keyword matches nothing",  "zzzxxyy_no_match",  "",                 "",            "empty"),
    ("location matches nothing", "",                  "zzzxxyy_no_place", "",            "empty"),
    ("date far in the past",     "",                  "",                 "1999-01-01",  "empty"),
    ("keyword wallet",           "wallet",            "",                 "",            "any"),
    ("location library",         "",                  "Library",          "",            "any"),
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


def do_login(driver, email, password):
    driver.get(LOGIN_URL)
    driver.find_element(By.ID, "email").send_keys(email)
    driver.find_element(By.ID, "password").send_keys(password)
    btn = driver.find_element(By.CSS_SELECTOR, "input.btn")
    btn.click()
    WebDriverWait(driver, 10).until(EC.staleness_of(btn))


def safe_click(driver, element):
    """Scroll the element to the middle so the footer can't cover it, then click."""
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
    time.sleep(0.5)
    try:
        element.click()
    except Exception:
        driver.execute_script("arguments[0].click();", element)


def cards(driver):
    return driver.find_elements(By.CSS_SELECTOR, "div.item-card")


def empty_state(driver):
    found = driver.find_elements(By.CSS_SELECTOR, "div.empty-state")
    return found[0].text.strip() if found else ""


def search(driver, q="", location="", found_date=""):
    driver.get(FOUND_URL)
    driver.find_element(By.ID, "q").send_keys(q)
    driver.find_element(By.ID, "location").send_keys(location)
    if found_date:
        date_input = driver.find_element(By.ID, "found_date")
        driver.execute_script("arguments[0].value = arguments[1];", date_input, found_date)
    btn = driver.find_element(By.CSS_SELECTOR, "button.btn-primary")
    safe_click(driver, btn)
    WebDriverWait(driver, 10).until(EC.staleness_of(btn))


def need_cards(driver):
    if not cards(driver):
        pytest.skip("No found items in the database. Report one as a finder first.")


# ---------------- ONE direct login for the whole file ----------------
@pytest.fixture(scope="module")
def owner_browser():
    browser = new_chrome()
    do_login(browser, MY_EMAIL, MY_PASSWORD)
    assert "owners_report.php" in browser.current_url, \
        f"Login failed or {MY_EMAIL} is not an OWNER account. URL: {browser.current_url}"
    yield browser
    time.sleep(SLOW * 2)
    browser.quit()


@pytest.fixture
def owner(owner_browser, log):
    """Same logged-in browser for every test, starting on the Found Items page."""
    log(f"Using the logged-in owner: {MY_EMAIL}")
    owner_browser.get(FOUND_URL)
    return owner_browser


# ---------------- page content ----------------
def test_found_items_page_loads(owner, log):
    heading = owner.find_element(By.CLASS_NAME, "page-title").text
    log(f"Title: {owner.title}   Heading: {heading}")
    assert owner.title == "Found Items"
    assert heading == "Found Items"
    assert "Hi," in owner.find_element(By.CLASS_NAME, "user").text


def test_active_menu_is_found_items(owner, log):
    active = owner.find_element(By.CSS_SELECTOR, "nav.nav-center a.active").text
    log(f"Active menu item: {active}")
    assert active == "Found Items"


def test_filter_form_elements(owner, log):
    for element_id in ("q", "location", "found_date"):
        assert owner.find_element(By.ID, element_id).is_displayed()
    log("Keyword, Location and Found Date fields are visible")
    assert owner.find_element(By.CSS_SELECTOR, "button.btn-primary").text == "Search"


def test_list_or_empty_message(owner, log):
    count = len(cards(owner))
    log(f"Item cards on page: {count}   Empty message: {empty_state(owner)!r}")
    assert count > 0 or empty_state(owner) == EMPTY_TEXT


def test_card_contents(owner, log):
    need_cards(owner)
    card = cards(owner)[0]
    title = card.find_element(By.CSS_SELECTOR, "h3.item-title").text
    badge = card.find_element(By.CSS_SELECTOR, "span.badge").text
    meta = card.find_element(By.CSS_SELECTOR, "div.meta").text
    log(f"First card: {title!r}  badge={badge!r}")
    log(f"Meta: {meta!r}")
    assert title != ""
    assert badge == "Available"
    assert "Found by:" in meta and "Found at:" in meta and "Date:" in meta


# ---------------- search cases (from the list above) ----------------
@pytest.mark.parametrize("desc,q,location,found_date,expected", SEARCH_CASES,
                         ids=[c[0].replace(" ", "_") for c in SEARCH_CASES])
def test_search_cases(owner, log, desc, q, location, found_date, expected):
    search(owner, q, location, found_date)
    count = len(cards(owner))
    log(f"Typed    : keyword={q!r}  location={location!r}  date={found_date!r}")
    log(f"Expected : {expected}")
    log(f"Page says: {count} card(s), empty message: {empty_state(owner)!r}")
    if expected == "empty":
        assert count == 0
        assert empty_state(owner) == EMPTY_TEXT
    else:
        assert count > 0 or empty_state(owner) == EMPTY_TEXT


def test_search_keeps_typed_values(owner, log):
    search(owner, q="wallet", location="Library")
    q_val = owner.find_element(By.ID, "q").get_attribute("value")
    loc_val = owner.find_element(By.ID, "location").get_attribute("value")
    log(f"After search: keyword field={q_val!r}  location field={loc_val!r}  URL={owner.current_url}")
    assert q_val == "wallet" and loc_val == "Library"
    assert "q=wallet" in owner.current_url


def test_reset_clears_filters(owner, log):
    search(owner, q="wallet", location="Library")
    reset = owner.find_element(By.LINK_TEXT, "Reset")
    safe_click(owner, reset)
    WebDriverWait(owner, 10).until(lambda d: "q=" not in d.current_url)
    log(f"After Reset: {owner.current_url}")
    assert owner.find_element(By.ID, "q").get_attribute("value") == ""
    assert owner.find_element(By.ID, "location").get_attribute("value") == ""


# ---------------- item links ----------------
def test_view_details_link(owner, log):
    need_cards(owner)
    card = cards(owner)[0]
    title = card.find_element(By.CSS_SELECTOR, "h3.item-title").text
    link = card.find_element(By.CSS_SELECTOR, "a.btn-outline")
    safe_click(owner, link)
    WebDriverWait(owner, 10).until(EC.url_contains("found_item_details.php"))
    body = owner.find_element(By.TAG_NAME, "body").text
    log(f"Opened details for {title!r}: {owner.current_url}")
    assert "?id=" in owner.current_url
    assert "Fatal error" not in body and "Warning:" not in body
    assert "Not Found" not in body


def test_claim_link_goes_to_claim_section(owner, log):
    need_cards(owner)
    link = cards(owner)[0].find_element(By.CSS_SELECTOR, "a.btn-primary")
    safe_click(owner, link)
    WebDriverWait(owner, 10).until(EC.url_contains("found_item_details.php"))
    log(f"Opened: {owner.current_url}")
    assert "?id=" in owner.current_url
    assert owner.current_url.endswith("#claim")


# ---------------- navigation ----------------
def test_nav_report_lost(owner, log):
    owner.find_element(By.LINK_TEXT, "Report Lost").click()
    WebDriverWait(owner, 10).until(EC.url_contains("owners_report.php"))
    log(f"Opened: {owner.current_url}")


def test_nav_my_claims(owner, log):
    owner.find_element(By.LINK_TEXT, "My Claims").click()
    WebDriverWait(owner, 10).until(EC.url_contains("owner_my_claim.php"))
    log(f"Opened: {owner.current_url}")


# ---------------- access control (separate browser, not logged in) ----------------
def test_found_items_needs_login(driver, log):
    driver.get(FOUND_URL)
    WebDriverWait(driver, 10).until(EC.url_contains("login.php"))
    log(f"Opened owners_found_item.php without login -> {driver.current_url}")
    assert "owners_view" not in driver.current_url


# ---------------- type your own values (run with -s) ----------------
def test_search_custom_input(owner, log, request):
    if request.config.getoption("capture") != "no":
        pytest.skip("Run with -s to type your own data")
    q = input("\nKeyword (optional): ")
    location = input("Location (optional): ")
    found_date = input("Found date YYYY-MM-DD (optional): ")
    search(owner, q, location, found_date)
    log(f"Typed    : keyword={q!r}  location={location!r}  date={found_date!r}")
    log(f"Page says: {len(cards(owner))} card(s), empty message: {empty_state(owner) or 'none'}")
    input("Press Enter to close the browser...")


# ---------------- logout MUST stay last: it ends the shared session ----------------
def test_logout_then_page_is_protected(owner, log):
    owner.find_element(By.LINK_TEXT, "Logout").click()
    log(f"After logout: {owner.current_url}")
    owner.get(FOUND_URL)
    WebDriverWait(owner, 10).until(EC.url_contains("login.php"))
    log(f"Opened found items page again -> {owner.current_url}")
    assert "owners_view" not in owner.current_url