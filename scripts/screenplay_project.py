#!/usr/bin/env python3
"""Phase-one screenplay records; local files only, standard library only.

Checks declared source mappings, not literary truth or undeclared omissions.
No model calls, media generation, production segments, or automatic approval.
"""
from __future__ import annotations

import argparse
import copy
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import tempfile


LEVELS = {'locked', 'performance', 'structural'}
CHANNELS = {'visual', 'spoken', 'inner_voice', 'voiceover', 'system', 'written'}
SOUND = {'spoken', 'inner_voice', 'voiceover', 'system'}
KINDS = {'event', 'dialogue', 'inner', 'system', 'message', 'narration'}
EPISTEMIC = {'fact', 'reported', 'belief', 'hypothesis', 'unknown'}
METHODS = {'verbatim', 'condensed', 'rephrased', 'visualized', 'expanded'}
LIMITS = '只核已登记来源单元、引用与文字；未登记内容、剧情语义、真实授权和实际表演时长须另行核对。'


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode('utf-8')).hexdigest()


def content_hash(project):
    return digest({k: project[k] for k in ('source', 'settings', 'source_units', 'scenes', 'scene_order')})


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8')


def write_new(path, raw):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as handle:
        handle.write(raw)


def atomic_json(path, value):
    path = Path(path)
    fd, tmp = tempfile.mkstemp(prefix='.' + path.name + '.', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as handle:
            handle.write(json_bytes(value))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


@contextmanager
def locked_file(path):
    lock = Path(str(path) + '.lock')
    lock.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError as exc:
        raise ValueError('项目已有写入锁；检查正在进行的写入后再处理。') from exc
    try:
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        yield
    finally:
        lock.unlink(missing_ok=True)


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def integer(value):
    return isinstance(value, int) and not isinstance(value, bool)


def source_file(project, directory):
    path = Path(project['source']['path'])
    return path if path.is_absolute() else Path(directory) / path


def validate(project, directory, strict=False):
    issues = []

    def issue(code, message, path='$', severity='error'):
        issues.append({'code': code, 'message': message, 'path': path, 'severity': severity})

    def incomplete(code, message, path='$'):
        issue(code, message, path, 'error' if strict else 'warning')

    if not isinstance(project, dict):
        return {'ok': False, 'issues': [{'code': 'project_type', 'message': '项目须为对象', 'path': '$', 'severity': 'error'}], 'limits': LIMITS}
    if not integer(project.get('schema_version')) or project.get('schema_version') != 1:
        issue('schema_version', 'schema_version 必须为整数 1')
    if not nonempty(project.get('project_id')):
        issue('project_id', '缺少 project_id')
    if not integer(project.get('revision')) or project.get('revision', -1) < 0:
        issue('revision', 'revision 必须为非负整数')
    if not isinstance(project.get('change_log'), list):
        issue('change_log', 'change_log 必须为工具维护的列表')
    if 'confirmation' not in project:
        issue('confirmation', '未确认项目也须显式保存 confirmation=null')
    settings = project.get('settings')
    if not isinstance(settings, dict):
        settings = {}
        issue('settings', 'settings 必须为对象')
    if settings.get('profile') not in {'steady', 'performance'}:
        issue('profile', 'profile 只能为 steady 或 performance')
    level = settings.get('adaptation_level')
    if level not in LEVELS:
        issue('adaptation_level', '缺少有效改编权限记录')
    allowed_reorder = settings.get('allow_order_change', False)
    if not isinstance(allowed_reorder, bool):
        issue('order_permission', 'allow_order_change 必须为布尔值')
    if allowed_reorder and (level != 'structural' or not nonempty(settings.get('authorization'))):
        issue('order_permission', '重排需 structural 与具体授权依据')
    raw_text = None
    source = project.get('source')
    if not isinstance(source, dict) or not nonempty(source.get('path')) or not nonempty(source.get('sha256')):
        issue('source', '缺少母版路径和哈希')
    else:
        try:
            raw = source_file(project, directory).read_bytes()
            if hashlib.sha256(raw).hexdigest() != source['sha256']:
                issue('source_changed', '母版字节已变化，不能继续使用旧映射')
            raw_text = raw.decode('utf-8')
        except (OSError, UnicodeError, ValueError) as exc:
            issue('source_read', '无法读取 UTF-8 母版：' + str(exc))

    units_list = project.get('source_units')
    scenes_list = project.get('scenes')
    order = project.get('scene_order')
    if not isinstance(units_list, list):
        issue('source_units', 'source_units 必须为列表')
        units_list = []
    if not isinstance(scenes_list, list):
        issue('scenes', 'scenes 必须为列表')
        scenes_list = []
    if not isinstance(order, list) or any(not nonempty(sid) for sid in order):
        issue('scene_order', 'scene_order 必须为场次 ID 列表')
        order = []
    if not units_list:
        incomplete('no_source_units', '尚未登记原文单元，不能证明内容覆盖')
    if not scenes_list:
        incomplete('no_scenes', '尚未登记完整场次')

    units, scenes = {}, {}
    for index, unit in enumerate(units_list):
        path = '$.source_units[%d]' % index
        if not isinstance(unit, dict) or not nonempty(unit.get('id')):
            issue('unit_id', '原文单元须有显式 ID', path)
            continue
        uid = unit['id']
        if uid in units:
            issue('duplicate_unit_id', '重复原文单元 ID：' + uid, path)
            continue
        units[uid] = unit
        start, end = unit.get('start'), unit.get('end')
        valid_range = integer(start) and integer(end) and 0 <= start < end
        if not valid_range or (raw_text is not None and end > len(raw_text)):
            issue('source_span', '原文范围须为有效 Unicode 代码点区间', path)
        elif raw_text is not None and unit.get('text') != raw_text[start:end]:
            issue('source_text', 'text 不等于原文字面切片', path)
        if not nonempty(unit.get('text')):
            issue('unit_text', '原文单元 text 不能为空', path)
        if unit.get('kind') not in KINDS or unit.get('channel') not in CHANNELS:
            issue('unit_kind_channel', 'kind 或 channel 无效', path)
        if unit.get('epistemic') not in EPISTEMIC:
            issue('epistemic', '须记录事实/传闻/信念/猜测等信息属性', path)
        if not isinstance(unit.get('required'), bool) or not isinstance(unit.get('locked'), bool):
            issue('unit_flags', 'required、locked 须显式为布尔值', path)
        owner = unit.get('owner')
        if owner is not None and not nonempty(owner):
            issue('owner', 'owner 须为身份字符串或 null', path)
        if unit.get('channel') in SOUND and not nonempty(owner):
            issue('sound_owner', '实际声音必须有主人', path)
    for index, scene in enumerate(scenes_list):
        path = '$.scenes[%d]' % index
        if not isinstance(scene, dict) or not nonempty(scene.get('id')):
            issue('scene_id', '场次须有显式稳定 ID', path)
            continue
        sid = scene['id']
        if sid in scenes:
            issue('duplicate_scene_id', '重复场次 ID：' + sid, path)
            continue
        scenes[sid] = scene
        for field in ('episode', 'heading', 'text', 'entry_state', 'exit_state'):
            if not nonempty(scene.get(field)):
                issue('scene_field', '场次缺少非空 ' + field, path)
        if 'estimated_seconds' in scene and (isinstance(scene['estimated_seconds'], bool) or not isinstance(scene['estimated_seconds'], (int, float)) or not math.isfinite(scene['estimated_seconds']) or scene['estimated_seconds'] <= 0):
            issue('estimated_seconds', '估算时长须为有限正数', path)
    if len(order) != len(set(order)):
        issue('duplicate_scene_order', 'scene_order 中的场次不得重复')
    if set(order) != set(scenes):
        issue('scene_order_refs', 'scene_order 必须恰好覆盖全部场次 ID')

    mapped = {uid: [] for uid in units}
    chronology = []
    for sid in order:
        if sid not in scenes:
            continue
        scene = scenes[sid]
        text = scene.get('text') if isinstance(scene.get('text'), str) else ''
        links = scene.get('links')
        if not isinstance(links, list):
            issue('links', '场次 links 须为列表', '$.scenes.' + sid)
            continue
        valid_links = []
        seen = set()
        for link in links:
            path = '$.scenes.' + sid + '.links'
            if not isinstance(link, dict) or not nonempty(link.get('unit_id')):
                issue('link', '映射须有 unit_id', path)
                continue
            uid = link['unit_id']
            if uid not in units:
                issue('unknown_unit', '映射引用未知原文单元：' + uid, path)
                continue
            start, end = link.get('start'), link.get('end')
            if not integer(start) or not integer(end) or not 0 <= start < end <= len(text):
                issue('destination_span', '目标范围不是场次正文的有效切片', path)
                continue
            key = (uid, start, end)
            if key in seen:
                issue('duplicate_mapping', '同一映射重复', path)
                continue
            seen.add(key)
            unit = units[uid]
            for field in ('owner', 'channel', 'epistemic'):
                if field not in link or link.get(field) != unit.get(field):
                    issue(field + '_drift', '映射的 %s 与来源登记不一致' % field, path)
            if link.get('method') not in METHODS:
                issue('mapping_method', '须记录有效处理方式', path)
            literal = unit.get('locked') is True or (level == 'locked' and unit.get('channel') in SOUND | {'written'})
            if literal and link.get('method') != 'verbatim':
                issue('locked_method', '锁定文字只能使用 verbatim 映射', path)
            valid_links.append((start, end, unit.get('start', -1), uid, text[start:end]))
        for start, end, source_start, uid, piece in sorted(valid_links):
            mapped[uid].append({'scene_id': sid, 'start': start, 'end': end, 'text': piece})
            if integer(source_start):
                chronology.append(source_start)
        if not valid_links:
            incomplete('unmapped_scene', '该场尚无有效来源去向，不能冻结为完整改编稿', '$.scenes.' + sid)
    for uid, unit in units.items():
        pieces = mapped[uid]
        literal = unit.get('locked') is True or (level == 'locked' and unit.get('channel') in SOUND | {'written'})
        if (unit.get('required') or literal) and not pieces:
            incomplete('unmapped_unit', '必需或锁定原文单元尚无去向：' + uid, '$.source_units.' + uid)
        if pieces and literal and ''.join(piece['text'] for piece in pieces) != unit.get('text'):
            issue('locked_text', '目标拼回后不等于锁定原句：' + uid, '$.source_units.' + uid)
    if not allowed_reorder and chronology != sorted(chronology):
        issue('source_order', '当前权限不允许改变已登记信息的呈现顺序')
    confirmation = project.get('confirmation')
    if confirmation is not None:
        if not isinstance(confirmation, dict) or not nonempty(confirmation.get('user_confirmation')) or not nonempty(confirmation.get('source_review')):
            issue('confirmation', '确认记录缺少已获用户确认和来源核对依据')
        else:
            try:
                if confirmation.get('content_hash') != content_hash(project):
                    issue('stale_confirmation', '台本或依据已变化，原确认失效')
            except (KeyError, ValueError, TypeError):
                issue('confirmation', '确认内容无法计算指纹')
    return {'ok': not any(i['severity'] == 'error' for i in issues), 'issues': issues,
            'revision': project.get('revision'), 'hash': digest(project),
            'source_units': len(units), 'mapped_units': sum(bool(v) for v in mapped.values()),
            'scenes': len(scenes), 'confirmed': confirmation is not None, 'limits': LIMITS}


def require_valid(project, directory, strict=False):
    result = validate(project, directory, strict)
    if not result['ok']:
        raise ValueError('; '.join(i['code'] + ': ' + i['message'] for i in result['issues'] if i['severity'] == 'error'))
    return result


def init_project(path, source, project_id, profile='steady', adaptation_level='locked',
                 allow_order_change=False, authorization=''):
    path, source = Path(path).resolve(), Path(source).resolve()
    if profile not in {'steady', 'performance'} or adaptation_level not in LEVELS:
        raise ValueError('无效 profile 或 adaptation_level')
    if allow_order_change and (adaptation_level != 'structural' or not nonempty(authorization)):
        raise ValueError('重排需 structural 与具体授权依据')
    if not nonempty(project_id):
        raise ValueError('project_id 不能为空')
    snapshot = path.with_name(path.stem + '.novel.txt')
    if path.exists() or snapshot.exists() or path == source or snapshot == source:
        raise ValueError('项目或母版目标已存在；请选新文件名，不覆盖原文件')
    raw = source.read_bytes()
    raw.decode('utf-8')
    project = {'schema_version': 1, 'project_id': project_id, 'revision': 0,
               'source': {'path': snapshot.name, 'sha256': hashlib.sha256(raw).hexdigest()},
               'settings': {'profile': profile, 'adaptation_level': adaptation_level,
                            'allow_order_change': allow_order_change, 'authorization': authorization},
               'source_units': [], 'scenes': [], 'scene_order': [], 'confirmation': None, 'change_log': []}
    with locked_file(path):
        if path.exists() or snapshot.exists():
            raise ValueError('项目或母版目标已存在')
        write_new(snapshot, raw)
        try:
            write_new(path, json_bytes(project))
        except Exception:
            snapshot.unlink()
            raise
    return validate(project, path.parent)


def check_base(project, patch):
    if not integer(patch.get('base_revision')) or patch.get('base_revision') != project['revision'] or patch.get('base_hash') != digest(project):
        raise ValueError('stale_revision: 补丁不是基于当前完整项目，请先读取当前版本')


def commit(path, old, project, reason, changed):
    project['revision'] = old['revision'] + 1
    now = datetime.now(timezone.utc).isoformat()
    project['change_log'].append({'revision': project['revision'], 'previous_hash': digest(old),
                                  'reason': reason, 'affected_scene_ids': changed, 'utc': now})
    history = path.with_name(path.stem + '.history')
    history.mkdir(exist_ok=True)
    historical = history / ('%06d-%s.json' % (old['revision'], digest(old)[:16]))
    if historical.exists():
        if historical.read_bytes() != json_bytes(old):
            raise ValueError('历史快照冲突，不覆盖已有记录')
    else:
        write_new(historical, json_bytes(old))
    atomic_json(path, project)


def revise_project(path, patch, reopen=False):
    path = Path(path).resolve()
    if not isinstance(patch, dict):
        raise ValueError('补丁须为对象')
    allowed = {'base_revision', 'base_hash', 'reason', 'append_units', 'upsert_scenes', 'remove_scene_ids', 'scene_order'}
    if set(patch) - allowed:
        raise ValueError('补丁包含不允许修改的字段：' + ', '.join(sorted(set(patch) - allowed)))
    if not nonempty(patch.get('reason')):
        raise ValueError('补丁须记录具体 reason')
    with locked_file(path):
        old = read_json(path)
        require_valid(old, path.parent)
        check_base(old, patch)
        if old['confirmation'] is not None and not reopen:
            raise ValueError('已确认台本；在已有修订授权下显式 --reopen，并记录依据')
        project = copy.deepcopy(old)
        before_ids = {scene['id'] for scene in old['scenes']}
        additions = patch.get('append_units', [])
        updates = patch.get('upsert_scenes', [])
        removals = patch.get('remove_scene_ids', [])
        if not all(isinstance(value, list) for value in (additions, updates, removals)):
            raise ValueError('append_units/upsert_scenes/remove_scene_ids 须为列表')
        update_ids = [scene.get('id') if isinstance(scene, dict) else None for scene in updates]
        if any(not nonempty(sid) for sid in update_ids) or len(update_ids) != len(set(update_ids)):
            raise ValueError('upsert_scenes 须有唯一显式场次 ID')
        if any(not nonempty(sid) for sid in removals) or len(removals) != len(set(removals)) or set(removals) - before_ids:
            raise ValueError('remove_scene_ids 引用无效或重复场次')
        if set(removals) & set(update_ids):
            raise ValueError('同一补丁不得同时删除和更新一场')
        project['source_units'].extend(copy.deepcopy(additions))
        by_id = {scene['id']: scene for scene in project['scenes'] if scene['id'] not in removals}
        for scene in updates:
            by_id[scene['id']] = copy.deepcopy(scene)
        project['scenes'] = list(by_id.values())
        if 'scene_order' in patch:
            project['scene_order'] = copy.deepcopy(patch['scene_order'])
        if (set(update_ids) - before_ids or removals) and 'scene_order' not in patch:
            raise ValueError('新增或删除场次时须显式提供 scene_order；不按数组位置猜身份')
        old_payload = {k: old[k] for k in ('source_units', 'scenes', 'scene_order')}
        new_payload = {k: project[k] for k in old_payload}
        if new_payload == old_payload:
            raise ValueError('补丁没有实际修改')
        changed = [sid for sid in list(dict.fromkeys(old['scene_order'] + project['scene_order']))
                   if sid in set(update_ids) | set(removals)]
        if project['scene_order'] != old['scene_order']:
            changed = list(dict.fromkeys(changed + old['scene_order'] + project['scene_order']))
        project['confirmation'] = None
        require_valid(project, path.parent)
        commit(path, old, project, patch['reason'], changed)
        result = validate(project, path.parent)
        result.update({'affected_scene_ids': changed, 'confirmation_invalidated': old['confirmation'] is not None})
        return result


def freeze_project(path, base_revision, base_hash, user_confirmation, source_review, confirmed_by_user=False):
    if not confirmed_by_user or not nonempty(user_confirmation) or not nonempty(source_review):
        raise ValueError('须记录实际已获得的用户确认与人工来源核对依据；工具不会自行取得授权')
    path = Path(path).resolve()
    with locked_file(path):
        old = read_json(path)
        check_base(old, {'base_revision': base_revision, 'base_hash': base_hash})
        require_valid(old, path.parent, strict=True)
        if old['confirmation'] is not None:
            raise ValueError('该稿已经确认，无需重复冻结')
        project = copy.deepcopy(old)
        project['confirmation'] = {'content_hash': content_hash(project),
                                   'user_confirmation': user_confirmation, 'source_review': source_review,
                                   'utc': datetime.now(timezone.utc).isoformat()}
        commit(path, old, project, '记录已获用户确认', [])
        return validate(project, path.parent, strict=True)


def context_for(project, directory, scene_ids):
    require_valid(project, directory)
    order = project['scene_order']
    selected = set(scene_ids)
    if not selected or selected - set(order):
        raise ValueError('须选择已存在的场次 ID')
    by_id = {scene['id']: scene for scene in project['scenes']}
    selected_order = [sid for sid in order if sid in selected]
    nearby = set()
    for sid in selected:
        i = order.index(sid)
        nearby.update(order[max(0, i - 1):i + 2])
    units = {unit['id']: unit for unit in project['source_units']}
    relevant_ids = {link['unit_id'] for sid in selected for link in by_id[sid]['links']}
    level = project['settings']['adaptation_level']
    global_units = [unit for unit in project['source_units'] if unit['locked'] or unit['epistemic'] != 'fact']
    return {'project_id': project['project_id'], 'revision': project['revision'], 'hash': digest(project),
            'settings': copy.deepcopy(project['settings']),
            'scenes': [copy.deepcopy(by_id[sid]) for sid in selected_order],
            'adjacent_states': [{k: by_id[sid][k] for k in ('id', 'episode', 'heading', 'entry_state', 'exit_state')}
                                for sid in order if sid in nearby - selected],
            'source_excerpts': [copy.deepcopy(unit) for unit in project['source_units'] if unit['id'] in relevant_ids],
            'global_locked_and_knowledge_units': copy.deepcopy(global_units),
            'unmapped_required_units': [unit['id'] for unit in units.values()
                                      if (unit['required'] or unit['locked'] or (level == 'locked' and unit['channel'] in SOUND | {'written'}))
                                      and not any(link['unit_id'] == unit['id'] for scene in project['scenes'] for link in scene['links'])],
            'limits': LIMITS + ' 相邻状态与全局已登记信息须人工判断是否充分；全局信息不表示当前角色已经知情，不要把局部上下文当成全故事。'}


def render(project, directory, episode=None):
    require_valid(project, directory)
    scenes = {scene['id']: scene for scene in project['scenes']}
    selected = [scenes[sid] for sid in project['scene_order'] if episode is None or scenes[sid]['episode'] == episode]
    if not selected:
        raise ValueError('没有可导出的场次')
    result = ['# ' + project['project_id'], '', '状态：' + ('已确认制作稿' if project['confirmation'] else '待确认台本'), '']
    last_episode = None
    for index, scene in enumerate(selected, 1):
        if scene['episode'] != last_episode:
            result += ['## ' + scene['episode'], '']
            last_episode = scene['episode']
        duration = '｜估算 %s 秒' % scene['estimated_seconds'] if 'estimated_seconds' in scene else ''
        result += ['### 场 %d｜%s｜%s%s' % (index, scene['id'], scene['heading'], duration), '', scene['text'], '']
    return '\n'.join(result)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    init = sub.add_parser('init')
    init.add_argument('project')
    init.add_argument('--source', required=True)
    init.add_argument('--id', required=True)
    init.add_argument('--profile', choices=['steady', 'performance'], default='steady')
    init.add_argument('--adaptation-level', choices=sorted(LEVELS), default='locked')
    init.add_argument('--allow-order-change', action='store_true')
    init.add_argument('--authorization', default='')
    check = sub.add_parser('check')
    check.add_argument('project')
    check.add_argument('--strict', action='store_true')
    revise = sub.add_parser('revise')
    revise.add_argument('project')
    revise.add_argument('--patch', required=True)
    revise.add_argument('--reopen', action='store_true')
    context = sub.add_parser('context')
    context.add_argument('project')
    context.add_argument('--scene', action='append', required=True)
    context.add_argument('--output')
    output = sub.add_parser('render')
    output.add_argument('project')
    output.add_argument('--episode')
    output.add_argument('--output')
    freeze = sub.add_parser('freeze')
    freeze.add_argument('project')
    freeze.add_argument('--base-revision', type=int, required=True)
    freeze.add_argument('--base-hash', required=True)
    freeze.add_argument('--confirmed-by-user', action='store_true')
    freeze.add_argument('--confirmation', required=True)
    freeze.add_argument('--source-review', required=True)
    args = parser.parse_args(argv)
    try:
        path = Path(args.project).resolve()
        if args.command == 'init':
            result = init_project(path, args.source, args.id, args.profile, args.adaptation_level, args.allow_order_change, args.authorization)
        elif args.command == 'revise':
            result = revise_project(path, read_json(args.patch), args.reopen)
        elif args.command == 'freeze':
            result = freeze_project(path, args.base_revision, args.base_hash, args.confirmation, args.source_review, args.confirmed_by_user)
        else:
            project = read_json(path)
            if args.command == 'check':
                result = validate(project, path.parent, args.strict)
            elif args.command == 'context':
                result = context_for(project, path.parent, args.scene)
                if args.output:
                    write_new(args.output, json_bytes(result))
                    result = {'saved': str(Path(args.output).resolve()), 'limits': LIMITS}
            else:
                text = render(project, path.parent, args.episode)
                if args.output:
                    write_new(args.output, text.encode('utf-8'))
                    result = {'saved': str(Path(args.output).resolve()), 'confirmed': project['confirmation'] is not None}
                else:
                    print(text)
                    return 0
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        return 0 if result.get('ok', True) else 1
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(json.dumps({'ok': False, 'error': str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
