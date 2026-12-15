"""Finds where redBus shows the cancellation / refund policy (no login, no payment).
Run: py discover_policy.py
Dump 1 is automatic (seat panel open). Then YOU click anything that looks like
'Cancellation policy' / 'Bus policies' / 'Know more' and press Enter for the next dump.
Do NOT click Continue, Fill passenger details or Pay. Type q + Enter to quit.
"""
import sys, time
from datetime import date, timedelta
from selenium import webdriver
from selenium.webdriver.common.by import By

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

JS = r"""
const vis = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
const kw = /cancel|refund|policy|policies|amenit|review|bus details|know more|terms/i;
const out = ['--- clickable things mentioning cancel/refund/policy ---'];
document.querySelectorAll('button,a,[role=tab],[role=button],[role=link],h2,h3,h4').forEach(e => {
  if (!vis(e)) return;
  const t = ((e.innerText || '').trim().replace(/\s+/g, ' ')).slice(0, 60);
  const a = e.getAttribute('aria-label') || '';
  if (kw.test(t) || kw.test(a))
    out.push([e.tagName, e.id, a.slice(0, 60), e.getAttribute('role') || '', (e.className || '').toString().slice(0, 50), t].join(' | '));
});
out.push('--- table rows / lines that contain a % or a rupee amount ---');
document.querySelectorAll('tr,li,div,p,span').forEach(e => {
  if (!vis(e) || e.children.length > 3) return;
  const t = (e.innerText || '').trim().replace(/\s+/g, ' ');
  if (t.length > 3 && t.length < 90 && /(\d+\s?%|₹\s?\d|hrs|hours)/i.test(t) && /cancel|refund|before|hrs|hours/i.test(t))
    out.push(e.tagName + ' | ' + (e.className || '').toString().slice(0, 45) + ' | ' + t);
});
return [...new Set(out)];
"""

def dump(d, title):
    print(f"\n===== {title} | {d.current_url[:80]} =====")
    for line in d.execute_script(JS)[:80]:
        print(line)

d = webdriver.Chrome(); d.maximize_window()
day = (date.today() + timedelta(days=1)).strftime("%d-%b-%Y")
d.get("https://www.redbus.in/search?fromCityName=Majestic%20(Kempegowda%20Bus%20Station)%2C%20Bengaluru"
      f"&fromCityId=66016&srcCountry=IND&fromCityType=AREA&toCityName=Tumakuru&toCityId=95225"
      f"&destCountry=IND&toCityType=CITY&onward={day}&doj={day}")
time.sleep(12)
try:
    btn = d.find_element(By.CSS_SELECTOR, "button[aria-label^='View seats for']")
    d.execute_script("arguments[0].scrollIntoView({block:'center'}); arguments[0].click();", btn)
    time.sleep(5)
except Exception as e:
    print("Could not open seat panel automatically:", type(e).__name__)
n = 1
while True:
    try:
        dump(d, f"DUMP {n}")
    except Exception as e:
        print("Dump failed:", type(e).__name__)
    n += 1
    if input("\nNow open any cancellation / policy view yourself, then Enter (q to quit): ").strip().lower() == "q":
        break
try:
    d.quit()
except Exception:
    pass
