import time
import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE = "http://localhost/LOST_AND_FOUND_PROJEC_Testing"
LOGIN_URL = f"{BASE}/views/login.php"
REGISTER_URL = f"{BASE}/views/register.php"

# ============ EDIT YOUR TEST DATA HERE ============
# (description, email, password, expected message)
LOGIN_CASES = [
    ("empty email",    "",                    "Test@1234", "Email cannot be empty"),
    ("empty password", "a@test.com",          "",          "Password cannot be empty"),
    ("invalid email",  "not-an-email",        "Test@1234", "Invalid email format"),
    ("short password", "a@test.com",          "abc",       "Password must be at least 6 characters long"),
    ("unknown email",  "nobody_xyz@test.com", "Test@1234", "Email or password didn't match"),
    # add your own row here
]
# ==================================================


def messages(driver):
    """All messages currently shown on the page."""
    return [s.text for s in driver.find_elements(By.CSS_SELECTOR, "span.err") if s.text.strip()]


def do_login(driver, email, password):
    driver.get(LOGIN_URL)
    driver.find_element(By.ID, "email").send_keys(email)
    driver.find_element(By.ID, "password").send_keys(password)
    btn = driver.find_element(By.CSS_SELECTOR, "input.btn")
    btn.click()
    WebDriverWait(driver, 10).until(EC.staleness_of(btn))


def register_in_browser(driver, role):
    """Register a new account by filling the real form in Chrome."""
    email = f"{role.lower()}_{int(time.time() * 1000)}@test.com"
    password = "Test@1234"
    driver.get(REGISTER_URL)
    driver.find_element(By.NAME, "name").send_keys(f"Selenium {role.title()}")
    Select(driver.find_element(By.NAME, "role")).select_by_value(role)
    driver.find_element(By.NAME, "email").send_keys(email)
    driver.find_element(By.NAME, "phone").send_keys("01712345678")
    driver.find_element(By.NAME, "address").send_keys("Dhaka, Bangladesh")
    driver.find_element(By.NAME, "password").send_keys(password)
    driver.find_element(By.NAME, "confirm_password").send_keys(password)
    btn = driver.find_element(By.CSS_SELECTOR, "input.btn")
    btn.click()
    WebDriverWait(driver, 10).until(EC.staleness_of(btn))
    return email, password


# ---------------- page and links ----------------
def test_login_page_loads(driver, log):
    driver.get(LOGIN_URL)
    log(f"Page title: {driver.title}")
    assert driver.title == "Login"


def test_show_password_checkbox(driver, log):
    driver.get(LOGIN_URL)
    pwd = driver.find_element(By.ID, "password")
    log(f"Before click, type = {pwd.get_attribute('type')}")
    driver.find_element(By.ID, "showpassword").click()
    log(f"After click,  type = {pwd.get_attribute('type')}")
    assert pwd.get_attribute("type") == "text"


def test_signup_link(driver, log):
    driver.get(LOGIN_URL)
    driver.find_element(By.LINK_TEXT, "Sign Up").click()
    WebDriverWait(driver, 10).until(EC.url_contains("register.php"))
    log(f"Opened: {driver.current_url}")


def test_forgot_password_link(driver, log):
    driver.get(LOGIN_URL)
    driver.find_element(By.LINK_TEXT, "Forgot Password?").click()
    WebDriverWait(driver, 10).until(EC.url_contains("forgot_password.php"))
    log(f"Opened: {driver.current_url}")


# ---------------- validation cases (from the list above) ----------------
@pytest.mark.parametrize("desc,email,password,expected", LOGIN_CASES,
                         ids=[c[0].replace(" ", "_") for c in LOGIN_CASES])
def test_login_cases(driver, log, desc, email, password, expected):
    do_login(driver, email, password)
    shown = messages(driver)
    log(f"Typed    : email='{email}'  password='{password}'")
    log(f"Expected : {expected}")
    log(f"Page says: {shown}")
    assert expected in " ".join(shown)


# ---------------- register in Chrome, then log in ----------------
def test_login_wrong_password(driver, log):
    email, password = register_in_browser(driver, "OWNER")
    log(f"Registered in Chrome: {email}")
    do_login(driver, email, "Wrong@9999")
    shown = messages(driver)
    log(f"Typed    : email='{email}'  password='Wrong@9999'")
    log(f"Page says: {shown}")
    assert "Email or password didn't match" in " ".join(shown)


def test_owner_register_then_login(driver, log):
    email, password = register_in_browser(driver, "OWNER")
    log(f"Registered in Chrome: {email}")
    do_login(driver, email, password)
    log(f"Redirected to: {driver.current_url}")
    assert "owners_view/owners_report.php" in driver.current_url


def test_finder_register_then_login(driver, log):
    email, password = register_in_browser(driver, "FINDER")
    log(f"Registered in Chrome: {email}")
    do_login(driver, email, password)
    log(f"Redirected to: {driver.current_url}")
    assert "finders_view/reportFoundItem.php" in driver.current_url


# ---------------- type your own values (run with -s) ----------------
def test_login_custom_input(driver, log, request):
    if request.config.getoption("capture") != "no":
        pytest.skip("Run with -s to type your own data")
    email = input("\nEmail: ")
    password = input("Password: ")
    do_login(driver, email, password)
    log(f"Typed    : email='{email}'  password='{password}'")
    log(f"URL now  : {driver.current_url}")
    log(f"Page says: {messages(driver) or 'no error messages'}")
    input("Press Enter to close the browser...")