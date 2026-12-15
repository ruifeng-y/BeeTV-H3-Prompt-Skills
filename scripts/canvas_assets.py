#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Asset-card, stable numbering and continuity helpers for H3 Ref2VA export."""
from __future__ import annotations
import copy
import json
import math
import re
import unicodedata
from decimal import Decimal
from pathlib import Path

HEAD = re.compile(r'^\s*【第\s*(\d+)\s*段\s*[｜|]\s*(\d+(?:\.\d+)?)\s*秒】[^\S\n]*$', re.M)
REFERENCE = re.compile(r'^\s*(?:引用资产|参考资产|资产引用)\s*[:：]\s*(.+)$', re.M)
SPOKEN = re.compile(r'<d>\s*\[[^\]]+\]\s*(.*?)</d>', re.S)
# 项目内 posture 为固定枚举，正文统一输出中文表述；未登记的值原样保留。
POSTURE_ZH = {'seated': '坐着', 'standing': '站着', 'lying': '躺着',
              'kneeling': '跪着', 'crouching': '蹲着', 'leaning': '倚靠着'}
RATIOS = {'16:9', '9:16', '1:1', '4:3', '3:4', '3:2', '2:3', '21:9'}
ROLE_LABEL = {'identity':'角色参考', 'group':'群像参考', 'space':'场景参考', 'style':'风格参考',
              'first_frame':'首帧参考', 'last_frame':'尾帧参考',
              'continuity':'连续性参考', 'voice':'声音参考'}
# 全局资产编号制式：类别字母前缀 + 类内连续数字；显示资产名 = 编号_主体_区别，纯下划线。
# 引用资产行写作 @显示资产名；@ 只用于引用资产行，其余位置写裸名称。
ROLE_PREFIX = {'identity': 'C', 'group': 'G', 'space': 'SC', 'voice': 'V', 'style': 'ST',
               'first_frame': 'F', 'last_frame': 'L', 'continuity': 'K'}
DEFAULT_ROLE_PREFIX = 'SC'
ASSET_NUMBER_RE = r'(?:C|SC|V|G|PR|ST|F|L|K)\d+[A-Za-z]*'
ASSET_TITLE = re.compile(r'^## ((?:C|SC|V|G|PR|ST|F|L|K)\d+_[^\s；;，,、]+)[^\S\n]*$', re.M)
ASSET_REF_TOKEN = re.compile(r'@((?:C|SC|V|G|PR|ST|F|L|K)\d+_[^\s；;，,、]+)')


def display_asset_name(number: str, base: str) -> str:
    """显示资产名 = 编号_主体_区别；编号与基础名分开登记，拼接只发生在显示层。"""
    return '%s_%s' % (number, base)
DEFAULT_RATIO = {'identity': '2:3', 'group': '16:9', 'space': '16:9', 'style': '16:9'}
PROJECT_RATIO_ROLES = {'first_frame', 'last_frame', 'continuity'}
RATIO_LESS_ROLES = {'voice'}
FALLBACK_RATIO = '16:9'
FRAME_ROLE_LABELS = {ROLE_LABEL[role] for role in PROJECT_RATIO_ROLES}
SIDECAR_SUFFIX = '.canvas-export.json'

def sidecar_path(project_path) -> Path:
    """编号侧车文件：与项目同级、同名换后缀，不改动 project.json 本身。"""
    return Path(project_path).with_suffix(SIDECAR_SUFFIX)


def load_numbering(project_path) -> dict:
    """读取项目编号侧车，沿用已经登记的图号、名称和声音身份。"""
    path = sidecar_path(project_path)
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError) as exc:
            raise ValueError('无法读取编号侧车 %s：%s' % (path, exc))
        if isinstance(data, dict):
            return data
        raise ValueError('编号侧车 %s 顶层不是对象；不能丢弃历史编号后重新分配' % path)
    return {}


def build_numbering(project: dict, stored: dict) -> dict:
    """沿用侧车里已发过的编号，只为新资产/新角色追加，不改动已有对应关系。"""
    export = dict(stored or {})
    assets = project.get('assets', [])
    characters = project.get('characters', [])

    numbers = dict(export.get('asset_numbering') or {})
    used = set(numbers.values())
    counters = {}
    for record in assets:
        ident = record.get('id')
        if not ident or ident in numbers:
            continue
        prefix = ROLE_PREFIX.get(record.get('role'), DEFAULT_ROLE_PREFIX)
        index = counters.get(prefix, 1)
        while ('%s%d' % (prefix, index)) in used:
            index += 1
        numbers[ident] = '%s%d' % (prefix, index)
        used.add(numbers[ident])
        counters[prefix] = index + 1

    speakers = dict(export.get('speaker_numbering') or {})
    used_s = set(speakers.values())
    counter = 1
    for record in characters:
        ident = record.get('id')
        if not ident or ident in speakers:
            continue
        while ('S%d' % counter) in used_s:
            counter += 1
        speakers[ident] = 'S%d' % counter
        used_s.add('S%d' % counter)
        counter += 1

    export['asset_numbering'] = numbers
    export['speaker_numbering'] = speakers
    export['asset_names'] = _build_asset_names(project, export)
    return export


def save_numbering(project_path, export: dict) -> Path:
    path = sidecar_path(project_path)
    path.write_text(json.dumps(export, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return path


def _finite_number(value) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value)
    except (OverflowError, TypeError, ValueError):
        return False


def _seconds_text(value) -> str:
    """禁止 NaN/Inf/布尔值；用十进制正文避免 %g 导出科学计数法或截断精度。"""
    if not _finite_number(value) or value <= 0:
        raise ValueError('invalid_duration：生成时长必须是有限正数，实际为 %r' % value)
    result = format(Decimal(str(value)), 'f')
    return result.rstrip('0').rstrip('.') if '.' in result else result


def _issue(code, message, where='', severity='error') -> dict:
    return {'code': code, 'message': message, 'where': where, 'severity': severity}


def _duration_issues(project: dict) -> list[dict]:
    """检查实际生成秒数、已配置的上下限及可选成片目标的数值类型。"""
    issues = []
    settings = project.get('settings', {})
    if not isinstance(settings, dict):
        return [_issue('project_structure', 'settings 必须是对象', '$.settings')]
    bounds = {}
    for name in ('generation_min_seconds', 'generation_max_seconds'):
        if name in settings:
            value = settings[name]
            if not _finite_number(value) or value <= 0:
                issues.append(_issue('duration_bounds', '%s 必须是有限正数' % name, '$.settings.' + name))
            else:
                bounds[name] = value
    minimum, maximum = bounds.get('generation_min_seconds'), bounds.get('generation_max_seconds')
    if minimum is not None and maximum is not None and minimum > maximum:
        issues.append(_issue('duration_bounds', '生成时长下限不得大于上限', '$.settings'))

    for i, segment in enumerate(project.get('segments', [])):
        if not isinstance(segment, dict):
            continue
        path = '$.segments[%d]' % i
        duration = segment.get('duration')
        valid_duration = _finite_number(duration) and duration > 0
        if not valid_duration:
            issues.append(_issue('invalid_duration', 'duration 必须是有限正数，不能是字符串或布尔值', path + '.duration'))
        elif ((minimum is not None and duration < minimum)
              or (maximum is not None and duration > maximum)):
            issues.append(_issue('duration_bounds', '生成时长 %s 超出项目配置的 %s..%s 秒'
                                 % (duration, minimum if minimum is not None else '未设下限',
                                    maximum if maximum is not None else '未设上限'), path + '.duration'))
        if 'target_duration' in segment:
            target = segment['target_duration']
            if not _finite_number(target) or target <= 0:
                issues.append(_issue('target_duration', '可选 target_duration 必须是有限正数', path + '.target_duration'))
    return issues


def _export_data_issues(project: dict, export: dict) -> list[dict]:
    """检查导出器消费的项目数据，阻止丢引用和丢台词。"""
    if not isinstance(project, dict):
        return [_issue('project_structure', '项目必须是 JSON 对象')]
    from studio_contract import model_settings_issues

    issues = []
    settings = project.get('settings', {})
    if isinstance(settings, dict):
        for item in model_settings_issues(settings, require_video=project.get('schema_version') == 1):
            issues.append(_issue(item['code'], item['message'], item['path']))
    tables = {}
    for name in ('characters', 'scenes', 'assets', 'source_lines', 'segments'):
        records = project.get(name, [])
        if not isinstance(records, list):
            issues.append(_issue('project_structure', '%s 必须是数组' % name, '$.' + name))
            continue
        table = {}
        for i, record in enumerate(records):
            where = '$.%s[%d]' % (name, i)
            if not isinstance(record, dict) or not isinstance(record.get('id'), str) or not record['id'].strip():
                issues.append(_issue('project_structure', '记录必须有非空字符串 id', where))
                continue
            if record['id'] in table:
                issues.append(_issue('duplicate_id', '重复 id：%s' % record['id'], where + '.id'))
            table[record['id']] = record
        tables[name] = table
    if len(tables) != 5:
        return issues
    issues.extend(_duration_issues(project))
    for field, pattern in (('asset_numbering', ASSET_NUMBER_RE), ('speaker_numbering', r'S\d+')):
        used = set()
        numbering = export.get(field, {})
        if not isinstance(numbering, dict):
            issues.append(_issue('numbering_invalid', '%s 必须是对象' % field, field))
            continue
        for ident, number in numbering.items():
            if not isinstance(number, str) or not re.fullmatch(pattern, number):
                issues.append(_issue('numbering_invalid', '侧车中 %s 的编号无效，不自动重排' % ident, field))
            elif number in used:
                issues.append(_issue('numbering_collision', '侧车编号 %s 分配给多个 id，不自动重排' % number, field))
            else:
                used.add(number)
    try:
        names = _build_asset_names(project, export)
    except ValueError as exc:
        code, _, message = str(exc).partition('：')
        issues.append(_issue(code, message, 'asset_names'))
        names = {}
    used_names = {}
    for ident, name in names.items():
        key = _asset_name_key(name)
        if re.search(r'\s', name):
            issues.append(_issue('asset_name_spacing',
                                 '资产 %s 的名称「%s」含空白；制式为 编号_主体_区别，纯下划线连接'
                                 % (ident, name), 'asset_names.' + ident, 'warning'))
        if key in used_names and used_names[key] != ident:
            issues.append(_issue('asset_name_collision',
                                 '资产 %s 与 %s 共用显示名「%s」；请用“主体_区别”的下划线区别段区分'
                                 % (used_names[key], ident, name), 'asset_names.' + ident))
        else:
            used_names[key] = ident
    for ident, asset in tables['assets'].items():
        for field, table in (('character_id', 'characters'), ('scene_id', 'scenes')):
            link = asset.get(field)
            if link is not None and (not isinstance(link, str) or link not in tables[table]):
                issues.append(_issue('asset_owner_unknown', '资产 %s 的 %s 未登记' % (ident, field), ident))
        if ident not in export.get('asset_numbering', {}):
            issues.append(_issue('numbering_missing', '资产 %s 没有导出编号' % ident, ident))
    counts = {ident: 0 for ident in tables['source_lines']}
    previous_source = -1
    for i, segment in enumerate(project.get('segments', [])):
        if not isinstance(segment, dict):
            continue
        path = '$.segments[%d]' % i
        references = segment.get('references', [])
        if not isinstance(references, list):
            issues.append(_issue('project_structure', 'references 必须是数组', path + '.references'))
            references = []
        seen = set()
        for j, reference in enumerate(references):
            rp = '%s.references[%d]' % (path, j)
            ident = reference.get('asset_id') if isinstance(reference, dict) else None
            if not isinstance(ident, str) or ident not in tables['assets']:
                issues.append(_issue('reference_unknown', '引用资产未登记：%s；不能静默省略' % ident, rp))
                continue
            if ident in seen:
                issues.append(_issue('reference_duplicate', '同段重复引用资产 %s' % ident, rp))
            seen.add(ident)
            if reference.get('role') is not None and reference['role'] != tables['assets'][ident].get('role'):
                issues.append(_issue('reference_role', '引用用途与资产登记用途不一致', rp))
        dialogue = segment.get('dialogue', [])
        if not isinstance(dialogue, list):
            issues.append(_issue('project_structure', 'dialogue 必须是数组', path + '.dialogue'))
            continue
        for j, entry in enumerate(dialogue):
            dp = '%s.dialogue[%d]' % (path, j)
            if not isinstance(entry, dict):
                issues.append(_issue('project_structure', '台词条目必须是对象', dp))
                continue
            line_id = entry.get('line_id')
            line = tables['source_lines'].get(line_id, {}) if isinstance(line_id, str) else {}
            if line_id is not None and not line:
                issues.append(_issue('dialogue_line', '台词引用了未登记原文单元 %s' % line_id, dp))
            text = entry.get('text', line.get('text', ''))
            if not isinstance(text, str) or not text.strip():
                issues.append(_issue('dialogue_text', '台词为空或不是字符串，不能静默省略', dp))
            elif line and text != line.get('text'):
                issues.append(_issue('dialogue_text', '台词与登记原文不一致（包括标点和空白）', dp))
            elif text != text.strip():
                issues.append(_issue('dialogue_boundary_whitespace',
                                     '原句含边界空白；导出保留原字节，但画布提取可能吞掉开头空白，请核对', dp, 'warning'))
            if entry.get('channel') != 'on_screen_text':
                cid = entry.get('speaker_id') or line.get('speaker_id')
                if not isinstance(cid, str) or cid not in tables['characters']:
                    issues.append(_issue('speaker_unknown', '有声台词的说话人未登记', dp))
                elif line.get('speaker_id') is not None and cid != line['speaker_id']:
                    issues.append(_issue('speaker_drift', '条目改换了原文单元的声音主人', dp))
                if line:
                    counts[line_id] += 1
                    if 'audible' in line and line['audible'] is not True:
                        issues.append(_issue('dialogue_not_audible', '原文单元未声明可听，却被挂成声音', dp))
                    offset = line.get('start')
                    if isinstance(offset, int) and not isinstance(offset, bool):
                        if offset < previous_source:
                            issues.append(_issue('dialogue_order', '输出台词顺序倒退，不能改变登记原文顺序', dp))
                        previous_source = max(previous_source, offset)
                elif line_id is None:
                    issues.append(_issue('source_coverage_unavailable', '台词未关联 source_lines，只能检查文本格式，不能证明原文覆盖',
                                         dp, 'warning'))
            if 'start' in entry or 'end' in entry:
                start, end, duration = entry.get('start'), entry.get('end'), segment.get('duration')
                window_ok = (_finite_number(start) and _finite_number(end) and _finite_number(duration)
                             and 0 <= start < end <= duration)
                if not window_ok:
                    issues.append(_issue('dialogue_window', '台词窗口必须位于实际生成时长内', dp))
                estimate = entry.get('estimated_seconds')
                if estimate is not None:
                    if not _finite_number(estimate) or estimate < 0:
                        issues.append(_issue('dialogue_estimate', 'estimated_seconds 必须是有限非负数', dp))
                    elif window_ok and estimate > end - start:
                        issues.append(_issue('dialogue_fit', '预计声音长度超过分配的生成时间窗口', dp))
    for ident, line in tables['source_lines'].items():
        if line.get('audible') is True and counts[ident] != 1:
            issues.append(_issue('audible_coverage', '有声原文单元 %s 应出现一次，实际 %d 次' % (ident, counts[ident]),
                                 '$.source_lines.' + ident))
    return issues


def validate_project(project: dict, export: dict, base_dir=None, ready=False) -> list[dict]:
    """完整 v1 复用既有契约；简化项目仍可草稿导出，不冒充 ready。"""
    issues = _export_data_issues(project, export)
    if isinstance(project, dict) and 'schema_version' in project and project.get('schema_version') != 1:
        issues.append(_issue('schema_version', '仅支持已登记的 schema_version=1；省略版本的简化项目只能作为草稿'))
    if isinstance(project, dict) and project.get('schema_version') == 1 and base_dir is not None:
        from studio_contract import validate
        report = validate(project, Path(base_dir), ready=ready)
        for group, severity in (('errors', 'error'), ('warnings', 'warning')):
            for item in report[group]:
                issues.append(_issue(item['code'], item['message'], item.get('path', ''), severity))
    elif ready:
        issues.append(_issue('ready_contract_required', '--ready 需要完整 schema_version=1 项目及原文/素材文件校验'))
    unique = {}
    for issue in issues:
        unique.setdefault((issue['code'], issue['where'], issue['severity']), issue)
    return list(unique.values())


def _ratio_for(record: dict, export: dict, project_ratio, warnings: list):
    """资产卡的建议画幅；音频类资产返回 None（不输出画幅行）。

    - 侧车里的 asset_ratios 覆盖优先；
    - 首帧/尾帧/连续性参考是图像，必须与视频画幅一致，取项目 settings.aspect_ratio；
    - 声音参考是音频，没有画幅；
    - 其余按角色默认（人物定妆 2:3、群像/场景/风格 16:9）。
    """
    role = record.get('role')
    if role in RATIO_LESS_ROLES:
        return None
    override = (export.get('asset_ratios') or {}).get(record.get('id'))
    if override in RATIOS:
        return override
    if role in PROJECT_RATIO_ROLES:
        if project_ratio in RATIOS:
            return project_ratio
        warnings.append('资产 %s 的角色是「%s」，画幅需与视频一致，但项目 settings.aspect_ratio '
                        '缺失或不可用（%s）；已按 %s 输出，请在项目里明确画幅'
                        % (record.get('id'), role, project_ratio or '未填', FALLBACK_RATIO))
        return FALLBACK_RATIO
    if role in DEFAULT_RATIO:
        return DEFAULT_RATIO[role]
    warnings.append('资产 %s 的角色「%s」不在本技能登记的角色里，已按 %s 输出建议画幅；'
                    '请改用登记角色（%s）'
                    % (record.get('id'), role or '未填', FALLBACK_RATIO, '/'.join(sorted(ROLE_LABEL))))
    return FALLBACK_RATIO


# --------------------------------------------------------------------------- 导出

def _scene_label(scene: dict, ident: str, number: str, warnings: list) -> str:
    """场景资产卡显示的资产名称：优先 scenes[].name，其次描述首句，最后回落内部 id。"""
    name = str(scene.get('name') or '').strip()
    if name:
        return name
    description = str(scene.get('description') or '').strip()
    if description:
        head = re.split(r'[，。、；,;.]', description)[0].strip()
        if head:
            label = head[:16] + ('…' if len(head) > 16 else '')
            warnings.append('场景资产 %s（%s）未提供显示名 scenes[].name，已用描述首句生成「%s」；'
                            '要固定显示名请在场景表补 name' % (number, ident, label))
            return label
    warnings.append('场景资产 %s（%s）既无 scenes[].name 也无 description，已用内部 id 作资产名称'
                    % (number, ident))
    return ident


def _asset_name_key(name: str) -> str:
    """保守识别仅全半角、大小写或空白不同的撞名；不改写实际显示名。"""
    return unicodedata.normalize('NFKC', ' '.join(name.split())).casefold()


def _checked_asset_name(value, where: str) -> str:
    if (not isinstance(value, str) or not value.strip() or value != value.strip()
            or any(unicodedata.category(char) in ('Cc', 'Cf') for char in value)):
        raise ValueError('asset_name_invalid：%s 必须是无首尾空白、无换行/隐藏控制符的非空单行名称' % where)
    return value


def _needs_voice_suffix(name: str) -> bool:
    return not any(token in name for token in ('声音', '音色', '内心声', '旁白', '播报'))


def _dedupe_voice_name(explicit: str, record: dict, characters: dict, scenes: dict) -> str:
    """Ensure voice assets do not keep the exact same display name as the related visual asset."""
    if record.get('role') != 'voice':
        return explicit
    target_names = set()
    owner = record.get('character_id')
    if owner and owner in characters:
        target_names.add(str(characters.get(owner, {}).get('name') or '').strip())
    scene_id = record.get('scene_id')
    if scene_id and scene_id in scenes:
        target_names.add(str(scenes.get(scene_id, {}).get('name') or '').strip())
    norm = _asset_name_key(explicit)
    if any(_asset_name_key(name) == norm for name in target_names if name):
        return explicit + ('_声音参考' if _needs_voice_suffix(explicit) else '')
    return explicit


def _base_asset_name(record: dict, characters: dict, scenes: dict, number: str, warnings: list) -> str:
    ident = record.get('id')
    owner, scene_link = record.get('character_id'), record.get('scene_id')
    if owner:
        name = str(characters.get(owner, {}).get('name') or ident)
        return name + '_声音参考' if record.get('role') == 'voice' else name
    if record.get('role') == 'space':
        scene = scenes.get(scene_link) if scene_link else scenes.get(ident)
        return _scene_label(scene or {}, ident, number, warnings)
    scene = scenes.get(scene_link) if scene_link else {}
    name = str(scene.get('name') or '').strip() or ident
    if name == ident:
        warnings.append('资产 %s（%s）既未绑定角色（character_id）也未绑定场景（scene_id），'
                        '资产名称使用内部 id；请补归属或直接给出显示名' % (number, ident))
    return name


def _build_asset_names(project: dict, export: dict) -> dict:
    """首次使用显式名或稳定后缀；已发名称沿用侧车，不因重排/追加图片漂移。"""
    stored = export.get('asset_names', {})
    if not isinstance(stored, dict):
        raise ValueError('asset_name_invalid：侧车 asset_names 必须是对象，不能丢弃已发名称后重建')
    names = dict(stored)
    for ident, name in names.items():
        if not isinstance(ident, str) or not ident.strip():
            raise ValueError('asset_name_invalid：asset_names 的键必须是非空资产 ID')
        _checked_asset_name(name, 'asset_names.' + ident)

    assets = project.get('assets', [])
    characters = {c['id']: c for c in project.get('characters', [])}
    scenes = {s['id']: s for s in project.get('scenes', [])}
    numbers = export['asset_numbering']
    bases = {}
    counts = {}
    for record in assets:
        ident = record.get('id')
        if not ident:
            continue
        if 'name' in record:
            explicit = _checked_asset_name(record['name'], 'assets.' + ident + '.name')
            explicit = _dedupe_voice_name(explicit, record, characters, scenes)
            if ident in names and names[ident] != explicit:
                raise ValueError('asset_name_changed：资产 %s 的 name「%s」与已发名称「%s」不同；'
                                 '先按用户授权统一迁移项目、侧车与画布绑定，不能静默改名'
                                 % (ident, explicit, names[ident]))
            names[ident] = explicit
        base = _base_asset_name(record, characters, scenes, numbers.get(ident, ident), [])
        bases[ident] = _checked_asset_name(base, '资产 ' + ident + ' 的默认名称')
        key = _asset_name_key(base)
        counts[key] = counts.get(key, 0) + 1

    # 保留已删除资产的历史名称，防止新图接管画布里尚存在的旧卡。
    used = {_asset_name_key(name) for name in names.values()}
    for record in assets:
        ident = record.get('id')
        if not ident or ident in names:
            continue
        base = bases[ident]
        name = base
        if counts[_asset_name_key(base)] > 1 or _asset_name_key(name) in used:
            counter = 1
            stem = base if record.get('role') == 'voice' and record.get('character_id') else base + '_参考'
            name = '%s%d' % (stem, counter)
            while _asset_name_key(name) in used:
                counter += 1
                name = '%s%d' % (stem, counter)
        names[ident] = name
        used.add(_asset_name_key(name))
    return names


IDENTITY_KEYS = ('类型', '用途', '性别', '年龄感', '风格', '外貌设定', '发型', '体型',
                 '服装', '情绪基调', '负面约束')
SCENE_KEYS = ('类型', '用途', '风格', '空间布局', '材质陈设', '光线机位', '画面约束', '负面约束')
VOICE_KEYS = ('类型', '用途', '声音身份', '对应人物', '声音年龄', '语言',
              '核心声音身份', '发声与语言习惯', '角色情绪表达边界',
              '声音一致性约束', '初始参考音频生成要求', '初始试听文本')
GROUP_KEYS = ('类型', '用途', '风格', '群体身份', '人群规模', '人群构成',
              '个体辨识', '服饰差异', '空间分布', '表情与动作',
              '构图与景深', '连续性锚点', '画面约束', '负面约束')


def _prompt_fields(prompt: str, keys: tuple[str, ...]) -> dict[str, str]:
    """Read named fields while retaining the authored wording of every value."""
    names = '|'.join(re.escape(key) for key in keys)
    marker = re.compile(
        r'(?:^|\n)[ \t]*(?:- )?(?:[一二三四五六七八九十]+、)?(' + names + r')(?:（[^）]*）)?[:：][ \t]*'
        r'|【(' + names + r')】')
    matches = list(marker.finditer(prompt))
    result = {}
    for i, match in enumerate(matches):
        value = prompt[match.end():matches[i + 1].start() if i + 1 < len(matches) else len(prompt)].strip()
        key = match[1] or match[2]
        if value:
            result[key] = (result[key] + '\n' + value) if key in result else value
    if matches and prompt[:matches[0].start()].strip():
        prefix = prompt[:matches[0].start()].strip()
        primary = '外貌设定' if '外貌设定' in keys else '空间布局' if '空间布局' in keys else '核心声音身份'
        result[primary] = prefix + ('\n' + result[primary] if result.get(primary) else '')
    return result


def _asset_profile(record: dict, project: dict, export: dict) -> dict[str, str]:
    """Resolve the current project profile without rewriting confirmed prompts."""
    role = record.get('role')
    is_voice = role == 'voice' or record.get('kind') == 'audio'
    is_group = role == 'group'
    keys = VOICE_KEYS if is_voice else GROUP_KEYS if is_group else IDENTITY_KEYS if role == 'identity' else SCENE_KEYS
    owner = next((person for person in project.get('characters', [])
                  if person.get('id') == record.get('character_id')), {})
    scene = next((item for item in project.get('scenes', [])
                  if item.get('id') == record.get('scene_id')), {})
    profile = record.get('asset_profile') or {}
    if not profile:
        profile = (owner.get('voice_profile') if is_voice else
                   (owner.get('group_profile') or owner.get('asset_profile')) if is_group else
                   owner.get('asset_profile') if role == 'identity' else scene.get('asset_profile')) or {}
    prompt = str(record.get('prompt') or record.get('description') or '').strip()
    if record.get('status') == 'accepted' and prompt:
        profile = _prompt_fields(prompt, keys)
    elif not profile and prompt:
        profile = _prompt_fields(prompt, keys)
    if not isinstance(profile, dict):
        raise ValueError('资产 %s 的 asset_profile 必须是对象' % record.get('id'))
    result = {str(k): str(v).strip() for k, v in profile.items() if v is not None and str(v).strip()}
    primary = ('核心声音身份' if is_voice else '群体身份' if is_group else
               '外貌设定' if role == 'identity' else '空间布局')
    if not result and prompt:
        result[primary] = prompt
    style = str(export.get('style_words') or project.get('settings', {}).get('style_words') or
                project.get('settings', {}).get('visual_style') or '').strip()
    negative = str(record.get('negative') or export.get('negative_words') or '').strip()
    if is_voice:
        defaults = {'类型': '声音资产', '用途': '声音参考', '声音身份': '待登记声音身份',
                    '对应人物': str(owner.get('name') or '独立声音参考'),
                    '声音年龄': '符合该声音主人的实际年龄与声区阶段',
                    '语言': '标准自然普通话',
                    '核心声音身份': str(owner.get('voice_description') or '沿用已确认声音的稳定音色与年龄感'),
                    '发声与语言习惯': '语速、咬字与停顿按当前剧情演绎，不改变基础声纹',
                    '角色情绪表达边界': '情绪变化属于表演变化，不得改变基础声纹',
                    '声音一致性约束': '所有现场对白、内心声与画外声使用同一声音身份，禁止声纹漂移',
                    '初始参考音频生成要求': '单人纯人声干声，无配乐、环境音、混响和设备滤波，不添加额外对白',
                    '初始试听文本': '你好，我已经准备好了。（仅试听，不新增剧情台词）'}
        if owner.get('entity_type') == 'group':
            defaults.update({
                '对应人物': str(owner.get('name') or record.get('name') or '已登记群体') + '（集体身份，不对应单张人物肖像）',
                '核心声音身份': str(owner.get('voice_description') or '多名男女成员的独立声线自然错落叠合，具有真实人群的高低参差与先后错落；不是单人独白或整齐合唱。'),
                '发声与语言习惯': '多名成员按不同音高、音色和语速先后接续，必要时自然重叠；不是齐声朗读。',
                '初始参考音频生成要求': '群体分层干声：分别建立数名不同年龄、声区和音色的男女成员声线，再以自然先后与松散重叠方式组合；不使用单人独白模板；无配乐、环境音、混响或设备滤波。',
                '初始试听文本': '「人都到齐了么？」\\n「快看，测验开始了。」\\n「不知道这次谁会出风头。」表演要求：不同声部依次接续并有少量自然重叠，不齐声朗读。',
            })
    elif is_group:
        from asset_prompt_frame import group_fields
        defaults = group_fields(owner, visual_style=style)
    elif role == 'identity':
        from asset_prompt_frame import _age_label, _gender_label
        defaults = {'类型': '人物资产', '用途': '形象', '性别': _gender_label(owner),
                    '年龄感': _age_label(owner)[0], '风格': style or '符合项目既定风格',
                    '外貌设定': str(owner.get('description') or '符合该角色已确认形象'),
                    '发型': str(owner.get('hairstyle') or owner.get('hair') or '符合该角色已确认发型'),
                    '体型': str(owner.get('physique') or owner.get('body_type') or '符合该角色年龄与身份'),
                    '服装': str(owner.get('clothing') or owner.get('costume') or '沿用当前剧情已确认服装'),
                    '情绪基调': str(owner.get('mood') or '自然，具体情绪依当前剧情演绎'),
                    '负面约束': negative or '多人物拼贴，重复面孔，肢体畸形，文字水印'}
    else:
        defaults = {'类型': '场景资产', '用途': '场景', '风格': style or '符合项目既定风格',
                    '空间布局': str(scene.get('description') or '沿用已确认场景的空间布局'),
                    '材质陈设': '沿用场景已确认材质与陈设',
                    '光线机位': '沿用场景已确认光线与机位',
                    '画面约束': '单张场景参考，保持已确认空间关系',
                    '负面约束': negative or '多画面拼贴，文字水印'}
    result = {key: result.get(key) or value for key, value in defaults.items()}
    result['类型'] = defaults['类型']
    result['用途'] = defaults['用途']
    if is_voice:
        cid = record.get('character_id')
        sid = export.get('speaker_numbering', {}).get(cid)
        if sid:
            result['声音身份'] = sid
        names_map = export.get('asset_names') or {}
        linked = []
        for item in project.get('assets', []):
            if item.get('role') in ('identity', 'group') and item.get('character_id') == cid:
                num = export.get('asset_numbering', {}).get(item.get('id'))
                base = names_map.get(item.get('id'))
                if num:
                    linked.append(display_asset_name(num, base) if base else num)
        if any(linked):
            result['对应人物'] = '；'.join(linked)
    return result


def _asset_heading(display: str) -> str:
    return '## %s' % display


def _asset_block(project: dict, export: dict, warnings: list) -> list[str]:
    """Render one fixed asset-card format for every registered reference."""
    from asset_prompt_frame import field_lines
    numbers = export['asset_numbering']
    names = export.get('asset_names') or _build_asset_names(project, export)
    project_ratio = project.get('settings', {}).get('aspect_ratio')
    lines = ['# 一、人物／群像／场景／声音资产', '']
    for record in project.get('assets', []):
        ident = record.get('id')
        if ident not in numbers:
            continue
        role = record.get('role')
        is_voice = role == 'voice' or record.get('kind') == 'audio'
        is_group = role == 'group'
        number, name = numbers[ident], names[ident]
        display = display_asset_name(number, name)
        profile = _asset_profile(record, project, export)
        ratio = None if is_voice else _ratio_for(record, export, project_ratio, warnings)
        lines.extend((_asset_heading(display), '', f'- 资产编号：{number}', f'- 资产名称：{display}',
                      '- 用途：' + ('声音参考' if is_voice else ROLE_LABEL.get(role, '场景参考'))))
        if ratio:
            lines.append('- 建议画幅：' + ratio)
        lines.append('')
        keys = VOICE_KEYS if is_voice else GROUP_KEYS if is_group else IDENTITY_KEYS if role == 'identity' else SCENE_KEYS
        lines.extend(field_lines([(key, profile[key]) for key in keys]))
        lines.append('')
    return lines


def _on_screen_clause(project: dict, segment: dict) -> list[str]:
    """画内文字按规范嵌入正文：英文直双引号逐字保留原文，写清物理载体与谁能看到，
    不写成 (Sn) says: 台词，也不用 on-screen text ... reads: 一类元指令前缀。
    载体取 dialogue 条目或 source_line 的 carrier 字段；缺 carrier 时给出兜底句，
    仍保持引号逐字包裹与载体锚定要求。"""
    by_id = {line['id']: line for line in project.get('source_lines', [])}
    out = []
    for entry in segment.get('dialogue', []):
        if entry.get('channel') != 'on_screen_text':
            continue
        line = by_id.get(entry.get('line_id'), {})
        text = entry.get('text', line.get('text', ''))
        if not text:
            continue
        carrier = str(entry.get('carrier') or line.get('carrier') or '').strip()
        # 《短剧声音与归属规范》第八节与《全参考写作指南》5.1：画布文本路径中必要无声文字
        # 直接嵌入描述句，用英文直双引号 " 逐字保留原本语言、字句与标点，不翻译、不改标点，
        # 并写清物理载体与谁能看到；不挂 says，不用元指令前缀。显示窗口保留在项目时间表里，
        # 不把秒数预算塞进模型正文；此条始终无声。
        if carrier:
            out.append('%s上浮现"%s"的逐字可见文字，停留约三秒供人读清。' % (carrier, text))
        else:
            out.append('画面中的实物载体上浮现"%s"的逐字可见文字，写明该载体与谁能看到，停留约三秒供人读清。' % text)
    return out



def _character_name(project: dict, ident: str) -> str:
    for index, character in enumerate(project.get('characters', []), 1):
        if character.get('id') == ident:
            return str(character.get('name') or character.get('description') or '人物%d' % index).strip()
    raise ValueError('state_character：可见状态引用了未登记角色，不能把内部 id 当人物名称')


def _physical_people(segment: dict) -> set:
    """有实例声明时只把 physical 视为画内实体，不把系统/手机影像/记忆变成在场肉身。"""
    instances = segment.get('visible_instances', [])
    if instances:
        return {item.get('character_id') for item in instances
                if isinstance(item, dict) and item.get('representation') == 'physical'}
    # 空实例表不吞掉已声明的实际初始人物状态；不按全局角色表或对白说话人补实体。
    state = segment.get('entry_state') or {}
    return set(state.get('characters', {})) if isinstance(state, dict) else set()





def _visual_state(project: dict, segment: dict, state: dict, opening: bool, interim=False) -> str:
    if not isinstance(state, dict):
        return ''
    people = state.get('characters', {})
    physical = _physical_people(segment)
    scene = next((item for item in project.get('scenes', []) if item.get('id') == segment.get('scene_id')), {})
    seats = scene.get('seats', {})
    props = {item['id']: item for item in project.get('props', [])}

    def prop_name(ident):
        prop = props.get(ident, {})
        value = prop.get('name') or prop.get('description')
        if not value:
            raise ValueError('prop_description：可见持物缺少名称/描述，不能导出内部道具 id %s' % ident)
        return str(value).strip().rstrip('.。')

    phrases = []
    for ident, person in people.items():
        if ident not in physical or not isinstance(person, dict):
            continue
        name = _character_name(project, ident)
        posture = str(person.get('posture') or '').strip()
        position = str(person.get('position') or '').strip()
        # posture 是项目内固定枚举（seated/standing 等），正文仍按中文表述输出。
        posture = POSTURE_ZH.get(posture, posture)
        if posture or position:
            if posture and position:
                phrases.append('%s%s，位于%s' % (name, posture, position))
            elif posture:
                phrases.append('%s%s' % (name, posture))
            else:
                phrases.append('%s位于%s' % (name, position))
        held = person.get('holds', [])
        if held:
            phrases.append('%s拿着%s' % (name, '和'.join(prop_name(item) for item in held)))
    for ident, occupant in state.get('seats', {}).items():
        if occupant is None:
            description = seats.get(ident)
            if description:
                phrases.append('%s空着' % str(description).strip().rstrip('.。'))
    for ident, holder in state.get('props', {}).items():
        if holder is None:
            phrases.append('%s未被拿起' % prop_name(ident))
    if not phrases:
        return ''
    prefix = '开场时，' if opening else ('此时，' if interim else '镜头结束时，')
    return prefix + '；'.join(phrases) + '。'


def _visible_instance_text(project: dict, segment: dict) -> str:
    phrases = []
    for item in segment.get('visible_instances', []):
        name = _character_name(project, item.get('character_id'))
        representation = item.get('representation')
        if representation == 'physical':
            phrases.append('%s以实体在场。' % name)
        elif representation == 'phone_image':
            phrases.append('手机屏幕上出现%s的影像。' % name)
        elif representation == 'memory':
            phrases.append('以主观记忆画面呈现%s。' % name)
        elif representation == 'group':
            phrases.append('%s以群体形式在场，沿用对应G群像参考，保留成员差异、前中后景层次与群体空间分布。' % name)
        else:
            raise ValueError('instance_representation：未登记的人物呈现类型，不能静默变成实体')
    return ''.join(phrases)


def _transition_text(project: dict, segment: dict) -> str:
    transition = segment.get('transition') or {}
    kind = transition.get('kind')
    scene = next((item for item in project.get('scenes', []) if item.get('id') == segment.get('scene_id')), {})
    place = str(scene.get('name') or scene.get('description') or '该地点').strip().rstrip('.。')
    if kind == 'continuous':
        return '动作从上一镜连续承接。'
    if kind == 'cut':
        return '画面切到%s。' % place
    if kind == 'new_scene':
        return '新场景在%s展开。%s' % (place, str(transition.get('reason') or '').strip())
    if kind == 'time_jump':
        return '时间过去一段后，镜头在%s展开。%s' % (place, str(transition.get('reason') or '').strip())
    return ''


def _join_text(pieces) -> str:
    """中文句末标点后不补空格；英文或未收尾的片段之间保留一个空格。"""
    out = ''
    for item in pieces:
        text = str(item or '').strip()
        if not text:
            continue
        if out and not re.search(r'[。！？；：…，、」』）]$', out):
            out += ' '
        out += text
    return out


def _segment_description(project: dict, segment: dict) -> str:
    """把已确认的可见计划编译为自然叙述；事件只按原数组出现一次，不输出状态键或事件秒数。"""
    prompt = segment.get('prompt') or {}
    events = segment.get('events', [])
    reasons = [str(event.get('reason') or '').strip() for event in events]
    if events and any(not reason for reason in reasons):
        raise ValueError('event_description：事件缺少可见动作 reason，不能只导出内部 changes')

    def sentence_key(value):
        return re.sub(r'\s+', ' ', value).strip().rstrip('.。!?！？').casefold()

    def sentences(value):
        return [item for item in re.split(r'(?<=[.!?])\s+|(?<=[。！？])\s*', value.strip()) if item]

    event_sentences = {sentence_key(sentence) for reason in reasons for sentence in sentences(reason)}

    def authored(value):
        # 作者已在 performance/visual 里写过的同一句事件，交由事件序列输出一次。
        return _join_text(sentence for sentence in sentences(str(value or ''))
                          if sentence_key(sentence) not in event_sentences)

    parts = [_transition_text(project, segment), authored(prompt.get('visual')),
             _visible_instance_text(project, segment),
             _visual_state(project, segment, segment.get('entry_state'), opening=True),
             prompt.get('camera'), authored(prompt.get('performance'))]
    current = copy.deepcopy(segment.get('entry_state') or {})
    for event, reason in zip(events, reasons):
        parts.append(reason)
        changed_people, changed_seats, changed_props = set(), set(), set()
        for change in event.get('changes', []):
            path = str(change.get('path') or '').split('.')
            allowed = ((len(path) == 3 and path[0] == 'characters'
                        and path[2] in ('posture', 'position', 'seat', 'holds'))
                       or (len(path) == 2 and path[0] in ('seats', 'props')))
            if not allowed:
                raise ValueError('event_path：事件变化不是已支持的可见状态字段')
            container = current
            for key in path[:-1]:
                container = container.get(key) if isinstance(container, dict) else None
            if not isinstance(container, dict) or path[-1] not in container or 'to' not in change:
                raise ValueError('event_path：事件没有可复放的已登记状态，不猜测中间动作')
            container[path[-1]] = copy.deepcopy(change['to'])
            {'characters': changed_people, 'seats': changed_seats, 'props': changed_props}[path[0]].add(path[1])
        visible_changes = {
            'characters': {key: value for key, value in current.get('characters', {}).items() if key in changed_people},
            'seats': {key: value for key, value in current.get('seats', {}).items() if key in changed_seats},
            'props': {key: value for key, value in current.get('props', {}).items() if key in changed_props},
        }
        parts.append(_visual_state(project, segment, visible_changes, opening=False, interim=True))
    if events or segment.get('exit_state') != segment.get('entry_state'):
        parts.append(_visual_state(project, segment, segment.get('exit_state'), opening=False))
    parts.extend(_on_screen_clause(project, segment))
    return _join_text(parts)


