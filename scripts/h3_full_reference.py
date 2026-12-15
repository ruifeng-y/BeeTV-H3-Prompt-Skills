#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MiniMax H3 Ref2VA six-field, complete assets, one-file exporter.

Reference placeholders still require real images/audio at execution time.
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from pathlib import Path

import canvas_assets as support
from asset_prompt_frame import (character_prompt, character_fields, character_negative,
                                appearance_priority, scene_prompt, SCENE_NEGATIVE,
                                group_fields, group_prompt)

ASSET_REF = re.compile(support.ASSET_REF_TOKEN)
S_LABEL = re.compile(r'\(S\d+\)')
NON_HUMAN = ('系统', '播报', 'system', '规则播报')
SIX_FIELDS = ('subject_definitions', 'summary', 'retention_analysis',
              'detailed_description', 'overall_soundscape', 'non_diegetic_music')
FIELD_HEADER = re.compile(r'^([a-z][a-z_]*)[:：][^\S\n]*', re.M)


def _spoken_speakers(project: dict) -> set[str]:
    source = {record['id']: record for record in project.get('source_lines', [])}
    speakers = set()
    for segment in project.get('segments', []):
        for entry in segment.get('dialogue', []):
            if entry.get('channel') == 'on_screen_text':
                continue
            speaker = entry.get('speaker_id') or source.get(entry.get('line_id'), {}).get('speaker_id')
            if speaker:
                speakers.add(speaker)
    return speakers


def _clean_scene_prompt(value: str) -> str:
    return scene_prompt(value)


def _voice_prompt(character: dict, audition: str = '') -> str:
    name = character.get('name') or character['id']
    voice = str(character.get('voice_description') or '').strip()
    if not voice:
        voice = '自然普通话中声区，咬字清楚，音色稳定可辨识。'
    if character.get('entity_type') == 'group':
        return (f'独立群体声音资产；声音主人：{name}（集体身份，不对应单张人物脸）。'
                f'核心声音身份（不可随意改变）：{voice}。采用数名男女成员的分层干声，'
                '分别保留不同年龄、音高、音色和说话节奏，再以自然先后与松散重叠方式组合；'
                '不是单人独白，不是整齐齐声合唱。嘲讽、惋惜、附和和哄笑按具体群体反应分配，'
                '不得把不同独立露脸角色的台词都伪装成群声。无配乐、环境音、混响或设备滤波。'
                f'初始试听文本仅用于建立群体声部：『{audition or "人都到齐了么？快看，测验开始了。"}』。'
                '真实群体音频未提供时标为待生成/待绑定。')
    return (f'独立声音资产；声音主人：{name}。核心声音身份（不可随意改变）：{voice}'
            '以干净单人干声从零建立固定声纹，年龄感与声线不得成熟化或幼态化；'
            '语速、停顿及情绪按具体镜头演绎，情绪表演不得改变基础声纹；现场对白与内心声使用同一身份，'
            '画外/内心声不得生成现场口型。无配乐、环境音、混响或设备滤波。'
            f'初始试听文本：『{audition or "你好，我已经准备好了。"}』。试听内容只用于建立与试听声音身份，不得自动添加进剧情对白。真实音频未提供时标为待生成/待绑定。')


def prepare_project(project: dict) -> dict:
    """为当前项目的*实际声音主人及场景*补资产卡；不改变故事段落/台词。"""
    data = copy.deepcopy(project)
    data.setdefault('settings', {})
    settings = data['settings']
    if settings.get('video_model') not in (None, '', 'MiniMax H3'):
        raise ValueError('video_model 必须为 MiniMax H3；不静默切换用户的视频模型')
    settings['video_model'] = 'MiniMax H3'
    supported = settings.get('supported_modes')
    if supported not in (None, [], ['Ref2VA']):
        raise ValueError('supported_modes 必须为 ["Ref2VA"]')
    settings['supported_modes'] = ['Ref2VA']
    if settings.get('speaker_scope') not in (None, '', 'project'):
        raise ValueError('speaker_scope 必须为 project，全项目沿用同一声音身份')
    settings['speaker_scope'] = 'project'
    for segment in data.get('segments', []):
        if segment.get('mode') not in (None, '', 'Ref2VA'):
            raise ValueError('分镜 mode 必须为 Ref2VA')
        segment['mode'] = 'Ref2VA'
    # Do not set image_model here: KREA2 prompt template and selected generation model differ.
    assets = data.setdefault('assets', [])
    by_id = {record['id']: record for record in assets}
    characters = {record['id']: record for record in data.get('characters', [])}
    scenes = {record['id']: record for record in data.get('scenes', [])}

    # Explicit authored prompts are the single source of truth, regardless of length.
    # Only cards with no prompt receive a new prompt from the reusable attribute frame.
    for record in assets:
        role = record.get('role')
        if role == 'group' and record.get('character_id') in characters:
            if record.get('status') == 'accepted' or str(record.get('prompt') or '').strip():
                continue
            owner = characters[record['character_id']]
            if owner.get('entity_type') != 'group':
                raise ValueError('群像资产 %s 的归属角色必须声明 entity_type=group' % record.get('id'))
            style = settings.get('style_words') or settings.get('visual_style') or ''
            record['asset_profile'] = group_fields(owner, visual_style=style)
            record['prompt'] = group_prompt(owner, visual_style=style)
            record.setdefault('negative', record['asset_profile']['负面约束'])
        elif role == 'identity' and record.get('character_id') in characters:
            if record.get('status') == 'accepted' or str(record.get('prompt') or '').strip():
                continue
            owner = characters[record['character_id']]
            style = settings.get('style_words') or settings.get('visual_style') or ''
            record['asset_profile'] = character_fields(
                {**owner, 'asset_profile': record.get('asset_profile') or owner.get('asset_profile') or {}},
                existing_description=owner.get('description') or record.get('description') or '',
                visual_style=style, appearance_tier=appearance_priority(owner, settings))
            record['prompt'] = character_prompt(
                {**owner, 'asset_profile': record['asset_profile']},
                visual_style=style, appearance_tier=appearance_priority(owner, settings))
            record.setdefault('negative', character_negative(owner))
        elif role == 'space' and record.get('status') != 'accepted':
            if not str(record.get('prompt') or '').strip():
                raw_scene = record.get('description') or scenes.get(record.get('scene_id'), {}).get('description') or ''
                record['prompt'] = _clean_scene_prompt(raw_scene)
                # Avoid inventing architectural details not present in the script.
                # Real per-field scene data may also be supplied via scene.asset_profile.
                if not record.get('asset_profile'):
                    scene_data = scenes.get(record.get('scene_id'), {})
                    record['asset_profile'] = scene_data.get('asset_profile') or {
                        '类型': '场景资产',
                        '风格': settings.get('style_words') or settings.get('visual_style') or '符合项目既定风格',
                        '空间布局': str(raw_scene or '真实可信的已登记场景，按原项目空间资料执行').strip(),
                        '画面约束': '无人空镜，单张场景参考，不放置人物',
                        '负面约束': SCENE_NEGATIVE,
                    }
            record.setdefault('negative', SCENE_NEGATIVE)

    # Complete only missing scene cards, never override confirmed reference media.
    used_scene_ids = {segment.get('scene_id') for segment in data.get('segments', []) if segment.get('scene_id')}
    for sid in sorted(used_scene_ids):
        if sid not in scenes:
            continue  # Project validation reports unknown scene; don't invent a replacement.
        existing = [record for record in assets if record.get('scene_id') == sid and record.get('role') == 'space']
        if not existing:
            scene = scenes[sid]
            aid = 'auto-scene-' + sid
            if aid in by_id:
                raise ValueError('自动场景资产ID冲突：' + aid)
            record = {'id': aid, 'kind': 'image', 'role': 'space', 'status': 'planned',
                      'scene_id': sid, 'name': str(scene.get('name') or sid),
                      'prompt': _clean_scene_prompt(scene.get('description')),
                      'asset_profile': scene.get('asset_profile') or {
                          '类型': '场景资产',
                          '风格': settings.get('style_words') or settings.get('visual_style') or '符合项目既定风格',
                          '空间布局': str(scene.get('description') or '真实可信的已登记场景').strip(),
                          '画面约束': '无人空镜，单张场景参考，不放置人物',
                          '负面约束': SCENE_NEGATIVE,
                      },
                      'negative': SCENE_NEGATIVE,
                      'depends_on': []}
            assets.append(record)
            by_id[aid] = record

    # Create a collective G reference for visible group instances, and C portraits only
    # for individual characters. A group is never converted into one giant "person".
    visible = []
    visible_groups = []
    for segment in data.get('segments', []):
        instances = segment.get('visible_instances', [])
        if instances:
            for entry in instances:
                representation = entry.get('representation')
                cid = entry.get('character_id')
                if not cid:
                    continue
                if representation == 'group' or characters.get(cid, {}).get('entity_type') == 'group':
                    if cid not in visible_groups:
                        visible_groups.append(cid)
                elif representation in ('physical', 'phone_image', 'memory') and cid not in visible:
                    visible.append(cid)
        else:
            for cid in support._physical_people(segment):
                if characters.get(cid, {}).get('entity_type') == 'group':
                    if cid not in visible_groups:
                        visible_groups.append(cid)
                elif cid not in visible:
                    visible.append(cid)

    for cid in visible_groups:
        if cid not in characters:
            continue
        person = characters[cid]
        if person.get('entity_type') != 'group':
            raise ValueError('可见群像角色 %s 必须声明 entity_type=group' % cid)
        if any(record.get('role') == 'group' and record.get('character_id') == cid for record in assets):
            continue
        aid = 'auto-group-' + cid
        if aid in by_id:
            raise ValueError('自动群像资产ID冲突：' + aid)
        style = settings.get('style_words') or settings.get('visual_style') or ''
        profile = group_fields(person, visual_style=style)
        record = {
            'id': aid, 'kind': 'image', 'role': 'group', 'character_id': cid,
            'status': 'planned', 'name': str(person.get('name') or cid) + '_群像',
            'asset_profile': profile, 'prompt': group_prompt(person, visual_style=style),
            'negative': profile['负面约束'], 'depends_on': [],
        }
        assets.append(record)
        by_id[aid] = record

    # An individual who is clearly visible still needs an individual identity image.
    for cid in visible:
        if cid not in characters or any(record.get('role') == 'identity' and record.get('character_id') == cid for record in assets):
            continue
        person = characters[cid]
        if any(word in str(person.get('name') or '').lower() for word in NON_HUMAN):
            continue
        aid = 'auto-character-' + cid
        if aid in by_id:
            raise ValueError('自动人物资产ID冲突：' + aid)
        record = {
            'id': aid, 'kind': 'image', 'role': 'identity', 'character_id': cid,
            'status': 'planned', 'name': str(person.get('name') or cid),
            'asset_profile': character_fields(
                person, visual_style=settings.get('style_words') or
                settings.get('visual_style') or '',
                appearance_tier=appearance_priority(person, settings)),
            'negative': character_negative(person),
            'depends_on': [],
        }
        record['prompt'] = character_prompt(
            {**person, 'asset_profile': record['asset_profile']},
            visual_style=settings.get('style_words') or settings.get('visual_style') or '',
            appearance_tier=appearance_priority(person, settings))
        assets.append(record)
        by_id[aid] = record

    # Every audible speaker receives an actual VOICE CARD (not an image masquerading as audio).
    first_spoken = {}
    original_source_lines = {item['id']: item for item in data.get('source_lines', [])}
    for segment in data.get('segments', []):
        for entry in segment.get('dialogue', []):
            if entry.get('channel') == 'on_screen_text':
                continue
            source_line = original_source_lines.get(entry.get('line_id'), {})
            cid = entry.get('speaker_id') or source_line.get('speaker_id')
            wording = str(entry.get('text') or source_line.get('text') or '').strip()
            if cid and wording and cid not in first_spoken:
                first_spoken[cid] = wording[:70]
    for cid in sorted(_spoken_speakers(data)):
        if cid not in characters:
            continue  # Existing source/schema check will report orphaned speaker.
        if any(record.get('role') == 'voice' and record.get('character_id') == cid for record in assets):
            continue
        person = characters[cid]
        aid = person.get('voice_id') or 'auto-voice-' + cid
        if aid in by_id:
            raise ValueError('声音ID与已有资产发生冲突，请明确声音资产引用：' + aid)
        name = str(person.get('name') or cid)
        record = {'id': aid, 'kind': 'audio', 'role': 'voice', 'status': 'planned',
                  'character_id': cid, 'name': name + '_声音参考',
                  'prompt': _voice_prompt(person, first_spoken.get(cid, '')),
                  'asset_profile': person.get('voice_profile') or {
                      '声音身份': '项目统一S编号',
                      '对应人物': name,
                      '声音年龄': '符合该声音主人的实际年龄与声区阶段',
                      '语言': '标准自然普通话',
                      '核心声音身份': str(person.get('voice_description') or '自然普通话，中声区，清楚且可辨识的稳定音色').strip(),
                      '发声与语言习惯': '节奏与情绪按原有镜头表演，不改变基础声纹',
                      '角色情绪表达边界': '情绪变化属于表演变化，不得改变基础声纹',
                      '声音一致性约束': '所有现场对白、内心声与画外声使用同一声音身份，禁止声纹漂移',
                      '初始参考音频生成要求': '单人纯人声干声，无配乐、环境音、混响和设备滤波；不添加额外对白',
                      '初始试听文本': str(first_spoken.get(cid) or '你好，我已经准备好了。')+'（仅试听，不新增剧情台词）',
                  },
                  'depends_on': []}
        if person.get('entity_type') == 'group':
            profile = record.get('asset_profile') or {}
            if not isinstance(profile, dict):
                profile = {}
            group_voice = (
                '群体分层干声：分别建立数名不同年龄、声区和音色的男女成员声线，再以自然先后与松散重叠方式组合；'
                '不使用单人独白模板；无配乐、环境音、混响或设备滤波。')
            current_requirement = str(profile.get('初始参考音频生成要求') or '')
            if not current_requirement or '单人' in current_requirement or '独白' in current_requirement:
                profile['初始参考音频生成要求'] = group_voice
            current_identity = str(profile.get('核心声音身份') or '')
            if not current_identity:
                profile['核心声音身份'] = str(person.get('voice_description') or
                    '多名男女成员的独立声线自然错落叠合，具有真实人群的高低参差；不是单人独白或整齐合唱。')
            if not person.get('voice_profile'):
                profile['初始试听文本'] = (
                    '「人都到齐了么？」\n「快看，测验开始了。」\n「不知道这次谁会出风头。」'
                    '表演要求：不同声部依次接续并有少量自然重叠，不齐声朗读。')
            record['asset_profile'] = profile
        assets.append(record)
        by_id[aid] = record

    # Make the selected G asset explicit in each segment's references so project
    # validation and TXT export consume the same visual input.
    for segment in data.get('segments', []):
        group_ids = []
        instances = segment.get('visible_instances', [])
        if instances:
            group_ids = [entry.get('character_id') for entry in instances
                         if entry.get('representation') == 'group' and entry.get('character_id')]
        else:
            group_ids = [cid for cid in support._physical_people(segment)
                         if characters.get(cid, {}).get('entity_type') == 'group']
        if not group_ids:
            continue
        references = segment.setdefault('references', [])
        if not isinstance(references, list):
            raise ValueError('段 %s 的 references 必须是数组' % segment.get('id'))
        for group_id in dict.fromkeys(group_ids):
            choices = [item for item in assets if item.get('role') == 'group'
                       and item.get('character_id') == group_id]
            existing = [item for item in references if isinstance(item, dict)
                        and item.get('role') == 'group'
                        and next((asset for asset in assets
                                  if asset.get('id') == item.get('asset_id')), {}).get('character_id') == group_id]
            if existing:
                continue
            if len(choices) != 1:
                raise ValueError('段 %s 的群体 %s 缺少唯一群像资产，请显式选择对应 G 资产' %
                                 (segment.get('id'), characters[group_id].get('name') or group_id))
            references.append({'asset_id': choices[0]['id'], 'role': 'group'})
    return data


def _get_references(project: dict, segment: dict) -> list[dict]:
    """Apply exact segment references; augment only uniquely identified required inputs."""
    by_id = {record['id']: record for record in project.get('assets', [])}
    characters = {record['id']: record for record in project.get('characters', [])}
    source = {record['id']: record for record in project.get('source_lines', [])}
    refs = []
    used = set()

    def add(ident):
        if ident not in by_id:
            raise ValueError('引用资产不存在：%s（段 %s）' % (ident, segment.get('id')))
        if ident not in used:
            refs.append(by_id[ident])
            used.add(ident)

    for item in segment.get('references', []):
        if item.get('asset_id'):
            add(item['asset_id'])

    scene_id = segment.get('scene_id')
    if scene_id and not any(item.get('role') == 'space' and item.get('scene_id') == scene_id for item in refs):
        matches = [item for item in project.get('assets', []) if item.get('role') == 'space'
                   and item.get('scene_id') == scene_id]
        if len(matches) == 1:
            add(matches[0]['id'])
        elif len(matches) > 1:
            raise ValueError('场景 %s 存在多张参考图，段 %s 须在 references 中选择视角，避免错绑' %
                             (scene_id, segment.get('id')))

    instances = segment.get('visible_instances', [])
    visual_entities = []
    if instances:
        for entry in instances:
            representation = entry.get('representation')
            if representation in ('physical', 'phone_image', 'memory', 'group'):
                cid = entry.get('character_id')
                if cid and (cid, representation) not in visual_entities:
                    visual_entities.append((cid, representation))
    else:
        for cid in support._physical_people(segment):
            representation = 'group' if characters.get(cid, {}).get('entity_type') == 'group' else 'physical'
            if (cid, representation) not in visual_entities:
                visual_entities.append((cid, representation))
    for cid, representation in visual_entities:
        if not cid or cid not in characters:
            continue
        is_group = representation == 'group' or characters[cid].get('entity_type') == 'group'
        target_role = 'group' if is_group else 'identity'
        if any(item.get('role') == target_role and item.get('character_id') == cid for item in refs):
            continue
        choices = [item for item in project.get('assets', [])
                   if item.get('role') == target_role and item.get('character_id') == cid]
        if len(choices) == 1:
            add(choices[0]['id'])
        elif len(choices) > 1:
            if is_group:
                raise ValueError('群像 %s 有多套群像参考；段 %s 必须明确选择对应资产，禁止猜选' %
                                 (characters[cid].get('name') or cid, segment.get('id')))
            raise ValueError('人物 %s 有多套形象参考；段 %s 必须明确选择对应造型图，禁止猜脸' %
                             (characters[cid].get('name') or cid, segment.get('id')))
        else:
            label = '群像视觉资产' if is_group else '人物身份资产'
            raise ValueError('段 %s 的可见%s缺少对应资产：%s' %
                             (segment.get('id'), label, characters[cid].get('name') or cid))

    for entry in segment.get('dialogue', []):
        if entry.get('channel') == 'on_screen_text':
            continue
        cid = entry.get('speaker_id') or source.get(entry.get('line_id'), {}).get('speaker_id')
        if not cid:
            continue
        if any(item.get('role') == 'voice' and item.get('character_id') == cid for item in refs):
            continue
        choices = [item for item in project.get('assets', [])
                   if item.get('role') == 'voice' and item.get('character_id') == cid]
        preferred = characters.get(cid, {}).get('voice_id')
        selected = next((item for item in choices if item['id'] == preferred), None)
        if not selected and len(choices) == 1:
            selected = choices[0]
        if selected:
            add(selected['id'])
        else:
            raise ValueError('段 %s 发声者 %s 没有唯一的声音资产，禁止仅写S编号' %
                             (segment.get('id'), cid))
    return refs


def _line_for_dialogue(project: dict, entry: dict) -> str:
    source = {record['id']: record for record in project.get('source_lines', [])}
    return str(entry.get('text') or source.get(entry.get('line_id'), {}).get('text') or '')


def _safe_prompt_text(text: str) -> str:
    # Preserve approved text as is. No summarization, word substitutions or approximate quotes.
    return str(text or '').strip()


def _music_text(value: str) -> str:
    """Use the accepted empty-music sentinel; Chinese authored descriptions stay Chinese."""
    text = _safe_prompt_text(value)
    normalized = ' '.join(text.casefold().split()).rstrip(' .。!！;；')
    absent = {'', 'n/a', 'none', 'no music', 'no bgm', 'no background music',
              'no non-diegetic music', 'no non diegetic music', 'silence',
              '无', '无配乐', '无背景音乐', '无bgm', '不加配乐', '不添加配乐',
              '不要背景音乐', '不需要配乐'}
    return 'N/A' if normalized in absent else text




SHOT_CUT = re.compile(r'At\s+(\d{2}:\d{2}\.\d{3}),\s*the camera cuts to', re.IGNORECASE)


def _compile_shot_blocks(description: str) -> list[str]:
    """Normalize authored Shot labels; each official cut anchor starts one new Shot."""
    value = re.sub(r'\[Shot\s+\d+\]', '', str(description or '')).strip()
    if not value:
        return []
    starts = [match.start() for match in SHOT_CUT.finditer(value)]
    if not starts:
        return [value]
    blocks = []
    cursor = 0
    for start in starts:
        chunk = value[cursor:start].strip()
        if chunk:
            blocks.append(chunk)
        cursor = start
    tail = value[cursor:].strip()
    if tail:
        blocks.append(tail)
    return blocks


def _shot_count(description: str) -> int:
    return len(_compile_shot_blocks(description)) or 1

SEQUENCE_BOUNDARY_REASONS = {
    'scene_opening', 'time_jump', 'location_jump',
    'previous_event_completed', 'project_duration_cap', 'verified_platform_limit',
}
SEQUENCE_PLAN_TEXT_FIELDS = (
    'sequence_id', 'dramatic_event', 'source_scope', 'trigger',
    'goal_or_conflict', 'progression', 'turning_point', 'outcome',
    'continuity_in', 'visible_opening_action', 'visible_outgoing_action',
    'continuity_out', 'dialogue_bundle', 'duration_basis',
)
SEQUENCE_MERGE_CHECKS = (
    'same_scene', 'same_time', 'same_goal', 'causal_continuity',
    'dialogue_continuity', 'emotional_continuity',
)


def _validate_sequence_plans(project: dict) -> None:
    """Require persisted Sequence reasoning before compiling importable H3 text."""
    segments = project.get('segments', [])
    settings = project.get('settings', {})
    maximum = settings.get('generation_max_seconds')
    seen = set()
    merge_attempts = set()
    for index, segment in enumerate(segments, 1):
        path = 'segments[%d].sequence_plan' % index
        plan = segment.get('sequence_plan')
        if not isinstance(plan, dict):
            raise ValueError('%s 缺失；必须先完成 Sequence Map 和相邻合并审查' % path)
        for field in SEQUENCE_PLAN_TEXT_FIELDS:
            value = plan.get(field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError('%s.%s 必须为非空文本' % (path, field))
        dialogue_line_ids = plan.get('dialogue_line_ids')
        expected_dialogue_ids = [entry.get('line_id') for entry in segment.get('dialogue', [])]
        if (not isinstance(dialogue_line_ids, list)
                or any(not isinstance(item, str) or not item.strip() for item in dialogue_line_ids)
                or dialogue_line_ids != expected_dialogue_ids):
            raise ValueError('%s.dialogue_line_ids 必须按原顺序与本段 dialogue[].line_id 完全一致' % path)
        sequence_id = plan['sequence_id']
        if sequence_id in seen:
            raise ValueError('%s.sequence_id 重复：%s' % (path, sequence_id))
        seen.add(sequence_id)
        if index > 1:
            previous = segments[index - 2].get('sequence_plan') or {}
            current_event = re.sub(r'\s+', ' ', plan['dramatic_event']).strip().casefold()
            previous_event = re.sub(r'\s+', ' ', str(previous.get('dramatic_event') or '')).strip().casefold()
            if current_event and current_event == previous_event:
                raise ValueError('%s.dramatic_event 与上一 Sequence 完全重复；摘要必须描述本段独立的戏剧变化，不能用模板填充' % path)
        boundary = plan.get('boundary_before')
        if not isinstance(boundary, dict):
            raise ValueError('%s.boundary_before 必须是结构化对象' % path)
        reason_code = boundary.get('reason_code')
        if reason_code not in SEQUENCE_BOUNDARY_REASONS:
            raise ValueError('%s.boundary_before.reason_code 不在允许列表中' % path)
        if index == 1:
            if reason_code != 'scene_opening':
                raise ValueError('第一个 Sequence 的 boundary_before 必须是 scene_opening')
            continue
        if reason_code == 'scene_opening':
            raise ValueError('%s 不能在首段之后再次使用 scene_opening' % path)
        detail = boundary.get('reason_detail')
        if not isinstance(detail, str) or not detail.strip():
            raise ValueError('%s.boundary_before.reason_detail 必须说明具体拆分事实' % path)
        review = boundary.get('merge_review')
        if not isinstance(review, dict):
            raise ValueError('%s.boundary_before.merge_review 缺失，必须逐对审查相邻 Sequence' % path)
        for field in SEQUENCE_MERGE_CHECKS:
            if not isinstance(review.get(field), bool):
                raise ValueError('%s.boundary_before.merge_review.%s 必须是布尔值' % (path, field))
        attempt = review.get('merge_attempt')
        if not isinstance(attempt, str) or len(attempt.strip()) < 24:
            raise ValueError('%s.boundary_before.merge_review.merge_attempt 必须具体记录尝试过的合并方式与判断依据，不能只填模板短句' % path)
        if reason_code == 'project_duration_cap':
            combined = boundary.get('combined_estimated_seconds')
            if not (review['same_scene'] and review['same_time'] and review['same_goal']):
                raise ValueError('%s 的 project_duration_cap 必须是同场、同时、同一连续目标的事件容量拆分' % path)
            if (isinstance(combined, bool) or not isinstance(combined, (int, float))
                    or not isinstance(maximum, (int, float)) or isinstance(maximum, bool)
                    or combined <= maximum):
                raise ValueError('%s 的 project_duration_cap 必须证明相邻事件合并后超过项目 generation_max_seconds；不得冒充平台限制' % path)
        normalized_attempt = re.sub(r'\s+', ' ', attempt.strip()).casefold()
        if normalized_attempt in merge_attempts:
            raise ValueError('%s 的 merge_attempt 与其他边界完全重复；必须针对当前相邻事件记录实际尝试' % path)
        merge_attempts.add(normalized_attempt)
        if reason_code == 'previous_event_completed':
            if review['same_goal'] and review['causal_continuity']:
                raise ValueError('%s 的 previous_event_completed 与 same_goal/causal_continuity=true 矛盾；必须说明前一事件为何真正完成' % path)
        if reason_code == 'project_duration_cap':
            attempt_text = attempt.casefold()
            generic_phrases = ('尝试过合并', '已尝试合并', '无法合并', '需要拆分')
            if len(attempt.strip()) < 24 or any(phrase in attempt_text for phrase in generic_phrases):
                raise ValueError('%s 的 merge_attempt 过于笼统；必须写明具体合并调度及失败原因' % path)
        if reason_code == 'verified_platform_limit':
            evidence = boundary.get('platform_evidence')
            if settings.get('platform_verified') is not True or not isinstance(evidence, str) or not evidence.strip():
                raise ValueError('%s 的 verified_platform_limit 必须有 platform_verified=true 和具体实测证据' % path)
        transition = segment.get('transition') or {}
        if reason_code == 'time_jump' and transition.get('kind') != 'time_jump':
            raise ValueError('%s 的 time_jump 理由必须与 transition.kind 一致' % path)
        if reason_code == 'location_jump' and transition.get('kind') != 'new_scene':
            raise ValueError('%s 的 location_jump 理由必须与 transition.kind=new_scene 一致' % path)


def _entry_to_text(project: dict, segment: dict, refs: list[dict], export: dict, index: int) -> str:
    visuals = [item for item in refs if item.get('role') != 'voice' and item.get('kind') != 'audio']
    images = [item for item in visuals if item.get('kind') != 'video']
    videos = [item for item in visuals if item.get('kind') == 'video']
    audio = [item for item in refs if item.get('role') == 'voice' or item.get('kind') == 'audio']
    if not visuals and not audio:
        raise ValueError('段 %s 无实际可引用素材；请补齐真实的人物、场景或声音参考，不能虚构 <Picture>/<Audio> 槽位' % segment.get('id'))
    p_labels = {item['id']: 'Picture %d' % (i + 1) for i, item in enumerate(images)}
    v_labels = {item['id']: 'Video %d' % (i + 1) for i, item in enumerate(videos)}
    visual_labels = {**p_labels, **v_labels}
    s_labels = {item['id']: 'Subject %d' % (i + 1) for i, item in enumerate(visuals)}
    a_labels = {item['id']: 'Audio %d' % (i + 1) for i, item in enumerate(audio)}
    numbers = export['asset_numbering']
    names = export['asset_names']
    speakers = export['speaker_numbering']
    characters = {c['id']: c for c in project.get('characters', [])}
    scene_lookup = {s['id']: s for s in project.get('scenes', [])}

    def disp(aid: str) -> str:
        return support.display_asset_name(numbers[aid], names.get(aid, aid))

    # <Picture N> 是本段局部槽位，不等于全局资产名；两者不一致时显式写出映射行，
    # 避免后续改稿时误读（<Picture 1> 未必对应第一个资产）。
    lines = ['【第%d段｜%s秒】' % (index, support._seconds_text(segment['duration'])),
             '引用资产：%s' % '；'.join('@' + disp(item['id']) for item in refs)]
    if images:
        lines.append('本段映射：%s' % '；'.join(
            '<%s> = %s' % (p_labels[item['id']], disp(item['id'])) for item in images))
    lines.append('subject_definitions:')
    for item in visuals:
        aid = item['id']
        person = characters.get(item.get('character_id'))
        scene = scene_lookup.get(item.get('scene_id'))
        subject, picture = s_labels[aid], visual_labels[aid]
        name = names[aid]
        if item.get('role') == 'identity':
            noun = '出镜身份「%s」' % (person.get('name') if person else name)
            meaning = '脸部结构、符合年龄的体态比例、发型与已确认服装'
        elif item.get('role') == 'group':
            noun = '群体视觉身份「%s」' % (person.get('name') if person else name)
            meaning = '主要可辨认成员各自不同的面部特征、服饰差异、前中后景层次和群体空间分布；群像不等于一张重复人脸'
        elif item.get('role') == 'space':
            noun = '视觉环境「%s」' % (scene.get('name') if scene else name)
            meaning = '原有建筑布局、陈设道具、材质、光照方向与空间关系'
        elif item.get('role') == 'style':
            noun = '共享视觉风格参考「%s」' % name
            meaning = '已确认的渲染质感、色板与材质水平，不改变剧情事实'
        elif item.get('role') in ('first_frame', 'last_frame', 'continuity'):
            frame_word = {'first_frame': '首帧', 'last_frame': '尾帧', 'continuity': '连续性'}[item['role']]
            noun = '%s画面参考「%s」' % (frame_word, name)
            meaning = '已确立的构图、视觉连续性与实体物件'
        else:
            noun = '被引用的视觉资产「%s」' % name
            meaning = '其既定且可见的外观'
        lines.append('<%s> 引自 <%s>，是%s（项目 %s），须保留%s。' %
                     (subject, picture, noun, disp(aid), meaning))

    for item in audio:
        aid = item['id']
        owner = item.get('character_id')
        person = characters.get(owner)
        corresponding = next((s_labels[v['id']] for v in visuals if v.get('character_id') == owner), None)
        who = (('<%s>' % corresponding) if corresponding else
               ((person.get('name') or owner) if person else names[aid]))
        speaker = speakers.get(owner)
        if not speaker:
            raise ValueError('声音 %s 没有全局稳定 S 标签' % aid)
        lines.append('<%s> 是 %s（%s）的音色参考，项目 %s；只参考稳定音色，不复制试听词句。' %
                     (a_labels[aid], who, speaker, disp(aid)))

    subject_list = '、'.join('<%s>' % s_labels[item['id']] for item in visuals)
    audio_list = '、'.join('<%s>' % a_labels[item['id']] for item in audio)
    plan = segment.get('sequence_plan') or {}
    event_summary = str(plan.get('dramatic_event') or '').strip()
    if not event_summary:
        raise ValueError('段 %s 缺少真实戏剧事件摘要：请在 sequence_plan.dramatic_event 中概括本段实际变化' % segment.get('id'))
    lines.extend(['summary:', '本次单次生成呈现：%s。画面主体为%s%s。' %
                  (event_summary.rstrip('。！？'), subject_list or '当前场景主体',
                   ('；声音身份参考 ' + audio_list) if audio else ''),
                  'retention_analysis:'])

    # Retention is per-reference, not a blanket status. A project may override the
    # default with segment.reference_retention[asset_id] = {status, rationale}.
    retention = segment.get('reference_retention') or {}
    if not isinstance(retention, dict):
        raise ValueError('段 %s 的 reference_retention 必须是以 asset_id 为键的对象' % segment.get('id'))
    for item in visuals:
        subject = s_labels[item['id']]
        configured = retention.get(item['id'], {})
        if not isinstance(configured, dict):
            raise ValueError('资产 %s 的 reference_retention 必须是包含 status/rationale 的对象' % item['id'])
        role = item.get('role')
        default_status = ('fully_preserved' if role in ('identity', 'group', 'space', 'continuity')
                          else 'attribute_transfer' if role == 'style'
                          else 'partially_preserved' if role in ('first_frame', 'last_frame')
                          else 'weak_reference')
        status = configured.get('status') or default_status
        rationale = configured.get('rationale') or (
            '保留人物身份、脸部特征与已确认服装；只改变本段实际发生的动作、表情和机位。'
            if role == 'identity' else
            '保留群像中主要成员的面部差异、服饰体系、群体层次与空间分布；允许成员按当前剧情改变表情、视线和动作，不复制或合并人脸。'
            if role == 'group' else
            '保留场景空间布局、建筑关系、材质与光照基准；只呈现本段剧情需要的可见变化。'
            if role == 'space' else
            '将参考中的色彩、材质和影像质感迁移到目标画面，不复制其具体构图或剧情内容。'
            if role == 'style' else
            '只将参考帧作为对应时刻的构图/状态锚点，不要求整段持续复制该帧。'
            if role in ('first_frame', 'last_frame') else
            '保留已确立的连续性约束，允许当前动作按剧情发展。'
            if role == 'continuity' else
            '仅弱参考该素材的可见类别或大致特征，不将其视为精确身份锁定。')
        if status not in ('fully_preserved', 'partially_preserved', 'attribute_transfer', 'weak_reference'):
            raise ValueError('资产 %s 的视觉保留状态无效：%s' % (item['id'], status))
        if not isinstance(rationale, str) or not rationale.strip():
            raise ValueError('资产 %s 的视觉保留理由必须为非空文本' % item['id'])
        lines.append('<%s>: %s - %s' % (subject, status, rationale.strip()))
    for item in audio:
        configured = retention.get(item['id'], {})
        if not isinstance(configured, dict):
            raise ValueError('音频资产 %s 的 reference_retention 必须是包含 status/rationale 的对象' % item['id'])
        status = configured.get('status') or 'reference'
        rationale = configured.get('rationale') or '仅参考稳定音色与发声特征，不复制试听文本或无关环境声。'
        if status not in ('fully_copy', 'partially_copy', 'reference', 'weak_reference'):
            raise ValueError('音频资产 %s 的保留状态无效：%s' % (item['id'], status))
        if not isinstance(rationale, str) or not rationale.strip():
            raise ValueError('音频资产 %s 的保留理由必须为非空文本' % item['id'])
        lines.append('<%s>: %s - %s' % (a_labels[item['id']], status, rationale.strip()))

    lines.append('detailed_description:')
    settings = project.get('settings', {})
    style = settings.get('style_words') or settings.get('visual_style') or '项目已确认的视觉风格'
    authored_detail = str((segment.get('prompt') or {}).get('h3_detailed_description') or '').strip()
    shot_blocks = ([] if authored_detail else
                   _compile_shot_blocks(support._segment_description(project, segment)))
    if not shot_blocks and not authored_detail:
        raise ValueError('段 %s 缺少可见镜头正文' % segment.get('id'))
    # Preferred authoring path: a complete, playback-ordered Chinese H3 body may be
    # supplied in prompt.h3_detailed_description. It must contain the exact dialogue
    # once, in its actual temporal position. The exporter never translates or appends
    # dialogue after all shots on this path.
    if not authored_detail:
        lines.append('[Shot 1] 视觉风格：%s。保持符合年龄的角色体态与既定光照，动作中按以下方式使用精确视觉参考：' % style)
        for item in visuals:
            sub = s_labels[item['id']]
            pic = visual_labels[item['id']]
            if item.get('role') == 'identity':
                lines.append('保持 <%s> 与 <%s> 一致，包括原有脸型几何、比例与服装；只在原构图实际出现的范围内呈现该主体。' % (sub, pic))
            elif item.get('role') == 'group':
                lines.append('将 <%s> / <%s> 作为同一群体的多人视觉参考；保持前景重点成员各自不同的脸部结构与服饰，保留前中后景空间层次，背景群众可自然降低细节但不能把前景脸模糊成色块；不同成员的表情、视线和动作按剧情分别呈现，禁止复制、镜像或合并人脸。' % (sub, pic))
            elif item.get('role') == 'space':
                lines.append('动作发生在 <%s> 中，空间布局、家具几何与光照与 <%s> 一致；源场景参考为无人空镜，但本镜可以有剧本人物。' % (sub, pic))
            else:
                lines.append('将 <%s> 作为来自 <%s> 的%s参考使用，保留其既定职责，不新造剧情元素。' %
                             (sub, pic, item.get('role') or '视觉'))
    source = {record['id']: record for record in project.get('source_lines', [])}
    if authored_detail:
        lines.append(authored_detail)
        spoken = [_line_for_dialogue(project, entry) for entry in segment.get('dialogue', [])
                  if entry.get('channel') != 'on_screen_text' and _line_for_dialogue(project, entry)]
        authored_dialogue = [match.strip() for match in support.SPOKEN.findall(authored_detail)]
        if authored_dialogue != spoken:
            raise ValueError('段 %s 的 h3_detailed_description 必须按项目原顺序逐句包含全部对白且每句恰好一次' %
                             segment.get('id'))
        for entry in segment.get('dialogue', []):
            if entry.get('channel') == 'on_screen_text':
                continue
            owner = entry.get('speaker_id') or source.get(entry.get('line_id'), {}).get('speaker_id')
            if not owner or owner not in speakers:
                raise ValueError('段 %s 的有声台词缺少稳定说话人身份' % segment.get('id'))
            voice_asset = next((item for item in audio if item.get('character_id') == owner), None)
            if not voice_asset:
                raise ValueError('段 %s 的台词没有引用对应声音资产：%s' % (segment.get('id'), owner))
            wording = _line_for_dialogue(project, entry)
            speaker_marker = '(%s) says:' % speakers[owner]
            dialogue_pattern = re.compile(
                re.escape(speaker_marker) + r'\s*<d>\s*\[[^\]]+\]\s*'
                + re.escape(wording) + r'\s*</d>')
            matches = list(dialogue_pattern.finditer(authored_detail))
            if len(matches) != 1:
                raise ValueError('段 %s 的台词必须恰好一次绑定到正确声音身份 (%s)' %
                                 (segment.get('id'), speakers[owner]))
            previous_end = authored_detail.rfind('</d>', 0, matches[0].start())
            previous_shot = authored_detail.rfind('[Shot ', 0, matches[0].start())
            clause_start = max(previous_end + len('</d>'), previous_shot)
            clause_prefix = authored_detail[clause_start:matches[0].start()]
            audio_token = '<%s>' % a_labels[voice_asset['id']]
            if audio_token not in clause_prefix:
                raise ValueError('段 %s 的该句台词前必须在同一镜头/台词单元中引用对应音频资产 <%s>' %
                                 (segment.get('id'), a_labels[voice_asset['id']]))
    else:
        lines.append(_safe_prompt_text(shot_blocks[0]))
        for shot_index, shot_text in enumerate(shot_blocks[1:], 2):
            lines.append('[Shot %d] %s' % (shot_index, _safe_prompt_text(shot_text)))

    # Compatibility fallback for older project files. New Skill output must use
    # h3_detailed_description whenever dialogue and visual beats interleave.
    for entry in ([] if authored_detail else segment.get('dialogue', [])):
        if entry.get('channel') == 'on_screen_text':
            continue
        who = entry.get('speaker_id') or source.get(entry.get('line_id'), {}).get('speaker_id')
        if not who or who not in speakers:
            raise ValueError('台词缺少声音主人：段 %s' % segment.get('id'))
        sn = speakers[who]
        text = _line_for_dialogue(project, entry)
        if not text:
            continue
        voice_asset = next((item for item in audio if item.get('character_id') == who), None)
        if not voice_asset:
            raise ValueError('段 %s 的台词没有引用对应声音资产：%s' % (segment.get('id'), who))
        visual = next((item for item in visuals if item.get('character_id') == who), None)
        subject = ('<%s> ' % s_labels[visual['id']]) if visual else ''
        acoustic = '<%s>' % a_labels[voice_asset['id']]
        language = source.get(entry.get('line_id'), {}).get('language') or 'Chinese'
        ch = entry.get('channel') or 'diegetic'
        if ch == 'inner_voice':
            lead = '作为内心声，%s(%s) 使用 %s 的稳定音色，双唇保持闭合，不做口型：' % (subject, sn, acoustic)
        elif ch == 'voiceover':
            lead = '画外，%s(%s) 以 %s 的稳定音色说话，画面内看不到发声的嘴：' % (subject, sn, acoustic)
        else:
            lead = '%s(%s) 现场开口，使用 %s 的稳定音色并配合自然口型：' % (subject, sn, acoustic)
        delivery = str(entry.get('delivery') or '').strip()
        # 演绎说明并进同一句，避免出现“…口型： 演绎：”这类叠冒号。
        base = lead.rstrip('，。：')
        lead = (base + '，演绎：' + delivery + '。') if delivery else (base + '。')
        # Exact dialogue bytes are preserved, and all dialogue appears only inside <d>.
        lines.append(lead + ' (%s) says: <d>[%s] %s</d>' %
                     (sn, language, text))

    used_voices = {entry.get('speaker_id') or source.get(entry.get('line_id'), {}).get('speaker_id')
                   for entry in segment.get('dialogue', []) if entry.get('channel') != 'on_screen_text'}
    for item in audio:
        if item.get('character_id') not in used_voices:
            lines.append('若剧本动作中的非语言声音使用 <%s>，只参考其既定声音质感；不生成台词，也不播放试听文本。'
                         % a_labels[item['id']])

    prompt_data = segment.get('prompt') or {}
    soundscape_value = _safe_prompt_text(prompt_data.get('soundscape'))
    complete_silence = prompt_data.get('complete_silence') is True
    if soundscape_value.casefold() == 'n/a' and not complete_silence:
        raise ValueError('段 %s 只有用户明确要求整段完全静音时，overall_soundscape 才能使用 N/A' % segment.get('id'))
    music = _music_text(prompt_data.get('music'))
    if complete_silence:
        if soundscape_value and soundscape_value.casefold() != 'n/a':
            raise ValueError('段 %s 设置 complete_silence=true 时，不得同时填写环境声内容' % segment.get('id'))
        if music != 'N/A':
            raise ValueError('段 %s 设置 complete_silence=true 时，non_diegetic_music 也必须为 N/A' % segment.get('id'))
        if any(entry.get('channel') != 'on_screen_text' and _line_for_dialogue(project, entry)
               for entry in segment.get('dialogue', [])):
            raise ValueError('段 %s 含有声对白，不能将 overall_soundscape 标记为整段完全静音' % segment.get('id'))
        if audio:
            raise ValueError('段 %s 设置 complete_silence=true 时，不得引用音频资产' % segment.get('id'))
        soundscape = 'N/A'
    else:
        soundscape = soundscape_value or '无额外环境声；仅保留画面动作自然产生的声音。'
    lines.append('overall_soundscape: %s' % _safe_prompt_text(soundscape))
    lines.append('non_diegetic_music: %s' % _safe_prompt_text(music))
    lines.append('')
    return '\n'.join(lines)


def render_full(project: dict, export: dict) -> str:
    _validate_sequence_plans(project)
    warnings = []
    assets = support._asset_block(project, export, warnings)
    header = [
        '【项目】%s' % (project.get('name') or project.get('project_id') or 'H3完整项目'),
        '【视频模型】MiniMax H3',
        '【视频画幅】%s（在实际视频生成入口设置）' % (project.get('settings', {}).get('aspect_ratio') or '按项目配置'),
        '【导出模式】H3 Ref2VA full-reference（六字段中文正文，逐段显式 Picture/Subject/Audio）；资产显示名（编号_主体_区别）为全局标识，H3槽位每段重排。',
        '【交付】单份完整文本，不自动分批，不改变原文／台词／时长；声音资产为参考提示词时须先生成并绑定真实音频。',
        '【重要】未连接实际 eggs 导入器或真实媒体前，不能宣称六字段已在接收端解析并自动绑定。',
        '',
    ]
    body = []
    for i, segment in enumerate(project.get('segments', []), 1):
        refs = _get_references(project, segment)
        body.append(_entry_to_text(project, segment, refs, export, i))
    return '\n'.join(header + assets + ['# 二、分镜脚本', ''] + body).rstrip() + '\n'


def parse_six_fields(block: str, index: int) -> dict[str, str]:
    """Read the six ordered, nonempty H3 fields of one segment."""
    headings = list(FIELD_HEADER.finditer(block))
    if tuple(match[1] for match in headings) != SIX_FIELDS:
        raise ValueError('第 %s 段必须依次包含六个唯一H3字段：%s' % (index, '、'.join(SIX_FIELDS)))
    fields = {}
    for i, match in enumerate(headings):
        value = block[match.end():headings[i + 1].start() if i + 1 < len(headings) else len(block)].strip()
        if not value:
            raise ValueError('第 %s 段H3字段 %s 必须有内容' % (index, match[1]))
        fields[match[1]] = value
    return fields


def structural_check(text: str, project: dict, export: dict) -> tuple[int, int]:
    """Minimal deterministic check during export; NOT repeated model QA or semantic approval."""
    _validate_sequence_plans(project)
    heading = list(support.HEAD.finditer(text))
    segments = project.get('segments', [])
    if len(heading) != len(segments):
        raise ValueError('分镜段数不完整：原项目 %s，输出 %s' % (len(segments), len(heading)))
    expected_names = {}
    for item in project.get('assets', []):
        ident = item['id']
        expected_names[ident] = support.display_asset_name(
            export['asset_numbering'][ident], export['asset_names'].get(ident, ident))
    known = set(expected_names.values())
    cards = [m.group(1) for m in support.ASSET_TITLE.finditer(text)]
    expected_cards = set(known)
    if len(cards) != len(set(cards)) or set(cards) != expected_cards:
        raise ValueError('资产卡名称必须与项目登记资产完整且唯一对应')
    for index, (head, segment) in enumerate(zip(heading, segments), 1):
        if int(head[1]) != index:
            raise ValueError('段号不连续：第 %s 段' % index)
        if float(head[2]) != float(segment['duration']):
            raise ValueError('分镜时长与原项目不一致：第 %s 段' % index)
        block = text[head.end(): heading[index].start() if index < len(heading) else len(text)]
        matches = list(support.REFERENCE.finditer(block))
        if len(matches) != 1:
            raise ValueError('第 %s 段缺少唯一“引用资产”行' % index)
        ids = [m.group(1) for m in ASSET_REF.finditer(matches[0][1])]
        if not ids or any(ident not in known for ident in ids) or len(ids) != len(set(ids)):
            raise ValueError('第 %s 段引用了不存在或重复的资产名' % index)
        expected_refs = [expected_names[item['id']] for item in _get_references(project, segment)]
        if ids != expected_refs:
            raise ValueError('第 %s 段引用资产与项目登记引用或顺序不一致' % index)
        fields = parse_six_fields(block, index)
        # Each declared visual/audio reference must be used again within detailed_description.
        detail = fields['detailed_description']
        shot_labels = [int(value) for value in re.findall(r'\[Shot\s+(\d+)\]', detail)]
        cut_anchors = list(SHOT_CUT.finditer(detail))
        if not shot_labels or shot_labels != list(range(1, len(shot_labels) + 1)):
            raise ValueError('第 %s 段镜头编号必须从 Shot 1 开始且连续唯一' % index)
        if len(cut_anchors) != len(shot_labels) - 1:
            raise ValueError('第 %s 段镜头数量必须与真实切点数量一致' % index)
        cut_seconds = []
        for anchor in cut_anchors:
            minutes, seconds = anchor.group(1).split(':')
            cut_seconds.append(int(minutes) * 60 + float(seconds))
        if any(left >= right for left, right in zip(cut_seconds, cut_seconds[1:])):
            raise ValueError('第 %s 段切点时间必须严格递增' % index)
        if cut_seconds and cut_seconds[-1] >= float(segment['duration']):
            raise ValueError('第 %s 段切点必须早于本段生成时长' % index)
        declared_subjects = set(re.findall(r'<Subject \d+>', fields['subject_definitions']))
        declared_pictures = set(re.findall(r'<Picture \d+>', fields['subject_definitions']))
        declared_audio = set(re.findall(r'<Audio \d+>', fields['subject_definitions']))
        declared_video = set(re.findall(r'<Video \d+>', fields['subject_definitions']))
        declared = declared_subjects | declared_pictures | declared_audio | declared_video
        if not declared:
            raise ValueError('第 %s 段必须定义全参考素材' % index)
        for token in declared:
            if token not in detail:
                raise ValueError('第 %s 段在H3正文没有实际调用 %s' % (index, token))
        used = set(re.findall(r'<(?:Subject|Picture|Audio|Video) \d+>', detail))
        if used != declared:
            raise ValueError('第 %s 段H3正文素材调用必须与 subject_definitions 一致' % index)
        original_dialogue = [_line_for_dialogue(project, x) for x in segment.get('dialogue', [])
                             if x.get('channel') != 'on_screen_text']
        generated_dialogue = [match.strip() for match in support.SPOKEN.findall(detail)]
        if generated_dialogue != original_dialogue:
            raise ValueError('第 %s 段对白原句或顺序发生变化' % index)
        # 画内文字硬规则：必须用英文直双引号逐字包裹原文（不翻译、不改标点）。
        # 注意：不得复用外层参数名 text，避免遮蔽函数入参的正文。
        lines_by_id = {x['id']: x for x in project.get('source_lines', [])}
        for entry in segment.get('dialogue', []):
            if entry.get('channel') != 'on_screen_text':
                continue
            screen_text = entry.get('text') or lines_by_id.get(entry.get('line_id'), {}).get('text', '')
            if screen_text and ('"%s"' % screen_text) not in detail:
                raise ValueError('第 %s 段画内文字未用英文直双引号逐字包裹："%s"' % (index, screen_text))
    return len(heading), len(cards)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description='MiniMax H3逐段全参考 + 单文件资产导入文本导出')
    sub = parser.add_subparsers(dest='command', required=True)
    ex = sub.add_parser('export', help='生成包含全部资产卡与六字段分镜的完整TXT')
    ex.add_argument('project', help='已确认剧情/分镜对应项目 JSON')
    ex.add_argument('-o', '--out', required=True, help='TXT完整输出路径（不得覆盖输入项目）')
    args = parser.parse_args(argv)
    try:
        source = Path(args.project).resolve()
        target = Path(args.out).resolve()
        if source == target or support.sidecar_path(source).resolve() == target:
            raise ValueError('禁止覆盖输入项目或编号侧车')
        original = json.loads(source.read_text(encoding='utf-8-sig'))
        project = prepare_project(original)
        export = support.build_numbering(project, support.load_numbering(source))
        issues = support._export_data_issues(project, export)
        errors = [x for x in issues if x['severity'] == 'error']
        if errors:
            raise ValueError('项目结构错误：' + '；'.join(x['message'] for x in errors[:5]))
        text = render_full(project, export)
        count, asset_count = structural_check(text, project, export)
        target.parent.mkdir(parents=True, exist_ok=True)
        # Do not overwrite source assets including registered local media.
        for record in project.get('assets', []):
            path = record.get('path')
            if path:
                resolved = (Path(path) if Path(path).is_absolute() else source.parent / path).resolve()
                if target == resolved:
                    raise ValueError('导出输出与已登记素材文件冲突')
        target.write_text(text, encoding='utf-8-sig')
        support.save_numbering(source, export)
        print('已写出：%s | %d 段 | %d 张资产卡 | %d 字符；未实际生成/绑定媒体或验证接收端。' %
              (target, count, asset_count, len(text)))
        return 0
    except (OSError, ValueError, TypeError, AttributeError, KeyError, OverflowError) as err:
        print('导出失败：%s' % err, file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
