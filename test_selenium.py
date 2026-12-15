"""Selenium UI tests. Run: pytest test_selenium.py -v  (needs Chrome installed)"""
import re, threading, time, urllib.request
import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from selenium.webdriver.chrome.options import Options
import app as appmod

URL = "https://www.redbus.in/"

@pytest.fixture(scope="session", autouse=True)
def server():
    t = threading.Thread(target=lambda: appmod.app.run(port=5000), daemon=True)
    t.start(); time.sleep(1)

@pytest.fixture(autouse=True)
def reset_state(server):
    urllib.request.urlopen(urllib.request.Request(URL + "/reset", method="POST"))

def new_driver():
    o = Options(); o.add_argument("--headless=new"); o.add_argument("--no-sandbox")
    d = webdriver.Chrome(options=o); d.implicitly_wait(3)
    return d

@pytest.fixture
def driver():
    d = new_driver()
    yield d; d.quit()

def book(d, seat, name="Prerit", point="Majestic"):
    d.get(URL)
    d.find_element(By.ID, f"seat-{seat}").click()
    d.find_element(By.ID, "passenger").send_keys(name)
    Select(d.find_element(By.ID, "boarding")).select_by_visible_text(point)
    d.find_element(By.ID, "book-btn").click()
    return d.find_element(By.ID, "message").text

def test_select_and_book_seat(driver):
    assert "Booked!" in book(driver, "A1")
    assert not driver.find_element(By.ID, "seat-A1").is_enabled()

def test_booked_seat_is_disabled(driver):
    book(driver, "A2")
    assert "booked" in driver.find_element(By.ID, "seat-A2").get_attribute("class")

def test_boarding_point_selection(driver):
    assert "Booked!" in book(driver, "B1", point="Tumkur")

def test_empty_name_shows_error(driver):
    assert "Error" in book(driver, "A3", name="")

def test_simultaneous_booking_same_seat_two_browsers(driver):
    d2 = new_driver()
    try:
        for d in (driver, d2):
            d.get(URL); d.find_element(By.ID, "seat-B2").click()
            d.find_element(By.ID, "passenger").send_keys("U")
        driver.find_element(By.ID, "book-btn").click()   # user 1 wins
        d2.find_element(By.ID, "book-btn").click()       # user 2 had a stale page
        assert "Booked!" in driver.find_element(By.ID, "message").text
        assert "already booked" in d2.find_element(By.ID, "message").text
    finally:
        d2.quit()

@pytest.mark.parametrize("hours,refund", [(72, 900), (30, 750), (15, 500), (5, 250), (1, 0)])
def test_cancellation_refund_decision_table(driver, hours, refund):
    msg = book(driver, "A1")
    bid = re.search(r"ID: (\w+)", msg).group(1)
    driver.find_element(By.ID, "booking-id").send_keys(bid)
    driver.find_element(By.ID, "hours").send_keys(str(hours))
    driver.find_element(By.ID, "cancel-btn").click()
    assert f"Refund: {refund}" in driver.find_element(By.ID, "message").text
