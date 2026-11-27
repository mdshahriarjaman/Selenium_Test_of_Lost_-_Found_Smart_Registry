
import time

def test_homepage(driver):

    driver.get(
        "http://localhost/LOST_AND_FOUND_PROJEC_Testing/"
    )

    print("Current URL:", driver.current_url)
    print("Page Title:", driver.title)

    assert driver.title == "Welcome | Lost & Found"

    print("Homepage test passed!")


    time.sleep(5)
