import time
import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE = "http://localhost/LOST_AND_FOUND_PROJEC_Testing"
REGISTER_URL = f"{BASE}/views/register.php"

# ============ EDIT YOUR TEST DATA HERE ============
# Values used when a case does not change them.
# {unique} = a new email every run
DEFAULT = dict(name="Test User", role="OWNER", email="{unique}", phone="01712345678",
               address="Dhaka, Bangladesh", password="Test@1234", confirm_password="Test@1234")

# (description, changes to DEFAULT, field to check or "success", expected message)
REGISTER_CASES = [
    ("empty name",      dict(name=""),               "name",    "Name cannot be empty"),
    ("no role",         dict(role=""),               "role",    "Role is required"),
    ("empty email",     dict(email=""),              "email",   "Email cannot be empty"),
    ("invalid email",   dict(email="bad-email"),     "email",   "Invalid email format"),
    ("invalid phone",   dict(phone="abc123"),        "phone",   "Phone number must be 10-15 digits"),
    ("short address",   dict(address="abc"),         "address", "Address too short"),
    ("short password",  dict(password="Ab1", confirm_password="Ab1"),
                        "password", "Password must be at least 6 characters"),
    ("no uppercase",    dict(password="test1234", confirm_password="test1234"),
                        "password", "Password must contain at least one uppercase letter"),
    ("no lowercase",    dict(password="TEST1234", confirm_password="TEST1234"),
                        "password", "Password must contain at least one lowercase letter"),
    ("no digit",        dict(password="TestTest", confirm_password="TestTest"),
                        "password", "Password must contain at least one digit"),
    ("mismatch",        dict(confirm_password="Different@99"),
                        "confirm_password", "Passwords do not match"),
    ("success finder",  dict(role="FINDER"),         "success", "Registration successful! Please login."),
    ("success no phone/address", dict(phone="", address=""),
                        "success", "Registration successful! Please login."),
    # add your own row here
]
# ==================================================


def unique_email():
    return f"reg_{int(time.time() * 1000)}@test.com"


def error_after(driver, field):
    xpath = f"//*[@name='{field}']/following-sibling::span[1]"
    return driver.find_element(By.XPATH, xpath).text.strip()


def messages(driver):
    return [s.text for s in driver.find_elements(By.CSS_SELECTOR, "span.err") if s.text.strip()]


def submit_form(driver, data):
    driver.get(REGISTER_URL)
    driver.find_element(By.NAME, "name").send_keys(data["name"])
    if data["role"]:
        Select(driver.find_element(By.NAME, "role")).select_by_value(data["role"])
    driver.find_element(By.NAME, "email").send_keys(data["email"])
    driver.find_element(By.NAME, "phone").send_keys(data["phone"])
    driver.find_element(By.NAME, "address").send_keys(data["address"])
    driver.find_element(By.NAME, "password").send_keys(data["password"])
    driver.find_element(By.NAME, "confirm_password").send_keys(data["confirm_password"])
    btn = driver.find_element(By.CSS_SELECTOR, "input.btn")
    btn.click()
    WebDriverWait(driver, 10).until(EC.staleness_of(btn))


# ---------------- page and links ----------------
def test_register_page_loads(driver, log):
    driver.get(REGISTER_URL)
    log(f"Page title: {driver.title}")
    assert driver.title == "Register"


def test_show_password_toggles_both(driver, log):
    driver.get(REGISTER_URL)
    driver.find_element(By.ID, "showpassword").click()
    t1 = driver.find_element(By.ID, "password").get_attribute("type")
    t2 = driver.find_element(By.ID, "confirm_password").get_attribute("type")
    log(f"After click: password={t1}, confirm={t2}")
    assert t1 == "text" and t2 == "text"


def test_login_link(driver, log):
    driver.get(REGISTER_URL)
    driver.find_element(By.LINK_TEXT, "Login here").click()
    WebDriverWait(driver, 10).until(EC.url_contains("login.php"))
    log(f"Opened: {driver.current_url}")


# ---------------- validation and success cases (from the list above) ----------------
@pytest.mark.parametrize("desc,changes,field,expected", REGISTER_CASES,
                         ids=[c[0].replace(" ", "_") for c in REGISTER_CASES])
def test_register_cases(driver, log, desc, changes, field, expected):
    data = {**DEFAULT, **changes}
    data["email"] = data["email"].replace("{unique}", unique_email())
    submit_form(driver, data)

    log(f"Typed    : {data}")
    log(f"Expected : {expected}")
    log(f"Page says: {messages(driver)}")

    if field == "success":
        assert "login.php" in driver.current_url
        assert driver.find_element(By.CSS_SELECTOR, "span.err.gen").text == expected
    else:
        assert error_after(driver, field) == expected


# ---------------- duplicate email: register twice in Chrome ----------------
def test_register_duplicate_email(driver, log):
    data = {**DEFAULT, "email": unique_email()}

    submit_form(driver, data)                      # first time: succeeds
    log(f"First registration: {data['email']} -> {driver.current_url}")

    submit_form(driver, data)                      # second time: same email
    log(f"Second registration page says: {messages(driver)}")
    assert error_after(driver, "email") == "Email already registered"


# ---------------- type your own values (run with -s) ----------------
def test_register_custom_input(driver, log, request):
    if request.config.getoption("capture") != "no":
        pytest.skip("Run with -s to type your own data")
    data = dict(
        name=input("\nFull name: "),
        role=input("Role (OWNER/FINDER): ").upper(),
        email=input("Email: "),
        phone=input("Phone (optional): "),
        address=input("Address (optional): "),
        password=input("Password: "),
        confirm_password=input("Confirm password: "),
    )
    submit_form(driver, data)
    log(f"Typed    : {data}")
    log(f"URL now  : {driver.current_url}")
    log(f"Page says: {messages(driver) or 'no error messages'}")
    input("Press Enter to close the browser...")