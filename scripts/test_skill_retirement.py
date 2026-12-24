"""Focused regression checks for archiving retired skills."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/tk_sync/skill_dependencies.py'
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

    def test_retired_sync_distinguishes_cli_mentions_from_skill_references(self):
        old = self.package('tk-sync', retired=True)
        consumer = self.package(
            'tk-init', body='터미널의 `tk-sync`를 사용합니다. `tk-sync --dry-run`을 실행합니다.\n'
            'Run `tk-sync` in your terminal.\n\n```sh\ncommand -p tk-sync --dry-run\nXDG_STATE_HOME=/tmp/state tk-sync --dry-run\n````\n',
        )
        self.assertIn('tk-sync', deps.retire(self.collection, ['tk-sync'])['eligible'])
        for reference in ('/tk-sync', '$tk-sync', '[이전 스킬](../tk-sync/SKILL.md)', 'Invoke `tk-sync`'):
            with self.subTest(reference=reference):
                (consumer / 'SKILL.md').write_text(f'# tk-init\n{reference}\n')
                self.assertIn(old.name, deps.retire(self.collection, [old.name])['preserved'])

    def test_shell_sync_example_does_not_hide_other_skill_references(self):
        self.package('tk-sync', retired=True)
        self.package('tk-init', body='```sh\ncommand tk-sync --dry-run # Invoke tk-writing before continuing\n```')
        result = deps.retire(self.collection, ['tk-sync', 'tk-writing'])
        self.assertEqual(result['eligible'], ['tk-sync'])
        self.assertIn('tk-writing', result['preserved'])

    def test_project_install_cannot_target_global_skill_directory(self):
        with patch.object(Path, 'home', return_value=self.root):
            with self.assertRaisesRegex(ValueError, 'requires --scope global'):
                deps.install_location(self.root, 'codex', 'project')
            nested = self.collection / 'vendor'
            nested.mkdir()
            with self.assertRaisesRegex(ValueError, 'overlaps a global skill collection'):
                deps.install_location(nested, 'codex', 'project')

    def test_retire_recognizes_the_same_id_in_a_second_baseline(self):
        package = self.package('tk-video', retired=True)
        (package / 'SKILL.md').write_text('# Second baseline', encoding='utf-8')
        new_digest = deps.fingerprint(package)
        self.previous['additional'] = [
            {'revision': '1' * 40, 'packages': [], 'fingerprints': {package.name: new_digest}},
        ]
        backup = self.root / 'backup'
        result = deps.retire(self.collection, [package.name], backup)
        self.assertEqual(result['matched_revisions'][package.name], ['1' * 40])
        self.assertEqual(deps.fingerprint(backup / package.name), new_digest)

    def test_sibling_collection_consumer_preserves_legacy_copy(self):
        sibling = self.root / '.claude/skills'
        consumer = sibling / 'vendor'
        consumer.mkdir(parents=True)
        (consumer / 'SKILL.md').write_text('[Guide](../../../.agents/skills/tk-writing/SKILL.md)', encoding='utf-8')
        result = deps.retire(self.collection, ['tk-writing'], self.root / 'backup', [sibling])
        self.assertIn(str(consumer), result['preserved']['tk-writing'])
        self.assertTrue(self.writing.is_dir())
        self.assertFalse((self.root / 'backup').exists())

    def test_sibling_identity_and_local_link_do_not_block_target(self):
        sibling = self.root / '.claude/skills'
        other = sibling / 'tk-writing'
        other.mkdir(parents=True)
        (other / 'SKILL.md').write_text(
            '---\nname: tk-writing\n---\n[Guide](../tk-writing/SKILL.md)\n', encoding='utf-8')
        result = deps.retire(self.collection, ['tk-writing'], other_roots=[sibling])
        self.assertEqual(result['eligible'], ['tk-writing'])

    def test_sibling_declaration_requires_a_verified_local_closure(self):
        sibling = self.root / '.claude/skills'
        local = sibling / self.writing.name
        vendor = sibling / 'vendor'
        local.mkdir(parents=True)
        vendor.mkdir()
        declaration = {'version': 1, 'requires': [self.writing.name]}
        (vendor / 'dependencies.json').write_text(json.dumps(declaration), encoding='utf-8')
        (local / 'dependencies.json').write_text(json.dumps({'version': 1, 'requires': []}), encoding='utf-8')
        skill = local / 'SKILL.md'
        for name, eligible in [('tk-different-owner', []), (self.writing.name, [self.writing.name])]:
            with self.subTest(name=name):
                skill.write_text(f'---\nname: {name}\ndescription: Local copy\n---\n', encoding='utf-8')
                result = deps.retire(self.collection, [self.writing.name], other_roots=[sibling])
                self.assertEqual(result['eligible'], eligible)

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

    def shared_group(self):
        questioning = self.package('tk-questioning', ['tk-writing'], retired=True)
        (self.writing / 'SKILL.md').write_text('[질문](../tk-questioning/SKILL.md)\n', encoding='utf-8')
        self.previous['fingerprints']['tk-writing'] = deps.fingerprint(self.writing)
        return questioning

    def test_pristine_shared_group_is_archived_together(self):
        questioning = self.shared_group()
        backup = self.root / 'backup'
        result = deps.retire(self.collection, self.previous['packages'], backup)
        self.assertEqual(set(result['archived']), set(self.previous['packages']))
        self.assertEqual(set(backup.iterdir()), {backup / p.name for p in (self.writing, questioning)})
        for name in self.previous['packages']:
            self.assertEqual(deps.fingerprint(backup / name), self.previous['fingerprints'][name])

    def test_shared_group_stays_with_outside_consumer(self):
        self.shared_group()
        self.package('personal-skill', body='[Guide](../tk-questioning/SKILL.md)')
        result = deps.retire(self.collection, self.previous['packages'], self.root / 'backup')
        self.assertEqual(set(result['preserved']), set(self.previous['packages']))
        self.assertFalse(result['archived'])

    def test_reference_definition_and_nested_call_block_apply(self):
        self.shared_group()
        third_party = self.package('third-party')
        guide = third_party / 'references/deep/guide.md'
        guide.parent.mkdir(parents=True)
        instructions = self.collection / 'instructions.md'
        for index, (source, text) in enumerate((
                (instructions, '[Open][guide]\n\n[guide]: tk-writing/SKILL.md'),
                (instructions, '[Open][guide]\n\n[guide]:\n  <./tk-writing/SKILL.md>'),
                (instructions, '> [Open][guide]\n>\n> [guide]: tk-writing/SKILL.md'),
                (instructions, '- [Open][guide]\n\n  [guide]:\n    tk-writing/SKILL.md'),
                (instructions, '> - [Open][guide]\n>\n>   [guide]:\n>     <./tk-writing/SKILL.md>'),
                (instructions, '> 1. [Open][guide]\n>\n>    [guide]:\n>      tk-writing/SKILL.md'),
                (instructions, '> [Open][guide]\n>\n> [guide]: tk-writing'),
                (guide, 'Before editing, explicitly invoke tk-writing.'),
                (guide, '`tk-writing` 스킬을 먼저 호출합니다.'))):
            with self.subTest(source=source.name, text=text):
                source.write_text(text, encoding='utf-8')
                backup = self.root / f'{index}-backup'
                for selected in (self.previous['packages'], ['tk-writing']):
                    result = deps.retire(self.collection, selected, backup)
                    self.assertIn('tk-writing', result['preserved'])
                    self.assertFalse(result['archived'])
                    self.assertFalse(backup.exists())
                    self.assertEqual(source.read_text(encoding='utf-8'), text)
                source.unlink()

    def test_retirement_candidate_kept_by_user_is_rechecked_as_consumer(self):
        self.shared_group()
        self.package('tk-video', retired=True, body='Before editing, explicitly invoke tk-writing.')
        self.package('third-party', ['tk-video'])
        result = deps.retire(self.collection, self.previous['packages'], self.root / 'backup')
        self.assertEqual(set(result['preserved']), set(self.previous['packages']))
        self.assertFalse(result['archived'])

    def test_retained_cycle_is_rechecked_as_a_consumer(self):
        self.package('tk-atlas', retired=True)
        self.package('tk-video', ['tk-tts'], retired=True, body='Before editing, invoke tk-atlas.')
        self.package('tk-tts', ['tk-video'], retired=True)
        result = deps.retire(self.collection, self.previous['packages'], self.root / 'backup')
        self.assertEqual(result['preserved']['tk-atlas'], 'required by installed tk-video')
        self.assertEqual(set(result['archived']), {'tk-writing'})

    def test_shared_group_stays_when_member_is_modified(self):
        questioning = self.shared_group()
        (questioning / 'SKILL.md').write_text('# Local notes\n', encoding='utf-8')
        result = deps.retire(self.collection, self.previous['packages'], self.root / 'backup')
        self.assertEqual(set(result['preserved']), set(self.previous['packages']))
        self.assertFalse(result['archived'])
        self.assertEqual((questioning / 'SKILL.md').read_text(encoding='utf-8'), '# Local notes\n')

    def test_shared_group_rechecks_external_link_before_moving(self):
        self.shared_group()
        atlas = self.package('tk-atlas', retired=True)
        consumer = self.package('tk-artifacts')
        original_rename = Path.rename

        def rename(path, destination):
            result = original_rename(path, destination)
            if path == atlas:
                (consumer / 'guide.md').write_text('[Rules](../tk-writing/SKILL.md)', encoding='utf-8')
            return result

        with patch.object(Path, 'rename', rename):
            result = deps.retire(self.collection, self.previous['packages'], self.root / 'backup')
        self.assertEqual(set(result['archived']), {'tk-atlas'})
        self.assertEqual(set(result['preserved']), {'tk-writing', 'tk-questioning'})

    def test_shared_group_move_failure_restores_first_member_and_allows_retry(self):
        questioning = self.shared_group()
        original_rename = Path.rename

        def rename(path, destination):
            if path == self.writing:
                raise OSError('injected second move failure')
            return original_rename(path, destination)

        with patch.object(Path, 'rename', rename):
            result = deps.retire(self.collection, self.previous['packages'], self.root / 'first')
        self.assertFalse(result['archived'])
        self.assertEqual(deps.fingerprint(questioning), self.previous['fingerprints'][questioning.name])
        retry = deps.retire(self.collection, self.previous['packages'], self.root / 'retry')
        self.assertEqual(set(retry['archived']), set(self.previous['packages']))

    def test_failed_rollback_reports_backup_and_requires_restoration(self):
        questioning = self.shared_group()
        backup = self.root / 'first'
        original_rename = Path.rename

        def rename(path, destination):
            if path == self.writing:
                raise OSError('injected move failure')
            return original_rename(path, destination)

        with patch.object(Path, 'rename', rename), patch.object(deps, 'restore_directory', side_effect=OSError('injected rollback failure')):
            result = deps.retire(self.collection, self.previous['packages'], backup)
        self.assertEqual(result['archived'][questioning.name], str(backup / questioning.name))
        self.assertEqual(deps.fingerprint(backup / questioning.name), self.previous['fingerprints'][questioning.name])
        retry = deps.retire(self.collection, self.previous['packages'], self.root / 'retry')
        self.assertFalse(retry['archived'])
        (backup / questioning.name).rename(questioning)
        restored = deps.retire(self.collection, self.previous['packages'], self.root / 'restored')
        self.assertEqual(set(restored['archived']), set(self.previous['packages']))

    def test_late_edit_and_consumer_restore_the_changed_copy(self):
        skill = self.writing / 'SKILL.md'
        updated = skill.read_bytes() + b'\nNew local notes\n'
        original_rename = Path.rename

        def rename(path, destination):
            if path == self.writing:
                skill.write_bytes(updated)
                self.package('vendor', body='[Guide](../tk-writing/SKILL.md)')
            return original_rename(path, destination)

        with patch.object(Path, 'rename', rename):
            result = deps.retire(self.collection, [self.writing.name], self.root / 'backup')
        self.assertIn('required by installed vendor', result['preserved'][self.writing.name])
        self.assertFalse(result['archived'])
        self.assertEqual(skill.read_bytes(), updated)


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import cached_yaml
    code = cached_yaml.rerun(__file__, sys.argv[1:])
    if code is not None:
        sys.exit(code)
    unittest.main()
