#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Eggs H3 full-reference exporter. One complete TXT with all asset cards and six H3 fields.

Usage:
    python scripts/canvas_bundle.py export 项目.json -o eggs_完整.txt
    python scripts/canvas_bundle.py check eggs_完整.txt [--project 项目.json]
"""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path

import canvas_assets as support
import h3_full_reference as full

SIX_FIELDS = tuple(field + ':' for field in full.SIX_FIELDS)


def check_text(text: str) -> tuple[int,int]:
    """Minimal structural check for one complete full-reference TXT."""
    segments = list(support.HEAD.finditer(text))
    if not segments:
        raise ValueError('缺少【第N段｜M秒】分镜段头')
    cards = [m.group(1) for m in support.ASSET_TITLE.finditer(text)]
    cards_set = set(cards)
    if not cards_set or len(cards_set) != len(cards):
        raise ValueError('资产卡必须有完整且唯一的 编号_名称 标识')
    for i, m in enumerate(segments, 1):
        if int(m[1]) != i:
            raise ValueError('段号不连续：第%d段' % i)
        block = text[m.end():segments[i].start() if i<len(segments) else len(text)]
        fields = full.parse_six_fields(block, i)
        ref_line = list(support.REFERENCE.finditer(block))
        if len(ref_line) != 1:
            raise ValueError('第%d段必须有唯一引用资产行' % i)
        ids = [t.group(1) for t in support.ASSET_REF_TOKEN.finditer(ref_line[0][1])]
        if not ids or len(ids)!=len(set(ids)) or any(ref not in cards_set for ref in ids):
            raise ValueError('第%d段的引用资产有缺失、重复或未登记' % i)
        pre = fields['subject_definitions']
        detail = fields['detailed_description']
        declared = set(re.findall(r'<(?:Subject|Picture|Audio|Video) \d+>', pre))
        if not declared:
            raise ValueError('第%d段没有全参考素材定义' % i)
        for token in declared:
            if token not in detail:
                raise ValueError('第%d段H3正文没有使用 %s' % (i,token))
        used = set(re.findall(r'<(?:Subject|Picture|Audio|Video) \d+>', detail))
        if used != declared:
            raise ValueError('第%d段H3正文素材调用必须与 subject_definitions 一致' % i)
    return len(segments),len(cards)


def main(argv=None) -> int:
    parser=argparse.ArgumentParser(description='H3六字段全参考单文件导出')
    sub=parser.add_subparsers(dest='command', required=True)
    export=sub.add_parser('export',help='输出H3 Ref2VA六字段和资产卡的完整TXT')
    export.add_argument('project')
    export.add_argument('-o','--out',required=True)
    check=sub.add_parser('check',help='核对H3六字段完整TXT的结构')
    check.add_argument('target')
    check.add_argument('--project')
    args=parser.parse_args(argv)
    if args.command == 'export':
        return full.main(['export',args.project,'-o',args.out])
    try:
        text=Path(args.target).read_text(encoding='utf-8-sig')
        if args.project:
            path=Path(args.project)
            data=json.loads(path.read_text(encoding='utf-8-sig'))
            ready=full.prepare_project(data)
            sidecar=support.load_numbering(path)
            numbered=support.build_numbering(ready,sidecar)
            count,assets=full.structural_check(text,ready,numbered)
        else:
            count,assets=check_text(text)
        print('H3全参考结构检查完成：%d 段，%d 张已登记资产卡。未验证真实媒体或画布解析。' % (count,assets))
        return 0
    except (OSError,ValueError,TypeError,KeyError,AttributeError,OverflowError) as exc:
        print('检查失败：%s' % exc,file=sys.stderr)
        return 1


if __name__=='__main__':
    raise SystemExit(main())
