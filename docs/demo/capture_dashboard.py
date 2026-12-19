"""Capture the dashboard states used in the demonstration video.

Start the dashboard first (streamlit run app.py), then:  python docs/demo/capture_dashboard.py
Uses Playwright with the installed Microsoft Edge (pip install playwright; no browser download needed).
Writes 1920x1080 PNGs to docs/demo/frames/dash_*.png."""
from pathlib import Path
from playwright.sync_api import sync_playwright

URL = "http://localhost:8501"
OUT = Path(__file__).parent / "frames"
OUT.mkdir(exist_ok=True)


def shot(pg, name, wait=3500):
    pg.wait_for_timeout(wait)
    pg.screenshot(path=str(OUT / f"dash_{name}.png"))
    print("captured", name)


def tab(pg, name):
    pg.get_by_role("tab", name=name, exact=True).click()
    pg.wait_for_timeout(1500)


def pick(pg, label, value):
    """Choose `value` in the Streamlit selectbox whose label is `label`."""
    box = pg.locator(f'input[role=combobox][aria-label^="{label}"]:visible').first
    box.click()
    pg.keyboard.type(value)
    pg.keyboard.press("Enter")


def scroll(pg, dy):
    """Scroll the page with the pointer at the far left margin, away from maps (which would zoom)."""
    pg.mouse.move(30, 600)
    pg.mouse.wheel(0, dy)


with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True)
    pg = browser.new_page(viewport={"width": 1600, "height": 900}, device_scale_factor=1.2)
    pg.goto(URL)
    pg.get_by_role("tab", name="Risk map").wait_for(timeout=60000)
    shot(pg, "01_riskmap", 8000)

    # move the month slider back to January 2024 (peak of the 2023-24 epidemic) and select Jaffna
    pg.get_by_role("slider").focus()
    for _ in range(22):
        pg.keyboard.press("ArrowLeft")
    pg.wait_for_timeout(2500)
    pick(pg, "Select district", "Jaffna")
    shot(pg, "02_riskmap_jan2024_jaffna", 6000)
    pg.get_by_text("cases", exact=True).first.click()
    shot(pg, "03_riskmap_cases", 6000)

    tab(pg, "Trends")
    shot(pg, "04_trends_national")
    pick(pg, "Area", "Colombo")
    shot(pg, "05_trends_colombo")

    tab(pg, "Clusters")
    shot(pg, "06_clusters_map", 5000)
    scroll(pg, 600)
    shot(pg, "07_clusters_table", 2000)
    scroll(pg, -2000)

    tab(pg, "Forecast")
    shot(pg, "08_forecast_national")
    pick(pg, "Area", "Colombo")
    shot(pg, "09_forecast_colombo")
    scroll(pg, 600)
    shot(pg, "10_forecast_table", 2000)
    scroll(pg, -2000)

    tab(pg, "Model evaluation")
    shot(pg, "11_eval_test_district")
    scroll(pg, 500)
    shot(pg, "12_eval_test_table", 2000)
    scroll(pg, -2000)
    pg.get_by_text("validation", exact=True).click()
    shot(pg, "13_eval_validation_district")
    pg.get_by_text("test", exact=True).click()
    pg.wait_for_timeout(1500)
    pg.get_by_text("national", exact=True).click()
    shot(pg, "14_eval_test_national")

    # 2026 Forecast / Predictions tab
    pg.reload(); pg.get_by_role("tab", name="Risk map").wait_for(timeout=60000); pg.wait_for_timeout(5000)
    tab(pg, "2026 Forecast / Predictions")
    shot(pg, "15_2026_national_top", 5000)
    scroll(pg, 550)
    shot(pg, "16_2026_national_year", 2500)
    scroll(pg, -3000)
    pick(pg, "District (or national)", "Colombo")
    pg.wait_for_timeout(3000)
    scroll(pg, 550)
    shot(pg, "17_2026_colombo_year", 3000)
    scroll(pg, -3000)
    pg.get_by_text("Single month", exact=True).click()
    pg.wait_for_timeout(1500)
    pg.get_by_role("slider").last.focus()
    for _ in range(6):                      # January -> July 2026
        pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(3000)
    scroll(pg, 550)
    shot(pg, "18_2026_july_ranking", 3000)
    scroll(pg, -3000)
    pg.get_by_text("Scenario settings", exact=False).click()
    pg.wait_for_timeout(1000)
    pg.get_by_text("High (upper 80% bound)", exact=True).click()
    shot(pg, "19_2026_high_scenario", 4000)
    browser.close()
