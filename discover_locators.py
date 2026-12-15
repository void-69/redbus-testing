"""Dumps visible inputs/buttons/seat-like elements. Run: py discover_locators.py
After each dump, click through redBus yourself (search -> View seats -> pick seat),
then press Enter to dump the next screen. Type q + Enter to quit."""
import time
from selenium import webdriver

JS = """
const out = [];
const sel = 'input, [role="combobox"], button, [role="button"], [role="option"], [class*="seat" i], [class*="boarding" i], [class*="bpdp" i]';
document.querySelectorAll(sel).forEach(e => {
  const r = e.getBoundingClientRect();
  if (r.width === 0 || r.height === 0) return;
  const t = (e.innerText||'').trim().replace(/\\n/g,' ').slice(0,30);
  if (e.tagName==='BUTTON' && !e.id && !e.getAttribute('aria-label') && /^[A-Z0-9,]{3,}$/.test(t)) return; // skip coupon chips
  out.push([e.tagName, e.id, e.getAttribute('aria-label'), e.getAttribute('role'),
            (e.className||'').toString().slice(0,70), t].join(' | '));
});
return out;
"""

d = webdriver.Chrome()
d.maximize_window()
d.get("https://www.redbus.in/")
time.sleep(6)
n = 1
while True:
    print(f"\n===== DUMP {n}: {d.current_url} =====\nTAG | id | aria-label | role | class | text")
    for line in d.execute_script(JS)[:120]:
        print(line)
    n += 1
    if input("\nClick to the next screen in the browser, then Enter (q to quit): ").strip().lower() == "q":
        break
d.quit()
