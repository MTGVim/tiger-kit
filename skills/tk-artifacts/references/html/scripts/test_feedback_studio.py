"""Regression checks for feedback studio in a legacy Archify dialog."""
import os
from pathlib import Path
import shutil
import unittest

from html_controls import assemble_delivery_shell

ARCHIFY = """<!doctype html>
<html lang="ko" data-archify-artifact="explainer">
<head><meta charset="utf-8"><title>Archify 예제</title></head>
<body>
  <h1>예제</h1>
  <section id="panel-1" class="panel">
    <div class="panel-head"><button class="ask-button">질문</button></div>
  </section>
  <dialog class="ask-dialog" aria-label="질문">
    <form>
      <p class="ask-where">예제</p>
      <textarea aria-label="입력"></textarea>
      <footer><button type="submit">입력</button></footer>
    </form>
  </dialog>
  <script>document.querySelector('.ask-button').onclick = () =>
    document.querySelector('.ask-dialog').showModal();</script>
</body>
</html>
"""


class FeedbackStudioTests(unittest.TestCase):
    def test_archify_modal_shows_validation_toast_and_restores_it_on_close(self):
        required = os.environ.get("REPORT_BROWSER_REQUIRED")
        try:
            from playwright.sync_api import expect, sync_playwright
        except ImportError:
            if required:
                self.fail("Playwright is required for report browser regression checks")
            self.skipTest("Playwright is not installed")
        mac_chrome = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
        executable = (shutil.which("chromium") or shutil.which("google-chrome")
                      or shutil.which("google-chrome-stable")
                      or (str(mac_chrome) if mac_chrome.is_file() else None))
        html = assemble_delivery_shell(ARCHIFY, owner="tk-artifacts")
        with sync_playwright() as playwright:
            if not executable and not Path(playwright.chromium.executable_path).is_file():
                if required:
                    self.fail("Chromium is required for report browser regression checks")
                self.skipTest("Chromium is not installed")
            kwargs = {"executable_path": executable} if executable else {}
            browser = playwright.chromium.launch(headless=True, **kwargs)
            try:
                for width in (375, 1440):
                    with self.subTest(width=width):
                        page = browser.new_page(viewport={"width": width, "height": 860},
                                                color_scheme="dark", reduced_motion="reduce")
                        page.set_content(html)
                        page.get_by_role("button", name="질문").click()
                        dialog = page.get_by_role("dialog", name="질문")
                        submit = dialog.get_by_role("button", name="목록에 담기")
                        submit.click()
                        toast = dialog.get_by_role("status")
                        expect(toast).to_have_text("피드백 내용을 입력하세요.")
                        expect(toast).to_have_css("background-color", "rgb(21, 23, 28)")
                        expect(toast).to_have_css("opacity", "1")
                        expect(toast).to_have_css("transition-duration", "0s")
                        expect(submit).to_be_focused()
                        box = toast.bounding_box()
                        self.assertGreaterEqual(box["x"], 0)
                        self.assertGreaterEqual(box["y"], 0)
                        self.assertLessEqual(box["x"] + box["width"], width)
                        self.assertLessEqual(box["y"] + box["height"], 860)
                        page.keyboard.press("Escape")
                        expect(page.locator("[data-tk-delivery-shell] > .fs-toast")).to_have_count(1)
                        page.close()
            finally:
                browser.close()


if __name__ == "__main__":
    unittest.main()
