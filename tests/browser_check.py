"""Browser smoke test. Start the local API before running this script."""
import os
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as p:
    executable = os.environ.get("CHROME_PATH")
    browser = p.chromium.launch(**({"executable_path": executable} if executable else {"channel": "chrome"}))
    page = browser.new_page(viewport={"width": 1440, "height": 1000})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(os.environ.get("AQUA_URL", "http://127.0.0.1:8000"))
    expect(page.get_by_role("heading", name="Water quality, in focus.")).to_be_visible()
    page.get_by_role("button", name="Analyse a sample").click()
    page.locator('input[name="Sulfate"]').fill("10")
    page.get_by_role("button", name="Run prediction").click()
    expect(page.locator("#result")).to_contain_text("The model caps these inputs")
    expect(page.locator("#result").get_by_text("Model score ·", exact=False)).to_be_visible()
    expect(page.locator("#result")).to_contain_text("threshold 0.42")
    page.get_by_role("link", name="Run history").click()
    expect(page.get_by_role("heading", name="Run history")).to_be_visible()
    expect(page.get_by_role("button", name="Open", exact=True)).to_have_count(1)
    page.get_by_role("link", name="Model evaluation").click()
    expect(page.get_by_role("heading", name="Confusion matrix")).to_be_visible()
    expect(page.get_by_role("heading", name="External stress test")).to_be_visible()
    expect(page.locator(".external tbody")).to_contain_text("42,840")
    page.locator("summary").click()
    expect(page.locator(".comparison details tbody tr")).to_have_count(26)
    expect(page.locator(".matrix")).to_contain_text("105")
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.get_by_role("link", name="Dataset explorer").click()
    page.locator("#filter").select_option("1")
    expect(page.locator("#explore-table tbody tr").first).to_be_visible()
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors, errors
    browser.close()
    print("Dashboard, prediction, history, evaluation and mobile layout passed.")
