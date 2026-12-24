#!/usr/bin/env python3
"""Regression tests for the report builder and report-shell checks."""
import base64
import io
import json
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
from html_controls import assemble_delivery_shell, component_assets, embed_local_media
from package_html import ExportPayload, PAYLOAD, reader_copy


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

    def test_list_table_and_figure_directly_under_a_paragraph_are_separate(self):
        def render(text):
            return build_page.render(build_page.split_blocks(text))
        self.assertEqual(render("설명:\n- 하나\n- 둘"), "<p>설명:</p>\n<ul><li>하나</li><li>둘</li></ul>")
        self.assertEqual(render("설명:\n1. 하나"), "<p>설명:</p>\n<ol><li>하나</li></ol>")
        self.assertIn("<table>", render("표:\n| a | b |\n|---|---|\n| 1 | 2 |"))
        with self.assertRaisesRegex(ValueError, "figure file not found"):
            render("그림:\n[[figure:none]]")
        self.assertEqual(render("여러 줄\n2026. 문단\n| 막대 | 글"), "<p>여러 줄 2026. 문단 | 막대 | 글</p>")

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

    def test_link_label_formats_code_without_creating_nested_links(self):
        source = '[백엔드 `<ref[id]>` 및 **예시**](https://example.test?a=1&b=2)'
        self.assertEqual(build_page.inline(source),
                         '<a href="https://example.test?a=1&amp;b=2">백엔드 <code>&lt;ref[id]&gt;</code>'
                         ' 및 <strong>예시</strong></a>')
        nested = build_page.inline('[[안쪽](https://example.test/inner)](https://example.test/outer)')
        self.assertEqual(nested.count('<a href='), 1)
        self.assertNotIn('href="https://example.test/outer"', nested)
        self.assertNotIn('<a ', build_page.inline('[코드](javascript:alert)'))
        bold_code = '**앞 `a**b` 뒤**'
        self.assertEqual(build_page.inline(bold_code), '<strong>앞 <code>a**b</code> 뒤</strong>')
        self.assertEqual(build_page.inline(f'[{bold_code}](https://example.test)'),
                         '<a href="https://example.test"><strong>앞 <code>a**b</code> 뒤</strong></a>')

    def test_report_uses_system_fonts_without_embedding_a_font(self):
        page = build_page.build('# 보고서\n\n## 본문\n한글과 English', self.args)
        self.assertIn('--tk-font: system-ui,', page)
        self.assertNotIn('@font-face', page)
        self.assertNotIn('data:font/', page)

    def test_properties_preserve_literal_values_and_render_links_under_title(self):
        manuscript = (
            '---\n프론트: "[저장소](https://example.test/repo)"\n확인일: 2026-12-10\n'
            '"<키>": "<script>alert(1)</script>"\n---\n\n'
            '# 보고서\n기존 부제\n\n## 절\n본문'
        )
        page = build_page.build(manuscript, self.args)
        self.assertIn('<header id="top"><h1>보고서</h1><p class="meta">기존 부제</p>'
                      '<dl class="rp-properties"><dt>프론트</dt><dd><a href="https://example.test/repo" target="_blank" rel="noopener noreferrer">'
                      '저장소</a></dd><dt>확인일</dt><dd>2026-12-10</dd>'
                      '<dt>&lt;키&gt;</dt><dd>&lt;script&gt;alert(1)&lt;/script&gt;</dd></dl></header>', page)
        self.assertEqual(check_page.static_check(page), [])
        for invalid in (
            '---\nfoo: !!python/object/apply:os.system ["exit 42"]\n---\n# 제목',
            '---\n옵션: [두, 값]\n---\n# 제목',
            '---\n옵션: 첫 값\n옵션: 둘째 값\n---\n# 제목',
            '---\n옵션: 닫히지 않음\n# 제목',
        ):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, 'YAML'):
                build_page.build(invalid, self.args)
        self.assertNotIn('<dl class="rp-properties">', build_page.build(self.manuscript, self.args))

    def test_decision_warns_without_blocking_legacy_and_formats_recommendation(self):
        decision = (
            '# 보고서\n\n## 결정\n:::decision\n대상 저장 방식을 정합니다.\n\n'
            '| 선택 | 설명 |\n| 4rem | * |\n| --- | --- |\n| A. 저장 | 보존 |\n| B. 삭제 | 정리 |\n\n'
            '> 추천: A. 저장\n> 변경을 보존합니다.\n> - 확인 사항\n> - 필요 권한\n:::'
        )
        with patch('sys.stderr', new_callable=io.StringIO) as diagnostics:
            page = build_page.build(decision, self.args)
        self.assertEqual(diagnostics.getvalue(), '')
        self.assertIn('<div class="callout"><p>추천: A. 저장</p><p>변경을 보존합니다.</p><ul>'
                      '<li>확인 사항</li><li>필요 권한</li></ul></div>', page)
        sentence = decision.split('> 추천:', 1)[0] + '저장을 추천합니다. 변경을 보존합니다.\n:::'
        with patch('sys.stderr', new_callable=io.StringIO) as diagnostics:
            build_page.build(sentence, self.args)
        self.assertEqual(diagnostics.getvalue(), '')
        for candidate, expected in (
            (decision.replace('| A. 저장', '| C. 저장'), 'A부터 순서대로'),
            (decision.replace('추천: A. 저장', '추천: B. 삭제'), 'A안의 이름과 추천 문장'),
        ):
            with self.subTest(expected=expected), patch('sys.stderr', new_callable=io.StringIO) as diagnostics:
                self.assertIn('<div class="decision">', build_page.build(candidate, self.args))
                self.assertIn(expected, diagnostics.getvalue())

    def test_nested_figure_spacing_and_browser_gap_warning(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            if os.environ.get("REPORT_BROWSER_REQUIRED"):
                self.fail("Playwright is required for report browser regression checks")
            self.skipTest("Playwright is not installed")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / 'fixture.html').write_text('<figure class="fig" style="margin:24px 0 48px"><p>그림</p></figure>', encoding='utf-8')
            manuscript = (
                '# 문서\n\n## 자료\n:::details 참고\n첫 문단\n\n[[figure:fixture]]\n\n다음 문단\n:::'
            )
            with patch.object(build_page.Ctx, 'figures', path):
                page_html = build_page.build(manuscript, self.args)
        with sync_playwright() as playwright:
            executable = next((shutil.which(binary) for binary in ('chromium', 'google-chrome', 'google-chrome-stable')
                               if shutil.which(binary)), None)
            browser = playwright.chromium.launch(headless=True, **(
                {'executable_path': executable} if executable else {}))
            try:
                page = browser.new_page(viewport={'width': 375, 'height': 900})
                page.set_content(page_html)
                details = page.locator('details.rp-details')
                self.assertIsNone(details.get_attribute('open'))
                figure = page.locator('.tk-figure-spacing')
                self.assertEqual(figure.evaluate('node => getComputedStyle(node).marginBlockEnd'), '4px')
                self.assertEqual(figure.locator('figure').evaluate('node => getComputedStyle(node).marginBlockEnd'), '0px')
                self.assertFalse(any('report block gap' in warning for warning in
                                     page.evaluate(check_page.RUNTIME)['warnings']))
                figure.evaluate("node => node.style.marginBlockEnd = '70px'")
                self.assertIn('report block gap exceeds 40px: section-자료 (70px)',
                              page.evaluate(check_page.RUNTIME)['warnings'])
                self.assertIsNone(details.get_attribute('open'))
            finally:
                browser.close()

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

    def test_static_check_rejects_remote_css_poster_and_srcset(self):
        for body in ('<style>@import "https://fonts.example/a.css";</style>',
                     '<div style="background:url(//cdn.example/a.png)"></div>',
                     '<video poster="https://cdn.example/p.jpg"></video>',
                     '<img srcset="a.png 1x, https://cdn.example/b.png 2x">'):
            errors = check_page.static_check("<h1>t</h1>" + body, "gallery")
            self.assertTrue(any("automatic remote resource" in error for error in errors), body)
        allowed = ('<pre><code>@import url(https://x.example/a.css)</code></pre><a href="#f">a</a>'
                   "<style>/* url(https://x.example) */a{filter:url(#f);"
                   "background:url(\"data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg'/>\")}</style>"
                   '<img srcset="data:image/png;base64,AA 1x,">')
        self.assertEqual(check_page.static_check("<h1>t</h1>" + allowed, "gallery"), [])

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
                    self.assertTrue(page.screenshot())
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

    def test_media_used_by_player_and_download_is_embedded_once(self):
        player = '<video data-media-src="a%20b.mp4"></video><a data-media-download href="a%20b.mp4" download="x.mp4">x</a>'
        single = '<video src="a%20b.mp4"></video><audio data-media-src="c.wav"></audio><a href="c.wav" download>c</a>'
        with tempfile.TemporaryDirectory() as root:
            Path(root, "a b.mp4").write_bytes(b"<video>")
            Path(root, "c.wav").write_bytes(b"sound")
            video, sound = (base64.b64encode(data).decode() for data in (b"<video>", b"sound"))
            page = embed_local_media(f"<body>{player}{single}<!-- </body> --></body>", root)
            self.assertEqual(page, '<body><video data-media-src="#tk-media-1"></video>'
                '<a data-media-download href="#tk-media-1" download="x.mp4">x</a>'
                f'<video src="data:video/mp4;base64,{video}"></video><audio data-media-src="data:audio/wav;base64,{sound}"></audio>'
                f'<a href="data:audio/wav;base64,{sound}" download>c</a><!-- </body> -->'
                f'<script id="tk-offline-media" type="application/json">{{"#tk-media-1": "data:video/mp4;base64,{video}"}}</script></body>')
            for markup, share in ((f"<body>{player}</body>", False),
                                  (f'<body>{player}<script id="tk-offline-media" type="application/json">{{}}</script></body>', True)):
                self.assertEqual(embed_local_media(markup, root, share=share).count(video), 2)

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
            base = Path(directory).resolve()
            source, result = base / 'source.html', base / 'result.html'
            source.write_text(build_page.build(self.manuscript, self.args), encoding='utf-8')
            with patch.object(deliver_page, 'package') as package:
                deliver_page.deliver(source, result)
            package.assert_not_called()
            self.assertNotIn('<template data-ht-export', result.read_text(encoding="utf-8"))

    def test_export_distinguishes_studio_api_example_from_live_script(self):
        source = '<html><head></head><body><code>window.__feedbackStudio</code></body></html>'
        page = assemble_delivery_shell(source, owner='tk-explain').encode()
        self.assertIn(b'<code>window.__feedbackStudio</code>', reader_copy(page))
        with self.assertRaises(ValueError):
            reader_copy(page.replace(b'<!-- /feedback-studio -->', b''))
        with self.assertRaises(ValueError):
            reader_copy(page.replace(b'</body>', b'<script>window.__feedbackStudio = {}</script></body>'))

    def test_delivery_download_omits_feedback_and_source_metadata(self):
        self.args.no_download = False
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory).resolve()
            manuscript = base / 'manuscript.md'
            source, result = base / 'source.html', base / 'result.html'
            manuscript.write_text(self.manuscript, encoding='utf-8')
            source.write_text(build_page.build(self.manuscript, self.args), encoding='utf-8')
            deliver_page.deliver(source, result, owner_skill='tk-explain', source_path=str(manuscript))
            delivery = result.read_text(encoding='utf-8')
            self.assertIn('<!-- feedback-studio -->', delivery)
            payload = ExportPayload()
            payload.feed(PAYLOAD.search(delivery).group())
            manifest = json.loads(base64.b64decode(''.join(payload.parts)))
            downloaded = base64.b64decode(manifest['files'][0]['base64']).decode('utf-8')
            original = source.read_text(encoding='utf-8')
            self.assertEqual(downloaded, deliver_page.share_markup(original, False))
            self.assertIn('data-ht-download', downloaded)
            self.assertNotIn(str(manuscript), downloaded)


if __name__ == '__main__':
    unittest.main()
