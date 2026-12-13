#!/usr/bin/env python3
"""Local project records, scoped edits, prompt export and evidence registration.

No generation, upload, agent spawning, or paid API calls. Standard library only.
"""
from __future__ import annotations

import argparse
import copy
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import sys

from studio_contract import CREATION_MODES, VIDEO_MODEL, validate, segment_fingerprint


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode('utf-8')).hexdigest()


def file_hash(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8')
    fd, tmp = tempfile.mkstemp(prefix='.' + path.name + '.', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


@contextmanager
def locked(path):
    lock = Path(str(path) + '.lock')
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise ValueError('Project is being written, or a previous run left a lock. Inspect it before removal.')
    try:
        os.write(fd, str(os.getpid()).encode()); os.close(fd)
        yield
    finally:
        lock.unlink(missing_ok=True)


def get_segment(project, sid):
    matches = [s for s in project.get('segments', []) if s.get('id') == sid]
    if len(matches) != 1:
        raise ValueError('Unknown or duplicate segment: ' + sid)
    return matches[0]


def dependencies(project, sid, seen=None):
    seen = set() if seen is None else seen
    for upstream in get_segment(project, sid).get('depends_on', []):
        if upstream == sid or upstream in seen:
            continue
        seen.add(upstream); dependencies(project, upstream, seen)
    return seen


def effective_fingerprint(project, sid):
    upstream = dependencies(project, sid)
    accepted = sorted((o['segment_id'], o['sha256']) for o in project.get('outputs', [])
                      if o.get('status') == 'accepted' and o.get('segment_id') in upstream)
    return digest({'plan': segment_fingerprint(project, sid), 'accepted_upstream_media': accepted})


def mark_stale(project):
    changed = []
    # Fixed point: an upstream invalidation also invalidates its consumers.
    while True:
        round_changed = False
        for out in project.get('outputs', []):
            if out.get('status') not in ('accepted', 'observed'):
                continue
            try:
                same = out.get('segment_fingerprint') == effective_fingerprint(project, out['segment_id'])
            except (KeyError, ValueError):
                same = False
            if not same:
                out['status'] = 'stale'; out['stale_reason'] = 'Plan, asset or accepted upstream result changed.'
                changed.append(out['id']); round_changed = True
        if not round_changed:
            return changed


def commit(path, before, after, reason):
    if digest(read(path)) != digest(before):
        raise ValueError('Project changed since read; refusing a stale write.')
    report = validate(after, Path(path).parent)
    if not report['ok']:
        raise ValueError('Edit failed validation: ' + canonical(report['errors']))
    invalidated = mark_stale(after)
    after['revision'] = before['revision'] + 1
    history = Path(path).parent / (Path(path).stem + '.history')
    old = history / f"r{before['revision']:05d}-{digest(before)[:12]}.json"
    if not old.exists():
        atomic_json(old, before)
    after.setdefault('change_log', []).append({'revision': after['revision'], 'reason': reason,
                                               'previous_hash': digest(before), 'invalidated_outputs': invalidated,
                                               'utc': datetime.now(timezone.utc).isoformat()})
    atomic_json(path, after)
    return {'revision': after['revision'], 'project_hash': digest(after), 'invalidated_outputs': invalidated}


OWNERS = {
    'direction': {'prompt.visual', 'prompt.camera'},
    'performance': {'prompt.performance', 'dialogue'},
    'assets': {'references'},
    'continuity': {'entry_state', 'events', 'exit_state', 'visible_instances', 'transition', 'depends_on', 'occupancy_required'},
}
OWNERS['director'] = set().union(*OWNERS.values()) | {'duration', 'mode', 'characters', 'scene_id', 'prompt.soundscape', 'prompt.music'}


def apply_patch_file(path, patch):
    with locked(path):
        before = read(path)
        if patch.get('base_revision') != before.get('revision') or patch.get('base_hash') != digest(before):
            raise ValueError('Patch is based on a different project revision/hash.')
        owner = patch.get('owner')
        if owner not in OWNERS:
            raise ValueError('Unknown patch owner.')
        edits = patch.get('edits')
        if not isinstance(edits, list) or not edits:
            raise ValueError('Patch needs nonempty edits.')
        after = copy.deepcopy(before)
        for edit in edits:
            field = edit.get('field')
            if field not in OWNERS[owner]:
                raise ValueError(f'{owner} cannot change {field}')
            item = get_segment(after, edit['segment_id'])
            keys = field.split('.')
            for key in keys[:-1]:
                item = item.setdefault(key, {})
            item[keys[-1]] = copy.deepcopy(edit['value'])
        return commit(path, before, after, patch.get('reason', 'Scoped ' + owner + ' patch'))


def bind_asset(path, aid, media_path, accepted=False):
    media_path = Path(media_path).resolve(strict=True)
    if not media_path.is_file():
        raise ValueError('Asset must be a file.')
    with locked(path):
        before = read(path); after = copy.deepcopy(before)
        found = [a for a in after['assets'] if a['id'] == aid]
        if len(found) != 1:
            raise ValueError('Declare one asset with this ID before binding it.')
        found[0].update(path=str(media_path), sha256=file_hash(media_path), status='accepted' if accepted else 'planned')
        return commit(path, before, after, 'Bind actual file to ' + aid)


def revise_project(path, proposal):
    """Director-only structural proposal; immutable source and history stay local."""
    allowed = {'settings', 'source_lines', 'characters', 'scenes', 'props', 'assets', 'segments'}
    with locked(path):
        before = read(path)
        if proposal.get('owner') != 'director':
            raise ValueError('Only the director can submit a structural revision.')
        if proposal.get('base_revision') != before['revision'] or proposal.get('base_hash') != digest(before):
            raise ValueError('Proposal is based on a different project revision/hash.')
        updates = proposal.get('updates')
        if not isinstance(updates, dict) or not updates or not set(updates) <= allowed:
            raise ValueError('Structural updates may change only project content, not source, outputs, revision or history.')
        after = copy.deepcopy(before)
        after.update(copy.deepcopy(updates))
        new_lines = {x['id']: x for x in after['source_lines']}
        for line in before['source_lines']:
            replacement = new_lines.get(line['id'])
            if not replacement or any(replacement.get(k) != line.get(k) for k in ('start','end','text')):
                raise ValueError('Existing original-text units cannot be deleted or rewritten by a structural revision.')
        return commit(path, before, after, proposal.get('reason', 'Director structural revision'))


def describe_state(project, segment, state):
    chars = {c['id']: c for c in project['characters']}
    scenes = {s['id']: s for s in project.get('scenes', [])}
    props = {p['id']: p['description'] for p in project.get('props', [])}
    seats = scenes.get(segment['scene_id'], {}).get('seats', {})
    lines = []
    for cid, item in state.get('characters', {}).items():
        person = chars[cid]
        text = person.get('description') or person['name']
        text += ': ' + item['posture'] + ', ' + item['position']
        if item.get('seat') is not None:
            text += ', occupying ' + seats.get(item['seat'], 'the seat at that position')
        if item.get('holds'):
            text += ', holding ' + ', '.join(props.get(p, '[object description needed]') for p in item['holds'])
        lines.append(text + '.')
    for seat, occupant in state.get('seats', {}).items():
        location = seats.get(seat, 'seat ' + seat)
        name = (chars[occupant].get('description') or chars[occupant]['name']) if occupant else 'nobody'
        lines.append(location + ' is occupied by ' + name + '.')
    for prop, owner in state.get('props', {}).items():
        if owner is None:
            lines.append(props.get(prop, '[object description needed]') + ' is not being held.')
    return ' '.join(lines)


def observe_output(path, sid, media_path, frame_dir=None):
    from studio_media import inspect_media
    info=inspect_media(media_path,frame_dir)
    with locked(path):
        before=read(path); after=copy.deepcopy(before)
        get_segment(after,sid)
        out={'id':sid+'-'+info['sha256'][:12], 'segment_id':sid,'path':info['path'], 'sha256':info['sha256'],
             'segment_fingerprint':effective_fingerprint(after,sid),'status':'observed','media':info}
        if any(o['id']==out['id'] for o in after.get('outputs',[])):
            raise ValueError('This media is already registered; use its existing output ID.')
        after.setdefault('outputs',[]).append(out)
        result=commit(path,before,after,'Register observed media; not quality approval')
        return dict(result,output=out)


def accept_output(path, oid, review):
    from studio_media import inspect_media, check_review
    with locked(path):
        before=read(path); after=copy.deepcopy(before)
        outputs=[o for o in after.get('outputs',[]) if o['id']==oid]
        if len(outputs)!=1: raise ValueError('Unknown output ID.')
        output=outputs[0]; seg=get_segment(after,output['segment_id'])
        current=effective_fingerprint(after,seg['id'])
        if output.get('status')=='stale' or output['segment_fingerprint']!=current or review.get('segment_fingerprint')!=current:
            raise ValueError('Output/review is from an outdated plan.')
        info=inspect_media(output['path'])
        if info['sha256']!=output['sha256']:
            raise ValueError('Media bytes changed after registration.')
        check=check_review(info,review,seg,after)
        if not check['ok']: raise ValueError('Review is incomplete or failed: '+canonical(check['errors']))
        if review.get('observed_exit_state')!=seg['exit_state']:
            raise ValueError('Actual exit state must be explicitly recorded and agree with the accepted plan; resolve differences first.')
        for previous in after.get('outputs',[]):
            if previous['segment_id']==seg['id'] and previous['status']=='accepted': previous['status']='superseded'
        output.update(status='accepted',review=review,media=info,observed_exit_state=review['observed_exit_state'])
        return commit(path,before,after,'Accept reviewed media '+oid)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='cmd',required=True)
    p=sub.add_parser('init'); p.add_argument('project'); p.add_argument('--source',required=True); p.add_argument('--id',required=True)
    p.add_argument('--image-model', default='', help='Optional image-model choice for this project; video generation remains fixed to MiniMax H3.')
    p.add_argument('--creation-mode', choices=sorted(CREATION_MODES),
                   help='Optional story-origin record. Does not grant creation permission or bypass confirmed screenplay/source checks.')
    p.add_argument('--adaptation-level', choices=('locked', 'performance', 'structural'), default='locked',
                   help='Record existing adaptation authorization; this option does not grant permission.')
    p=sub.add_parser('validate'); p.add_argument('project'); p.add_argument('--ready',action='store_true'); p.add_argument('--report')
    p=sub.add_parser('status'); p.add_argument('project')
    p=sub.add_parser('apply'); p.add_argument('project'); p.add_argument('patch')
    p=sub.add_parser('revise'); p.add_argument('project'); p.add_argument('proposal')
    p=sub.add_parser('bind'); p.add_argument('project'); p.add_argument('--id',required=True); p.add_argument('--file',required=True); p.add_argument('--accepted',action='store_true')
    p=sub.add_parser('observe'); p.add_argument('project'); p.add_argument('--segment',required=True); p.add_argument('--file',required=True); p.add_argument('--frames')
    p=sub.add_parser('accept'); p.add_argument('project'); p.add_argument('--output',required=True); p.add_argument('--review',required=True)
    args=parser.parse_args(); path=Path(args.project).resolve()
    try:
        if args.cmd=='init':
            if path.exists(): raise ValueError('Project already exists.')
            source=Path(args.source).resolve(strict=True); raw=source.read_bytes(); raw.decode('utf-8-sig')
            path.parent.mkdir(parents=True,exist_ok=True)
            snapshot=path.with_suffix('.source.txt')
            with snapshot.open('xb') as f: f.write(raw)
            project={'schema_version':1,'project_id':args.id,'revision':0,'source':{'path':str(snapshot),'sha256':file_hash(snapshot)},
                     'settings':{'platform_verified':False,'image_model':args.image_model.strip(),'video_model':VIDEO_MODEL,
                                 'supported_modes':['Ref2VA'],'speaker_scope':'project',
                                 'adaptation_level':args.adaptation_level},
                     'source_lines':[],'characters':[],'scenes':[],'props':[],'assets':[],'segments':[],'outputs':[]}
            if args.creation_mode is not None:
                project['settings']['creation_mode'] = args.creation_mode
            atomic_json(path,project); result={'project':str(path),'status':'initialized_draft','next':'Populate source units, settings, characters, assets and segments; then validate.'}
        elif args.cmd=='validate':
            result=validate(read(path),path.parent,ready=args.ready)
            if args.report: atomic_json(Path(args.report),result)
            print(json.dumps(result,ensure_ascii=False,indent=2)); return 0 if result['ok'] else 1
        elif args.cmd=='status':
            project=read(path); validation=validate(project,path.parent)
            result={'revision':project['revision'],'project_hash':digest(project),'valid':validation['ok'],
                    'errors':validation['errors'],'warnings':validation['warnings'],'segments':[]}
            for seg in project['segments']:
                fp=effective_fingerprint(project,seg['id'])
                items=[]
                for o in project.get('outputs',[]):
                    if o['segment_id']!=seg['id']: continue
                    state=o['status'] if o['segment_fingerprint']==fp else 'stale'
                    if not validation['ok']: state='blocked_invalid_inputs'
                    elif o.get('path') and (not Path(o['path']).is_file() or file_hash(o['path'])!=o['sha256']):
                        state='blocked_media_changed'
                    items.append({'id':o['id'],'status':state,'recorded_status':o['status']})
                result['segments'].append({'id':seg['id'],'fingerprint':fp,'outputs':items})
        elif args.cmd=='apply': result=apply_patch_file(path,read(args.patch))
        elif args.cmd=='revise': result=revise_project(path,read(args.proposal))
        elif args.cmd=='bind': result=bind_asset(path,args.id,args.file,args.accepted)
        elif args.cmd=='observe': result=observe_output(path,args.segment,args.file,args.frames)
        elif args.cmd=='accept': result=accept_output(path,args.output,read(args.review))
        print(json.dumps(result,ensure_ascii=False,indent=2)); return 0
    except (OSError,ValueError,KeyError,TypeError,RuntimeError) as exc:
        print(json.dumps({'ok':False,'error':str(exc)},ensure_ascii=False),file=sys.stderr); return 2


if __name__=='__main__':
    raise SystemExit(main())
