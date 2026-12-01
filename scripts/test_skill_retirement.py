"""Focused regression checks for archiving retired skills."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / 'skills/tk-setup-skills/scripts/skill_dependencies.py'
SPEC = importlib.util.spec_from_file_location('tigerkit_dependencies', SCRIPT)
deps = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(deps)


class RetirementTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.collection = self.root / '.agents/skills'
        self.collection.mkdir(parents=True)
        self.previous = {'revision': '0' * 40, 'packages': [], 'fingerprints': {}}
        patcher = patch.object(deps, 'previous_release', return_value=self.previous)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.writing = self.package('tk-writing', retired=True)

    def package(self, name, requires=(), *, retired=False, body=''):
        package = self.collection / name
        package.mkdir(parents=True)
        (package / 'SKILL.md').write_text(f'# {name}\n{body}', encoding='utf-8')
        (package / 'dependencies.json').write_text(
            json.dumps({'version': 1, 'requires': list(requires)}), encoding='utf-8')
        if retired:
            self.previous['packages'].append(name)
            self.previous['fingerprints'][name] = deps.fingerprint(package)
        return package

    def test_modified_current_skill_link_and_user_files_are_preserved(self):
        consumer = self.package('tk-artifacts')
        (consumer / 'guide.md').write_text('[Local](.agents/skills/tk-writing/SKILL.md)', encoding='utf-8')
        before = deps.fingerprint(consumer)
        backup = self.root / 'backup'
        result = deps.retire(self.collection, ['tk-writing'], backup)
        self.assertIn('tk-writing', result['preserved'])
        self.assertFalse(backup.exists())
        self.assertTrue((self.writing / 'SKILL.md').is_file())
        self.assertEqual(deps.fingerprint(consumer), before)

    def test_root_metadata_does_not_block_retirement(self):
        metadata = self.collection / '.DS_Store'
        metadata.write_bytes(b'\x00\xff')
        result = deps.retire(self.collection, ['tk-writing'], self.root / 'backup')
        self.assertIn('tk-writing', result['archived'])
        self.assertEqual(metadata.read_bytes(), b'\x00\xff')

    def test_unreadable_consumer_is_reported_and_preserved(self):
        consumer = self.package('personal-skill')
        (consumer / 'guide.md').write_bytes(b'\xff')
        self.package('tk-artifacts', ['tk-writing'])
        result = deps.retire(self.collection, ['tk-writing'], self.root / 'backup')
        self.assertIn('cannot verify references of personal-skill', result['preserved']['tk-writing'])
        self.assertTrue(self.writing.is_dir())

    def test_user_link_and_third_party_indirect_dependency(self):
        personal = self.package('personal-skill', body='[Writing](../tk-writing/SKILL.md)')
        direct = deps.retire(self.collection, ['tk-writing'])
        self.assertEqual(direct['preserved']['tk-writing'], 'required by installed personal-skill')
        (personal / 'SKILL.md').write_text('# Personal\n', encoding='utf-8')

        video = self.package('tk-video', ['tk-writing'], retired=True)
        self.package('third-party/nested-skill', ['tk-video'])
        result = deps.retire(self.collection, ['tk-writing', 'tk-video'], self.root / 'backup')
        self.assertEqual(result['preserved']['tk-video'], 'required by installed third-party')
        self.assertEqual(result['preserved']['tk-writing'], 'required by installed tk-video')
        self.assertTrue(video.is_dir() and self.writing.is_dir())

    def test_move_failure_keeps_remaining_dependencies_and_can_retry(self):
        video = self.package('tk-video', ['tk-writing'], retired=True)
        tts = self.package('tk-tts', ['tk-video'], retired=True)
        original_rename = Path.rename

        def rename(path, destination):
            if path == video:
                raise OSError('injected move failure')
            return original_rename(path, destination)

        selected = ['tk-writing', 'tk-video', 'tk-tts']
        with patch.object(Path, 'rename', rename):
            result = deps.retire(self.collection, selected, self.root / 'first')
        self.assertIn('tk-tts', result['archived'])
        self.assertIn('tk-video', result['preserved'])
        self.assertIn('tk-writing', result['preserved'])
        self.assertTrue(video.is_dir() and self.writing.is_dir())
        self.assertFalse(tts.exists())
        retry = deps.retire(self.collection, list(reversed(selected)), self.root / 'retry')
        self.assertEqual(set(result['archived']) | set(retry['archived']), set(selected))
        for name in selected:
            archived = result['archived'].get(name) or retry['archived'][name]
            self.assertEqual(deps.fingerprint(Path(archived)), self.previous['fingerprints'][name])

    def test_cycle_and_its_dependency_stay_installed(self):
        self.package('tk-video', ['tk-tts', 'tk-writing'], retired=True)
        self.package('tk-tts', ['tk-video'], retired=True)
        self.package('tk-atlas', retired=True)
        result = deps.retire(self.collection, self.previous['packages'], self.root / 'backup')
        self.assertEqual(set(result['archived']), {'tk-atlas'})
        self.assertEqual(set(result['preserved']), {'tk-video', 'tk-tts', 'tk-writing'})
        self.assertTrue(self.writing.is_dir())


if __name__ == '__main__':
    unittest.main()
