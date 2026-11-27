import os
import socket
import time

import pytest
from selenium import webdriver
from selenium.webdriver.remote.webelement import WebElement

LOG = {}   # test name -> list of detail lines for the final report

# Seconds to pause after every typing / clicking action.
# Change it here, or run:  $env:SLOW=2; py -m pytest selenium_tests
SLOW = float(os.environ.get("SLOW", "1"))


def _slow_down():
    if SLOW <= 0:
        return
    orig_send_keys = WebElement.send_keys
    orig_click = WebElement.click

    def send_keys(self, *args):
        orig_send_keys(self, *args)
        time.sleep(SLOW)

    def click(self):
        time.sleep(SLOW)
        orig_click(self)
        time.sleep(SLOW)

    WebElement.send_keys = send_keys
    WebElement.click = click


_slow_down()


# ---------- check XAMPP is running ----------
@pytest.fixture(scope="session", autouse=True)
def check_services():
    for port, name in [(80, "Apache"), (3306, "MySQL")]:
        s = socket.socket()
        s.settimeout(2)
        try:
            s.connect(("localhost", port))
        except OSError:
            pytest.exit(f"{name} is not running on port {port}. Start it in XAMPP.")
        finally:
            s.close()


# ---------- browser ----------
@pytest.fixture
def driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    browser = webdriver.Chrome(options=options)
    browser.implicitly_wait(3)
    yield browser
    time.sleep(SLOW * 2)      # keep the final page visible before closing
    browser.quit()


# ---------- log(): saves details for the final report ----------
@pytest.fixture
def log(request):
    def _log(message):
        LOG.setdefault(request.node.name, []).append(message)
    return _log


# ---------- final report printed in the terminal ----------
def pytest_terminal_summary(terminalreporter):
    stats = terminalreporter.stats
    reports = stats.get("passed", []) + stats.get("failed", []) + stats.get("error", [])
    reports = [r for r in reports if r.when == "call" or r.outcome != "passed"]
    if not reports:
        return

    terminalreporter.write_sep("=", "SELENIUM TEST REPORT")
    for r in reports:
        name = r.nodeid.split("::")[-1]
        status = "PASS" if r.outcome == "passed" else "FAIL"
        terminalreporter.write_line(f"[{status}] {name}   ({r.duration:.1f}s)")
        for line in LOG.get(name, []):
            terminalreporter.write_line(f"        {line}")

    passed = len(stats.get("passed", []))
    failed = len(stats.get("failed", [])) + len(stats.get("error", []))
    terminalreporter.write_sep("-", f"TOTAL: {passed + failed}   PASSED: {passed}   FAILED: {failed}")