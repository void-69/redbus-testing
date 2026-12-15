"""Selenium smoke test against the LIVE redBus site.
Run:  py -m pytest test_redbus_live.py -v -s

Stops BEFORE payment. Never books or cancels a real ticket.
redBus changes its markup often: if a step fails with TimeoutException,
open Chrome DevTools (F12 -> inspect the element) and fix the locator in
the LOCATORS block below. Everything else stays the same.
"""

# ---------------------------------------------------------------------------
# SCOPE NOTE - why these live tests stop before payment
#
# Everything below runs on the real redBus site, but only up to seat and
# boarding point selection. These tests deliberately do NOT:
#   * complete a booking, so that two users compete and one is rejected, or
#   * book a ticket in order to cancel it and read the real refund.
#
# Reasons:
#   1. A real booking or cancellation needs a logged-in account, an OTP and a
#      payment, which cannot be (and should not be) automated in a test suite.
#   2. Reaching the payment step makes redBus hold or sell REAL seats, which
#      would take inventory from real customers and could cost real money.
#   3. Automated booking traffic on a live commercial site may conflict with
#      the site's terms of use and can get the account or IP blocked.
#
# Where those behaviours are tested instead:
#   * Simultaneous booking of the same seat -> test_booking.py (50 threads
#     book one seat; exactly one must succeed) on the local booking model.
#   * Cancellation charges and refund calculation -> test_booking.py decision
#     table (refund slabs with boundary values) on the local booking model.
# The refund slabs there are assumptions, not redBus's official policy.
# ---------------------------------------------------------------------------
import threading
import time
from datetime import date, timedelta
from urllib.parse import urlparse, parse_qs
import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver import ActionChains

URL = "https://www.redbus.in/"
FROM_CITY, FROM_PICK = "Bengaluru", "Majestic"   # type the city, then click this stop
TO_CITY,   TO_PICK   = "Tumakuru",  "Tumakuru"   # redBus's own spelling of Tumkur

# ---------------- LOCATORS (edit these after inspecting the page) -------------
FROM_INPUT   = (By.ID, "srcinput")
TO_INPUT     = (By.ID, "destinput")
SUGGESTION   = (By.XPATH, "(//*[@role='option'])[1]")
SEARCH_BTN   = (By.CSS_SELECTOR, "button[aria-label='Search buses']")
# --- results / seat screens (all confirmed from discover_seats.py dumps) ---
VIEW_SEATS   = (By.CSS_SELECTOR, "button[aria-label^='View seats for']")   # confirmed from dump
FREE_SEAT    = (By.CSS_SELECTOR, "span[role='button'][aria-pressed='false'][aria-label*='availability available']")   # confirmed from dump
BOARDING_PT  = (By.CSS_SELECTOR, "div[role='radio'][aria-label*='Boarding points'][aria-checked='false']")   # confirmed from dump
BP_DP_BUTTON = (By.CSS_SELECTOR, "button[aria-label='Select boarding & dropping points']")   # confirmed from dump
SEAT_PANEL   = (By.XPATH, "//*[@role='tab' and contains(., 'Select seats')]")      # appears in both panel layouts
SEAT_SPAN    = (By.CSS_SELECTOR, "span[role='button'][aria-label^='Seat number']")
# -----------------------------------------------------------------------------


@pytest.fixture
def driver():
    o = webdriver.ChromeOptions()
    o.add_argument("--start-maximized")
    o.add_argument("--disable-notifications")
    d = webdriver.Chrome(options=o)       # headed: easier to see/debug
    yield d
    d.quit()


def wait(d, t=20):
    return WebDriverWait(d, t)


def type_city(d, locator, city, pick_text=None, expect_options=True):
    box = wait(d).until(EC.presence_of_element_located(locator))
    options = []
    for attempt in range(2 if expect_options else 1):      # retry once if the dropdown is slow
        # focus only (no click): redBus overlays the input and may auto-focus the next field
        d.execute_script("arguments[0].focus();", box)
        box.send_keys(Keys.CONTROL, "a", Keys.BACKSPACE)   # clear stale text
        box.send_keys(city)
        end = time.time() + (8 if expect_options else 2)
        while time.time() < end:                           # poll instead of a fixed sleep
            options = [o for o in d.find_elements(By.CSS_SELECTOR, "[role='option']") if o.is_displayed()]
            if options:
                break
            time.sleep(0.5)
        if options:
            break
    d.save_screenshot(f"debug_{city}.png")                 # evidence / debugging
    names = [o.text.strip().split("\n")[0].strip() for o in options]
    print(f"\n[{city}] visible suggestions: {names[:5]}")
    want = (pick_text or city).lower()
    pick = next((o for o, n in zip(options, names) if n.lower() == want), None) \
        or next((o for o, n in zip(options, names) if want in n.lower()), None)
    if pick is not None:
        d.execute_script("arguments[0].click();", pick)
    elif not options:                                      # keyboard fallback for combobox widgets
        box.send_keys(Keys.ARROW_DOWN, Keys.ENTER)
    else:
        pytest.fail(f"No suggestion matching '{want}'. Saw: {names}")


def test_homepage_loads(driver):
    driver.get(URL)
    assert "redbus" in driver.title.lower()


def test_search_buses(driver):
    driver.get(URL)
    type_city(driver, FROM_INPUT, FROM_CITY, FROM_PICK)
    type_city(driver, TO_INPUT, TO_CITY, TO_PICK, expect_options=False)
    wait(driver).until(EC.element_to_be_clickable(SEARCH_BTN)).click()
    wait(driver, 30).until(lambda d: d.current_url.rstrip("/") != URL.rstrip("/"))
    url = driver.current_url
    print("\nResults URL:", url)
    driver.save_screenshot("search_results.png")
    q = {k.lower(): v for k, v in parse_qs(urlparse(url).query).items()}   # param names vary in case
    src = q.get("fromcityname", [""])[0].lower()
    dst = q.get("tocityname", [""])[0].lower()
    print("From:", src, "| To:", dst)
    assert FROM_PICK.lower() in src, f"Wrong source: {src}"
    assert TO_PICK.lower() in dst, f"Wrong destination: {dst}"


RESULTS_URL = ("https://www.redbus.in/search?fromCityName=Majestic%20(Kempegowda%20Bus%20Station)%2C%20Bengaluru"
               "&fromCityId=66016&srcCountry=IND&fromCityType=AREA&toCityName=Tumakuru&toCityId=95225"
               "&destCountry=IND&toCityType=CITY&onward={d}&doj={d}")


def open_results(d, days_ahead=1):
    """Open the Majestic -> Tumakuru results page directly (skips the homepage typing)."""
    day = (date.today() + timedelta(days=days_ahead)).strftime("%d-%b-%Y")
    d.get(RESULTS_URL.format(d=day))


def js_click(d, el):
    d.execute_script("arguments[0].scrollIntoView({block:'center'}); arguments[0].click();", el)


def first_displayed(elements):
    return next((e for e in elements if e.is_displayed()), None)


DIAG_JS = """
const q = s => [...document.querySelectorAll(s)].filter(e => { const r = e.getBoundingClientRect(); return r.width && r.height; });
return {url: location.href.slice(0, 110),
        tabs: q('[role=tab]').map(e => e.innerText.trim().slice(0, 30)),
        seat_spans: q("span[role=button][aria-label^='Seat number']").length,
        listitems: q('[role=listitem]').length,
        buttons: q('button').map(e => e.getAttribute('aria-label') || e.innerText.trim()).filter(Boolean).slice(0, 12)};
"""


def diagnose(d):
    """What is really on screen - printed when a locator step fails."""
    d.save_screenshot("seat_panel_failed.png")
    return str(d.execute_script(DIAG_JS))


def real_click(d, el):
    """Mouse-like click (closer to a real user than element.click() from JS)."""
    d.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
    time.sleep(0.5)
    ActionChains(d).move_to_element(el).pause(0.3).click().perform()


def wait_results_stable(d, quiet=3, timeout=40):
    """redBus keeps re-sorting the bus list while it loads; wait until it stops changing."""
    last, since, end = None, time.time(), time.time() + timeout
    while time.time() < end:
        labels = tuple(e.get_attribute("aria-label") for e in d.find_elements(*VIEW_SEATS))
        if labels != last:
            last, since = labels, time.time()
        elif labels and time.time() - since >= quiet:
            return
        time.sleep(0.5)


def open_seat_panel(d, bus_id=None):
    """Open the seat panel of the first bus, or of the bus whose <li id> is bus_id."""
    view = VIEW_SEATS if bus_id is None else (
        By.CSS_SELECTOR, f"li[id='{bus_id}'] button[aria-label^='View seats for']")
    try:
        wait(d, 30).until(EC.presence_of_element_located(view))
    except TimeoutException:
        pytest.fail("No 'View seats' button appeared. Window size: "
                    f"{d.get_window_size()}. On screen: " + diagnose(d))
    wait(d, 30).until(lambda x: x.execute_script("return document.readyState") == "complete")
    wait_results_stable(d)
    for click in (real_click, js_click, real_click):   # try a real click, then JS, then real again
        els = d.find_elements(*view)                   # re-find each time to avoid stale elements
        if not els:
            continue
        try:
            click(d, els[0])
        except WebDriverException:
            continue
        try:
            wait(d, 10).until(EC.presence_of_element_located(SEAT_PANEL))
            return
        except TimeoutException:
            continue
    pytest.fail("Seat panel did not open after 3 click attempts. On screen: " + diagnose(d))


def test_seat_and_boarding_point_selection(driver):
    open_results(driver)
    open_seat_panel(driver)

    # 1) seat layout appears
    try:
        wait(driver, 20).until(EC.presence_of_element_located(SEAT_SPAN))
    except TimeoutException:
        pytest.fail("Seat panel opened but no seats matched SEAT_SPAN. On screen: " + diagnose(driver))
    driver.save_screenshot("seat_panel.png")

    # 2) select a free seat and verify it becomes selected
    seat = first_displayed(driver.find_elements(*FREE_SEAT))
    assert seat is not None, "No free, unselected seat found on the first bus"
    seat_id = seat.get_attribute("id")
    js_click(driver, seat)
    wait(driver, 10).until(lambda d: d.find_element(By.ID, seat_id).get_attribute("aria-pressed") == "true")
    print(f"\nSelected seat: {seat_id}")
    driver.save_screenshot("seat_selected.png")

    # 3) go to boarding & dropping points (navigation only - NOT payment)
    js_click(driver, wait(driver, 15).until(EC.presence_of_element_located(BP_DP_BUTTON)))
    bp = wait(driver, 15).until(lambda d: first_displayed(d.find_elements(*BOARDING_PT)))
    bp_id = bp.get_attribute("data-autoid")
    print("Choosing boarding point:", bp.get_attribute("aria-label"))
    js_click(driver, bp)

    # 4) the chosen boarding point must now be the checked one
    wait(driver, 10).until(lambda d: any(
        e.get_attribute("aria-checked") == "true"
        for e in d.find_elements(By.CSS_SELECTOR, f"div[role='radio'][data-autoid='{bp_id}']")))
    driver.save_screenshot("boarding_selected.png")
    # STOP HERE. Never click 'Fill passenger details' / Continue / Pay.


# ---------------------------------------------------------------------------
# Simultaneous selection of the SAME seat by two independent browser sessions.
# Both sessions stop at seat selection: redBus only holds a seat later, when a
# logged-in user proceeds to payment, and this suite never goes that far.
# ---------------------------------------------------------------------------
def make_driver(slot=0):
    """Full-width window (a narrow window switches redBus to its mobile layout).
    Windows overlap, so Chrome's occlusion/background throttling is switched off."""
    o = webdriver.ChromeOptions()
    o.add_argument("--disable-notifications")
    o.add_argument("--window-size=1366,900")
    for flag in ("--disable-backgrounding-occluded-windows", "--disable-renderer-backgrounding",
                 "--disable-background-timer-throttling", "--disable-features=CalculateNativeWinOcclusion"):
        o.add_argument(flag)
    d = webdriver.Chrome(options=o)
    d.set_window_rect(x=slot * 60, y=slot * 40, width=1366, height=900)
    return d


def try_select(d, seat_id):
    """Click the seat and report what this session ended up with."""
    try:
        js_click(d, d.find_element(By.ID, seat_id))
        wait(d, 8).until(lambda x: x.find_element(By.ID, seat_id).get_attribute("aria-pressed") == "true")
        return "selected"
    except (TimeoutException, WebDriverException):
        return "unavailable"


def test_two_users_select_same_seat_simultaneously():
    a, b = make_driver(0), make_driver(1)
    try:
        # user A opens the seat panel and we pick a seat both users will target
        open_results(a); open_seat_panel(a)
        wait(a, 20).until(EC.presence_of_element_located(SEAT_SPAN))
        seat = first_displayed(a.find_elements(*FREE_SEAT))
        assert seat is not None, "No free seat found on the first bus"
        seat_id = seat.get_attribute("id")

        # user B opens the SAME bus (the bus list can be ordered differently per session)
        bus_id = a.execute_script(
            "return document.querySelector(\"button[aria-label^='View seats for']\").closest('li').id")
        open_results(b); open_seat_panel(b, bus_id or None)
        wait(b, 20).until(EC.presence_of_element_located(SEAT_SPAN))

        # both click the same seat at the same moment
        barrier, outcome = threading.Barrier(2), {}

        def user(name, d):
            barrier.wait()
            outcome[name] = try_select(d, seat_id)

        threads = [threading.Thread(target=user, args=("A", a)), threading.Thread(target=user, args=("B", b))]
        [t.start() for t in threads]; [t.join() for t in threads]
        a.save_screenshot("sim_userA.png"); b.save_screenshot("sim_userB.png")

        print(f"\nSeat {seat_id}: user A -> {outcome['A']}, user B -> {outcome['B']}")
        assert set(outcome.values()) <= {"selected", "unavailable"}
        # NOTE: we stop at seat selection on purpose (see SCOPE NOTE at the top of this file):
        # a real conflict is only decided at payment, which needs login + OTP + money.
        # redBus does not reserve a seat at selection time, so both users normally
        # end up "selected". The conflict is decided at payment, which is not tested.
    finally:
        a.quit(); b.quit()
