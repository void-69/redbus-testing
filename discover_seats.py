"""Opens the Majestic -> Tumakuru results, clicks 'View seats' on the first bus,
then dumps seat/boarding-related elements. Do NOT click Continue or Pay.
Run: py discover_seats.py
"""
import sys, time
from datetime import date, timedelta
from selenium import webdriver
from selenium.webdriver.common.by import By

sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # Windows console + rupee signs

JS = r"""
const re = /seat|berth|boarding|dropping|bpdp|deck|sleeper|lower|upper/i;
const vis = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
const groups = {};
document.querySelectorAll('*').forEach(e => {
  const c = (e.getAttribute('class') || '').toString();
  if (!re.test(c) || !vis(e)) return;
  const key = e.tagName + '.' + c.split(/\s+/).filter(x => re.test(x)).join('.');
  (groups[key] = groups[key] || []).push(e);
});
const out = ['--- class groups (seat/boarding related) ---'];
Object.entries(groups).sort((a, b) => b[1].length - a[1].length).slice(0, 25).forEach(([k, v]) =>
  out.push(k + '  x' + v.length + '  e.g. ' + v[0].outerHTML.replace(/\s+/g, ' ').slice(0, 260)));
out.push('--- short text labels ---');
document.querySelectorAll('button,[role=tab],[role=radio],label,h1,h2,h3,h4,span,div').forEach(e => {
  if (!vis(e) || e.children.length > 1) return;
  const t = (e.innerText || '').trim();
  if (t.length > 0 && t.length < 45 && /boarding|dropping|select seat|seat|continue|lower|upper|deck/i.test(t))
    out.push(e.tagName + ' | ' + (e.getAttribute('role') || '') + ' | ' + (e.getAttribute('aria-label') || '') + ' | ' + t);
});
out.push('--- svg/canvas count: ' + document.querySelectorAll('svg').length + ' / ' + document.querySelectorAll('canvas').length);
return out;
"""

def dump(d, title):
    print(f"\n===== {title} | {d.current_url[:90]} =====")
    seen = set()
    for line in d.execute_script(JS):
        if line not in seen:
            seen.add(line); print(line)

d = webdriver.Chrome()
d.maximize_window()
day = (date.today() + timedelta(days=1)).strftime("%d-%b-%Y")
d.get("https://www.redbus.in/search?fromCityName=Majestic%20(Kempegowda%20Bus%20Station)%2C%20Bengaluru"
      f"&fromCityId=66016&srcCountry=IND&fromCityType=AREA&toCityName=Tumakuru&toCityId=95225"
      f"&destCountry=IND&toCityType=CITY&onward={day}&doj={day}")
print("Opened the results page. Please do NOT close the Chrome window - the script will tell you when.")
time.sleep(8)
try:
    btn = d.find_element(By.CSS_SELECTOR, "button[aria-label^='View seats for']")
    print("Clicking 'View seats' on the first bus...")
    d.execute_script("arguments[0].scrollIntoView({block:'center'}); arguments[0].click();", btn)
    time.sleep(4)
except Exception as e:
    print("Could not click View seats:", type(e).__name__, str(e)[:200])

print("Browser windows open:", len(d.window_handles))
if len(d.window_handles) > 1:                      # the seat panel may open in a new tab/window
    d.switch_to.window(d.window_handles[-1])
    print("Switched to the newest window.")
try:
    d.save_screenshot("seat_panel_auto.png")
except Exception as e:
    print("Screenshot skipped:", type(e).__name__)
try:
    dump(d, "DUMP A: seat panel just opened")
except Exception as e:
    print("Dump A failed:", type(e).__name__, str(e)[:200])

input("\nNow click ONE free seat yourself, then press Enter...")
try:
    dump(d, "DUMP B: after selecting a seat")
except Exception as e:
    print("Dump B failed:", type(e).__name__, str(e)[:200])

input("\nNow open the BOARDING point list/tab (do NOT click Continue/Pay), then press Enter...")
try:
    dump(d, "DUMP C: boarding point list")
except Exception as e:
    print("Dump C failed:", type(e).__name__, str(e)[:200])

input("\nPress Enter to close the browser...")
try:
    d.quit()
except Exception:
    pass
