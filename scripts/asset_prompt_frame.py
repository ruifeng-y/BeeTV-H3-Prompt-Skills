#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用于缺省资产的通用提示词结构。

这是字段框架，不是角色人脸/剧情素材库。已有明确 prompt 的资产必须原样复用。
图片模型的真实结果需要实际查看，提示词不等于已生图。
"""
from __future__ import annotations

import re

BASE_CHARACTER_NEGATIVE = (
    'Q版，巨头小身，人体畸形，多人物，多视图拼贴，重复面孔，水印'
)
ADULT_ONLY_NEGATIVE = '儿童头身比例，未成年感'
CHILD_ONLY_NEGATIVE = '不符合实际年龄的成熟化造型'
SCENE_NEGATIVE = (
    '人物，人群，路人，患者，服务员，司机，乘客，儿童，人脸，手，脚，'
    '人影，人物倒影，人体轮廓，人形摆件，假人，多画面拼贴，'
    '四宫格，文字水印，外挂字幕'
)


def _age_label(person: dict) -> tuple[str, bool | None]:
    age = person.get('age')
    if age is not None and str(age).strip():
        label = str(age).strip()
        try:
            value = int(float(label))
        except (ValueError, TypeError):
            value = None
        if value is not None:
            return f'{value}岁（遵循已确定人物年龄）', value >= 18
        return label, None
    desc = str(person.get('description') or '')
    match = re.search(r'(?<!\d)(\d{1,2})\s*岁', desc)
    if match:
        value = int(match.group(1))
        return f'{value}岁（来自既有人物描述）', value >= 18
    chinese_age = re.search(r'([一二三四五六七八九十两]{1,3})岁', desc)
    if chinese_age:
        digits = '零一二三四五六七八九'
        numerals = {ch: i for i, ch in enumerate(digits)}
        numerals['两'] = 2
        words = chinese_age.group(1)
        if '十' in words:
            a, b = words.split('十', 1)
            number = (numerals.get(a, 1) if a else 1) * 10 + (numerals.get(b, 0) if b else 0)
        else:
            number = numerals.get(words)
        if number is not None and number > 0:
            return f'{number}岁（来自既有人物描述）', number >= 18
    lower = desc.casefold()
    if any(s in lower for s in ('未成年', '小学生', '初中生', '儿童', 'child', 'teenage', 'adolescent')):
        return '按原文规定的未成年阶段，保持正常年龄比例', False
    if any(s in lower for s in ('成年', '中年', '老年', '成年人', '成年男性', '成年女性', '女人', '男人', 'adult', 'woman', 'man', 'middle-aged', 'elderly')):
        return '成年阶段；如原文未给数字，不擅自指定年龄', True
    return '依原文身份和已确认设定，不凭空指定具体年龄', None


def _gender_label(person: dict) -> str:
    gender = str(person.get('gender') or person.get('sex') or '').strip()
    if gender:
        return gender
    lower = str(person.get('description') or '').casefold()
    if re.search(r'\b(woman|female|girl|mother|nursewoman)\b', lower) or re.search(r'女性|女人|女生|女孩|女护士|母亲', lower):
        return '女（来自角色资料）'
    if re.search(r'\b(man|male|boy|father)\b', lower) or re.search(r'男性|男人|男生|男孩|父亲', lower):
        return '男（来自角色资料）'
    return '依原文人物资料；未说明时不得擅自改变身份'


# Appearance priority is a project-specific art direction, not a global all-beautiful filter.
# Explicit project data outranks heuristics; accepted asset prompts are never edited here.
_HIGH_VALUES = {'high', 'beauty', 'attractive', 'high_attractiveness', 'beauty_focus', '高颜值', '美貌', '重点高颜值'}
_NORMAL_VALUES = {'normal', 'natural', 'ordinary', 'standard', '普通', '自然', '写实', '平凡'}
_LEAD_ROLES = {'protagonist', 'lead', 'main', 'main_character', 'male_lead', 'female_lead',
               'hero', 'heroine', '主角', '男主', '女主', '双主角', '第一主角'}
_BEAUTY_CUES = ('校花', '绝色', '绝美', '倾国倾城', '俊美', '俊朗', '美貌', '貌美',
                '高颜值', '漂亮', '英俊', '帅气', '美丽', '容貌出众', '第一美人')
_ORDINARY_CUES = ('普通长相', '相貌平凡', '长相普通', '其貌不扬', '并不漂亮', '不漂亮',
                  '外貌平凡', '长得普通', '普通面貌')


def appearance_priority(person: dict, settings: dict | None = None) -> str:
    """Return 'high' or 'normal' for *newly written* identity art only.

    User/author annotations outrank narrative heuristics. Appearance importance
    is not inferred from screen time, number of dialogue lines, age or gender.
    """
    settings = settings or {}
    for key in ('appearance_priority', 'appearance_level', 'beauty_level'):
        value = str(person.get(key) or '').strip().casefold()
        if value in _HIGH_VALUES:
            return 'high'
        if value in _NORMAL_VALUES:
            return 'normal'
    ident = str(person.get('id') or '')
    if ident in settings.get('ordinary_character_ids', []):
        return 'normal'
    if ident in settings.get('high_appearance_character_ids', []):
        return 'high'
    if person.get('appearance_key_to_plot') is True or person.get('beauty_key_to_plot') is True:
        return 'high'
    desc = str(person.get('description') or '')
    if any(cue in desc for cue in _ORDINARY_CUES):
        return 'normal'
    role = str(person.get('role_type') or person.get('narrative_role') or
               person.get('story_role') or '').strip().casefold()
    if role in _LEAD_ROLES:
        return 'high'
    if re.search(r'^(?:本剧|本作|第一)?(?:男主|女主|主角)(?:[，。：:、,;；\s]|$)', desc):
        return 'high'
    if any(cue in desc for cue in _BEAUTY_CUES):
        return 'high'
    return 'normal'


def character_negative(person: dict) -> str:
    _, adult = _age_label(person)
    restriction = ADULT_ONLY_NEGATIVE if adult is True else CHILD_ONLY_NEGATIVE if adult is False else ''
    return BASE_CHARACTER_NEGATIVE + ('，' + restriction if restriction else '')


# Profiles hold concrete project attributes. Missing attributes use conservative
# identity-aware descriptions without importing a sample face or age.
ROLE_PROFILE_FIELDS = (
    '类型', '性别', '年龄感', '风格', '外貌设定', '发型', '体型',
    '服装', '情绪基调', '负面约束'
)
GROUP_PROFILE_FIELDS = (
    '类型', '用途', '风格', '群体身份', '人群规模', '人群构成',
    '个体辨识', '服饰差异', '空间分布', '表情与动作',
    '构图与景深', '连续性锚点', '画面约束', '负面约束'
)
# Main asset aspect ratio lives in the outer `建议画幅：2:3`.
# Shot framing is optional and never an implicit full-body/close-up order.


def character_fields(person: dict, *, face_hint: str = '',
                     existing_description: str = '', visual_style: str = '',
                     appearance_tier: str | None = None) -> dict[str, str]:
    """Resolve concrete character attributes for the asset-card body.

    ``person.asset_profile`` is the authoritative art direction.  Original
    project descriptions remain protected and are never overwritten.
    """
    profile = person.get('asset_profile') or {}
    if not isinstance(profile, dict):
        profile = {}
    tier = appearance_tier or appearance_priority(person)
    if tier not in ('high', 'normal'):
        raise ValueError('appearance_tier must be high or normal')
    age, adult = _age_label(person)
    age = age.replace('；如原文未给数字，不擅自指定年龄', '（原文未给具体数字）')
    age = age.replace('依原文身份和已确认设定，不凭空指定具体年龄', '原文未写明年龄，以既定身份的自然年龄外观呈现')
    raw = str(existing_description or person.get('description') or '').strip()
    default_face = (raw or face_hint or '面容符合身份和年龄，五官自然、彼此可区分').strip()
    visual = str(visual_style or person.get('visual_style') or '').strip()
    if not visual:
        visual = '3D动漫电影风，人物比例自然、形象清晰'  # Only if project supplies no style
    # Beauty level alters the emphasis, never the character identity.
    if tier == 'high' and '高颜值' not in visual and '绝美' not in visual:
        visual = '高颜值' + visual
    if tier == 'high' and '容貌出众' not in default_face:
        default_face += '；容貌出众、具有自身辨识度'
    elif tier == 'normal' and '相貌自然可信' not in default_face:
        default_face += '；相貌自然可信，不刻意美化或丑化'
    # No unconditional physical realism/remote full-body prompt: a 2:3 canvas is
    # merely an aspect ratio, not a subject-to-frame size or forced camera distance.
    hairstyle = str(person.get('hairstyle') or person.get('hair') or '').strip()
    if not hairstyle:
        hairstyle = ('自然短发、发型符合身份' if _gender_label(person).startswith('男')
                     else '自然整理的发型，与人物身份协调')
    physique = str(person.get('physique') or person.get('body_type') or '').strip()
    if not physique:
        physique = '体态符合年龄与职业，人体结构完整、比例自然'
    clothing = str(person.get('clothing') or person.get('costume') or '').strip()
    if not clothing:
        story_desc = str(person.get('description') or '').strip()
        clothing = (story_desc if any(w in story_desc.lower() for w in ('衫', '裤', '裙', '服', 'shirt', 'trousers', 'dress'))
                    else '衣着符合当前剧情的职业、场景和时代')
    mood = str(person.get('mood') or '').strip() or '自然、不夸张，具体情绪由剧情镜头决定'
    defaults = {
        '类型': '人物资产',
        '性别': _gender_label(person),
        '年龄感': age,
        '风格': visual,
        '外貌设定': default_face,
        '发型': hairstyle,
        '体型': physique,
        '服装': clothing,
        '情绪基调': mood,
        '负面约束': character_negative(person),
    }
    result = {key: str(profile.get(key) or defaults[key]).strip() for key in ROLE_PROFILE_FIELDS}
    # Explicitly specified framing is part of the role profile, otherwise omitted.
    # Do not invent full-body as a default when the user requests only 2:3.
    if str(profile.get('主图构图') or '').strip():
        result['主图构图'] = str(profile['主图构图']).strip()
    return result


LONG_FIELDS = frozenset(('外貌设定', '发型', '体型', '服装', '情绪基调', '负面约束',
                         '空间布局', '材质陈设', '光线机位', '画面约束',
                         '核心声音身份', '发声与语言习惯', '角色情绪表达边界',
                         '声音一致性约束', '初始参考音频生成要求', '初始试听文本',
                         '人群构成', '个体辨识', '服饰差异', '空间分布',
                         '表情与动作', '构图与景深', '连续性锚点'))

# 声音卡长字段按规范带小节序号与固定副标签渲染；数据键保持干净。
VOICE_SECTION_LABELS = {
    '核心声音身份': '一、核心声音身份（不可随意改变）',
    '发声与语言习惯': '二、发声与语言习惯',
    '角色情绪表达边界': '三、角色情绪表达边界',
    '声音一致性约束': '四、声音一致性约束',
    '初始参考音频生成要求': '五、初始参考音频生成要求',
    '初始试听文本': '六、初始试听文本',
}


def field_lines(items: list[tuple[str, str]]) -> list[str]:
    """Render contiguous body fields, with long values below their labels."""
    lines = []
    for key, raw in items:
        value = str(raw or '').strip()
        if not value:
            continue
        if key in LONG_FIELDS:
            lines.append(VOICE_SECTION_LABELS.get(key, key) + '：')
            lines.extend(line for line in re.sub(r'；[ \t]*\n?', '；\n', value).splitlines()
                         if line.strip())
        else:
            lines.append(key + '：' + value)
    return lines


def prompt_from_character_fields(fields: dict[str, str], *, person_name: str = '') -> str:
    """Render compact short fields and long values beneath their labels."""
    items = [
        ('类型', fields.get('类型', '人物资产')),
        ('用途', '形象'),
        ('性别', fields.get('性别', '')),
        ('年龄感', fields.get('年龄感', '')),
        ('风格', fields.get('风格', '')),
        ('外貌设定', fields.get('外貌设定', '')),
        ('发型', fields.get('发型', '')),
        ('体型', fields.get('体型', '')),
        ('服装', fields.get('服装', '')),
        ('情绪基调', fields.get('情绪基调', '')),
    ]
    if fields.get('主图构图'):
        items.append(('主图构图', fields['主图构图']))
    items.append(('负面约束', fields.get('负面约束', '')))
    title = (str(person_name).strip() + '\n') if str(person_name).strip() else ''
    return title + '\n'.join(field_lines(items)).rstrip()


def character_prompt(person: dict, *, face_hint: str = '',
                     existing_description: str = '', visual_style: str = '',
                     appearance_tier: str | None = None) -> str:
    fields = character_fields(person, face_hint=face_hint,
                              existing_description=existing_description,
                              visual_style=visual_style,
                              appearance_tier=appearance_tier)
    return prompt_from_character_fields(fields, person_name=str(person.get('name') or person.get('id') or '人物'))


def group_fields(group: dict, *, visual_style: str = '') -> dict[str, str]:
    """Resolve a collective visual reference; never turn a crowd into one face."""
    profile = group.get('group_profile') or group.get('asset_profile') or {}
    if not isinstance(profile, dict):
        profile = {}
    name = str(group.get('name') or group.get('id') or '已登记群体').strip()
    description = str(group.get('description') or '按剧本中已确定的群体身份与成员构成呈现').strip()
    style = str(visual_style or group.get('visual_style') or '').strip() or '沿用项目已确认的真人电影视觉风格'
    defaults = {
        '类型': '群像资产',
        '用途': '群像',
        '风格': style,
        '群体身份': name,
        '人群规模': '剧情未明确人数时，主体默认由8–12名可辨认的代表性成员构成，后景可自然延伸为更多群众；剧情明确人数时以剧情为准，不擅自增减重要人物。',
        '人群构成': description,
        '个体辨识': '前景与中景中可辨认的成员必须各自拥有不同的脸部结构，包括脸型长宽、眉眼关系、鼻梁鼻尖和唇形的自然差异；差异来自具体人物设计，不只靠发型或表情；禁止同脸复制、镜像脸和重复脸。',
        '服饰差异': '所有成员服饰遵循同一时代、家族或阵营的整体衣饰体系，但在衣袍款式、领口、腰带、织纹、材质和颜色深浅上自然区分；不做整齐划一的制服复制，也不凭空加入不符合设定的服装。',
        '空间分布': '按已登记场景的入口、通道、广场或室内空间关系自然分布；前景、中景、后景有真实纵深，不让成员互相穿插、重叠成一团。',
        '表情与动作': '根据剧情刺激分别分配好奇、议论、嘲讽、窃笑、惋惜、冷漠等反应；动作、视线和表情错落自然，不全员同时看向同一方向或做相同动作。',
        '构图与景深': '单张16:9横幅群像参考；承担独立表演的前景成员面部清晰、五官可辨，后排群众可以随距离自然降低细节，但不得把所有人脸都处理成模糊色块；画面保留前中后景层次。',
        '连续性锚点': '固定群体的整体时代与阵营气质、主要成员的相对站位、服装体系和空间分布；后续镜头可改变机位与动作，不得无故复制出新成员或让重点成员换脸。',
        '画面约束': '真实多人同处一个连续空间的单张群像，不是人物名单拼贴、九宫格、四宫格或多视图；主体人数、站位和可见成员符合本项目当前场景。',
        '负面约束': '重复面孔，克隆脸，镜像脸，同一人物复制，多人共用一张脸，所有人长相相同，统一复制的服装，前景人物面部模糊，整群无脸色块，人物粘连，肢体畸形，多画面拼贴，九宫格，四宫格，文字水印，外挂字幕',
    }
    return {key: str(profile.get(key) or value).strip()
            for key, value in defaults.items()}


def group_prompt(group: dict, *, visual_style: str = '') -> str:
    """Render a single 16:9 ensemble image prompt from the shared group profile."""
    fields = group_fields(group, visual_style=visual_style)
    return '\n'.join(field_lines([(key, fields[key]) for key in GROUP_PROFILE_FIELDS]))


def scene_prompt(description: str) -> str:
    """Auto-create ONE positive scene prompt; negatives live in the negative row."""
    text = str(description or '').strip() or '真实可信的建筑与陈设空间，明确物理布局与光线。'
    if not text.startswith('无人空镜'):
        text = '无人空镜。' + text
    if '横幅' not in text and '16:9' not in text:
        text = text.rstrip('。') + '。单张横幅场景主图，保持既定建筑、陈设布局与机位。'
    return text
