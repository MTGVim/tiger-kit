"""Build from Git and exercise the actual offline download in Chromium."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

TOUR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOUR.parent / 'tk-explain/references/html/scripts'))
import test_feedback_studio as studio


class SavedTour(unittest.TestCase):
    def test_split_highlights_and_reader_survive_download(self):
        with TemporaryDirectory() as tmp, studio.FeedbackStudioTests().chrome() as (browser, expect):
            root = Path(tmp).resolve()

            def git(*args):
                subprocess.run(['git', '-C', root, '-c', 'user.name=Fixture', '-c',
                                'user.email=fixture@example.org', *args], check=True)

            def tour(*args):
                subprocess.run([sys.executable, '-B', TOUR / 'scripts/tour.py', *args], check=True)

            git('init', '-q')
            code = root / 'example.py'
            code.write_text('a = 1\nb = 2\nc = 3\n', encoding='utf-8')
            git('add', code.name)
            git('commit', '-qm', 'before')
            code.write_text('a = 1\nx = 4\ny = 5\nb = 2\nc = 3\n', encoding='utf-8')
            git('commit', '-qam', 'after')
            index, story, entry, saved = (root / n for n in ('map.json', 'story.json', 'tour.html', 'saved.html'))
            tour('map', index, '--repo', root, '--commit', 'HEAD')
            note = '두 줄을 추가했습니다. 기존 값은 유지했습니다.\n\n첫 줄과 둘째 줄 사이에 변수를 정의했습니다.'
            story.write_text(json.dumps(dict(title='변수 정의', chapters=[
                dict(title='선언 순서', text='변수 두 개를 추가했습니다.',
                     blocks=[['example.py:old:1-3', note], ['example.py:2-3', note]])])), encoding='utf-8')
            tour('build', index, story, entry)
            page = browser.new_page(offline=True, viewport={'width': 1280, 'height': 800})
            page.set_default_timeout(4000)
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            for path in (entry, saved):
                page.goto(path.as_uri())
                expect(page.locator('#overview')).to_be_visible()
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
                expect(old.locator('.loc')).to_have_text('변경 전 1–3행')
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
