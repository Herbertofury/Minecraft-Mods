"""Real browser keyboard acceptance using the checked-in catalogue over loopback."""
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parent
with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(ROOT))) as http:
    thread = Thread(target=http.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            try:
                page = browser.new_page(viewport={"width": 1280, "height": 900})
                page.goto(f"http://127.0.0.1:{http.server_port}/")
                cards = page.locator("article.card")
                expect(cards.first).to_be_visible()
                buttons = [cards.nth(i).locator(".actions button").nth(1) for i in range(4)]
                for i in range(3):
                    button = buttons[i]
                    button.focus()
                    button.press("Space")
                    expect(button).to_be_focused()
                    expect(button).to_have_attribute("aria-pressed", "true")
                    expect(button).to_have_text("Selected")
                expect(page.locator("#comparecount")).to_have_text("3 of 3 selected")
                fourth = buttons[3]
                fourth.focus()
                fourth.press("Space")
                expect(fourth).to_be_focused()
                expect(fourth).to_have_text("Compare")
                expect(fourth).to_have_attribute("aria-pressed", "false")
                expect(page.locator("#comparecount")).to_contain_text("Deselect one")
                buttons[1].focus()
                buttons[1].press("Space")
                expect(buttons[1]).to_be_focused()
                expect(buttons[1]).to_have_text("Compare")
                expect(page.locator("#comparecount")).to_have_text("2 of 3 selected")
                fourth.focus()
                fourth.press("Space")
                expect(fourth).to_be_focused()
                expect(fourth).to_have_attribute("aria-pressed", "true")
                expect(page.locator("#comparecount")).to_have_text("3 of 3 selected")
                page.locator("#compare").click()
                expect(page.locator("#detail .comparetable")).to_be_visible()
                expect(page.locator("#detail .comparetable tr").first.locator("th")).to_have_count(4)
                page.locator("#close").click()
                expect(page.locator("#detail")).not_to_be_visible()
                print("PASS real browser keyboard comparison selection and three-item comparison")
            finally:
                browser.close()
    finally:
        http.shutdown()
        thread.join()
