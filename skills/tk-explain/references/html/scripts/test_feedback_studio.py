"""Browser regression checks for the feedback studio and legacy Archify."""
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from zipfile import ZipFile

import build_page
from add_feedback_studio import inject
from deliver_page import deliver
from html_controls import assemble_delivery_shell, download_button, export_script
from package_html import package, reader_copy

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


READING_PAGE = """<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><title>피드백 예제</title></head>
<body><main><h1>피드백 예제</h1><section id="intro"><h2>확인할 위치</h2>
<p data-quote>이 문장을 인용한 피드백을 목록에서 확인합니다.</p>
</section></main></body></html>
"""


class FeedbackStudioTests(unittest.TestCase):
    @contextmanager
    def chrome(self):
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
        with sync_playwright() as playwright:
            if not executable and not Path(playwright.chromium.executable_path).is_file():
                if required:
                    self.fail("Chromium is required for report browser regression checks")
                self.skipTest("Chromium is not installed")
            kwargs = {"executable_path": executable} if executable else {}
            browser = playwright.chromium.launch(headless=True, args=["--mute-audio"], **kwargs)
            try:
                yield browser, expect
            finally:
                browser.close()

    def test_saved_html_keeps_reader_controls_and_can_be_saved_again(self):
        args = SimpleNamespace(lang="ko", toc_label="목차", css=build_page.asset("page.css"),
                               js=build_page.asset("page.js"), no_download=False)
        report = build_page.build("# 문서\n\n## 첫 절\n" + "본문입니다.\n\n" * 90 + "## 끝\n마지막 절입니다.", args)
        canvas = READING_PAGE.replace("<main>", download_button() +
                                      '<main style="min-height:300vh">'
                                      '<button data-tk-feedback-target="intro">이 구간 피드백</button>').replace(
                                          "</body>", "<script>" + export_script() + "</script></body>")
        with TemporaryDirectory() as folder, self.chrome() as (browser, expect):
            root = Path(folder).resolve()
            for name, markup in (("report", report), ("canvas", canvas)):
                entry = root / (name + ".html")
                if name == "report":
                    source = root / "source.html"
                    source.write_text(markup, encoding="utf-8")
                    deliver(source, entry, owner_skill="tk-explain", source_path=source)
                else:
                    entry.write_text(inject(markup, owner="tk-explain"), encoding="utf-8")
                    package(root, [entry.name], entry.name, download_html=inject(markup, feedback=False))
                for width in (375, 1440):
                    with self.subTest(name=name, width=width):
                        page = browser.new_page(viewport={"width": width, "height": 780}, offline=True,
                                                reduced_motion="reduce", color_scheme="light")
                        page.set_default_timeout(3000)
                        errors = []
                        page.on("pageerror", lambda error: errors.append(str(error)))
                        tools = ".fs-reading-controls"
                        saved = root / f"{name}-{width}.html"
                        for path in (entry, saved):
                            page.goto(path.as_uri())
                            self.assertEqual(page.locator(".fs-tray-btn").count(), int(path == entry))
                            self.assertEqual(page.locator("[data-ht-theme-control]:visible").count(), 0)
                            if name == "canvas":
                                self.assertEqual(page.locator("[data-tk-feedback-target]:visible").count(), int(path == entry))
                            self.assertEqual(page.locator("body > header, [data-tk-topbar]").count(), 0)
                            self.assertEqual(page.locator(".fs-theme").count(), 1)
                            self.assertEqual(page.evaluate("document.documentElement.scrollWidth"), width)
                            if name == "report":
                                self.assertEqual(page.locator("body").bounding_box()["height"], 780)
                                self.assertEqual(page.evaluate("getComputedStyle(document.body).paddingRight"), "0px")
                            for selector in ("[aria-label=새로고침]", ".fs-theme", "[data-ht-download]"):
                                button = page.locator(tools + " " + selector)
                                box = button.bounding_box()
                                self.assertTrue(box and min(box["width"], box["height"]) >= 44)
                                self.assertTrue(0 <= box["x"] <= width - box["width"])
                                self.assertTrue(box["y"] > 650)
                            page.locator(".fs-theme").click()
                            target = "dark" if path == entry else "light"
                            expect(page.locator("html")).to_have_attribute("data-theme", target)
                            with page.expect_event("load"):
                                page.locator("[aria-label=새로고침]").first.click()
                            expect(page.locator("html")).to_have_attribute("data-theme", target)
                            if name == "report":
                                page.locator(".toc summary").click()
                                page.locator(".toc a").last.click()
                                expect(page.locator(".toc details")).not_to_have_attribute("open", "")
                            page.evaluate("(document.documentElement.classList.contains('fs-reading-scroll') ? document.body : document.scrollingElement).scrollTop = 5000")
                            page.locator(".fs-top").click()
                            page.wait_for_function("!document.body.scrollTop && !document.scrollingElement.scrollTop")
                            with page.expect_download() as download:
                                page.locator("[data-ht-download]").click()
                            export = download.value
                            self.assertEqual(export.suggested_filename, entry.name)
                            if path == entry:
                                export.save_as(saved)
                                data = saved.read_text(encoding="utf-8")
                                for token in ("__feedbackStudio", "feedback-studio", str(root), "fs-tray-btn"):
                                    self.assertNotIn(token, data)
                            else:
                                self.assertTrue(export.path().read_bytes() == saved.read_bytes())
                        self.assertEqual(errors, [])
                        page.close()

    def test_zip_download_keeps_relative_pages_without_editor_or_source(self):
        with TemporaryDirectory() as folder, self.chrome() as (browser, expect):
            root = Path(folder).resolve()
            (root / 'lessons').mkdir()
            names = ['index.html', 'lessons/one.html']
            for name, target in zip(names, ('lessons/one.html', '../index.html')):
                page = READING_PAGE.replace('</body>', f'<a href="{target}">다음</a>' + download_button()
                                            + '<script>' + export_script() + '</script></body>')
                (root / name).write_text(inject(page, source='/private/manuscript.md'), encoding='utf-8')
            package(root, names, 'course.zip')
            package(root, names, 'course.zip', check=True)
            tab = browser.new_page(offline=True)
            tab.goto((root / names[0]).as_uri())
            with tab.expect_download() as download:
                tab.locator('[data-ht-download]').click()
            with ZipFile(download.value.path()) as archive:
                self.assertEqual(archive.namelist(), names)
                for name in names:
                    data = archive.read(name)
                    self.assertNotIn(b'__feedbackStudio', data)
                    self.assertNotIn(b'/private/manuscript.md', data)
                archive.extractall(root / 'saved')
            tab.goto((root / 'saved/index.html').as_uri())
            with tab.expect_popup() as popup:
                tab.get_by_text('다음', exact=True).click()
            lesson = popup.value
            expect(lesson).to_have_url((root / 'saved/lessons/one.html').as_uri())
            expect(lesson.locator('.fs-theme')).to_be_visible()
            with lesson.expect_download() as again:
                lesson.locator('[data-ht-download]').click()
            self.assertEqual(again.value.suggested_filename, 'course.zip')
            self.assertTrue(again.value.path().read_bytes() == download.value.path().read_bytes())

    def test_archify_download_hides_native_feedback_only(self):
        source = ARCHIFY.replace('<h1>', '<button class="ask-floating">질문</button>'
                                 '<button class="export">Export</button><h1>')
        html = reader_copy(assemble_delivery_shell(source, owner="tk-explain").encode())
        with self.chrome() as (browser, expect):
            page = browser.new_page(offline=True)
            page.set_content(html.decode())
            expect(page.locator('.ask-button')).to_be_hidden()
            expect(page.locator('.ask-floating')).to_be_hidden()
            expect(page.locator('.export')).to_be_visible()
            expect(page.locator('.fs-theme')).to_be_visible()

    def test_archify_modal_shows_validation_toast_and_restores_it_on_close(self):
        html = assemble_delivery_shell(ARCHIFY, owner="tk-artifacts")
        with self.chrome() as (browser, expect):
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

    def test_reading_drawer_preserves_the_external_toast_and_marker_access(self):
        html = assemble_delivery_shell(READING_PAGE, owner="tk-artifacts")
        with self.chrome() as (browser, expect):
            for width in (375, 1440):
                with self.subTest(width=width):
                    page = browser.new_page(viewport={"width": width, "height": 860}, reduced_motion="reduce")
                    try:
                        page.set_content(html)
                        page.locator("[data-quote]").evaluate("""el => {
                            const range = document.createRange();
                            range.selectNodeContents(el);
                            getSelection().removeAllRanges();
                            getSelection().addRange(range);
                        }""")
                        page.locator(".fs-float").click()
                        page.locator(".fs-dialog textarea").fill("이 위치를 확인해 주세요.")
                        page.locator(".fs-dialog button[type=submit]").click()

                        toast = page.locator(".fs-toast")
                        expect(toast).to_be_visible()
                        expect(toast).to_have_attribute("data-kind", "success")
                        expect(toast.locator("svg")).to_have_attribute("aria-hidden", "true")
                        expect(toast).to_have_css("transition-duration", "0s")
                        expect(toast).to_have_css("pointer-events", "none")
                        expect(toast).to_have_css("opacity", "1")
                        toast_box = toast.bounding_box()
                        self.assertAlmostEqual(toast_box["x"] + toast_box["width"] / 2, width / 2, delta=1)
                        dock = page.locator(".fs-tray-btn")
                        drawer = page.get_by_role("dialog", name="모은 피드백")
                        dock.click()
                        expect(drawer).to_be_visible()
                        self.assertFalse(drawer.evaluate("el => el.matches(':modal')"))
                        self.assertFalse(drawer.evaluate("el => el.contains(document.querySelector('.fs-toast'))"))
                        self.assertAlmostEqual(toast.bounding_box()["y"], toast_box["y"], delta=1)
                        drawer_box = drawer.bounding_box()
                        self.assertTrue(drawer_box["x"] >= toast_box["x"] + toast_box["width"] or
                                        drawer_box["y"] + drawer_box["height"] <= toast_box["y"])
                        close = drawer.get_by_role("button", name="닫기")
                        expect(close.locator("svg")).to_have_attribute("aria-hidden", "true")
                        expect(close).to_have_text("")
                        page.mouse.move(toast_box["x"] + toast_box["width"] / 2, toast_box["y"])
                        expect(toast).to_have_css("opacity", "0.35")
                        expect(toast).to_have_css("filter", "blur(1.5px)")
                        dock.click()
                        expect(drawer).to_be_hidden()
                        expect(dock).to_have_attribute("aria-expanded", "false")
                        expect(dock).to_be_focused()

                        marker = page.get_by_role("button", name="피드백 1 열기", exact=False)
                        marker_box = marker.bounding_box()
                        right = marker_box["x"] + marker_box["width"]
                        middle = marker_box["y"] + marker_box["height"] / 2
                        page.mouse.move(right + 44, middle)
                        expect(marker).to_have_css("opacity", "0.5")
                        page.mouse.move(right + 36, middle)
                        expect(marker).to_have_css("opacity", "1")
                        page.mouse.move(width - 2, 2)
                        expect(marker).to_have_css("opacity", "0.5")
                        marker.press("Enter")
                        expect(drawer).to_be_visible()
                        expect(drawer.locator(".fs-item")).to_be_focused()
                        page.keyboard.press("Escape")
                        expect(drawer).to_be_hidden()
                        expect(marker).to_be_focused()
                        expect(marker).to_have_css("opacity", "1")
                    finally:
                        page.close()


    def test_wrapped_error_sits_between_the_list_and_touch_controls(self):
        html = assemble_delivery_shell(READING_PAGE, owner="tk-artifacts")
        with self.chrome() as (browser, expect):
            page = browser.new_page(viewport={"width": 320, "height": 860}, reduced_motion="reduce", has_touch=True)
            try:
                page.set_content(html)
                dock = page.locator(".fs-tray-btn")
                dock.tap()
                page.locator(".fs-dialog textarea").fill("페이지 전체 피드백")
                page.locator(".fs-dialog button[type=submit]").tap()
                dock.tap()
                page.evaluate("""() => {
                    Object.defineProperty(navigator, 'clipboard', {
                        value: { writeText: () => Promise.reject(new Error('clipboard disabled in fixture')) },
                    });
                    document.execCommand = () => false;
                }""")
                page.get_by_role("button", name="선택한 피드백 복사").tap()
                toast = page.locator(".fs-toast")
                expect(toast).to_have_attribute("data-kind", "error")
                expect(toast).to_have_css("opacity", "1")
                self.assertGreater(toast.locator("span").last.bounding_box()["height"], 25)
                boxes = [page.locator(selector).bounding_box() for selector in
                         (".fs-reading-drawer", ".fs-toast", ".fs-reading-controls")]
                drawer, notice, controls = boxes
                self.assertLessEqual(drawer["y"] + drawer["height"], notice["y"])
                self.assertLessEqual(notice["y"] + notice["height"], controls["y"])
                dock.tap()
                expect(page.locator(".fs-reading-drawer")).to_be_hidden()
            finally:
                page.close()


if __name__ == "__main__":
    unittest.main()
