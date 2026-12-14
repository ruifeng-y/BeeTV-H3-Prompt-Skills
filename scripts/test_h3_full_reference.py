#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""只验证机械格式和内容引用；不声称图片、声音、画布实测通过。"""
import copy
import tempfile
import unittest
from pathlib import Path
import json
import re

import canvas_assets as support
import h3_full_reference as full

BASE = Path(__file__).resolve().parents[1]


class FullReferenceExportTest(unittest.TestCase):
    def setUp(self):
        self.original = json.loads((BASE / 'assets/project-example/project.json').read_text(encoding='utf-8'))
        self.project = full.prepare_project(self.original)
        self.numbering = support.build_numbering(self.project, {})

    def test_new_character_cards_follow_attribute_frame_and_default_ratios(self):
        cards = '\n'.join(support._asset_block(self.project, self.numbering, []))
        for block in cards.split('## '):
            if '用途：角色参考' in block:
                self.assertIn('建议画幅：2:3', block)
                for field in ('类型','性别','年龄感','风格','外貌设定','发型','体型','服装','情绪基调','负面约束'):
                    self.assertIn('\n'+field+'：',block)
                self.assertNotIn('【性别】',block)
                self.assertNotIn('主图构图：', block)
            if '用途：场景参考' in block:
                self.assertIn('建议画幅：16:9', block)
                self.assertIn('无人空镜', block)
                self.assertIn('\n负面约束：\n', block)
            if '用途：声音参考' in block:
                self.assertIn('\n一、核心声音身份（不可随意改变）：\n', block)
                self.assertIn('\n六、初始试听文本：\n', block)
                self.assertNotIn('建议画幅',block)

    def test_current_project_style_and_chinese_age(self):
        p = copy.deepcopy(self.original)
        p['settings']['style_words'] = '复古水彩绘本风'
        p['characters'][0]['description'] = '二十四岁男性，短发，深蓝棉衫'
        # 已确认的 asset_profile 字段优先；本测试针对生成路径，先移除夹具中的冲突字段。
        p['characters'][0]['asset_profile'].pop('风格')
        p['characters'][0]['asset_profile'].pop('年龄感')
        prepared = full.prepare_project(p)
        prompt = next(a['prompt'] for a in prepared['assets'] if a['id'] == 'man-portrait')
        self.assertIn('复古水彩绘本风', prompt)
        self.assertIn('24岁', prompt)
        self.assertNotIn('电影级精细3D国漫', prompt)
        negative = next(a['negative'] for a in prepared['assets'] if a['id'] == 'man-portrait')
        self.assertIn('儿童头身比例', negative)

    def test_authored_short_prompt_is_not_overwritten(self):
        p = copy.deepcopy(self.original)
        p['assets'][0]['prompt'] = '我的定稿主图'
        updated = full.prepare_project(p)
        self.assertEqual(updated['assets'][0]['prompt'], '我的定稿主图')

    def test_role_appearance_priority_is_selective_not_all_high(self):
        from asset_prompt_frame import appearance_priority, character_prompt
        normal = {'id': 'worker', 'name': '路人', 'description': '成年饭店普通服务员，衣着朴素'}
        lead = {'id': 'hero', 'name': '主角', 'role_type': 'protagonist', 'description': '二十岁男性'}
        crucial = {'id': 'star', 'name': '校花', 'description': '原文公认的校花，容貌出众'}
        self.assertEqual(appearance_priority(normal), 'normal')
        self.assertEqual(appearance_priority(lead), 'high')
        self.assertEqual(appearance_priority(crucial), 'high')
        self.assertEqual(appearance_priority({'id':'plain', 'role_type':'lead', 'description':'相貌平凡的主角'}), 'normal')
        self.assertEqual(appearance_priority({'id':'star','description':'高颜值'},
                                             {'ordinary_character_ids':['star']}), 'normal')
        plain_prompt = character_prompt(normal, face_hint='自然短方脸')
        lead_prompt = character_prompt(lead, face_hint='横长眼与高鼻梁')
        self.assertIn('相貌自然可信', plain_prompt)
        self.assertIn('不刻意美化或丑化', plain_prompt)
        self.assertIn('容貌出众', lead_prompt)
        self.assertNotIn('默认保持高颜值', plain_prompt)

    def test_prepare_project_role_flag_and_settings_override(self):
        p = copy.deepcopy(self.original)
        p['characters'][0]['role_type'] = 'protagonist'
        p['characters'][1]['appearance_priority'] = 'normal'
        # 已确认的 asset_profile 字段优先；本测试针对生成路径，先移除夹具中的冲突字段。
        for person in p['characters']:
            person['asset_profile'].pop('外貌设定', None)
        made = full.prepare_project(p)
        man = next(a['prompt'] for a in made['assets'] if a['id'] == 'man-portrait')
        woman = next(a['prompt'] for a in made['assets'] if a['id'] == 'woman-portrait')
        self.assertIn('容貌出众', man)
        self.assertIn('相貌自然可信', woman)
        # Project-level ordinary override can suppress an inferred beauty cue.
        p['characters'][1].pop('appearance_priority')
        p['characters'][1]['description'] = '原文公认的校花'
        p['settings']['ordinary_character_ids'] = ['woman']
        made = full.prepare_project(p)
        woman = next(a['prompt'] for a in made['assets'] if a['id'] == 'woman-portrait')
        self.assertIn('相貌自然可信', woman)

    def test_voice_and_scene_cards_are_distinct(self):
        cards = support._asset_block(self.project, self.numbering, [])
        text = '\n'.join(cards)
        self.assertEqual(text.count('- 用途：角色参考'), 2)
        self.assertEqual(text.count('- 用途：场景参考'), 1)
        self.assertEqual(text.count('- 用途：声音参考'), 2)
        for block in text.split('## '):
            if '用途：声音参考' in block:
                self.assertNotIn('建议画幅', block)
        self.assertIn('无人空镜', text)

    def test_every_segment_has_visual_inline_refs(self):
        text = full.render_full(self.project, self.numbering)
        blocks = text.split('# 二、分镜脚本')[1].split('【第')[1:]
        self.assertEqual(len(blocks), 2)
        for block in blocks:
            self.assertIn('引用资产：', block)
            self.assertIn('subject_definitions:', block)
            self.assertIn('detailed_description:', block)
            self.assertIn('<Subject 1>', block.split('detailed_description:', 1)[1])
            self.assertIn('<Picture 1>', block.split('detailed_description:', 1)[1])

    def test_spoken_segment_audio_bound_and_silent_segment_does_not_invent_lines(self):
        text = full.render_full(self.project, self.numbering)
        first, second = text.split('【第1段', 1)[1].split('【第2段', 1)
        self.assertIn('用途：声音参考', text)
        self.assertIn('<Audio 1>', first.split('detailed_description:', 1)[1])
        self.assertIn('<Audio 2>', first.split('detailed_description:', 1)[1])
        self.assertIn('你好，站累了吧，这个位置给你。', first)
        self.assertIn('谢谢。', first)
        self.assertNotIn('<d>', second)
        self.assertNotIn('<Audio', second)

    def test_preserve_source_dialogue_and_duration(self):
        text = full.render_full(self.project, self.numbering)
        self.assertIn('【第1段｜8秒】', text)
        self.assertIn('【第2段｜6秒】', text)
        count, assets = full.structural_check(text, self.project, self.numbering)
        self.assertEqual((count, assets), (2, 5))
        self.assertEqual(self.original['segments'][0]['dialogue'], self.project['segments'][0]['dialogue'])
        self.assertEqual(self.original['segments'][1]['dialogue'], self.project['segments'][1]['dialogue'])

    def test_voice_audition_is_not_dialogue(self):
        self.assertIn('初始试听文本', next(a['prompt'] for a in self.project['assets'] if a['id'] == 'man-voice'))
        text = full.render_full(self.project, self.numbering)
        self.assertEqual(text.count('<d>[Chinese] 你好，站累了吧，这个位置给你。</d>'), 1)

    def test_project_model_and_duration_settings(self):
        self.assertFalse(self.project['settings'].get('image_model'))
        self.assertEqual([s['duration'] for s in self.project['segments']], [8, 6])
        self.assertEqual(self.project['settings']['video_model'], 'MiniMax H3')

    def test_one_file_over_30_segments(self):
        expanded = copy.deepcopy(self.original)
        expanded['segments'] = []
        # 31 silent shots, repeat only the second segment's physical setup.
        for i in range(31):
            shot = copy.deepcopy(self.original['segments'][1])
            shot['id'] = 'silent-%d' % i
            shot['depends_on'] = []
            shot['sequence_plan'] = copy.deepcopy(shot['sequence_plan'])
            shot['sequence_plan']['sequence_id'] = 'silent-seq-%d' % i
            shot['sequence_plan']['dramatic_event'] = '第%d个独立测试静默动作，用于验证长文件导出。' % i
            if i == 0:
                shot['sequence_plan']['boundary_before'] = {
                    'reason_code': 'scene_opening',
                    'reason_detail': '测试文件的第一个生成单元。'
                }
            else:
                shot['sequence_plan']['boundary_before'] = {
                    'reason_code': 'previous_event_completed',
                    'reason_detail': '测试夹具模拟前一事件完成后的独立静默片段。',
                    'merge_review': {
                        'same_scene': True, 'same_time': True, 'same_goal': False,
                        'causal_continuity': False, 'dialogue_continuity': False,
                        'emotional_continuity': False,
                        'merge_attempt': '仅用于验证大于30段的单文件导出，第%d个虚拟边界采用独立测试描述。' % i
                    }
                }
            expanded['segments'].append(shot)
        made = full.prepare_project(expanded)
        number = support.build_numbering(made, {})
        text = full.render_full(made, number)
        self.assertEqual(len(list(support.HEAD.finditer(text))), 31)
        self.assertNotIn('# ===== 第 2 批', text)
        self.assertIn('【第31段｜6秒】', text)

    def test_multiple_character_looks_need_explicit_reference(self):
        p = copy.deepcopy(self.project)
        # If more than one variant is present, the original segment's explicit ref is authoritative.
        p['assets'].append({'id': 'second-man', 'role': 'identity', 'kind': 'image', 'status': 'planned',
                            'character_id': 'man', 'prompt': 'A second wardrobe stage'})
        full._get_references(p, p['segments'][0])  # explicit man-portrait exists: succeeds
        p['segments'][0]['references'] = [r for r in p['segments'][0]['references']
                                          if r['asset_id'] != 'man-portrait']
        with self.assertRaisesRegex(ValueError, '多套形象'):
            full._get_references(p, p['segments'][0])

    def test_source_project_unmutated(self):
        original = copy.deepcopy(self.original)
        full.prepare_project(self.original)
        self.assertEqual(self.original, original)

    def test_existing_approved_assets_preserved(self):
        p = copy.deepcopy(self.original)
        p['assets'][0]['prompt'] = 'Approved unique face with distinct eyebrows and eyes.'
        p['assets'][0]['status'] = 'accepted'
        got = full.prepare_project(p)
        self.assertEqual(got['assets'][0]['prompt'], 'Approved unique face with distinct eyebrows and eyes.')

    def test_wrong_video_model_rejected(self):
        p = copy.deepcopy(self.original)
        p['settings']['video_model'] = 'another model'
        with self.assertRaisesRegex(ValueError, 'MiniMax H3'):
            full.prepare_project(p)


    def test_video_reference_keeps_video_slot(self):
        project = copy.deepcopy(self.project)
        project['assets'].append({'id': 'motion-ref', 'role': 'continuity', 'kind': 'video',
                                  'status': 'planned', 'name': '动作连续性', 'prompt': '既定动作节奏'})
        project['segments'][0]['references'].append({'asset_id': 'motion-ref', 'role': 'continuity'})
        numbering = support.build_numbering(project, {})
        text = full.render_full(project, numbering)
        block = text.split('【第1段｜8秒】', 1)[1].split('【第2段', 1)[0]
        fields = full.parse_six_fields(block, 1)
        self.assertIn('<Video 1>', fields['subject_definitions'])
        self.assertIn('<Video 1>', fields['detailed_description'])
        self.assertIn('动作连续性', fields['subject_definitions'])
        self.assertEqual(full.structural_check(text, project, numbering), (2, 6))

    def test_sound_identity_is_project_scoped(self):
        project = copy.deepcopy(self.original)
        project['segments'][1]['dialogue'] = [copy.deepcopy(project['segments'][0]['dialogue'][1])]
        project['segments'][0]['dialogue'] = [copy.deepcopy(project['segments'][0]['dialogue'][0])]
        project['segments'][0]['sequence_plan']['dialogue_line_ids'] = ['line-1']
        project['segments'][1]['sequence_plan']['dialogue_line_ids'] = ['line-2']
        prepared = full.prepare_project(project)
        numbering = support.build_numbering(prepared, {})
        text = full.render_full(prepared, numbering)
        second = text.split('【第2段', 1)[1]
        self.assertIn('(%s)' % numbering['speaker_numbering']['woman'], second)
        self.assertEqual(prepared['settings']['speaker_scope'], 'project')

    def test_ref2va_project_defaults_and_validation(self):
        project = copy.deepcopy(self.original)
        project['settings'].pop('supported_modes', None)
        project['settings'].pop('speaker_scope', None)
        project['segments'][0].pop('mode', None)
        prepared = full.prepare_project(project)
        self.assertEqual(prepared['settings']['supported_modes'], ['Ref2VA'])
        self.assertEqual(prepared['segments'][0]['mode'], 'Ref2VA')
        for change in ({'speaker_scope': 'other'}, {'supported_modes': ['other']}):
            project = copy.deepcopy(self.original)
            project['settings'].update(change)
            with self.assertRaises(ValueError):
                full.prepare_project(project)

    def test_stable_numbering_reserves_existing_identities(self):
        stored = {'asset_numbering': {'retired-asset': 'C1', 'man-portrait': 'C7'},
                  'speaker_numbering': {'retired-speaker': 'S1', 'man': 'S8'},
                  'asset_names': {'retired-asset': '已登记参考'}}
        numbered = support.build_numbering(self.project, stored)
        self.assertEqual(numbered['asset_numbering']['man-portrait'], 'C7')
        self.assertEqual(numbered['speaker_numbering']['man'], 'S8')
        self.assertNotIn('C1', [numbered['asset_numbering'][a['id']] for a in self.project['assets']])
        text = full.render_full(self.project, numbered)
        self.assertEqual(full.structural_check(text, self.project, numbered), (2, 5))

    def test_duration_and_reference_protection(self):
        text = full.render_full(self.project, self.numbering)
        with self.assertRaisesRegex(ValueError, '时长'):
            full.structural_check(text.replace('【第1段｜8秒】', '【第1段｜9秒】'),
                                  self.project, self.numbering)
        first = text.split('引用资产：', 1)[1].splitlines()[0]
        changed = '；'.join(first.split('；')[:-1])
        with self.assertRaisesRegex(ValueError, '引用资产'):
            full.structural_check(text.replace('引用资产：' + first, '引用资产：' + changed, 1),
                                  self.project, self.numbering)

    def test_absent_music_uses_na_and_soundscape_stays_authored(self):
        for value in ('', 'No non-diegetic music.', 'NO BGM', '无配乐。', 'N/A'):
            with self.subTest(value=value):
                self.assertEqual(full._music_text(value), 'N/A')
        self.assertEqual(full._music_text('Soft piano.'), 'Soft piano.')
        project = copy.deepcopy(self.project)
        project['segments'][0]['prompt']['music'] = 'No non-diegetic music.'
        project['segments'][0]['prompt']['soundscape'] = '车内轻微引擎声，远处电台传来剧情内的歌曲。'
        text = full.render_full(project, self.numbering)
        block = text.split('【第1段｜8秒】', 1)[1].split('【第2段', 1)[0]
        fields = full.parse_six_fields(block, 1)
        self.assertEqual(fields['non_diegetic_music'], 'N/A')
        self.assertEqual(fields['overall_soundscape'], project['segments'][0]['prompt']['soundscape'])
        self.assertEqual(project['segments'][0]['prompt']['music'], 'No non-diegetic music.')



    def test_authored_playback_ordered_detail_is_not_followed_by_appended_dialogue(self):
        project = copy.deepcopy(self.project)
        segment = project['segments'][0]
        refs = full._get_references(project, segment)
        visuals = [item for item in refs if item.get('role') != 'voice' and item.get('kind') != 'audio']
        audio = [item for item in refs if item.get('role') == 'voice' or item.get('kind') == 'audio']
        subject_tokens = ['<Subject %d>' % (i + 1) for i in range(len(visuals))]
        picture_tokens = ['<Picture %d>' % (i + 1) for i, item in enumerate(
            [x for x in visuals if x.get('kind') != 'video'])]
        audio_tokens = {item['character_id']: '<Audio %d>' % (i + 1) for i, item in enumerate(audio)}
        source = {item['id']: item for item in project.get('source_lines', [])}
        entries = [entry for entry in segment['dialogue'] if entry.get('channel') != 'on_screen_text']

        def dialogue_block(entry):
            owner = entry.get('speaker_id') or source.get(entry.get('line_id'), {}).get('speaker_id')
            speaker = self.numbering['speaker_numbering'][owner]
            return '(%s) says: <d>[Chinese] %s</d> %s' % (
                speaker, full._line_for_dialogue(project, entry), audio_tokens[owner])

        first = dialogue_block(entries[0])
        second = dialogue_block(entries[1])
        opening = '[Shot 1] 固定双人中景，%s。%s。' % (
            ' '.join(subject_tokens + picture_tokens), first)
        continuation = '[Shot 2] At 00:05.200, the camera cuts to 女子面部近景，%s。' % (
            ' '.join(subject_tokens + picture_tokens) + ' ' + second)
        ordered = opening + ' ' + continuation
        segment['prompt']['h3_detailed_description'] = ordered
        rendered = full.render_full(project, self.numbering)
        block = rendered.split('【第1段｜8秒】', 1)[1].split('【第2段', 1)[0]
        fields = full.parse_six_fields(block, 1)
        self.assertEqual(fields['detailed_description'], ordered)
        self.assertEqual(support.SPOKEN.findall(fields['detailed_description']),
                         [full._line_for_dialogue(project, item) for item in entries])
        self.assertEqual(full.structural_check(rendered, project, self.numbering), (2, 5))

        segment['prompt']['h3_detailed_description'] = opening.replace(first, second) + ' ' + continuation.replace(second, first)
        with self.assertRaisesRegex(ValueError, '原顺序'):
            full.render_full(project, self.numbering)

    def test_event_summary_cannot_be_overridden_by_generic_prompt_summary(self):
        project = copy.deepcopy(self.project)
        event = project['segments'][0]['sequence_plan']['dramatic_event']
        project['segments'][0]['prompt']['h3_summary'] = '本次为一个连续戏剧事件的单次生成。'
        rendered = full.render_full(project, self.numbering)
        block = rendered.split('【第1段｜8秒】', 1)[1].split('【第2段', 1)[0]
        summary = full.parse_six_fields(block, 1)['summary']
        self.assertIn(event.rstrip('。！？'), summary)
        self.assertNotIn('本次为一个连续戏剧事件的单次生成', summary)

    def test_previous_event_completed_cannot_claim_same_goal_and_causal_continuity(self):
        project = copy.deepcopy(self.project)
        boundary = project['segments'][1]['sequence_plan']['boundary_before']
        boundary['reason_code'] = 'previous_event_completed'
        review = boundary['merge_review']
        review['same_goal'] = True
        review['causal_continuity'] = True
        with self.assertRaisesRegex(ValueError, '矛盾'):
            full.render_full(project, self.numbering)

    def test_visual_retention_can_be_overridden_per_asset(self):
        project = copy.deepcopy(self.project)
        visual = next(item for item in project['segments'][0]['references']
                      if item.get('asset_id') == 'man-portrait')
        project['segments'][0]['reference_retention'] = {
            visual['asset_id']: {'status': 'partially_preserved', 'rationale': '只保留人物身份与面部特征，本段服装按剧情更换。'}
        }
        rendered = full.render_full(project, self.numbering)
        block = rendered.split('【第1段｜8秒】', 1)[1].split('【第2段', 1)[0]
        self.assertIn('partially_preserved', full.parse_six_fields(block, 1)['retention_analysis'])


    def test_soundscape_na_requires_explicit_complete_silence(self):
        project = copy.deepcopy(self.project)
        project['segments'][0]['prompt']['soundscape'] = 'N/A'
        with self.assertRaisesRegex(ValueError, '完全静音'):
            full.render_full(project, self.numbering)
        project['segments'][0]['prompt']['soundscape'] = '广场环境底噪。'
        project['segments'][1]['prompt']['soundscape'] = 'N/A'
        project['segments'][1]['prompt']['complete_silence'] = True
        rendered = full.render_full(project, self.numbering)
        block = rendered.split('【第2段｜6秒】', 1)[1]
        self.assertEqual(full.parse_six_fields(block, 2)['overall_soundscape'], 'N/A')
        project['segments'][0]['prompt']['soundscape'] = 'N/A'
        project['segments'][0]['prompt']['complete_silence'] = True
        with self.assertRaisesRegex(ValueError, '含有声对白'):
            full.render_full(project, self.numbering)
        silent = copy.deepcopy(self.project)
        silent['segments'][1]['prompt']['complete_silence'] = True
        silent['segments'][1]['prompt']['soundscape'] = 'N/A'
        silent['segments'][1]['prompt']['music'] = '柔和钢琴配乐。'
        with self.assertRaisesRegex(ValueError, 'non_diegetic_music'):
            full.render_full(silent, self.numbering)
        silent['segments'][1]['prompt']['music'] = '无配乐。'
        silent['segments'][1]['prompt']['soundscape'] = '公交车发动机声。'
        with self.assertRaisesRegex(ValueError, '不得同时填写环境声'):
            full.render_full(silent, self.numbering)

    def test_sequence_plan_is_required_before_formal_export(self):
        project = copy.deepcopy(self.project)
        project['segments'][0].pop('sequence_plan')
        with self.assertRaisesRegex(ValueError, 'Sequence Map'):
            full.render_full(project, self.numbering)

    def test_sequence_plan_dialogue_ids_must_match_segment_dialogue_order(self):
        project = copy.deepcopy(self.project)
        project['segments'][0]['sequence_plan']['dialogue_line_ids'] = ['line-2', 'line-1']
        with self.assertRaisesRegex(ValueError, 'dialogue_line_ids'):
            full.render_full(project, self.numbering)

    def test_sequence_split_requires_pairwise_merge_review(self):
        project = copy.deepcopy(self.project)
        boundary = project['segments'][1]['sequence_plan']['boundary_before']
        boundary.pop('merge_review')
        with self.assertRaisesRegex(ValueError, '逐对审查'):
            full.render_full(project, self.numbering)

    def test_project_duration_cap_must_be_proven_not_assumed_platform_limit(self):
        project = copy.deepcopy(self.project)
        boundary = project['segments'][1]['sequence_plan']['boundary_before']
        boundary['combined_estimated_seconds'] = 10
        with self.assertRaisesRegex(ValueError, '超过项目 generation_max_seconds'):
            full.render_full(project, self.numbering)



    def test_shot_compiler_normalizes_duplicate_labels_and_preserves_cut_order(self):
        source = ('[Shot 1] 人物在广场上抬头。 '
                  '[Shot 1] At 00:03.000, the camera cuts to 萧炎的近景：他握紧拳头。 '
                  '[Shot 8] At 00:06.500, the camera cuts to 魔石碑特写：碑面光芒渐亮。')
        blocks = full._compile_shot_blocks(source)
        self.assertEqual(len(blocks), 3)
        rendered = ''.join('[Shot %d] %s' % (i, block) for i, block in enumerate(blocks, 1))
        self.assertEqual(re.findall(r'\[Shot (\d+)\]', rendered), ['1', '2', '3'])
        self.assertEqual(len(full.SHOT_CUT.findall(rendered)), 2)
        self.assertIn('At 00:03.000, the camera cuts to', rendered)
        self.assertIn('At 00:06.500, the camera cuts to', rendered)


    def test_render_compiles_multiple_shots_once_with_consistent_retention(self):
        project = copy.deepcopy(self.project)
        project['segments'][0]['prompt']['camera'] = (
            '[Shot 1] 固定中景，人物抬头。 '
            '[Shot 1] At 00:03.000, the camera cuts to 人物近景：他握紧拳头。 '
            '[Shot 9] At 00:06.000, the camera cuts to 石碑特写：碑面亮起。')
        text = full.render_full(project, self.numbering)
        block = text.split('【第1段｜8秒】', 1)[1].split('【第2段', 1)[0]
        fields = full.parse_six_fields(block, 1)
        detail = fields['detailed_description']
        self.assertEqual(re.findall(r'\[Shot (\d+)\]', detail), ['1', '2', '3'])
        self.assertEqual(len(full.SHOT_CUT.findall(detail)), 2)
        self.assertIn('<Subject 1>: fully_preserved', fields['retention_analysis'])
        self.assertIn('<Subject 3>: fully_preserved', fields['retention_analysis'])
        self.assertIn('<Audio 1>: reference', fields['retention_analysis'])
        self.assertEqual(full.structural_check(text, project, self.numbering), (2, 5))


    def test_structural_check_rejects_non_monotonic_cut_times(self):
        project = copy.deepcopy(self.project)
        project['segments'][0]['prompt']['camera'] = (
            '开场中景。 At 00:05.000, the camera cuts to 人物近景：人物抬头。 '
            'At 00:03.000, the camera cuts to 石碑特写：碑面亮起。')
        text = full.render_full(project, self.numbering)
        with self.assertRaisesRegex(ValueError, '切点时间必须严格递增'):
            full.structural_check(text, project, self.numbering)

    def test_render_uses_event_summary_and_official_empty_music_sentinel(self):
        project = copy.deepcopy(self.project)
        project['segments'][0]['prompt']['music'] = 'No BGM'
        project['segments'][0]['prompt']['soundscape'] = ''
        text = full.render_full(project, self.numbering)
        block = text.split('【第1段｜8秒】', 1)[1].split('【第2段', 1)[0]
        fields = full.parse_six_fields(block, 1)
        self.assertIn(self.project['segments'][0]['sequence_plan']['dramatic_event'].rstrip('。！？'), fields['summary'])
        self.assertNotIn('[reference generation', text)
        self.assertIn('N/A', fields['non_diegetic_music'])
        self.assertIn('无额外环境声', fields['overall_soundscape'])
        self.assertEqual(fields['non_diegetic_music'], 'N/A')


if __name__ == '__main__':
    unittest.main()
