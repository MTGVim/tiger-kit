"""Build from Git and exercise the actual offline download in Chromium."""
import base64
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

TOUR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOUR.parent / 'tk-explain/references/html/scripts'))
import test_feedback_studio as studio


class SavedTour(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()

        def git(*args):
            subprocess.run(['git', '-C', root, '-c', 'user.name=Fixture', '-c',
                            'user.email=fixture@example.org', *args], check=True)

        git('init', '-q')
        code = root / 'example.py'
        code.write_text('a = 1\nb = 2\nc = 3\n', encoding='utf-8')
        (root / 'background.py').write_text('base = 1\n', encoding='utf-8')
        git('add', code.name, 'background.py')
        git('commit', '-qm', 'before')
        code.write_text('a = 1\nx = 4\ny = 5\nb = 2\nc = 3\n', encoding='utf-8')
        git('commit', '-qam', 'after')
        self.git = git
        self.index = root / 'map.json'
        self.story = root / 'story.json'
        self.entry = root / 'tour.html'
        self.tour('map', self.index, '--repo', root, '--commit', 'HEAD')
        self.note = '두 줄을 추가했습니다. 기존 값은 유지했습니다.\n\n첫 줄과 둘째 줄 사이에 변수를 정의했습니다.'
        self.chapter = dict(title='선언 순서', text='변수 두 개를 추가했습니다.',
                            blocks=[['example.py:old:1-3', self.note], ['example.py:2-3', self.note]],
                            figure=dict(title='변수 수', before=['3개', 1], after=['5개', 2]))
        self.spec = dict(title='변수 정의', chapters=[self.chapter])

    def tour(self, *args, check=True):
        return subprocess.run([sys.executable, '-B', TOUR / 'scripts/tour.py', *args],
                              check=check, text=True, stderr=None if check else subprocess.PIPE)

    def build(self, *args, check=True):
        self.story.write_text(json.dumps(self.spec), encoding='utf-8')
        return self.tour('build', self.index, self.story, self.entry, *args, check=check)

    def add_tests(self, count, *, tests_only=False):
        root = self.entry.parent
        (root / 'test_example.py').write_text(
            ''.join(f'assert {n} >= 0\n' for n in range(1, count+1)), encoding='utf-8')
        self.git('add', 'test_example.py')
        self.git('commit', '-qm', 'tests')
        self.index = root / 'tests.json'
        self.tour('map', self.index, '--repo', root, '--base', 'HEAD~1' if tests_only else 'HEAD~2')

    def bundle(self):
        payload = self.entry.read_text(encoding='utf-8').split('<script id="bundle"')[1]
        return json.loads(gzip.decompress(base64.b64decode(payload.split('>', 1)[1].split('<', 1)[0])))

    def test_map_from_a_subdirectory_reads_the_listed_paths(self):
        sub = self.entry.parent / 'sub'
        sub.mkdir()
        for name, flags in (('diff', ('--commit', 'HEAD')), ('explore', ())):
            index = self.entry.parent / f'{name}.json'
            self.tour('map', index, '--repo', sub, *flags)
            self.tour('read', index, 'example.py')

    def test_only_cited_rows_and_context_count_against_budget(self):
        root = self.entry.parent
        paths = [root / f'deps-{n}.lock' for n in range(4)]
        lines = [f'{n:04d} ' + 'x' * 244 + '\n' for n in range(1000)]
        for path in paths:
            path.write_text(''.join(lines), encoding='utf-8')
            self.git('add', path.name)
        self.git('commit', '-qm', 'four 250 KB files')
        lines[499] = 'new version\n'
        for path in paths:
            path.write_text(''.join(lines), encoding='utf-8')
        self.git('commit', '-qam', 'update a version')
        self.index = root / 'deps.json'
        self.tour('map', self.index, '--repo', root, '--commit', 'HEAD')
        self.chapter.pop('figure')
        self.chapter['blocks'] = [[f'{path.name}:500', '버전 변경'] for path in paths]
        self.build()
        self.tour('check', self.index, self.story)
        files = self.bundle()['files']
        self.assertEqual(len(files), len(paths))
        for file in files:
            self.assertEqual(set(map(int, file['rows'])), set(range(496, 503)))
            self.assertEqual(file['rows']['499'][1][2], 'new version')
        self.assertNotIn('0000 xxxxx', json.dumps(files))
        self.chapter['blocks'] = [[f'{path.name}:1-1000', '전체'] for path in paths] * 2
        self.build('--replace')
        self.tour('check', self.index, self.story)

    def test_excerpt_budget_rejects_oversize_before_replacing_output(self):
        root = self.entry.parent
        self.build()
        before = self.entry.read_bytes()
        for name in ('a.lock', 'b.lock', 'c.lock'):
            (root / name).write_text(('가' * 200 + '\n') * 850, encoding='utf-8')
            self.git('add', name)
        self.git('commit', '-qm', 'large additions')
        self.index = root / 'added.json'
        self.tour('map', self.index, '--repo', root, '--commit', 'HEAD')
        self.chapter.pop('figure')
        self.chapter['blocks'] = [[f'{n}.lock:1-850', '추가'] for n in 'abc']
        for proc in (self.build('--replace', check=False),
                     self.tour('check', self.index, self.story, check=False)):
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn('용량', proc.stderr)
        self.assertEqual(self.entry.read_bytes(), before)

    def test_diff_counts_visible_context_and_reports_exact_missing_ranges(self):
        self.add_tests(9)
        self.chapter['blocks'][1][0] = 'example.py:2'
        result = self.build(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.entry.exists())
        self.assertNotIn('example.py:3', result.stderr)
        self.assertIn('test_example.py:1-9', result.stderr)
        self.chapter['blocks'].append(['test_example.py:1', '테스트 시작'])
        self.story.write_text(json.dumps(self.spec), encoding='utf-8')
        result = self.tour('check', self.index, self.story, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('test_example.py:5-9', result.stderr)
        self.chapter['blocks'].append(['test_example.py:7', '나머지 테스트'])
        self.build()
        self.tour('check', self.index, self.story)

    def test_diff_omissions_require_a_reason_and_an_uncited_changed_file(self):
        self.add_tests(9)
        item = dict(path='test_example.py', reason='반복 검사 <예시>')
        for invalid in (item, [item, item], [dict(item, reason='  ')], [dict(item, reason=False)],
                        [dict(item, path='missing')], [dict(item, path='example.py')], [dict(item, line=1)]):
            with self.subTest(omit=invalid):
                self.spec['omit'] = invalid
                self.assertNotEqual(self.build(check=False).returncode, 0)
        self.spec['omit'] = [item]
        self.build()
        self.tour('check', self.index, self.story)
        data = self.bundle()
        self.assertEqual(data['totals'], dict(count=2, plus=11, minus=0))
        self.assertEqual([f['path'] for f in data['files']], ['example.py'])
        with studio.FeedbackStudioTests().chrome() as (browser, expect):
            page = browser.new_page(offline=True)
            page.goto(self.entry.as_uri())
            row = page.locator('.fileChanges li').filter(has_text=item['path'])
            expect(row).to_contain_text(item['reason'])
            page.close()
        self.chapter['blocks'].append(['test_example.py:1', '첫 줄만 인용'])
        self.assertNotEqual(self.build('--replace', check=False).returncode, 0)
        self.index = self.entry.with_name('explore.json')
        self.tour('map', self.index, '--repo', self.entry.parent, '--head', 'HEAD')
        self.chapter.pop('figure')
        self.chapter['blocks'] = [['example.py:1', '배경']]
        self.spec['omit'] = []
        self.assertNotEqual(self.build('--replace', check=False).returncode, 0)

    def test_ignore_space_realigns_changes_beyond_the_original_window(self):
        root = self.entry.parent
        code = root / 'example.py'
        code.write_text('a\nb\nc\nd\ne\nkey = 1\n', encoding='utf-8')
        self.git('commit', '-qam', 'before')
        code.write_text('key=1\nf\ng\nh\ni\nj\n', encoding='utf-8')
        self.git('commit', '-qam', 'move anchor')
        self.index = root / 'space.json'
        self.tour('map', self.index, '--repo', root, '--commit', 'HEAD')
        self.chapter.pop('figure')
        self.chapter['blocks'] = [['example.py:old:3', '앞부분 삭제']]
        result = self.build(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('example.py:2-6', result.stderr)
        self.chapter['blocks'].append(['example.py:4', '뒷부분 추가'])
        self.build()
        self.tour('check', self.index, self.story)
        file = self.bundle()['files'][0]
        self.assertEqual(len(file['rows']), 6)
        self.assertEqual(len(file['compact']['rows']), 11)

    def test_diff_reports_deletions_and_separate_hunks(self):
        root = self.entry.parent
        (root / 'example.py').write_text('x = 40\ny = 5\nb = 2\n', encoding='utf-8')
        self.git('commit', '-qam', 'replace and delete')
        self.index = root / 'removed.json'
        self.tour('map', self.index, '--repo', root, '--commit', 'HEAD')
        self.spec = dict(title='삭제', steps=[dict(title='변경', text='첫 줄', at='example.py:1')])
        result = self.build(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('example.py:old:2', result.stderr)
        self.assertIn('example.py:old:5', result.stderr)
        self.spec['steps'][0]['also'] = ['example.py:old:5']
        self.build()
        self.index = root / 'explore.json'
        self.tour('map', self.index, '--repo', root, '--head', 'HEAD')
        del self.spec['steps'][0]['also']
        self.build('--replace')

    def test_metadata_and_context_do_not_replace_changed_code(self):
        root = self.entry.parent
        (root / 'old.py').write_text('name = 1\n', encoding='utf-8')
        self.git('add', 'old.py')
        self.git('commit', '-qm', 'original')
        self.git('mv', 'old.py', 'moved.py')
        (root / 'image.bin').write_bytes(b'\0binary')
        (root / 'new.py').write_text('name = 2\n', encoding='utf-8')
        (root / 'link').symlink_to('new.py')
        (root / 'large.txt').write_bytes(b'x' * 600001)
        (root / 'legacy.txt').write_bytes(b'\xff')
        self.git('add', 'image.bin', 'new.py', 'link', 'large.txt', 'legacy.txt')
        head = subprocess.check_output(['git', '-C', root, 'rev-parse', 'HEAD'], text=True).strip()
        self.git('update-index', '--add', '--cacheinfo', f'160000,{head},module')
        self.git('commit', '-qm', 'move and add')
        self.index = root / 'metadata.json'
        self.tour('map', self.index, '--repo', root, '--commit', 'HEAD')
        self.chapter.pop('figure')
        self.chapter['blocks'] = [['example.py:1', '기존 변수']]
        result = self.build(check=False)
        self.assertIn('new.py', result.stderr)
        self.chapter['blocks'].append(['new.py:1', '변수 추가'])
        self.chapter['blocks'].append(['link:1', '링크'])
        rejected = self.build(check=False)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn('링크', rejected.stderr)
        self.chapter['blocks'].pop()
        self.build()
        with studio.FeedbackStudioTests().chrome() as (browser, expect):
            page = browser.new_page(offline=True)
            page.goto(self.entry.as_uri())
            for path, reason in [('image.bin', '바이너리'), ('link', '링크'), ('module', '서브모듈'),
                                 ('large.txt', '600 KB'), ('legacy.txt', 'UTF-8')]:
                item = page.locator('.fileChanges li').filter(has_text=path)
                expect(item).to_contain_text(reason)
            expect(page.locator('.fileChanges')).to_contain_text('old.py → moved.py')
            expect(page.locator('.blockHeading .blockNumber')).to_have_text(['01', '02'])
            expect(page.locator('.backgroundLabel')).to_have_text('배경 코드')
            page.close()

    def test_old_suffix_in_new_filename_is_not_a_revision(self):
        root = self.entry.parent
        (root / 'config').write_text('original\n', encoding='utf-8')
        self.git('add', 'config')
        self.git('commit', '-qm', 'original')
        self.git('rm', '-q', 'config')
        (root / 'config:old').write_text('other file\n', encoding='utf-8')
        self.git('add', 'config:old')
        self.git('commit', '-qm', 'new file')
        self.index = root / 'suffix.json'
        self.tour('map', self.index, '--repo', root, '--commit', 'HEAD')
        self.chapter['blocks'] = [['config:old:1', '기존 파일'], ['./config:old:1', '새 파일']]
        self.build()
        self.tour('read', self.index, 'config:old:1', './config:old:1')

    def test_check_identifies_wrong_figure_side(self):
        self.spec['chapters'] = [dict(self.chapter), dict(self.chapter), self.chapter]
        for field, index, actual, expected, syntax in (
            ('before', 2, '변경 후', '변경 전', 'path:old:줄'),
            ('after', 1, '변경 전', '변경 후', 'path:줄'),
        ):
            with self.subTest(field=field):
                figure = dict(before=['3개', 1], after=['5개', 2], title='변수 수')
                figure[field][1] = index
                self.chapter['figure'] = figure
                self.story.write_text(json.dumps(self.spec), encoding='utf-8')
                result = self.tour('check', self.index, self.story, check=False)
                self.assertNotEqual(result.returncode, 0)
                for detail in ('3장', f'figure.{field}', f'{index}번 블록', actual, expected, syntax):
                    self.assertIn(detail, result.stderr)

    def test_build_replaces_only_on_request_and_preserves_links(self):
        self.build()
        original = self.entry.read_bytes()
        self.spec['title'] = '수정한 제목'
        self.assertNotEqual(self.build(check=False).returncode, 0)
        self.assertEqual(self.entry.read_bytes(), original)
        self.build('--replace')
        self.assertIn('<title>수정한 제목</title>', self.entry.read_text(encoding='utf-8'))
        other = self.entry.with_name('other.html')
        self.entry.rename(other)
        updated = other.read_bytes()
        self.spec['title'] = '다른 제목'
        for link in (os.symlink, os.link):
            with self.subTest(link=link):
                link(other, self.entry)
                self.assertNotEqual(self.build('--replace', check=False).returncode, 0)
                self.assertTrue(self.entry.samefile(other))
                self.assertEqual(other.read_bytes(), updated)
                self.entry.unlink()

    def test_optional_chapter_aids_validate_evidence(self):
        self.chapter.update(examples=[dict(input='같은 입력', before=['이전', 2], after=['이후', 2])])
        result = self.build(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('1장 examples 1행.before가 2번 블록', result.stderr)
        self.chapter.pop('examples')
        self.chapter['tree'] = [dict(label='루트', children=[dict(label='항목', block=True)])]
        result = self.build(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('1장 tree에 1부터 2까지', result.stderr)
        self.chapter.pop('tree')
        self.chapter['patterns'] = [dict(label='반복', example='교체', blocks=[1, 2])] * 2
        result = self.build(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('각 블록은 한 번만', result.stderr)
        self.chapter.pop('patterns')
        self.chapter['blocks'][0][1] += '\n\n예: 명령어 한 번으로 바뀐 줄입니다.'
        self.chapter['blocks'][1][1] += '\n\n예: `x`를 읽으면 이전에는 오류가 났습니다.'
        self.build()
        result = self.tour('check', self.index, self.story, check=False)
        self.assertEqual(result.returncode, 0)
        self.assertIn('1장 1번 블록', result.stderr)
        self.assertNotIn('1장 2번 블록', result.stderr)

    def test_optional_chapter_aids_in_offline_download(self):
        self.add_tests(2)
        self.chapter.pop('figure')
        self.chapter.update(
            cue='변수 추가',
            examples=[dict(input='변수 조회', before=['조회 실패', 1], after=['`x` 반환', 2])],
            tree=[dict(label='루트', children=[dict(label='새 변수', block=2)])],
            patterns=[dict(label='검증 반복', example='같은 값 범위 검사', blocks=[3, 4])],
        )
        self.chapter['blocks'][0].append('이전 흐름도 문구')
        self.chapter['blocks'] += [['test_example.py:1', '첫 검증'], ['test_example.py:2', '둘째 검증'],
                                   ['background.py:1', '기존 설정']]
        self.build()
        saved = self.entry.with_name('saved.html')
        with studio.FeedbackStudioTests().chrome() as (browser, expect):
            page = browser.new_page(offline=True, viewport={'width': 375, 'height': 760})
            page.goto(self.entry.as_uri())
            with page.expect_download() as download:
                page.locator('.fs-controls [data-ht-download]').click()
            download.value.save_as(saved)
            page.goto(saved.as_uri())
            page.set_default_timeout(4500)
            expect(page.locator('.walkTitle .cueBadge')).to_have_text('변수 추가')
            self.assertEqual(page.locator('.pathway,.sequence,.walkChart').count(), 0)
            self.assertNotIn('이전 흐름도 문구', page.locator('#reader').inner_text())
            expect(page.locator('.patternSummary')).to_be_hidden()
            page.get_by_role('button', name='x 반환 · 02번 블록으로 이동').click()
            expect(page.locator('[data-feedback-location="read-1-2"]')).to_be_focused()
            page.get_by_role('button', name='새 변수 · 02번 블록으로 이동').click()
            expect(page.locator('.evidenceTree .blockNumber')).to_have_text('변경 · 02')
            page.locator('#options summary').click()
            page.locator('#ignoreTests').uncheck()
            page.locator('#options summary').click()
            expect(page.locator('.patternSummary')).to_contain_text('핵심 1개 · 반복 변경만 1개')
            expect(page.locator('.patternSummary')).to_contain_text('검증 반복 · 1개 파일 · 2개 블록')
            expect(page.locator('[data-feedback-location="read-1-3"]')).to_be_hidden()
            page.get_by_role('button', name='파일로 이동').click()
            expect(page.locator('.shortcuts button .blockNumber')).to_have_text(['01 · 02', '03 · 04', '05'])
            page.locator('.shortcuts button').filter(has_text='test_example.py').click()
            expect(page.locator('[data-feedback-location="read-1-3"]')).to_be_focused()
            expect(page.locator('[data-feedback-location="read-1-4"]')).to_be_hidden()
            page.locator('.patternBlock > summary').last.click()
            expect(page.locator('[data-feedback-location="read-1-4"]')).to_be_visible()
            page.locator('.walkTitle').click()
            expect(page.locator('.walk > summary .cueBadge')).to_be_visible()

    def test_test_only_tour_uses_view_settings(self):
        self.add_tests(2, tests_only=True)
        self.chapter.pop('figure')
        self.chapter['blocks'] = [['test_example.py:1', '첫 줄'], ['test_example.py:2', '둘째 줄']]
        self.build()
        with studio.FeedbackStudioTests().chrome() as (browser, expect):
            page = browser.new_page(offline=True, viewport={'width': 375, 'height': 760})
            page.goto(self.entry.as_uri())
            expect(page.locator('#emptyFilter')).to_be_visible()
            self.assertEqual(page.locator('.lead button').count(), 0)
            page.get_by_label('보기 설정').click()
            hide = page.get_by_label('테스트 파일 숨기기')
            hide.uncheck()
            expect(page.locator('#emptyFilter')).to_be_hidden()
            expect(page.locator('.sourceBlock:visible')).to_have_count(2)
            hide.check()
            expect(page.locator('.walk')).to_be_hidden()
            hide.uncheck()
            page.get_by_label('보기 설정').click()
            page.get_by_role('button', name='파일로 이동').press('Enter')
            page.locator('.shortcuts button').press('Enter')
            expect(page.locator('[data-feedback-location="read-1-1"]')).to_be_focused()
            page.close()

    def test_progress_theme_and_feedback_return_after_reload(self):
        self.add_tests(384)
        self.spec['chapters'].append(dict(title='검증', text='모든 값을 확인합니다.',
                                         blocks=[['test_example.py:1-384', '음수가 아닌지 확인합니다.']]))
        self.build()
        with studio.FeedbackStudioTests().chrome() as (browser, expect):
            page = browser.new_page(offline=True, color_scheme='light')
            page.set_default_timeout(4000)
            page.goto(self.entry.as_uri())
            page.locator('#storyboard .point').first.click()
            self.assertEqual(page.url, self.entry.as_uri())
            page.locator('.fs-theme').click()
            expect(page.locator('html')).to_have_attribute('data-theme', 'dark')
            first = page.locator('.walk').first
            done = first.locator('[data-check]')
            page.locator('#options summary').click()
            page.locator('#ignoreTests').uncheck()
            page.locator('#options summary').click()
            done.check()
            expect(page.locator('.walk').last).to_have_attribute('open', '')
            expect(first).not_to_have_attribute('open', '')
            page.reload()
            expect(page.locator('html')).to_have_attribute('data-theme', 'dark')
            expect(done).to_be_checked()
            expect(first).not_to_have_attribute('open', '')
            first.locator(':scope > summary').click()
            expect(done).to_be_checked()

            page.locator('#options summary').click()
            page.locator('#ignoreTests').uncheck()
            page.locator('#unified').click()
            page.locator('#options summary').click()
            snippet = page.locator('#snippet-read-2-1')
            snippet.scroll_into_view_if_needed()
            snippet.locator('.batch').last.evaluate("el => el.scrollIntoView({block: 'end'})")
            line = page.locator('#snippet-read-2-1-new-384')
            line.scroll_into_view_if_needed()
            line.evaluate("""el => {
                const range = document.createRange();
                range.selectNodeContents(el);
                getSelection().removeAllRanges();
                getSelection().addRange(range);
            }""")
            page.locator('.fs-float').click()
            page.locator('.fs-dialog textarea').fill('마지막 줄입니다.')
            page.locator('.fs-dialog button[type=submit]').click()
            expect(page.locator('.fs-toast')).to_be_visible()
            page.reload()
            expect(page.locator('#ignoreTests')).to_be_checked()
            page.locator('.fs-tray-btn').click()
            page.locator('.fs-where').click()
            expect(page.locator('#ignoreTests')).not_to_be_checked()
            expect(page.locator('#snippet-read-2-1')).to_have_attribute('data-feedback-view', 'compact-diff')
            expect(line).to_be_in_viewport()
            expect(line).to_have_text('assert 384 >= 0')
            page.close()

    def test_split_highlights_and_reader_survive_download(self):
        self.spec['overview'] = '변수 `x`와 `<y>&`를 추가합니다. <b>설명</b> 백틱은 `입니다.'
        self.build()
        html = self.entry.read_text(encoding='utf-8')
        fallback = html.split('<article id="fallback"')[1].split('</article>')[0]
        self.assertIn('<p>변수 <code>x</code>와 <code>&lt;y&gt;&amp;</code>를 추가합니다. '
                      '&lt;b&gt;설명&lt;/b&gt; 백틱은 `입니다.</p>', fallback)
        entry, note = self.entry, self.note
        root = entry.parent
        saved = root / 'saved.html'
        with studio.FeedbackStudioTests().chrome() as (browser, expect):
            page = browser.new_page(offline=True, viewport={'width': 1280, 'height': 800})
            page.set_default_timeout(4000)
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            for path in (entry, saved):
                page.goto(path.as_uri())
                expect(page.locator('#overview')).to_be_visible()
                expect(page.locator('#summary code')).to_have_text(['x', '<y>&'])
                expect(page.locator('#summary')).to_have_text('변수 x와 <y>&를 추가합니다. <b>설명</b> 백틱은 `입니다.')
                self.assertEqual(page.locator('.fs-tray-btn').count(), int(path == entry))
                self.assertEqual(page.locator('body > header, [data-tk-topbar]').count(), 0)
                self.assertEqual(page.locator('#overview').bounding_box()['height'], 800)
                expect(page.locator('.fs-top')).to_be_hidden()
                page.set_viewport_size({'width': 1280, 'height': 350})
                page.keyboard.press('End')
                page.wait_for_function("document.querySelector('#overview').scrollTop > 0", timeout=1500)
                page.keyboard.press('Home')
                page.wait_for_function("document.querySelector('#overview').scrollTop === 0", timeout=1500)
                page.set_viewport_size({'width': 1280, 'height': 800})
                old = page.locator('[data-feedback-location="read-1-1"]')
                expect(old.locator('.blockNumber')).to_have_text('01')
                expect(old.locator('.backgroundLabel')).to_have_text('배경 코드')
                expect(old.locator('.blockSummary')).to_have_text(note.split('\n')[0])
                expect(old.locator('.blockNote')).to_have_text(note.split('\n')[-1])
                self.assertEqual(old.locator('.focus:first-child').count(), 3)
                self.assertEqual(old.locator('.focusStart').count(), 2)
                self.assertEqual(old.locator('.focusEnd').count(), 2)
                self.assertEqual(old.locator('.emptyCell.focus,.focus:last-child').count(), 0)
                self.assertEqual(old.locator('.focusStart').first.evaluate(
                    "n => getComputedStyle(n, '::after').borderTopWidth"), '2px')
                self.assertEqual(page.locator('.add.focus').count(), 2)
                page.locator('#options summary').click()
                self.assertEqual(page.locator('#options input:checked').count(), 3)
                page.locator('#unified').click()
                self.assertEqual(page.locator('.splitLine').count(), 0)
                self.assertEqual(old.locator('.focus').count(), 3)
                page.locator('#split').click()
                page.locator('#options summary').click()
                page.set_viewport_size({'width': 320, 'height': 700})
                self.assertTrue(page.locator('#readerTools').evaluate(
                    "n => n.getBoundingClientRect().right < document.querySelector('.fs-controls').getBoundingClientRect().left"))
                page.set_viewport_size({'width': 1280, 'height': 800})
                with page.expect_download() as download:
                    page.locator('.fs-controls [data-ht-download]').click()
                if path == entry:
                    download.value.save_as(saved)
                    self.assertNotIn(str(root), saved.read_text(encoding='utf-8'))
                else:
                    self.assertTrue(download.value.path().read_bytes() == saved.read_bytes())
            self.assertEqual(errors, [])
            page.close()


if __name__ == '__main__':
    unittest.main()
