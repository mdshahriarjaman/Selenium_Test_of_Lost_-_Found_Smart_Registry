
from selenium import webdriver

driver = webdriver.Chrome()

driver.get("https://www.google.com")

print("Browser title:", driver.title)
print("Selenium is working!")

driver.quit()
