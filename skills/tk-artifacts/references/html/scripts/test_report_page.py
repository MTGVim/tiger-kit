#!/usr/bin/env python3
"""Regression tests for the report builder and report-shell checks."""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_page
import check_page
import check_concept_order
import deliver_page
from html_controls import assemble_delivery_shell, component_assets


class ReportPageTests(unittest.TestCase):
    def setUp(self):
        self.args = SimpleNamespace(lang="ko", toc_label="목차", css=build_page.asset("page.css"),
                                    js=build_page.asset("page.js"), no_download=True)
        self.manuscript = "# 요청 문서\n\n## 요청\n> 진행 방향을 검토해 주세요.\n\n## 참고 부록 ~~\n### 세부 근거\n\n- 결정: 추후 확인\n"

    def test_numbered_list_contains_indented_lists_in_order(self):
        manuscript = "# 제목\n\n## 순서\n1. 처음\n\n   - 선택\n     1. 세부\n   - 다음 선택\n\n2. 끝"
        page = build_page.build(manuscript, self.args)
        self.assertIn(
            "<ol><li>처음<ul><li>선택<ol><li>세부</li></ol></li><li>다음 선택</li></ul></li><li>끝</li></ol>",
            page,
        )

    def test_nested_list_continuation_stays_with_child(self):
        for marker, tag in (("1.", "ol"), ("-", "ul")):
            with self.subTest(marker=marker):
                manuscript = f"# Report\n\n## Steps\n1. Parent\n   {marker} Child\n      continuation\n      another line\n2. Next"
                page = build_page.build(manuscript, self.args)
                self.assertIn(
                    f"<ol><li>Parent<{tag}><li>Child continuation another line</li></{tag}></li><li>Next</li></ol>",
                    page,
                )

    def test_blank_line_before_nested_continuation_preserves_list_and_boundary(self):
        for marker, tag in (("1.", "ol"), ("-", "ul")):
            with self.subTest(marker=marker):
                manuscript = (
                    f"# Report\n\n## Steps\n1. Parent\n   {marker} Child\n\n"
                    f"      first line\n      second line\n   {marker} Child sibling\n2. Next\n\n"
                    "Regular paragraph\n\n:::note\nNext block\n:::"
                )
                page = build_page.build(manuscript, self.args)
                self.assertIn(
                    f"<ol><li>Parent<{tag}><li>Child first line second line</li>"
                    f"<li>Child sibling</li></{tag}></li><li>Next</li></ol>\n"
                    '<p>Regular paragraph</p>\n<div class="note"><p>Next block</p></div>',
                    page,
                )

    def test_partially_indented_paragraph_after_list_stays_separate(self):
        for marker, tag in (("1.", "ol"), ("-", "ul")):
            with self.subTest(marker=marker):
                manuscript = (
                    f"# Report\n\n## Steps\n{marker} Item\n\n"
                    "  Indented opening\nordinary continuation"
                )
                page = build_page.build(manuscript, self.args)
                self.assertIn(
                    f"<{tag}><li>Item</li></{tag}>\n<p>  Indented opening ordinary continuation</p>",
                    page,
                )

    def test_nested_labelled_items_do_not_become_card_fields(self):
        page = build_page.build("# 제목\n\n## 순서\n### 절차\n- 단계: 첫 작업\n  - 확인: 후속 검사", self.args)
        self.assertIn("<ul><li>단계: 첫 작업<ul><li>확인: 후속 검사</li></ul></li></ul>", page)
        flat = build_page.build("# 제목\n\n## 순서\n### 절차\n- 단계: 첫 작업\n- 확인: 후속 검사", self.args)
        self.assertIn("<dt>확인</dt><dd>후속 검사</dd>", flat)

    def test_folded_appendix_has_one_toc_entry_and_one_details(self):
        page = build_page.build(self.manuscript, self.args)
        self.assertIn('<section id="section-참고-부록" class="is-quiet is-folded"', page)
        self.assertIn('<details class="rp-fold"><summary><h2 id="section-참고-부록-h">참고 부록</h2></summary>', page)
        self.assertEqual(page.count('<details class="rp-fold">'), 1)
        self.assertEqual(page.count('<li><a href="#section-참고-부록">참고 부록</a></li>'), 1)
        self.assertNotIn('~~</h2>', page)
        self.assertEqual(check_page.static_check(page), [])

    def test_old_quiet_section_does_not_fold(self):
        page = build_page.build("# 제목\n\n## 부록 ~\n내용", self.args)
        self.assertIn('<section id="section-부록" aria-labelledby="section-부록-h" class=is-quiet>', page)
        self.assertNotIn('<details class="rp-fold">', page)

    def test_details_use_the_same_markdown_without_adding_toc_items(self):
        manuscript = """# 보고서

## 한 절
첫 줄입니다.
둘째 줄입니다.
:::details **참고**
## 내부 제목
#### 세부 제목
:::note
- 항목
:::
:::
#### 다음 제목
"""
        page = build_page.build(manuscript, self.args)
        self.assertIn('<p>첫 줄입니다. 둘째 줄입니다.</p>', page)
        self.assertIn('<details class="rp-details"><summary><strong>참고</strong></summary>', page)
        self.assertIn('<h2 class="sub">내부 제목</h2>', page)
        self.assertIn('<h4 class="sub">세부 제목</h4>', page)
        self.assertIn('<div class="note"><ul><li>항목</li></ul></div></details>', page)
        self.assertIn('<h4 class="sub">다음 제목</h4>', page)
        self.assertEqual(page.count('<li><a href="#s'), 1)

    def test_report_rejects_unsupported_headings_and_unclosed_details(self):
        for text in ('##### 제목', '# 제목', '####', ':::details 제목'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                build_page.build('# 보고서\n\n## 절\n:::note\n' + text + '\n:::', self.args)

    def test_hinted_table_escapes_html_and_keeps_code_literal(self):
        table = ('| 계정 | 사유 | 판정 |\n| 4rem | * | 8rem |\n| --- | --- | ---: |\n'
                 '| id | **먼저<br />다음** `<br>` <img src=x> | 확인 |')
        result = build_page.table(table)
        self.assertIn('<colgroup><col style="width:4rem"><col><col style="width:8rem"></colgroup>', result)
        self.assertIn('<strong>먼저<br>다음</strong> <code>&lt;br&gt;</code> &lt;img src=x&gt;', result)
        self.assertIn('<td class=num>확인</td>', result)
        self.assertIn('min-width:calc(4rem + 4rem + 8rem)', result)
        with self.assertRaises(ValueError):
            build_page.table(table.replace('4rem', 'url(https://example.invalid/)'))

    def test_no_download_removes_controls_status_and_export(self):
        page = build_page.build(self.manuscript, self.args)
        self.assertNotIn('<button type="button" data-ht-download', page)
        self.assertNotIn('<span data-ht-export-status', page)
        self.assertNotIn('<template data-ht-export', page)
        self.assertEqual(check_page.static_check(page), [])

    def test_delivery_replaces_stale_shared_styles_before_template_css(self):
        raw = build_page.build(self.manuscript, self.args)
        stale = raw.replace(component_assets(), '<style data-tk-components>:root{--tk-canvas:red}</style>\n')
        delivery = assemble_delivery_shell(stale)
        self.assertEqual(delivery.count('<style data-tk-components>'), 1)
        self.assertIn(component_assets(), delivery)
        self.assertLess(delivery.index('@layer tk-page'), delivery.index('/* page.css:'))
        self.assertEqual(check_page.static_check(delivery, require_studio=True), [])
        self.assertTrue(check_page.static_check(delivery.replace(component_assets(), ''), require_studio=True))

    def test_extra_css_follows_base_and_replacing_base_requires_tokens(self):
        with tempfile.TemporaryDirectory() as directory:
            css = Path(directory) / 'figure.css'
            css.write_text('svg{color:var(--text);background:var(--panel)}', encoding='utf-8')
            self.args.extra_css = css
            default = build_page.build(self.manuscript, self.args)
            self.assertLess(default.index('/* page.css:'), default.index('svg{color:var(--text)'))
            self.assertEqual(check_page.static_check(default), [])
            self.args.css, self.args.extra_css = css, None
            css.write_text('svg{color:var(--text)} /* :root{--text:white;--panel:black} */ '
                           'text::after{content:":root{--text:white;--panel:black}"} '
                           '.illustration { --text: white; --panel: black }', encoding='utf-8')
            replaced = build_page.build(self.manuscript, self.args)
            self.assertNotIn('/* page.css:', replaced)
            errors = check_page.static_check(replaced)
            self.assertTrue(any('missing --text' in error for error in errors), errors)
            self.assertTrue(any('missing --panel' in error for error in errors), errors)
            css.write_text('html[data-tk-report]{--text:white;--panel:black}', encoding='utf-8')
            complete = build_page.build(self.manuscript, self.args)
            self.assertEqual(check_page.static_check(complete), [])

    def test_generated_unicode_id_can_be_pinned_across_heading_changes(self):
        old_page = build_page.build("# 보고서\n\n## 조사 근거\n내용", self.args)
        new_page = build_page.build("# 수정한 보고서\n\n## 새 근거 {#section-조사-근거}\n내용", self.args)
        for page in (old_page, new_page):
            self.assertIn('<section id="section-조사-근거"', page)
            self.assertIn('href="#section-조사-근거"', page)
            self.assertEqual(check_page.static_check(page), [])
        with self.assertRaisesRegex(ValueError, '중복 절 ID'):
            build_page.build("# 보고서\n\n## A {#section-조사-근거}\n내용\n\n## B {#section-조사-근거-h}\n내용", self.args)
        for invalid in ('section-값 입력', 's1-h', 'top'):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, '예약된 절 ID'):
                build_page.build("# 보고서\n\n## A {#" + invalid + "}\n내용", self.args)

    def test_default_retains_download_control(self):
        self.args.no_download = False
        page = build_page.build(self.manuscript, self.args)
        self.assertIn('<button type="button" data-ht-download', page)
        self.assertTrue(any('download button without embedded export' in error
                            for error in check_page.static_check(page)))

    def test_manual_toc_is_not_a_valid_report_shell(self):
        manual = '<html><body><h1>제목</h1><nav class="toc">목차</nav></body></html>'
        errors = check_page.static_check(manual)
        self.assertTrue(any('report shell missing' in error for error in errors))
        self.assertFalse(any('one shell TOC' in error for error in errors))

    def test_shell_without_toc_reports_rebuild_instead_of_manual_toc(self):
        page = build_page.build(self.manuscript, self.args)
        page = page.replace('<nav class="toc"', '<nav class="other"')
        self.assertTrue(any('one shell TOC' in error and 'build_page.py' in error
                            for error in check_page.static_check(page)))

    def test_report_uses_floating_controls_and_rowspan_has_background(self):
        css = Path(self.args.css).read_text(encoding="utf-8")
        html = build_page.build(self.manuscript, self.args)
        self.assertIn('<div class="rp-tools" data-tk-report-controls>', html)
        self.assertNotIn('<a class="rp-title"', html)
        controls = html.split('<div class="rp-tools" data-tk-report-controls>', 1)[1].split('</nav>', 1)[0]
        self.assertLess(controls.index('<fieldset'), controls.index('<nav class="toc"'))
        self.assertIn('aria-label="목차"><svg', controls)
        self.assertIn('tbody td[rowspan], tbody th[rowspan] { background: var(--bg); }', css)

    def test_report_toolbar_has_no_font_size_selector(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            if os.environ.get("REPORT_BROWSER_REQUIRED"):
                self.fail("Playwright is required for report browser regression checks")
            self.skipTest("Playwright is not installed")
        html = build_page.build(self.manuscript, self.args)
        evidence = Path("artifacts")
        evidence.mkdir(exist_ok=True)
        with sync_playwright() as playwright:
            executable = (shutil.which("chromium") or shutil.which("google-chrome")
                          or shutil.which("google-chrome-stable"))
            browser = playwright.chromium.launch(headless=True, **(
                {"executable_path": executable} if executable else {}))
            try:
                for width in (375, 1440):
                    page = browser.new_page(viewport={"width": width, "height": 900})
                    page.set_content(html, wait_until="load")
                    self.assertEqual(page.locator("[data-ht-font-size]").count(), 0)
                    self.assertTrue(page.locator(".rp-tools").is_visible())
                    page.screenshot(path=str(evidence / f"report-toolbar-{width}.png"))
                    page.close()
            finally:
                browser.close()

    def test_section_identity_survives_reordering_and_lists_keep_start(self):
        sections = ['## 조사 결과 {#results}\n3. 첫 항목\n   7. 세부 항목', '## 조사 근거\n근거입니다.']
        for ordered in (sections, sections[::-1]):
            page = build_page.build("# 보고서\n\n" + "\n\n".join(ordered), self.args)
            self.assertIn('<section id="results"', page)
            self.assertIn('<section id="section-조사-근거"', page)
            self.assertIn('<span id="s1" aria-hidden="true"></span>', page)
            self.assertIn('<ol start="3"><li>첫 항목<ol start="7">', page)
        competing = ['## Overview\n내용', '## Explicit {#section-overview}\n내용']
        for ordered in (competing, competing[::-1]):
            page = build_page.build("# 보고서\n\n" + "\n\n".join(ordered), self.args)
            self.assertIn('<section id="section-overview-2"', page)
        with self.assertRaisesRegex(ValueError, '중복 절 ID'):
            build_page.build("# 보고서\n\n## A {#same}\n내용\n\n## B {#same}\n내용", self.args)

    def test_feedback_free_share_and_hosted_fragment(self):
        self.args.no_download = False
        source = build_page.build(self.manuscript, self.args)
        share = deliver_page.share_markup(source, False)
        self.assertIn('data-tk-delivery-shell="share"', share)
        self.assertIn('data-ht-download', share)
        self.assertNotIn('<!-- feedback-studio -->', share)
        fragment = deliver_page.share_markup(source, True)
        self.assertTrue(fragment.startswith('<title>'))
        self.assertNotRegex(fragment, r'<(?:html|head|body)\b')
        self.assertNotIn('data-ht-download', fragment)
        self.assertNotIn('data-ht-export', fragment)
        for hosted in (False, True):
            for path in ('file:///Users/private/report.md', '/tmp/private.md', '/private/var/folders/file.md',
                         '/Volumes/client/data.md', '%2Fhome%2Fprivate%2Freport.md'):
                with self.subTest(hosted=hosted, path=path):
                    with self.assertRaisesRegex(ValueError, 'local path'):
                        deliver_page.share_markup(source.replace('요청 문서', path), hosted)
        self.assertIn('<div data-ht-image-reader>', fragment)

    def test_concept_order_checks_figures_and_visible_definitions(self):
        spec = [{'name': '유형 A', 'use': '유형 A', 'definition': '유형 A는 '}]
        with tempfile.TemporaryDirectory() as directory:
            figures = Path(directory)
            (figures / "sample.html").write_text('<svg><text>유형 A</text></svg>', encoding='utf-8')
            summary = "# 보고서\n\n## 요약\n유형 A(첫 분류)를 검토했습니다.\n\n"
            figure = "## 결과\n[[figure:sample]]\n\n"
            meaning = "## 용어\n유형 A는 첫 분류입니다.\n\n"
            self.assertEqual(check_concept_order.check(summary + meaning + figure, figures, spec), [])
            self.assertEqual(len(check_concept_order.check(summary + figure + meaning, figures, spec)), 1)
            self.assertEqual(len(check_concept_order.check(summary + meaning.replace('용어','용어 ~~') + figure, figures, spec)), 1)
            headed = "## 유형 A의 결과\n결과입니다.\n\n"
            self.assertEqual(len(check_concept_order.check(summary + headed + meaning, figures, spec)), 1)
            hidden = "## 접힌 자료 ~~\n:::note\n## 내부 설명\n유형 A는 첫 분류입니다.\n:::\n\n"
            self.assertEqual(len(check_concept_order.check(summary + hidden + figure, figures, spec)), 1)

    def test_no_download_delivery_skips_packaging(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            source, result = base / 'source.html', base / 'result.html'
            source.write_text(build_page.build(self.manuscript, self.args), encoding='utf-8')
            called = []
            def fake_run(command, check):
                script = Path(command[1]).name
                called.append(script)
                if script == "add_feedback_studio.py":
                    result.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
            with patch.object(deliver_page.subprocess, 'run', side_effect=fake_run):
                deliver_page.deliver(source, result)
            self.assertEqual(called, ['add_feedback_studio.py', 'check_page.py'])
            self.assertNotIn('<template data-ht-export', result.read_text(encoding="utf-8"))


if __name__ == '__main__':
    unittest.main()
