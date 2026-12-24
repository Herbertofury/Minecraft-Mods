"""Real browser keyboard acceptance using the checked-in catalogue over loopback."""
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Event, Thread
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parent
index_requested = Event()
release_index = Event()


class DelayedCatalogueHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/catalogue-index.json"):
            index_requested.set()
            if not release_index.wait(timeout=15):
                self.send_error(504, "synthetic catalogue load timeout")
                return
        super().do_GET()


with ThreadingHTTPServer(("127.0.0.1", 0), partial(DelayedCatalogueHandler, directory=str(ROOT))) as http:
    thread = Thread(target=http.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            try:
                page = browser.new_page(viewport={"width": 1280, "height": 900})
                url = f"http://127.0.0.1:{http.server_port}/"
                try:
                    page.goto(url, wait_until="domcontentloaded")
                    assert index_requested.wait(timeout=5)
                    expect(page.locator("#count")).to_have_text("Loading catalogue…")
                    expect(page.locator("#more")).not_to_be_visible()
                    expect(page.get_by_role("button", name="Show 30 more")).to_have_count(0)
                finally:
                    release_index.set()
                cards = page.locator("article.card")
                expect(cards.first).to_be_visible()
                expect(page.locator("#more")).to_be_visible()
                title = cards.first.locator("h3").inner_text()
                details = cards.first.get_by_role("button", name="Read details")
                details.click()
                expect(page.get_by_role("dialog", name=title, exact=True)).to_be_visible()
                page.locator("#close").click()
                expect(details).to_be_focused()
                print("PASS real browser loading pagination hidden and detail dialog named by visible heading")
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
                expect(page.get_by_role("dialog", name="Compare research entries", exact=True)).to_be_visible()
                expect(page.locator("#detail .comparetable")).to_be_visible()
                expect(page.locator("#detail .comparetable tr").first.locator("th")).to_have_count(4)
                page.locator("#close").click()
                expect(page.locator("#detail")).not_to_be_visible()
                print("PASS real browser keyboard comparison selection and three-item comparison")
                assert cards.count() == 30
                original_first = cards.first.element_handle()
                assert original_first is not None
                more = page.locator("#more")
                more.focus()
                more.press("Enter")
                expect(cards).to_have_count(60)
                assert page.evaluate("(node) => node === document.querySelector('article.card')", original_first)
                expect(cards.first.locator(".actions button").nth(1)).to_have_attribute("aria-pressed", "true")
                expect(cards.nth(30).locator(".actions button").first).to_be_focused()
                more.focus()
                more.press("Space")
                expect(cards).to_have_count(90)
                assert page.evaluate("(node) => node === document.querySelector('article.card')", original_first)
                expect(cards.nth(60).locator(".actions button").first).to_be_focused()
                expect(page.locator("#comparecount")).to_have_text("3 of 3 selected")
                page.locator("#search").fill("zzzz-no-matching-entry-20261224")
                expect(cards).to_have_count(0)
                expect(more).not_to_be_visible()
                expect(page.get_by_role("button", name="Show 30 more")).to_have_count(0)
                page.locator("#search").fill(title)
                expect(cards).to_have_count(1)
                expect(more).not_to_be_visible()
                page.locator("#search").fill("")
                expect(cards).to_have_count(30)
                expect(more).to_be_visible()
                expect(cards.first.locator(".actions button").nth(1)).to_have_attribute("aria-pressed", "true")
                print("PASS real browser append-only pagination, focus into new results, selection and filter reset")
                clear = page.locator("#clearcompare")
                selected = cards.first.locator(".actions button").nth(1)
                retained = selected.element_handle()
                assert retained is not None
                clear.focus()
                clear.press("Space")
                expect(page.locator("#comparebar")).not_to_be_visible()
                expect(selected).to_be_focused()
                expect(selected).to_have_attribute("aria-pressed", "false")
                expect(page.locator(".actions button[aria-pressed=true]")).to_have_count(0)
                assert page.evaluate("(node) => node === document.querySelector('article.card .actions button:nth-child(2)')", retained)
                selected.press("Space")
                expect(selected).to_have_attribute("aria-pressed", "true")
                page.locator("#search").fill("zzzz-no-matching-entry-20261224")
                expect(cards).to_have_count(0)
                clear.focus()
                clear.press("Enter")
                expect(page.locator("#comparebar")).not_to_be_visible()
                expect(page.locator("#search")).to_be_focused()
                page.locator("#search").fill("")
                expect(cards).to_have_count(30)
                expect(page.locator(".actions button[aria-pressed=true]")).to_have_count(0)
                print("PASS real browser comparison Clear preserves cards and focus; hidden selected cards return focus to search")
                error_page = browser.new_page(viewport={"width": 1280, "height": 900})
                error_page.route("**/catalogue-index.json?*", lambda route: route.fulfill(status=503))
                error_page.goto(url)
                expect(error_page.locator("#count")).to_have_text("Catalogue unavailable")
                expect(error_page.locator("#more")).not_to_be_visible()
                expect(error_page.get_by_role("button", name="Show 30 more")).to_have_count(0)
                error_page.close()
                print("PASS real browser unavailable/empty/single-result pagination hidden, named comparison and available paging retained")

                malformed_page = browser.new_page(viewport={"width": 1280, "height": 900})
                fixture_id = "a" * 32
                fixture_index = {
                    "aliases": {}, "categories": ["Test"], "source_record_count": 1,
                    "merged_source_row_count": 0, "records": [{
                        "id": fixture_id, "name": "Synthetic source record", "categories": ["Test"],
                        "ecosystems": [], "edition": "Java", "type": "mod", "favorite": False,
                    }],
                }
                fixture_detail = {
                    "name": "Synthetic source record", "record_type": "mod", "categories": ["Test"],
                    "evidence_level": "Imported", "identity_review": "Synthetic only",
                    "source_records": [{
                        "name": "Synthetic historical evidence", "reason": "Preserved provenance",
                        "source_urls": ["https://example.com/first", "archived-source-not-a-url",
                                        "https://", "javascript:alert(1)", None, "http://example.org/last"],
                    }],
                }
                malformed_page.route("**/catalogue-index.json?*",
                                     lambda route: route.fulfill(json=fixture_index))
                malformed_page.route("**/details-a.json?*",
                                     lambda route: route.fulfill(json={fixture_id: fixture_detail}))
                malformed_page.goto(url)
                opener = malformed_page.get_by_role("button", name="Read details")
                opener.click()
                dialog = malformed_page.get_by_role("dialog", name="Synthetic source record")
                expect(dialog.get_by_text("Synthetic historical evidence", exact=True)).to_be_visible()
                expect(dialog.get_by_text("Preserved provenance", exact=True)).to_be_visible()
                expect(dialog.get_by_role("link", name="Source 1 · example.com")).to_have_attribute(
                    "href", "https://example.com/first")
                expect(dialog.get_by_role("link", name="Source 6 · example.org")).to_have_attribute(
                    "href", "http://example.org/last")
                for label in ("Source 2 · Unavailable link: archived-source-not-a-url",
                              "Source 3 · Unavailable link: https://",
                              "Source 4 · Unavailable link: javascript:alert(1)",
                              "Source 5 · Unavailable link"):
                    expect(dialog.get_by_text(label, exact=True)).to_be_visible()
                    expect(dialog.get_by_role("link", name=label, exact=True)).to_have_count(0)
                expect(dialog.get_by_text("Details could not load.", exact=False)).to_have_count(0)
                malformed_page.locator("#close").click()
                expect(opener).to_be_focused()
                malformed_page.close()
                print("PASS real browser malformed archived links stay inert without discarding source evidence")
            finally:
                browser.close()
    finally:
        http.shutdown()
        thread.join()
