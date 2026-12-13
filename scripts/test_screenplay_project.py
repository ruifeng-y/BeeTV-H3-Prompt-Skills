#!/usr/bin/env python3
"""Meaningful regressions for independent phase-one screenplay records."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import screenplay_project as screenplay


class ScreenplayTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / 'original.txt'
        self.raw = b'\xef\xbb\xbf' + '林清雪说：“别走。”\r\n门被推开。\r\n李倩看向门口。'.encode('utf-8')
        self.source.write_bytes(self.raw)
        self.text = self.raw.decode('utf-8')
        self.path = self.root / 'play.json'
        screenplay.init_project(self.path, self.source, '示例', 'steady', 'performance')

    def unit(self, uid, text, channel='visual', owner=None, locked=False, epistemic='fact'):
        start = self.text.index(text)
        return {'id': uid, 'start': start, 'end': start + len(text), 'text': text,
                'kind': 'dialogue' if channel == 'spoken' else 'event', 'channel': channel,
                'owner': owner, 'epistemic': epistemic, 'required': True, 'locked': locked}

    def scene(self, sid, text, unit, episode='第01集'):
        return {'id': sid, 'episode': episode, 'heading': '宿舍·夜', 'text': text,
                'entry_state': '人物在原位置', 'exit_state': '承接正文结果',
                'links': [{'unit_id': unit['id'], 'start': 0, 'end': len(text),
                           'owner': unit['owner'], 'channel': unit['channel'],
                           'epistemic': unit['epistemic'], 'method': 'verbatim'}]}

    def patch(self, **changes):
        data = screenplay.read_json(self.path)
        return {'base_revision': data['revision'], 'base_hash': screenplay.digest(data),
                'reason': '依据原文补充当前场次', **changes}

    def populate(self):
        u1 = self.unit('U1', '别走。', 'spoken', '林清雪', True)
        u2 = self.unit('U2', '门被推开。')
        u3 = self.unit('U3', '李倩看向门口。')
        scenes = [self.scene('SC-a', u1['text'], u1), self.scene('SC-b', u2['text'], u2),
                  self.scene('SC-c', u3['text'], u3, '第02集')]
        screenplay.revise_project(self.path, self.patch(append_units=[u1, u2, u3], upsert_scenes=scenes,
                                                       scene_order=['SC-a', 'SC-b', 'SC-c']))
        return screenplay.read_json(self.path)

    def codes(self, data, strict=False):
        return {i['code'] for i in screenplay.validate(data, self.root, strict)['issues']}

    def test_original_bytes_and_offsets_are_preserved(self):
        data = self.populate()
        self.assertTrue(screenplay.validate(data, self.root, True)['ok'])
        self.assertEqual(self.source.read_bytes(), self.raw)
        self.assertEqual(screenplay.source_file(data, self.root).read_bytes(), self.raw)
        self.assertEqual(data['source_units'][1]['start'], self.text.index('门被推开。'))
        with self.assertRaises(ValueError):
            screenplay.init_project(self.path, self.source, '不能覆盖')
        self.assertEqual(self.source.read_bytes(), self.raw)

    def test_profile_is_not_permission(self):
        other = self.root / 'other.json'
        screenplay.init_project(other, self.source, '另一版', profile='performance')
        self.assertEqual(screenplay.read_json(other)['settings']['adaptation_level'], 'locked')

    def test_draft_missing_coverage_blocks_strict_and_freeze(self):
        unit = self.unit('U1', '别走。', 'spoken', '林清雪', True)
        unit['required'] = False  # locked must still be covered
        screenplay.revise_project(self.path, self.patch(append_units=[unit]))
        data = screenplay.read_json(self.path)
        self.assertTrue(screenplay.validate(data, self.root)['ok'])
        self.assertFalse(screenplay.validate(data, self.root, True)['ok'])
        self.assertIn('unmapped_unit', self.codes(data, True))
        with self.assertRaises(ValueError):
            screenplay.freeze_project(self.path, data['revision'], screenplay.digest(data), '用户确认', '原文核对', True)

    def test_scene_ids_survive_inserting_a_scene(self):
        data = self.populate()
        before = copy.deepcopy(data['scenes'])
        extra = {'id': 'SC-new', 'episode': '第01集', 'heading': '同地·连续',
                 'text': '原文允许的连续动作衔接。', 'entry_state': '接 SC-a',
                 'exit_state': '接 SC-b', 'links': []}
        screenplay.revise_project(self.path, self.patch(upsert_scenes=[extra], scene_order=['SC-a', 'SC-new', 'SC-b', 'SC-c']))
        after = screenplay.read_json(self.path)
        self.assertEqual([s for s in after['scenes'] if s['id'] != 'SC-new'], before)
        self.assertEqual(after['scene_order'][2], 'SC-b')

    def test_reordering_content_requires_explicit_structural_permission(self):
        data = self.populate()
        changed = copy.deepcopy(data)
        changed['scene_order'] = ['SC-c', 'SC-a', 'SC-b']
        self.assertIn('source_order', self.codes(changed))
        changed['settings']['adaptation_level'] = 'structural'
        self.assertIn('source_order', self.codes(changed))
        changed['settings']['allow_order_change'] = True
        self.assertIn('order_permission', self.codes(changed))
        changed['settings']['authorization'] = '用户明确允许按此顺序调整信息揭示'
        self.assertTrue(screenplay.validate(changed, self.root, True)['ok'])

    def test_duplicate_ids_and_invalid_order_rejected(self):
        data = self.populate()
        for field, code in [('scenes', 'duplicate_scene_id'), ('source_units', 'duplicate_unit_id')]:
            bad = copy.deepcopy(data)
            bad[field].append(copy.deepcopy(bad[field][0]))
            self.assertIn(code, self.codes(bad))
        bad = copy.deepcopy(data)
        bad['scene_order'] = ['SC-a', 'SC-a', 'missing']
        self.assertIn('duplicate_scene_order', self.codes(bad))
        self.assertIn('scene_order_refs', self.codes(bad))

    def test_bad_source_target_and_unknown_mapping(self):
        data = self.populate()
        bad = copy.deepcopy(data)
        bad['source_units'][0]['start'] += 1
        self.assertIn('source_text', self.codes(bad))
        bad = copy.deepcopy(data)
        bad['scenes'][0]['links'][0]['end'] = 10000
        self.assertIn('destination_span', self.codes(bad))
        bad = copy.deepcopy(data)
        bad['scenes'][0]['links'][0]['unit_id'] = 'absent'
        self.assertIn('unknown_unit', self.codes(bad))

    def test_locked_sentence_drift_and_duplicate_playback(self):
        data = self.populate()
        bad = copy.deepcopy(data)
        bad['scenes'][0]['text'] = '快走。'
        self.assertIn('locked_text', self.codes(bad))
        bad = copy.deepcopy(data)
        link = copy.deepcopy(bad['scenes'][0]['links'][0])
        bad['scenes'][0]['links'].append(link)
        self.assertIn('duplicate_mapping', self.codes(bad))
        bad['scenes'][0]['text'] += '别走。'
        bad['scenes'][0]['links'][1].update(start=3, end=6)
        self.assertIn('locked_text', self.codes(bad))

    def test_owner_channel_and_knowledge_metadata_drift(self):
        data = self.populate()
        for field, value in [('owner', '李倩'), ('channel', 'inner_voice'), ('epistemic', 'reported')]:
            bad = copy.deepcopy(data)
            bad['scenes'][0]['links'][0][field] = value
            self.assertIn(field + '_drift', self.codes(bad))

    def test_stale_patch_and_source_unit_mutation_are_rejected(self):
        data = self.populate()
        old_patch = self.patch()
        edited = copy.deepcopy(data['scenes'][1])
        edited['exit_state'] = '门保持打开'
        screenplay.revise_project(self.path, self.patch(upsert_scenes=[edited]))
        with self.assertRaisesRegex(ValueError, 'stale_revision'):
            screenplay.revise_project(self.path, {**old_patch, 'upsert_scenes': [edited]})
        with self.assertRaises(ValueError):
            screenplay.revise_project(self.path, self.patch(source_units=[]))
        self.assertEqual(len(list((self.root / 'play.history').glob('*.json'))), 2)

    def test_immutable_snapshot_changes_are_detected(self):
        data = self.populate()
        screenplay.source_file(data, self.root).write_bytes(self.raw + '新增'.encode())
        self.assertIn('source_changed', self.codes(data))
        with self.assertRaises(ValueError):
            screenplay.revise_project(self.path, self.patch(append_units=[]))
        self.assertEqual(self.source.read_bytes(), self.raw)

    def test_freeze_reopen_invalidates_confirmation_preserves_other_scenes(self):
        data = self.populate()
        with self.assertRaises(ValueError):
            screenplay.freeze_project(self.path, data['revision'], screenplay.digest(data), '用户确认', '完成核对')
        screenplay.freeze_project(self.path, data['revision'], screenplay.digest(data), '用户已回复确认', '已对照本次全部原文核对', True)
        frozen = screenplay.read_json(self.path)
        changed = copy.deepcopy(frozen['scenes'][1])
        changed['exit_state'] = '门在身后打开'
        patch = self.patch(upsert_scenes=[changed])
        with self.assertRaises(ValueError):
            screenplay.revise_project(self.path, patch)
        result = screenplay.revise_project(self.path, patch, reopen=True)
        after = screenplay.read_json(self.path)
        self.assertTrue(result['confirmation_invalidated'])
        self.assertEqual(result['affected_scene_ids'], ['SC-b'])
        self.assertIsNone(after['confirmation'])
        self.assertEqual(after['scenes'][0], frozen['scenes'][0])
        self.assertEqual(after['scenes'][2], frozen['scenes'][2])

    def test_context_is_scoped_and_includes_neighbors_and_global_locks(self):
        data = self.populate()
        context = screenplay.context_for(data, self.root, ['SC-b'])
        self.assertEqual([s['id'] for s in context['scenes']], ['SC-b'])
        self.assertEqual([s['id'] for s in context['adjacent_states']], ['SC-a', 'SC-c'])
        self.assertNotIn('text', context['adjacent_states'][0])
        self.assertEqual([u['id'] for u in context['source_excerpts']], ['U2'])
        self.assertEqual([u['id'] for u in context['global_locked_and_knowledge_units']], ['U1'])
        self.assertNotIn(self.text, json.dumps(context, ensure_ascii=False))

    def test_source_free_scene_is_only_a_draft(self):
        data = self.populate()
        bad = copy.deepcopy(data)
        bad['scenes'][1]['links'] = []
        self.assertTrue(screenplay.validate(bad, self.root)['ok'])
        self.assertFalse(screenplay.validate(bad, self.root, True)['ok'])
        self.assertIn('unmapped_scene', self.codes(bad, True))

    def test_locked_mode_context_does_not_expand_every_ordinary_line(self):
        data = self.populate()
        data['settings']['adaptation_level'] = 'locked'
        # A non-key sentence is exact in this mode, but is not a global key fact.
        data['source_units'][0]['locked'] = False
        context = screenplay.context_for(data, self.root, ['SC-b'])
        self.assertEqual(context['global_locked_and_knowledge_units'], [])
        self.assertNotIn('别走。', json.dumps(context, ensure_ascii=False))

    def test_render_episode_selection_and_no_overwrite(self):
        data = self.populate()
        text = screenplay.render(data, self.root, '第02集')
        self.assertIn('李倩看向门口。', text)
        self.assertNotIn('别走。', text)
        out = self.root / 'script.txt'
        screenplay.write_new(out, text.encode('utf-8'))
        with self.assertRaises(FileExistsError):
            screenplay.write_new(out, b'overwrite')

    def test_cli_smoke_check_and_render(self):
        self.populate()
        script = Path(screenplay.__file__)
        result = subprocess.run([sys.executable, str(script), 'check', str(self.path), '--strict'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(json.loads(result.stdout)['ok'])
        result = subprocess.run([sys.executable, str(script), 'render', str(self.path), '--episode', '第02集'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('李倩看向门口。', result.stdout)


if __name__ == '__main__':
    unittest.main()
