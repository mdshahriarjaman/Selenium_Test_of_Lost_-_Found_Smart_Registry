import time
from selenium import webdriver
from selenium.webdriver.common.by import By

BASE = "http://localhost/LOST_AND_FOUND_PROJEC_Testing/views"

d = webdriver.Chrome()
d.maximize_window()

# login as admin
d.get(f"{BASE}/login.php")
d.find_element(By.ID, "email").send_keys("admin@gmail.com")
d.find_element(By.ID, "password").send_keys("Admin@123")
d.find_element(By.CSS_SELECTOR, "input.btn").click()
time.sleep(2)

print("\nURL  :", d.current_url)
print("TITLE:", d.title)

print("\n--- PAGE TEXT ---")
print(d.find_element(By.TAG_NAME, "body").text)

print("\n--- LINKS ---")
for a in d.find_elements(By.TAG_NAME, "a"):
    print(f"{a.text.strip()!r:30} -> {a.get_attribute('href')}")

print("\n--- BUTTONS AND INPUTS ---")
for e in d.find_elements(By.CSS_SELECTOR, "button, input, select, textarea"):
    print(e.tag_name, "| name =", e.get_attribute("name"),
          "| id =", e.get_attribute("id"),
          "| type =", e.get_attribute("type"),
          "| text =", (e.text or e.get_attribute("value") or "").strip()[:30])

input("\nPress Enter to close the browser...")
d.quit()