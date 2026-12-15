# -*- coding: utf-8 -*-
"""生成《第1章 陨落的天才》真人16:9 测试项目的确认稿与生产项目 JSON。

台词唯一来源：LINES。确认稿由 LINES 渲染，source_lines 从确认稿逐字切片，
保证制作稿、台词登记与画布导入稿共用同一文本。
"""
import hashlib
import json
import re
from pathlib import Path

BASE = Path("D:/AI/WorkSpace/WorkBuddy/ai短剧研究/h3-video-studio-zh_skill_20261209/tests")
SCREEN_PATH = BASE / "第1章_陨落的天才_真人16x9_制作确认稿.txt"
PROJECT_PATH = BASE / "第1章_陨落的天才_真人16x9_项目.json"
NOVEL = "D:/AI/WorkSpace/WorkBuddy/ai短剧研究/第1章 陨落的天才.txt"

# ---------------------------------------------------------------- 台词（唯一来源）
LINES = [
    ("ot1", "message", False, None, "斗之力，三段！"),
    ("l01", "spoken", True, "examiner", "萧炎，斗之力，三段！级别：低级！"),
    ("l02", "spoken", True, "clana", "三段？嘿嘿，果然不出我所料，这个“天才”这一年又是在原地踏步！"),
    ("l03", "spoken", True, "clanb", "哎，这废物真是把家族的脸都给丢光了。"),
    ("l04", "spoken", True, "clanb", "要不是族长是他的父亲，这种废物早就被赶出家族了，哪还有机会留在家族里白吃白喝。"),
    ("l05", "spoken", True, "clanc", "唉，昔年那名闻乌坦城的天才少年，如今怎么落魄成这般模样了啊？"),
    ("l06", "spoken", True, "clana", "谁知道呢，或许做了什么亏心事，惹得神灵降怒了吧……"),
    ("l07", "inner", True, "xiaoyan", "都如此刻薄势力吗？或许三年前，他们还曾在我面前露出过最谦卑的笑容，如今不过是想讨还回去吧……"),
    ("l08", "spoken", True, "examiner", "下一个，萧媚！"),
    ("l09", "spoken", True, "examiner", "萧媚，斗之气：七段！级别：高级！"),
    ("l10", "spoken", True, "xiaomei", "耶！"),
    ("l11", "spoken", True, "clanb", "啧啧，七段斗之气，真了不起，照这进度，顶多三年，她就能成为真正的斗者了吧……"),
    ("l12", "spoken", True, "clana", "不愧是家族中种子级别的人物啊……"),
    ("l13", "inner", True, "xiaomei", "当年的他，四岁练气，十岁便有九段斗之气，十一岁凝聚斗之气旋，是家族百年之内最年轻的斗者……"),
    ("l14", "spoken", True, "xiaomei", "唉……"),
    ("l15", "inner", True, "xiaomei", "可三年前，一夜之间，斗之气旋化为乌有，连斗之气也在不断流失……"),
    ("l16", "spoken", True, "examiner", "下一个，萧薰儿！"),
    ("l17", "spoken", True, "examiner", "斗之气：九段！级别：高级！"),
    ("l18", "spoken", True, "clanc", "……竟然到九段了，真是恐怖！家族年轻一辈的第一人，恐怕非薰儿小姐莫属了。"),
    ("l19", "spoken", True, "examiner", "薰儿小姐，半年之后，您应能凝聚斗气之旋；若成功，以十四岁成为真正的斗者，您便是萧家百年内的第二人！"),
    ("l20", "spoken", True, "xuner", "谢谢。"),
    ("l21", "spoken", True, "xuner", "萧炎哥哥。"),
    ("l22", "spoken", True, "xiaoyan", "我现在还有资格让你怎么叫么？"),
    ("l23", "spoken", True, "xuner", "萧炎哥哥，以前你曾经与薰儿说过，要能放下，才能拿起，提放自如，是自在人！"),
    ("l24", "spoken", True, "xiaoyan", "呵呵，自在人？我也只会说而已，你看我现在的模样，象自在人吗？而且……这世界，本来就不属于我。"),
    ("l25", "spoken", True, "xuner", "萧炎哥哥，虽然不知道你究竟是怎么回事，不过薰儿相信，你会重新站起来，取回属于你的荣耀与尊严……"),
    ("l26", "spoken", True, "xuner", "当年的萧炎哥哥，的确很吸引人……"),
    ("l27", "spoken", True, "xiaoyan", "呵呵……"),
]
LINE_BY_ID = {item[0]: item for item in LINES}

# ---------------------------------------------------------------- 人物登记（顺序决定 S 编号）
CHAR_ORDER = ["xiaoyan", "xiaomei", "xuner", "examiner", "clana", "clanb", "clanc"]
CHARACTERS = {
    "xiaoyan": {
        "name": "萧炎", "gender": "男", "age": "15",
        "appearance_priority": "high", "role_type": "protagonist",
        "description": "清秀稚嫩的少年脸庞，漆黑的眸子，眼下带着倦意，唇角常挂自嘲；三年前从天才跌落后神态颓废落魄，深藏不甘。",
        "hairstyle": "黑色短发束起，额前几缕碎发散落，略显凌乱。",
        "physique": "少年身形偏瘦，肩背微塌，站姿低垂。",
        "clothing": "深灰蓝色粗布圆领长衫，袖口磨损，腰束布带，黑色布鞋。",
        "mood": "压抑、自嘲、落寞，深藏不甘。",
        "voice_id": "voice-xiaoyan",
        "voice_description": "少年声线，中低声区偏哑，气息略沉，共鸣靠前，压抑时声音发紧，自嘲处语尾下沉；基础语速偏慢。",
    },
    "xiaomei": {
        "name": "萧媚", "gender": "女", "age": "14", "appearance_priority": "normal",
        "description": "十四岁少女，稚气未脱的小脸蕴含淡淡妩媚，清纯与妩媚并存，并非绝色，相貌清秀可爱、自然可信。",
        "hairstyle": "乌黑长发编成单辫垂在肩侧，额前留碎发。",
        "physique": "少女身形匀称纤细。",
        "clothing": "淡粉色绸面襦裙，对襟短衫，腰系浅色丝带，绣鞋。",
        "mood": "明快雀跃，在意旁人目光，略带虚荣。",
        "voice_id": "voice-xiaomei",
        "voice_description": "少女声线，清亮偏甜，声区偏高，得意时音调明显上扬，语速轻快。",
    },
    "xuner": {
        "name": "萧薰儿", "gender": "女", "age": "14",
        "appearance_priority": "high", "appearance_key_to_plot": True,
        "description": "十四岁紫裙少女，清雅绝伦，肤色白皙，眉眼秀致，气质清冷淡然如清莲初绽，平静中已有脱俗之气，容貌与气质胜过萧媚。",
        "hairstyle": "乌黑如瀑长发以紫带松松半束，发丝垂顺。",
        "physique": "娇小纤细，仪态端雅。",
        "clothing": "紫色绸缎长裙，袖口镶黑金丝纹，裙摆绣暗金莲纹，素色绣鞋。",
        "mood": "清冷平静，温和坚定，对萧炎格外真诚。",
        "voice_id": "voice-xuner",
        "voice_description": "少女声线，清冷柔润，微微稚嫩，声底干净温和，语速平缓，说话温和诚恳。",
    },
    "examiner": {
        "name": "中年测验员", "gender": "男", "age": "45", "appearance_priority": "normal",
        "description": "中年男子，面容方正，浓眉平直，眼神漠然，蓄短须，有常年执事的老练，相貌普通自然。",
        "hairstyle": "黑色发髻束顶。",
        "physique": "中等偏壮，站立挺直。",
        "clothing": "深褐色执事长袍，腰挂族中木牌，黑色布靴。",
        "mood": "公事公办的漠然，对强者恭声时放软。",
        "voice_id": "voice-examiner",
        "voice_description": "中年男声，浑厚平直，胸腔共鸣，公布成绩字字清晰，语气漠然，恭声时放缓放软。",
    },
    "clana": {
        "name": "族人甲", "gender": "男", "age": "15", "appearance_priority": "normal",
        "description": "十五岁族人少年，瘦长脸，眉梢上挑，嘴角惯常带讥笑，相貌普通偏刻薄。",
        "hairstyle": "黑发简单束起。",
        "physique": "瘦高。",
        "clothing": "浅青色锦面短衫，深色长裤，布鞋。",
        "mood": "尖酸，爱看热闹。",
        "voice_id": "voice-clana",
        "voice_description": "少年男声，尖亮带笑，音色轻薄，语速快，语气讥诮。",
    },
    "clanb": {
        "name": "族人乙", "gender": "男", "age": "15", "appearance_priority": "normal",
        "description": "十五岁族人少年，圆脸塌鼻，眼小有神，笑起来眼睛眯缝，相貌憨而普通。",
        "hairstyle": "黑发中分束发。",
        "physique": "微胖敦实。",
        "clothing": "棕黄色布袍，黑色布鞋。",
        "mood": "懒散起哄。",
        "voice_id": "voice-clanb",
        "voice_description": "少年男声，圆钝懒散，中低声区，爱拖长音，起哄腔。",
    },
    "clanc": {
        "name": "族人丙", "gender": "男", "age": "16", "appearance_priority": "normal",
        "description": "十六岁族人少年，清瘦温和的脸，眉间常带惋惜神色，相貌普通。",
        "hairstyle": "黑色短发。",
        "physique": "清瘦。",
        "clothing": "灰绿色布衫，深灰长裤。",
        "mood": "惋惜感慨，敬畏强者。",
        "voice_id": "voice-clanc",
        "voice_description": "少年男声，偏软偏低，自带叹息质感，语速慢。",
    },
}

STYLE = ("现实真人影视实拍质感：实景仙侠古装电影摄影，自然天光，真实石材、布料与皮肤质感，"
         "电影级浅景深，低饱和偏暖色板，人物比例自然，无动画感与CG感")
CHAR_NEG = "Q版，巨头小身，人体畸形，多人物，多视图拼贴，重复面孔，水印，不符合实际年龄的成熟化造型"
SCENE_NEG = ("人物，人群，路人，人脸，手，脚，人影，人物倒影，人体轮廓，假人，多画面拼贴，"
             "文字水印，外挂字幕")

# ---------------------------------------------------------------- 资产卡
def identity_asset(aid, cid, name, extra=None):
    c = CHARACTERS[cid]
    profile = {
        "类型": "人物资产",
        "性别": c["gender"],
        "年龄感": c["age"] + "岁（遵循已确定人物年龄）",
        "风格": STYLE,
        "外貌设定": c["description"],
        "发型": c["hairstyle"],
        "体型": c["physique"],
        "服装": c["clothing"],
        "情绪基调": c["mood"] + "一时剧情反应不固定为永久表情。",
        "负面约束": CHAR_NEG,
    }
    if extra:
        profile.update(extra)
    return {"id": aid, "kind": "image", "role": "identity", "status": "planned",
            "character_id": cid, "name": name, "negative": CHAR_NEG,
            "asset_profile": profile}

IDENTITY_ASSETS = [
    identity_asset("img-xiaoyan", "xiaoyan", "萧炎_测验日布衣"),
    identity_asset("img-xiaomei", "xiaomei", "萧媚_测验日粉裙"),
    identity_asset("img-xuner", "xuner", "萧薰儿_测验日紫裙"),
    identity_asset("img-examiner", "examiner", "中年测验员_执事袍"),
    identity_asset("img-clana", "clana", "族人甲_浅青短衫"),
    identity_asset("img-clanb", "clanb", "族人乙_棕黄布袍"),
    identity_asset("img-clanc", "clanc", "族人丙_灰绿布衫"),
]

SPACE_ASSET = {
    "id": "img-plaza", "kind": "image", "role": "space", "status": "planned",
    "scene_id": "plaza", "name": "乌坦城萧家演武广场", "negative": SCENE_NEG,
    "asset_profile": {
        "类型": "场景资产",
        "风格": STYLE,
        "空间布局": "无人空镜。开阔的青石板演武广场，中央立一座两人多高的黑色魔石碑，"
                    "碑面光滑可显现发光文字；碑前留出数步空地，四周是族人队列与围观区域，"
                    "广场边缘连着回廊与石阶，通向家族殿堂。",
        "材质陈设": "青石板地面带岁月磨损；魔石碑为整块黑色石料，下承石台；"
                    "四周旗杆悬挂萧家旗帜，回廊木柱漆色斑驳，石阶两侧立石灯。",
        "光线机位": "上午自然日光，天光自右上方洒落，碑面反光刺眼；"
                    "主机位位于碑前广场一侧，可平视碑面与人前队列，亦可环视人群。",
        "画面约束": "保留魔石碑居中的空间关系与四周开阔人群区域，不引入人物，不添加原文之外的陈设。",
        "负面约束": SCENE_NEG,
    },
}

VOICE_PROFILES = {
    "xiaoyan": {
        "name": "萧炎_主声",
        "核心声音身份": "十五岁少年的声线，中低声区偏哑，气息略沉，共鸣靠前，音色压抑而可辨识；"
                       "它是被生活压住的少年嗓，不是成熟青年声，也不能变成明亮高亢或苍老沙哑的方向。",
        "发声与语言习惯": "基础语速偏慢；咬字克制，气息沉；句尾常下沉；压抑时声音发紧；停顿多于常人，音量偏低。",
        "角色情绪表达边界": "平静时低而缓；自嘲时语尾下沉带干涩笑意；愤怒与不甘时声音发紧但不吼叫；"
                          "悲伤时气息更沉；所有变化属于表演变化，不得改变基础声纹。",
        "试听": ["斗之力，三段……呵，真是响亮的成绩。",
                "三年了，他们笑够了没有。",
                "总有一天，我会把丢掉的都拿回来。"],
    },
    "xiaomei": {
        "name": "萧媚_主声",
        "核心声音身份": "十四岁少女声线，清亮偏甜，声区偏高，得意时音调明显上扬；"
                       "它是娇俏明快的少女嗓，不能变成成熟女性声或低沉沙哑声。",
        "发声与语言习惯": "语速轻快，尾音活泼；咬字清脆；得意时句尾上扬，内心声时语速放缓、语气转怅然；音量自然。",
        "角色情绪表达边界": "雀跃时音调上扬轻快；羡慕时拖长感叹；怅然回忆时语速放缓、亮度下降；"
                          "嫉妒时压低带酸；不得改变基础声纹。",
        "试听": ["斗之气，七段！",
                "耶，这一次的成绩，总算没有让人失望吧？",
                "再过三年，我也要成为真正的斗者。"],
    },
    "xuner": {
        "name": "萧薰儿_主声",
        "核心声音身份": "十四岁少女声线，清冷柔润，微微稚嫩，声底干净温和，如清莲初绽；"
                       "它是清冷端雅的少女嗓，不能变成甜腻撒娇声或成熟女声。",
        "发声与语言习惯": "语速平缓，咬字清晰轻柔；认真处放缓，害羞处放轻；句尾干净收敛，音量不高而稳。",
        "角色情绪表达边界": "平静时清冷稳定；关切时放柔不失端庄；坚定时字字清晰；害羞时音量收小、语速微滞；"
                          "不得改变基础声纹。",
        "试听": ["萧炎哥哥。",
                "薰儿一直记得你说过的那句话。",
                "要能放下，才能拿起，做自在的人。"],
    },
    "examiner": {
        "name": "中年测验员_主声",
        "核心声音身份": "四十五岁中年男声，浑厚平直，胸腔共鸣，公布成绩字字清晰；"
                       "它是公事公办的执事嗓，不能变成青年声或粗鲁吼叫。",
        "发声与语言习惯": "基准语速沉稳；漠然公布时不带起伏；点名时扬声；恭声时放缓放软；停顿规整，音量中偏大。",
        "角色情绪表达边界": "漠然时平直无波；点名时亮声；恭声时音量微收、语速放缓；罕见笑意时声音微微松动；"
                          "不得改变基础声纹。",
        "试听": ["萧家成年测验，现在开始。",
                "斗之气，九段，级别，高级。",
                "成绩已记录在册，下一位，萧薰儿。"],
    },
    "clana": {
        "name": "族人甲_主声",
        "核心声音身份": "十五岁少年男声，尖亮带笑，音色轻薄，语速快；"
                       "它是刻薄爱看热闹的少年嗓，不能变成沉稳成年男声。",
        "发声与语言习惯": "语速快，幸灾乐祸时拖长音，轻慢接话干脆；句尾常带上扬的讥笑；音量偏高。",
        "角色情绪表达边界": "讥讽时尖亮拖长；捧场时干脆响亮；被驳时语塞短促；不得改变基础声纹。",
        "试听": ["三段？嘿嘿，不出我所料。",
                "昔日的天才，如今也就这样了。",
                "这热闹，可比测验有意思多了。"],
    },
    "clanb": {
        "name": "族人乙_主声",
        "核心声音身份": "十五岁少年男声，圆钝懒散，中低声区，带起哄腔；"
                       "它是跟风起哄的憨厚少年嗓，不能变成尖利声或成年声。",
        "发声与语言习惯": "爱拖长音，语速不紧不慢，刻薄处字字咬实；惊叹时上扬；音量自然偏大。",
        "角色情绪表达边界": "起哄时懒散拖音；刻薄时字字咬实；惊叹羡慕时音调上扬；不得改变基础声纹。",
        "试听": ["哎哟，这不是当年的天才吗。",
                "三年过去，还是老样子啊。",
                "要不是族长护着，他早被赶出家族了。"],
    },
    "clanc": {
        "name": "族人丙_主声",
        "核心声音身份": "十六岁少年男声，偏软偏低，自带叹息质感，语速慢；"
                       "它是惋惜感慨的少年嗓，不能变成尖刻声或成年声。",
        "发声与语言习惯": "语速慢，惋惜时语尾下沉，敬畏时压低声音；气息偏软，停顿多；音量中低。",
        "角色情绪表达边界": "惋惜时叹息感明显；敬畏时压低放轻；感慨时语速更慢；不得改变基础声纹。",
        "试听": ["唉，想当年他也是名闻乌坦城的人物。",
                "如今落到这步田地，真是可惜。",
                "谁知道他这几年到底经历了什么。"],
    },
}

def voice_asset(aid, cid):
    vp = VOICE_PROFILES[cid]
    c = CHARACTERS[cid]
    audition = "\n".join("「%s」" % s for s in vp["试听"])
    return {
        "id": aid, "kind": "audio", "role": "voice", "status": "planned",
        "character_id": cid, "name": vp["name"],
        "asset_profile": {
            "类型": "声音资产",
            "声音身份": "项目统一S编号",
            "对应人物": c["name"],
            "声音年龄": "%s岁%s的声区阶段（遵循已确定人物年龄）" % (c["age"], "少年" if c["gender"] == "男" else "少女"),
            "语言": "标准自然普通话",
            "核心声音身份": vp["核心声音身份"],
            "发声与语言习惯": vp["发声与语言习惯"],
            "角色情绪表达边界": vp["角色情绪表达边界"],
            "声音一致性约束": "所有后续现场对白、内心独白与画外声均使用同一声音身份；"
                            "必须保持声区、共鸣位置与咬字习惯稳定；"
                            "禁止成熟化、幼态化、过度沙哑、机械音、声纹漂移、混入背景音乐或混响。",
            "初始参考音频生成要求": "从零建立该声音身份的单人纯人声；单人独白；干净自然的近距离录音；"
                                  "无背景音乐、无环境音；无混响、无设备滤波；不添加其他人物声音；"
                                  "保留自然呼吸和真实口腔发声质感。",
            "初始试听文本": audition + "\n表演要求：三句保持同一声音身份，逐句情绪递进，不改变基础声线；"
                                     "三句均为完整自然句，合计约35-45个发音字，生成参考音频目标10秒左右；"
                                     "试听内容只建立音色，不并入剧情。",
        },
    }

VOICE_ASSETS = [
    voice_asset("voice-xiaoyan", "xiaoyan"),
    voice_asset("voice-xiaomei", "xiaomei"),
    voice_asset("voice-xuner", "xuner"),
    voice_asset("voice-examiner", "examiner"),
    voice_asset("voice-clana", "clana"),
    voice_asset("voice-clanb", "clanb"),
    voice_asset("voice-clanc", "clanc"),
]

ASSETS = IDENTITY_ASSETS + [SPACE_ASSET] + VOICE_ASSETS

# ---------------------------------------------------------------- 场景
SCENES = [{
    "id": "plaza",
    "name": "乌坦城萧家演武广场",
    "description": SPACE_ASSET["asset_profile"]["空间布局"],
}]

# ---------------------------------------------------------------- 确认稿（由 LINES 渲染）
SCREENPLAY = """《第1章 陨落的天才》中文制作确认稿
项目：现实真人风格 · 16:9 · 单次生成上限10秒
改编等级：performance（普通对白在授权内精炼口语化；决定身份、关系、条件与反转的关键句保留原意）
来源：D:/AI/WorkSpace/WorkBuddy/ai短剧研究/第1章 陨落的天才.txt（仅本次提供范围，不补写后续）
数字读法：段位数字均为中文数字，按原字面朗读，无转写映射。

【场景】乌坦城萧家演武广场，上午，萧家斗之气成年测验。全章一场连续场景，按四个戏剧过程推进。
【人物】萧炎（15岁，布衣落魄）、萧媚（14岁，粉裙）、萧薰儿（14岁，紫裙）、中年测验员（执事袍）、
族人甲（浅青短衫，尖刻）、族人乙（棕黄布袍，起哄）、族人丙（灰绿布衫，惋惜），另有广场族人人群。
【关键锁定句】"我现在还有资格让你怎么叫么？""要能放下，才能拿起，提放自如，是自在人！"
"这世界，本来就不属于我""薰儿相信，你会重新站起来，取回属于你的荣耀与尊严"
"当年的萧炎哥哥，的确很吸引人""萧家百年内的第二人"及碑面文字"斗之力，三段！"。

一、萧炎测验与广场嘲讽

上午的天光洒在青石广场上。测验魔石碑的黑色碑面亮起，浮现出五个刺眼的发光大字。

碑面文字（画内文字，无声，全场可读）：
«L:ot1»

碑前，十五岁的萧炎面无表情地望着那行亮字，唇角挂起一抹自嘲，紧握的手掌里指甲深深掐进掌心，带来阵阵钻心的疼。碑侧的中年测验员看清碑上信息，语气漠然公布。

测验员（现场对白，语气漠然）：
«L:l01»

话音刚落，人头汹涌的广场带起一阵嘲讽的骚动。

族人甲（现场对白，嗤笑拖长音）：
«L:l02»
族人乙（现场对白，摇头叹气）：
«L:l03»
族人乙（现场对白，不紧不慢地补刀）：
«L:l04»
族人丙（现场对白，惋惜低声）：
«L:l05»
族人甲（现场对白，轻慢接话）：
«L:l06»

不屑的嘲笑与惋惜的轻叹落在萧炎耳中，恍如一根根利刺扎在心脏上，他呼吸微微急促。

萧炎（内心声，双唇闭合）：
«L:l07»

他缓缓抬起头，漆黑的眸子木然扫过周围嘲讽的同龄人，嘴角的苦涩更浓；随后落寞地转身，安静地走回队伍最后一排，孤单的身影与周围的世界格格不入。

二、萧媚测验与旧忆

测验员（现场对白，扬声点名）：
«L:l08»

一名淡粉襦裙的少女从人群中快步跑出，附近的议论声顿时小了下去，一双双略微火热的目光锁定她的脸颊。萧媚快步上前，小手轻车熟路地按上漆黑的碑面，缓缓闭上眼睛；片刻之后，碑面亮起光芒。

测验员（现场对白，扬声公布，语气稍缓）：
«L:l09»
萧媚（现场对白，亮声雀跃）：
«L:l10»

人群里响起羡慕声。

族人乙（现场对白，惊叹羡慕）：
«L:l11»
族人甲（现场对白，笃定捧场）：
«L:l12»

萧媚与姐妹笑谈间，视线忽然透过人群，停在人群外那道孤单的身影上。她皱眉思虑，打消了走过去的念头。

萧媚（内心声，双唇闭合）：
«L:l13»
萧媚（现场对白，莫名轻叹）：
«L:l14»
萧媚（内心声，双唇闭合）：
«L:l15»

三、萧薰儿测验与褒奖

测验员（现场对白，清声点名）：
«L:l16»

喧闹的人群忽然安静下来，所有视线豁然转移。紫裙少女萧薰儿淡雅而立，平静的俏脸未因注目改变分毫。她莲步微移行至碑前，镶黑金丝的紫袖滑落，雪白皓腕轻触石碑；微微沉静，碑面刺眼的光芒再次绽放。

测验员（现场对白，扬声公布，格外清晰）：
«L:l17»

场中陷入寂静。寂静过后，族人丙咽了口唾沫，压低声音。

族人丙（现场对白，由衷敬畏）：
«L:l18»

测验员漠然的脸上罕见地露出一丝笑意，对少女略微恭声。

测验员（现场对白，恭声放缓放软）：
«L:l19»
萧薰儿（现场对白，平静礼貌）：
«L:l20»

她平淡地点头，安静地回转过身，在众人炽热的注目中，缓缓行向人群最后那道颓废的身影。

四、队尾的双人交流与离场

萧薰儿行到萧炎身旁顿下脚步，对着少年恭敬地弯了弯腰，清雅的笑容让周围少女嫉妒。

萧薰儿（现场对白，柔声清雅）：
«L:l21»
萧炎（现场对白，低哑自嘲）：
«L:l22»
萧薰儿（现场对白，温和坚定）：
«L:l23»
萧炎（现场对白，先干笑后渐低）：
«L:l24»
萧薰儿（现场对白，认真恳切，末句放柔）：
«L:l25»
萧薰儿（现场对白，绯红放轻，坦率）：
«L:l26»
萧炎（现场对白，尴尬干笑）：
«L:l27»

他没有再说什么，落寞地回转过身，朝广场之外缓缓行去。萧薰儿望着那道恍如与世隔绝的孤独背影，踌躇片刻；身后一干少年嫉妒的起哄声骤起。她提裙快步追了上去，与少年并肩而行，两道身影融进广场尽头的天光里。

（确认稿完）

附：人物与场景登记
- 萧炎：原文"清秀的稚嫩脸庞、漆黑的眸子"，三年前跌落后颓废；布衣，高颜值主角。
- 萧媚：原文"稚气未脱……蕴含淡淡妩媚……并算不上绝色"，按普通自然美貌设计。
- 萧薰儿：原文"清雅……犹如清莲初绽……比萧媚更胜几分"，高颜值。
- 中年测验员：原文"语气漠然"，对强者恭声；普通自然。
- 族人甲乙丙：承担原文广场群言的具名发言人，普通自然。
- 场景：萧家演武广场＋测验魔石碑（可显发光文字），上午日光；场景底图为无人空镜。
- 声音：八条声线均为独立声音资产；萧炎、萧媚、萧薰儿的内心声沿用本人同一声音身份。
"""

def render_screenplay():
    text = SCREENPLAY
    for lid, *_ in LINES:
        marker = "«L:%s»" % lid
        assert marker in text, marker
        text = text.replace(marker, LINE_BY_ID[lid][4])
    assert "«" not in text
    return text

# ---------------------------------------------------------------- 状态机（4名主要人物）
INIT_STATE = {
    "xiaoyan": {"posture": "standing", "position": "碑前", "seat": None, "holds": []},
    "xiaomei": {"posture": "standing", "position": "人群队列前排", "seat": None, "holds": []},
    "xuner": {"posture": "standing", "position": "人群队列前排", "seat": None, "holds": []},
    "examiner": {"posture": "standing", "position": "碑侧", "seat": None, "holds": []},
}
SEAT_STATE = {}
PROP_STATE = {}

def wrap_state(people):
    return {
        "characters": {k: {kk: (vv[:] if isinstance(vv, list) else vv) for kk, vv in v.items()}
                       for k, v in people.items()},
        "seats": dict(SEAT_STATE),
        "props": dict(PROP_STATE),
    }

# ---------------------------------------------------------------- 分镜（Sequence）定义
# refs：显式资产引用，顺序决定 <Subject/Picture/Audio> 槽位
# vis：物理在场的登记主要人物
# dlg：[(line_id, channel, start, end, delivery, extra)]
# events：[(at, kind, reason, [(path, to)])]
# plan：sequence_plan 文本字段
# boundary：reason_code / reason_detail / combined / merge_attempt（review 按事件关系填写）
SEGS = [
    dict(
        id="s01", dur=9, refs=["img-plaza", "img-xiaoyan"], vis=["xiaoyan"],
        dlg=[("ot1", "on_screen_text", 0.5, 4.0, "碑面发光大字，停留供全场读清")],
        events=[],
        visual="上午天光下，魔石碑碑面亮出测验结果，随后切入碑前少年的压抑反应。",
        camera="碑面特写起幅，切至少年近景。",
        soundscape="广场人群的低声嗡语与晨风掠过旗面的猎猎声；碑面亮字期间人群暂静。",
        detail="""[Shot 1] 现实真人影视实拍质感，上午的自然天光洒在青石广场上，实景古装电影摄影，浅景深，低饱和偏暖色板。镜头从两人多高的黑色魔石碑碑面特写展开：«S:img-plaza»（空间取自 «P:img-plaza»）的黑色碑面上浮现"斗之力，三段！"五个发光大字，白光刺眼，碑缘石纹清晰，这是碑前全场都能望见的测验结果。
[Shot 2] At 00:03.500, the camera cuts to 碑前少年的近景：«S:img-xiaoyan»（外貌与布衣取自 «P:img-xiaoyan»），十五岁的萧炎望着那行亮字，面无表情，唇角却慢慢挂起一抹自嘲；他垂在身侧的手缓缓握紧，指甲掐进掌心，指节泛白。镜头收束在少年半张侧脸与碑面反光的同框上。""",
        plan=dict(
            dramatic_event="触发：成年测验轮到萧炎，魔石碑亮出结果；行动：碑面浮现斗之力三段的亮字，萧炎盯着亮字自嘲、指甲掐进掌心；变化：三段低级的结果坐实，少年强压钻心疼痛。",
            source_scope="原文第2-3行：碑面文字与少年反应。",
            trigger="测验魔石碑亮出萧炎的测验结果。",
            goal_or_conflict="萧炎面对三年原地踏步的公开结果，压抑屈辱与不甘。",
            progression="碑面亮字（Beat1）→ 全场可见的结果（Beat2）→ 萧炎自嘲、掐掌心的压抑反应（Beat3）。",
            turning_point="三段低级的结果当众坐实。",
            outcome="结果成立，少年的压抑反应被镜头留存，交由公布与群嘲接续。",
            continuity_in="测验上午进行中，萧炎在碑前完成测验，人群围观。",
            visible_opening_action="碑面浮现斗之力，三段！的刺眼亮字，人群暂静。",
            visible_outgoing_action="萧炎握紧手掌、指甲掐进掌心，等待公布。",
            continuity_out="碑面结果成立；萧炎立在碑前，情绪压抑；测验员即将公布。",
            dialogue_bundle="画内文字：碑面亮字斗之力，三段！（无声，全场可读）；无台词。",
            duration_basis="画内文字阅读约3秒＋少年反应约5秒＋切换余量，合计9秒；无对白。",
        ),
        boundary=dict(reason_code="scene_opening",
                      reason_detail="全章唯一场景的起点：测验广场上午开测，本段直接进入碑面亮字。"),
    ),
    dict(
        id="s02", dur=7, refs=["img-plaza", "img-examiner", "img-xiaoyan", "voice-examiner"],
        vis=["examiner", "xiaoyan"],
        dlg=[("l01", "diegetic", 1.0, 5.5, "语气漠然，字字清晰")],
        events=[],
        visual="测验员看清碑面信息后漠然公布成绩，话音落下人群骚动骤起。",
        camera="碑侧中景起幅，切测验员半身近景。",
        soundscape="话音落下前人群只有低低的嗡声，公布一落，议论与骚动骤起；旗帜猎猎。",
        detail="""[Shot 1] 现实真人影视实拍质感，碑侧中景：«S:img-examiner»（外貌与执事袍取自 «P:img-examiner»），中年测验员垂眼看清«S:img-plaza»（空间取自 «P:img-plaza»）碑面上的信息，又扫一眼碑前笔直站立的«S:img-xiaoyan»（外貌取自 «P:img-xiaoyan»），神色漠然。
[Shot 2] At 00:01.000, the camera cuts to 测验员的半身近景，机位从人群边缘平视：他抬起下颌，语气漠然、字字清晰。«S:img-examiner» «SN:examiner» 现场开口，使用 «A:voice-examiner» 的浑厚中年音色并配合自然口型，演绎：公事公办，不带起伏。«SN:examiner» says: <d>[Chinese] 萧炎，斗之力，三段！级别：低级！</d>
话音落下，广场人群随即涌动起一阵压低的骚动，远处的少年立在原地没有动。""",
        plan=dict(
            dramatic_event="承接碑面结果，测验员当众漠然公布萧炎三段低级，人群由安静转为骚动，成绩成为公开事实。",
            source_scope="原文第4-5行：测验员公布与广场骚动。",
            trigger="碑面结果已被看清。",
            goal_or_conflict="测验员执行公布职责；公开本身把萧炎推向众人的目光。",
            progression="测验员核对信息（Beat1）→ 漠然公布（Beat2）→ 人群骚动骤起（Beat3）。",
            turning_point="成绩当众公布，萧炎的名声事实化。",
            outcome="公布完成，骚动四起，为群嘲开场。",
            continuity_in="碑面亮字成立，萧炎在碑前压抑站立，测验员在碑侧。",
            visible_opening_action="测验员垂眼核对碑面信息后抬起下颌。",
            visible_outgoing_action="公布词落定，人群骚动涌起。",
            continuity_out="成绩已公开；人群骚动中，测验员回到碑侧，萧炎仍在碑前。",
            dialogue_bundle="测验员：萧炎，斗之力，三段！级别：低级！（现场）。",
            duration_basis="公布句约2.5秒＋核对与骚动反应约4秒，合计7秒。",
        ),
        boundary=dict(
            reason_code="project_duration_cap",
            reason_detail="与前段同场同事件连续，但碑面亮字需约三秒供人读清，公布句约四秒半，两段自然时长合计约十二秒，超过项目单段十秒上限。",
            combined=12,
            merge_attempt="尝试把碑面亮字与测验员公布并成一段：亮字阅读约三秒加公布词约四秒半，再加少年反应与骚动起势，合计逾十二秒超出上限，只能在碑面特写与公布之间按读清文字的节点切开。",
        ),
    ),
    dict(
        id="s03", dur=10, refs=["img-plaza", "img-xiaoyan", "img-clana", "voice-clana"],
        vis=["xiaoyan"], participants_extra=["clana"],
        dlg=[("l02", "diegetic", 1.0, 8.5, "幸灾乐祸，拖长语调")],
        events=[],
        visual="公布声余波里，族人甲率先讥讽，人群低笑附和。",
        camera="人群近景，前景中景层次分明。",
        soundscape="人群哄笑与附和的低语，衣料摩擦声。",
        detail="""[Shot 1] 现实真人影视实拍质感，人群近景：公布声的余波里，«S:img-clana»（外貌与短衫取自 «P:img-clana»），瘦长脸的族人甲抱着手臂斜倚在队列边，朝«S:img-plaza»（空间取自 «P:img-plaza»）碑前的方向扬了扬下巴，嘴角挂起讥笑；远处«S:img-xiaoyan»（外貌取自 «P:img-xiaoyan»）立在碑前没有动。«S:img-clana» «SN:clana» 幸灾乐祸地开口，使用 «A:voice-clana» 尖亮带笑的少年音色，拖长语调，演绎：看热闹的轻慢。«SN:clana» says: <d>[Chinese] 三段？嘿嘿，果然不出我所料，这个“天才”这一年又是在原地踏步！</d>
说完他自顾自地笑出声，前景有人转头凑近，中景有人指向碑前，背景守住广场回廊的边界。""",
        plan=dict(
            dramatic_event="族人甲率先把原地踏步的讥讽钉在萧炎身上，周围低笑附和，群嘲正式开场。",
            source_scope="原文第6行：族人甲讥讽。",
            trigger="成绩公布后的骚动。",
            goal_or_conflict="族人甲借贬低萧炎取乐，人群围观附和。",
            progression="族人甲扬下巴起势（Beat1）→ 讥讽台词（Beat2）→ 自笑与人群附和（Beat3）。",
            turning_point="嘲讽从骚动转为具名攻击。",
            outcome="讥讽落定，低笑延续，为更刻薄的补刀铺垫。",
            continuity_in="成绩已公布，人群骚动中，萧炎在碑前，族人甲在队列边。",
            visible_opening_action="族人甲抱着手臂朝碑前方向扬下巴。",
            visible_outgoing_action="族人甲自顾自笑出声，人群低笑延续。",
            continuity_out="讥讽已出口，哄笑未平；族人乙准备接话。",
            dialogue_bundle="族人甲：三段？嘿嘿，果然不出我所料，这个“天才”这一年又是在原地踏步！（现场）。",
            duration_basis="讥讽句约7秒＋起势与附和约3秒，合计10秒。",
        ),
        boundary=dict(
            reason_code="project_duration_cap",
            reason_detail="与前段同属公布后的群嘲事件，但公布段已占约七秒，讥讽句另需约七秒，合计逾十一秒超出上限。",
            combined=11.5,
            merge_attempt="尝试让公布与族人甲的讥讽同段：公布词约四秒半加甲句约七秒已逾十一秒，且公布后需留出人群骚动的起势气口，只能在骚动涌起、甲抱臂起势处切开。",
        ),
    ),
    dict(
        id="s04", dur=10, refs=["img-plaza", "img-clanb", "img-xiaoyan", "voice-clanb"],
        vis=["xiaoyan"], participants_extra=["clanb"],
        dlg=[("l03", "diegetic", 1.0, 5.0, "摇头叹气，刻薄起哄")],
        events=[],
        visual="族人乙骂萧炎丢尽家族的脸，笑声里切碑前萧炎压抑的呼吸。",
        camera="人群近景起幅，切萧炎特写。",
        soundscape="人群低笑起伏，远处议论延续；青石板上的衣料轻响。",
        detail="""[Shot 1] 现实真人影视实拍质感，人群近景起幅：低笑未歇，«S:img-clanb»（外貌与布袍取自 «P:img-clanb»），圆脸微胖的族人乙接过话头，一边摇头一边叹气。«S:img-clanb» «SN:clanb» 接话，使用 «A:voice-clanb» 圆钝懒散的少年音色，拖长音，演绎：凉薄起哄。«SN:clanb» says: <d>[Chinese] 哎，这废物真是把家族的脸都给丢光了。</d>
[Shot 2] At 00:05.500, the camera cuts to 碑前«S:img-xiaoyan»（外貌取自 «P:img-xiaoyan»）的特写：附和的低笑在人群里起伏，少年垂着眼立在«S:img-plaza»（空间取自 «P:img-plaza»）的青石板上，呼吸微微发紧，胸口有克制的起伏，没有回头。""",
        plan=dict(
            dramatic_event="族人乙当众骂萧炎丢尽家族的脸，笑声里切到萧炎呼吸发紧的压抑反应，嘲讽开始扎进听者身上。",
            source_scope="原文第7行与第11行前半：族人乙讥讽与少年的身体反应。",
            trigger="族人甲的讥讽与哄笑。",
            goal_or_conflict="族人乙跟风贬低；萧炎被迫当众承受废物之名。",
            progression="族人乙摇头叹气接话（Beat1）→ 骂句出口（Beat2）→ 切萧炎呼吸发紧（Beat3）。",
            turning_point="嘲讽第一次以特写砸到萧炎的生理反应上。",
            outcome="废物之名落定，萧炎未回头，压抑加深。",
            continuity_in="讥讽与哄笑延续中，族人乙在人群里，萧炎在碑前。",
            visible_opening_action="族人乙摇头叹气接过话头。",
            visible_outgoing_action="萧炎垂眼压抑呼吸，低笑持续。",
            continuity_out="哄笑延续；族人乙将不紧不慢地补刀。",
            dialogue_bundle="族人乙：哎，这废物真是把家族的脸都给丢光了。（现场）。",
            duration_basis="骂句约4秒＋萧炎反应约5秒＋切换余量，合计10秒。",
        ),
        boundary=dict(
            reason_code="project_duration_cap",
            reason_detail="同一群嘲事件内，讥讽句与骂句加萧炎反应合计约十一秒半，超出项目单段十秒上限。",
            combined=11.5,
            merge_attempt="尝试把族人甲的讥讽与族人乙的骂句连排在一段：两句合计约十一秒半，中间还要留低笑附和的气口，超出上限，只能在笑声延续处按说话人轮次切开，让低笑作底噪跨段延续。",
        ),
    ),
    dict(
        id="s05", dur=10, refs=["img-plaza", "img-clanb", "img-xiaoyan", "voice-clanb"],
        vis=["xiaoyan"], participants_extra=["clanb"],
        dlg=[("l04", "diegetic", 0.5, 9.7, "不紧不慢，字字凉薄")],
        events=[],
        visual="族人乙补刀族长庇护的凉薄论调，人群中有人点头有人嗤笑。",
        camera="族人乙中近景固定，轻微缓推。",
        soundscape="人群嗤笑与点头附和的低语，旗帜猎猎声。",
        detail="""[Shot 1] 现实真人影视实拍质感，族人乙的中近景：«S:img-clanb»（外貌与布袍取自 «P:img-clanb»）环视周围附和的人群，语速不紧不慢，字字带着看热闹的凉薄。«S:img-clanb» «SN:clanb» 继续说下去，使用 «A:voice-clanb» 的同一少年音色，不紧不慢地咬字，演绎：懒散而刻薄。«SN:clanb» says: <d>[Chinese] 要不是族长是他的父亲，这种废物早就被赶出家族了，哪还有机会留在家族里白吃白喝。</d>
背景里有人点头，有人嗤笑；远处«S:img-xiaoyan»（外貌取自 «P:img-xiaoyan»）立在«S:img-plaza»（空间取自 «P:img-plaza»）碑前，没有声音传回来。""",
        plan=dict(
            dramatic_event="族人乙补刀要不是族长庇护萧炎早被赶出家族，把嘲讽升级为对萧炎去留的羞辱，凉薄论调在人群中蔓延。",
            source_scope="原文第8行：族人乙补刀（performance级精炼，语义不变）。",
            trigger="废物之名的哄笑。",
            goal_or_conflict="族人乙借族长庇护话题进一步贬低萧炎的价值。",
            progression="族人乙环视人群（Beat1）→ 补刀长句（Beat2）→ 人群点头嗤笑（Beat3）。",
            turning_point="嘲讽从骂名升级为否定其家族去留资格。",
            outcome="凉薄论调获得附和，萧炎在碑前无回应。",
            continuity_in="骂句与哄笑刚落，族人乙仍在人群里，萧炎在碑前压抑。",
            visible_opening_action="族人乙环视附和的人群，不紧不慢开口。",
            visible_outgoing_action="补刀句落定，人群中点头与嗤笑延续。",
            continuity_out="哄笑与议论延续；族人丙的惋惜感慨即将接上。",
            dialogue_bundle="族人乙：要不是族长是他的父亲，这种废物早就被赶出家族了，哪还有机会留在家族里白吃白喝。（现场）。",
            duration_basis="补刀句约9秒＋人群反应并行，合计10秒。",
        ),
        boundary=dict(
            reason_code="project_duration_cap",
            reason_detail="同一群嘲事件内，族人乙的骂句段与补刀长句段合计约十三秒，超出项目单段十秒上限。",
            combined=13,
            merge_attempt="尝试将族人乙的丢脸句与补刀长句并在一段：两句合计约十三秒，中间还需换气与人群反应的气口，超出上限，只能在乙换气重开的语气节点切分，凉薄语势跨段延续。",
        ),
    ),
    dict(
        id="s06", dur=10, refs=["img-plaza", "img-xiaoyan", "img-clanc", "img-clana", "voice-clanc", "voice-clana"],
        vis=["xiaoyan"], participants_extra=["clanc", "clana"],
        dlg=[("l05", "diegetic", 0.8, 5.6, "放低声音，叹息般惋惜"),
             ("l06", "diegetic", 5.8, 9.9, "轻慢接话，语速快")],
        events=[],
        visual="族人丙惋惜昔日天才，族人甲轻慢接话猜神灵降怒，嘲讽从讥笑转向定论。",
        camera="人群另一侧中景，切族人甲近景。",
        soundscape="人群的轻叹与低语，零星笑声。",
        detail="""[Shot 1] 现实真人影视实拍质感，人群另一侧中景：«S:img-clanc»（外貌与布衫取自 «P:img-clanc»），灰绿布衫的族人丙望着碑前方向，眉间浮起惋惜，轻轻摇头，放低声音；远处碑前，«S:img-xiaoyan»（外貌取自 «P:img-xiaoyan»）垂手立着，把四周的话收进耳中。«S:img-clanc» «SN:clanc» 感慨，使用 «A:voice-clanc» 偏软偏低的少年音色，语速慢，演绎：叹息般的惋惜。«SN:clanc» says: <d>[Chinese] 唉，昔年那名闻乌坦城的天才少年，如今怎么落魄成这般模样了啊？</d>
[Shot 2] At 00:05.800, the camera cuts to «S:img-clana»（外貌与短衫取自 «P:img-clana»）的近景：族人甲挑眉接话，嘴角带笑，语气轻慢，使用 «A:voice-clana» 的尖亮音色，演绎：轻慢的接话。«SN:clana» says: <d>[Chinese] 谁知道呢，或许做了什么亏心事，惹得神灵降怒了吧……</d>
说完他自己先笑了起来，身后是«S:img-plaza»（空间取自 «P:img-plaza»）上喧闹的人群。""",
        plan=dict(
            dramatic_event="族人丙惋惜昔日天才的落魄，族人甲接话猜他惹神灵降怒，群嘲从讥笑收束成对萧炎跌落原因的恶意定论。",
            source_scope="原文第9-10行：族人丙惋惜与族人甲接话。",
            trigger="补刀句后的人群议论。",
            goal_or_conflict="族人丙流露惋惜，族人甲把惋惜扭成更恶意的揣测。",
            progression="族人丙摇头低声感慨（Beat1）→ 切族人甲挑眉接话（Beat2）→ 甲自笑收束（Beat3）。",
            turning_point="嘲讽出现亏心事惹神怒的恶意归因。",
            outcome="恶意揣测落定，萧炎的刺激积累到顶点。",
            continuity_in="补刀与哄笑延续中，萧炎在碑前，两族人在人群不同侧。",
            visible_opening_action="族人丙摇头放低声音感慨。",
            visible_outgoing_action="族人甲说完先笑起来，人群喧闹延续。",
            continuity_out="嘲讽声四面包围萧炎，即将切入他的内心反应。",
            dialogue_bundle="族人丙：唉，昔年那名闻乌坦城的天才少年，如今怎么落魄成这般模样了啊？；族人甲：谁知道呢，或许做了什么亏心事，惹得神灵降怒了吧……（均现场）。",
            duration_basis="惋惜句约4.8秒＋接话句约4.1秒＋切换余量，合计10秒。",
        ),
        boundary=dict(
            reason_code="project_duration_cap",
            reason_detail="同一群嘲事件内，补刀段约十秒，惋惜与接话两句另需约九秒，合计约十五秒超出项目上限。",
            combined=15,
            merge_attempt="尝试把族人乙的补刀句与族人丙的惋惜句同段：补刀句已近十秒，丙句另需五秒上下，合并必然超限，只能在丙摇头惋惜的起势处切开，惋惜与接话独立成段。",
        ),
    ),
    dict(
        id="s07", dur=10, refs=["img-plaza", "img-xiaoyan", "voice-xiaoyan"], vis=["xiaoyan"],
        dlg=[("l07", "inner_voice", 0.8, 9.9, "内心声，苦涩压抑，语速放缓")],
        events=[],
        visual="嘲笑如利刺扎心，萧炎以内声自问当年众人的谦卑笑脸，苦涩更深。",
        camera="碑前特写起幅，切面部大特写缓慢微推。",
        soundscape="嘲讽声压低成背景嗡鸣，萧炎压抑的呼吸声清晰。",
        detail="""[Shot 1] 现实真人影视实拍质感，碑前特写起幅：«S:img-xiaoyan»（外貌与布衣取自 «P:img-xiaoyan»）立在«S:img-plaza»（空间取自 «P:img-plaza»）的青石板上，四面的嘲笑与轻叹落进耳中，他呼吸微微急促，胸口起伏。
[Shot 2] At 00:01.000, the camera cuts to 萧炎的面部大特写，缓慢微推：他以内声自问，双唇完全闭合，不做口型，使用 «A:voice-xiaoyan» 中低偏哑的少年音色，声音压抑发紧，演绎：苦涩而克制。«SN:xiaoyan» says: <d>[Chinese] 都如此刻薄势力吗？或许三年前，他们还曾在我面前露出过最谦卑的笑容，如今不过是想讨还回去吧……</d>（内心声，嘴唇完全闭合、无口型动作）
内心声落，他缓缓抬起头，漆黑的眸子木然扫过周围嘲讽的脸，嘴角的苦涩更浓。""",
        plan=dict(
            dramatic_event="嘲笑与轻叹如利刺扎心，萧炎以内声自问三年前众人的谦卑笑脸，认清刻薄势力的来由，苦涩更深。",
            source_scope="原文第11-13行前半：少年身体反应与内心独白（performance级精炼）。",
            trigger="四面八方的嘲讽声。",
            goal_or_conflict="萧炎在屈辱中试图理解人群的刻薄。",
            progression="呼吸急促（Beat1）→ 内心声自问（Beat2）→ 抬头木然扫视（Beat3）。",
            turning_point="萧炎把嘲讽理解为讨还三年前的落差。",
            outcome="苦涩加深，为落寞离场铺垫。",
            continuity_in="群嘲四起，萧炎在碑前承压。",
            visible_opening_action="萧炎呼吸微微急促，胸口起伏。",
            visible_outgoing_action="他抬头扫过嘲讽的脸，苦涩更浓。",
            continuity_out="萧炎即将转身走回队尾。",
            dialogue_bundle="萧炎内心声：都如此刻薄势力吗？或许三年前，他们还曾在我面前露出过最谦卑的笑容，如今不过是想讨还回去吧……",
            duration_basis="内心声约9.1秒＋呼吸与扫视并行，合计10秒。",
        ),
        boundary=dict(
            reason_code="project_duration_cap",
            reason_detail="同一承受事件内，群嘲两段与内心自问段合计约十四秒，且内心声需要嘲讽压低的安静窗，超出项目上限。",
            combined=14,
            merge_attempt="尝试让族人甲的接话与萧炎的内心自问同段：接话句约四秒加内心声约九秒，合计逾十三秒，且内心声需要嘲讽压低成背景的安静窗，只能在甲句落定后切出萧炎特写。",
        ),
    ),
    dict(
        id="s08", dur=7, refs=["img-plaza", "img-xiaoyan"], vis=["xiaoyan"],
        dlg=[],
        events=[(4.0, "walk", "萧炎落寞转身，脚步不快不慢地走回测验队伍的最后一排。",
                 [("characters.xiaoyan.position", "队伍最后一排")])],
        visual="萧炎不辩不怒，转身走回队伍最后一排，与热闹隔开。",
        camera="侧面中景跟拍，切队尾固定中景。",
        soundscape="人群议论未平的嗡声与脚步踩过青石板的声响。",
        detail="""[Shot 1] 现实真人影视实拍质感，侧面中景跟拍：«S:img-xiaoyan»（外貌与布衣取自 «P:img-xiaoyan»）收回视线，落寞地转身，脚步不快不慢地穿过议论未平的人群，走回«S:img-plaza»（空间取自 «P:img-plaza»）测验队伍的最后一排。
[Shot 2] At 00:04.000, the camera cuts to 队尾的固定中景：少年站定，垂着眼，肩背微塌；周围的同龄人三三两两凑在一起说笑，没人看他，孤单的身影与热闹隔着明显一段距离。""",
        plan=dict(
            dramatic_event="萧炎不辩不怒，落寞转身走回队伍最后一排站定，孤单身影与热闹人群隔开，承受嘲讽的事件在此收束。",
            source_scope="原文第13行后半：转身回队尾。",
            trigger="内心自问后的苦涩。",
            goal_or_conflict="萧炎选择退出人群的视线，而非回应。",
            progression="转身（Beat1）→ 穿过人群走向队尾（Beat2）→ 队尾站定垂眼（Beat3）。",
            turning_point="萧炎以疏离回应群嘲。",
            outcome="他站回队尾，与热闹格格不入，事件收束。",
            continuity_in="萧炎抬头扫视后立于碑前，人群议论未平。",
            visible_opening_action="萧炎收回视线，落寞转身。",
            visible_outgoing_action="他在队尾站定垂眼，人群在旁说笑。",
            continuity_out="萧炎位于队伍最后一排；测验员即将点名下一位。",
            dialogue_bundle="本段无台词（纯动作段）。",
            duration_basis="转身与走位约4秒＋队尾站定反应约3秒，合计7秒。",
        ),
        boundary=dict(
            reason_code="project_duration_cap",
            reason_detail="同一承受事件内，内心自问段约十秒，转身走位段另需约七秒，合计约十四秒超出项目上限。",
            combined=14,
            merge_attempt="尝试把内心自问与转身回队尾并在一段：内心声占约九秒，转身走位另需五秒以上，合计超限，只能在扫视人群的视线落点处切开，让转身动作独立成段承接。",
        ),
    ),
    dict(
        id="s09", dur=7, refs=["img-plaza", "img-examiner", "img-xiaomei", "voice-examiner"],
        vis=["examiner", "xiaomei"],
        dlg=[("l08", "diegetic", 0.8, 2.8, "扬声点名")],
        events=[(3.0, "walk", "萧媚从人群中快步跑出，在碑前站定。",
                 [("characters.xiaomei.position", "碑前")])],
        visual="测验员点名萧媚，少女从人群中跑出，议论声压低。",
        camera="碑侧中景起幅，切人群方向横移。",
        soundscape="点名后骤然压低的议论，少女跑动时衣料的窸窣声。",
        detail="""[Shot 1] 现实真人影视实拍质感，碑侧中景：«S:img-examiner»（外貌与执事袍取自 «P:img-examiner»）转向人群，扬声点名，使用 «A:voice-examiner» 的浑厚中年音色，演绎：亮声报出名字。«SN:examiner» says: <d>[Chinese] 下一个，萧媚！</d>
[Shot 2] At 00:03.000, the camera cuts to 人群方向的中景横移：一名淡粉襦裙的少女从队列中快步跑出，附近的议论声顿时小了下去，一双双目光追着她移动。«S:img-xiaomei»（外貌与襦裙取自 «P:img-xiaomei»）在«S:img-plaza»（空间取自 «P:img-plaza»）碑前站定，小脸上带着掩不住的雀跃。""",
        plan=dict(
            dramatic_event="测验员点名萧媚，少女从人群中跑出站到碑前，围观目光随之聚拢，萧媚测验事件开始。",
            source_scope="原文第14-15行：点名与萧媚出场。",
            trigger="测验员点名。",
            goal_or_conflict="萧媚上前完成测验并渴望好成绩。",
            progression="扬声点名（Beat1）→ 萧媚跑出、议论压低（Beat2）→ 碑前站定（Beat3）。",
            turning_point="叙事焦点从萧炎移到萧媚。",
            outcome="萧媚立于碑前准备触碑。",
            continuity_in="萧炎已退至队尾；测验员在碑侧继续主持。",
            visible_opening_action="测验员转向人群扬声点名。",
            visible_outgoing_action="萧媚在碑前站定，目光聚拢。",
            continuity_out="萧媚立于碑前，即将触碑闭眼。",
            dialogue_bundle="测验员：下一个，萧媚！（现场）。",
            duration_basis="点名句约2秒＋跑出与站定约5秒，合计7秒。",
        ),
        boundary=dict(
            reason_code="previous_event_completed",
            reason_detail="萧炎测验事件已以其退回队尾完成；萧媚测验是新的独立事件，目标与冲突主体更换。",
            combined=None,
            merge_attempt="尝试以点名直接承接萧炎站定队尾的画面：走位落点与点名跑出的调度挤在同段，且事件目标由萧炎承受群嘲更换为萧媚应试，无法在一次生成里自然完成，故按事件边界切开。",
            review=dict(same_scene=True, same_time=True, same_goal=False, causal_continuity=False,
                        dialogue_continuity=False, emotional_continuity=False),
        ),
    ),
    dict(
        id="s10", dur=10, refs=["img-plaza", "img-xiaomei", "img-examiner", "voice-examiner"],
        vis=["xiaomei", "examiner"],
        dlg=[("l09", "diegetic", 6.0, 9.5, "扬声公布，语气稍缓")],
        events=[],
        visual="萧媚触碑闭眼，碑面亮起七段高级，测验员公布成绩。",
        camera="碑前中景推近，切碑前二人中景。",
        soundscape="人群屏息后的低哗，碑面亮起时低低的惊叹。",
        detail="""[Shot 1] 现实真人影视实拍质感，碑前中景推近：«S:img-xiaomei»（外貌与襦裙取自 «P:img-xiaomei»）快步上前，小手轻车熟路地按上漆黑的«S:img-plaza»（空间取自 «P:img-plaza»）碑面，缓缓闭上眼睛；片刻之后，碑面亮起光芒，白光映亮她期待的小脸。
[Shot 2] At 00:05.800, the camera cuts to 碑前二人的中景：«S:img-examiner»（外貌与执事袍取自 «P:img-examiner»）看清碑上信息，扬声公布，使用 «A:voice-examiner» 的音色，语气比先前缓了几分，演绎：扬声公布。«SN:examiner» says: <d>[Chinese] 萧媚，斗之气：七段！级别：高级！</d>
公布声落下，周围人群的目光愈发火热，低低的惊叹四起。""",
        plan=dict(
            dramatic_event="萧媚触碑闭眼，魔石碑亮出七段高级，测验员公布成绩，围观目光愈发火热。",
            source_scope="原文第17-20行：触碑、碑面亮光与成绩公布。",
            trigger="萧媚站定碑前。",
            goal_or_conflict="萧媚渴望用成绩证明自己。",
            progression="触碑闭眼（Beat1）→ 碑面亮光（Beat2）→ 测验员公布七段高级（Beat3）。",
            turning_point="七段高级的结果成立。",
            outcome="成绩公布，人群赞叹蓄势。",
            continuity_in="萧媚立于碑前，测验员在旁主持。",
            visible_opening_action="萧媚小手按上碑面缓缓闭眼。",
            visible_outgoing_action="公布声落定，人群惊叹四起。",
            continuity_out="七段高级成绩成立；萧媚即将欢呼。",
            dialogue_bundle="测验员：萧媚，斗之气：七段！级别：高级！（现场）。",
            duration_basis="触碑闭眼与亮光约5.5秒＋公布句约3.5秒，合计10秒。",
        ),
        boundary=dict(
            reason_code="project_duration_cap",
            reason_detail="同一萧媚测验事件内，点名出场段约七秒，触碑与公布段约十秒，合计约十二秒超出项目上限。",
            combined=12,
            merge_attempt="尝试把点名跑出与触碑闭眼、碑面亮光并在一段：点名后需留人群压低议论的过渡约两秒，触碑与公布合计约八秒，整体逾十二秒，只能在萧媚站定碑前处切开。",
        ),
    ),
    dict(
        id="s11", dur=4, refs=["img-plaza", "img-xiaomei", "voice-xiaomei"], vis=["xiaomei"],
        dlg=[("l10", "diegetic", 0.6, 1.6, "亮声雀跃，尾音上扬")],
        events=[],
        visual="萧媚听到成绩扬声欢呼，得意笑容绽放。",
        camera="近景固定。",
        soundscape="人群羡慕的低哗与晨风声。",
        detail="""[Shot 1] 现实真人影视实拍质感，«S:img-xiaomei»（外貌与襦裙取自 «P:img-xiaomei»）的近景：听到成绩，她脸颊扬起得意的笑容，眼睛弯成月牙，朝人群亮声应答，使用 «A:voice-xiaomei» 清亮偏甜的少女音色，尾音上扬，演绎：抑制不住的雀跃。«SN:xiaomei» says: <d>[Chinese] 耶！</d>
她攥着小拳头轻轻挥了一下，头顶是«S:img-plaza»（空间取自 «P:img-plaza»）上空掠过的晨风。""",
        plan=dict(
            dramatic_event="萧媚听到七段高级的成绩扬声欢呼，得意雀跃，虚荣心得到满足。",
            source_scope="原文第21行：萧媚的欢呼与得意。",
            trigger="成绩公布。",
            goal_or_conflict="萧媚的情绪释放。",
            progression="扬声欢呼（Beat1）→ 攥拳挥动（Beat2）。",
            turning_point="好成绩带来的得意情绪外化。",
            outcome="欢呼落定，人群羡慕声接续。",
            continuity_in="七段高级已公布，萧媚在碑前。",
            visible_opening_action="萧媚扬声应答。",
            visible_outgoing_action="她攥拳轻挥，笑意不减。",
            continuity_out="萧媚得意而立，人群的羡慕议论即将响起。",
            dialogue_bundle="萧媚：耶！（现场）。",
            duration_basis="欢呼句约1秒＋得意反应约3秒，合计4秒。",
        ),
        boundary=dict(
            reason_code="project_duration_cap",
            reason_detail="同一萧媚测验事件内，触碑公布段约十秒，欢呼反应段约四秒，合计约十四秒超出项目上限。",
            combined=14,
            merge_attempt="尝试让公布成绩与萧媚的欢呼同段：碑面亮光与公布约九秒半，欢呼与得意反应另需约三秒半，合计逾十三秒，只能在公布声落下处切开让欢呼独立成段。",
        ),
    ),
    dict(
        id="s12", dur=10, refs=["img-plaza", "img-clanb", "img-xiaomei", "voice-clanb"],
        vis=["xiaomei"], participants_extra=["clanb"],
        dlg=[("l11", "diegetic", 1.0, 9.8, "惊叹羡慕，不紧不慢")],
        events=[],
        visual="族人乙感叹萧媚三年内可成真正斗者，羡慕声让碑前的她笑意更深。",
        camera="人群近景起幅，摇向碑前反应。",
        soundscape="人群的赞叹与附和声一浪接一浪。",
        detail="""[Shot 1] 现实真人影视实拍质感，人群近景起幅：«S:img-clanb»（外貌与布袍取自 «P:img-clanb»）啧啧感叹，周围一圈人羡慕地望着碑前，他朝碑前的方向抬了抬下巴。«S:img-clanb» «SN:clanb» 感叹，使用 «A:voice-clanb» 的圆钝少年音色，语速不紧不慢，演绎：惊叹与羡慕。«SN:clanb» says: <d>[Chinese] 啧啧，七段斗之气，真了不起，照这进度，顶多三年，她就能成为真正的斗者了吧……</d>
天光下，«S:img-xiaomei»（外貌取自 «P:img-xiaomei»）听着，笑意更深；«S:img-plaza»（空间取自 «P:img-plaza»）碑前的羡慕声一浪接一浪。""",
        plan=dict(
            dramatic_event="族人乙感叹萧媚照此进度顶多三年可成真正斗者，羡慕声四起，让她笑意更深。",
            source_scope="原文第22-24行：族人感叹与萧媚虚荣（performance级精炼）。",
            trigger="欢呼后的羡慕声。",
            goal_or_conflict="族人感慨萧媚的天赋前景；萧媚享受注视。",
            progression="族人乙抬下巴起势（Beat1）→ 感叹长句（Beat2）→ 萧媚笑意更深（Beat3）。",
            turning_point="萧媚被人群前景预期抬高。",
            outcome="羡慕声确立萧媚的受捧位置。",
            continuity_in="欢呼已落，萧媚得意立于碑前。",
            visible_opening_action="族人乙朝碑前方向抬下巴啧啧感叹。",
            visible_outgoing_action="萧媚笑意更深，羡慕声延续。",
            continuity_out="族人甲即将接上种子级人物的夸赞。",
            dialogue_bundle="族人乙：啧啧，七段斗之气，真了不起，照这进度，顶多三年，她就能成为真正的斗者了吧……（现场）。",
            duration_basis="感叹句约8.5秒＋反应并行，合计10秒。",
        ),
        boundary=dict(
            reason_code="project_duration_cap",
            reason_detail="同一萧媚受捧事件内，欢呼段约四秒，感叹长句段约十秒，合计约十四秒超出项目上限。",
            combined=14,
            merge_attempt="尝试把欢呼与族人乙的长感叹并在一段：欢呼句虽短，但乙句约八秒半，加上碑前得意的并行反应，合计逾十三秒，只能在欢呼落定、羡慕声四起处切开。",
        ),
    ),
    dict(
        id="s13", dur=8, refs=["img-plaza", "img-clana", "img-xiaomei", "img-xiaoyan", "voice-clana"],
        vis=["xiaomei", "xiaoyan"], participants_extra=["clana"],
        dlg=[("l12", "diegetic", 1.0, 4.0, "笃定捧场")],
        events=[],
        visual="族人甲夸萧媚是种子级人物，她的视线却穿过人群落在萧炎背影上。",
        camera="人群近景，切萧媚近景与远景背影同框。",
        soundscape="赞叹声渐低，风掠过广场。",
        detail="""[Shot 1] 现实真人影视实拍质感，人群近景：低笑的余音里，«S:img-clana»（外貌与短衫取自 «P:img-clana»）语气笃定地接上一句夸赞，使用 «A:voice-clana» 的尖亮音色，演绎：笃定的捧场。«SN:clana» says: <d>[Chinese] 不愧是家族中种子级别的人物啊……</d>
[Shot 2] At 00:04.500, the camera cuts to «S:img-xiaomei»（外貌与襦裙取自 «P:img-xiaomei»）的近景：她的视线忽然透过攒动的人群，落在人群外那道孤单的身影上——远景深处，«S:img-xiaoyan»（外貌取自 «P:img-xiaoyan»）立在«S:img-plaza»（空间取自 «P:img-plaza»）队尾的背影入画；她脸上的笑容顿了一瞬。""",
        plan=dict(
            dramatic_event="族人甲夸萧媚是种子级人物，她的视线却穿过人群落在队尾萧炎的背影上，笑容顿住。",
            source_scope="原文第25行：萧媚视线落在萧炎身影上。",
            trigger="羡慕声中的受捧。",
            goal_or_conflict="萧媚在被捧起的当下，注意到被踩下去的旧人。",
            progression="族人甲笃定夸赞（Beat1）→ 萧媚视线穿过人群（Beat2）→ 笑容顿住（Beat3）。",
            turning_point="萧媚的目光从虚荣场转向萧炎。",
            outcome="她望定背影，思虑将起。",
            continuity_in="羡慕声延续，萧媚在碑前，萧炎在队尾。",
            visible_opening_action="族人甲笃定接话夸赞。",
            visible_outgoing_action="萧媚望着远景背影，笑容顿住。",
            continuity_out="萧媚凝望背影，内心回忆即将展开。",
            dialogue_bundle="族人甲：不愧是家族中种子级别的人物啊……（现场）。",
            duration_basis="夸赞句约3秒＋视线转向与反应约4.5秒，合计8秒。",
        ),
        boundary=dict(
            reason_code="project_duration_cap",
            reason_detail="同一萧媚心绪事件内，感叹段约十秒与视线转向段约八秒合计约十二秒，超出项目上限。",
            combined=12,
            merge_attempt="尝试把族人乙的长感叹与族人甲的夸赞连排：两句合计约十二秒，超出上限，且甲句后需要萧媚视线转向的反应镜头，只能在夸赞落定处切开接入视线镜头。",
        ),
    ),
    dict(
        id="s14", dur=10, refs=["img-plaza", "img-xiaomei", "voice-xiaomei"], vis=["xiaomei"],
        dlg=[("l13", "inner_voice", 0.8, 9.8, "内心声，由怀念转为怅然")],
        events=[],
        visual="萧媚望着背影皱眉思虑，以内声回忆当年十岁九段、十一岁凝聚气旋的最年轻斗者。",
        camera="近景固定，背景人群虚化。",
        soundscape="人群喧闹压成模糊的背景声。",
        detail="""[Shot 1] 现实真人影视实拍质感，萧媚近景固定，背景人群虚化：«S:img-xiaomei»（外貌与襦裙取自 «P:img-xiaomei»）望着那道背影，眉头轻轻蹙起，思虑片刻，打消了走过去的念头。她双唇完全闭合，以内声回忆，使用 «A:voice-xiaomei» 的少女音色，语速放缓，演绎：由怀念渐渐转为怅然。«SN:xiaomei» says: <d>[Chinese] 当年的他，四岁练气，十岁便有九段斗之气，十一岁凝聚斗之气旋，是家族百年之内最年轻的斗者……</d>（内心声，嘴唇完全闭合、无口型动作）
虚化的背景里只剩«S:img-plaza»（空间取自 «P:img-plaza»）喧闹的轮廓。""",
        plan=dict(
            dramatic_event="萧媚望着背影皱眉思虑并打消过去的主意，以内声忆起萧炎当年的天才轨迹：四岁练气、十岁九段、十一岁凝聚气旋成为百年内最年轻斗者。",
            source_scope="原文第26-27行：打消念头与当年轨迹（叙述转内心声，performance授权）。",
            trigger="视线锁定队尾背影。",
            goal_or_conflict="萧媚权衡两人如今的阶层差距。",
            progression="皱眉思虑（Beat1）→ 打消念头（Beat2）→ 内心声忆旧（Beat3）。",
            turning_point="她确认与萧炎已不在同一阶层。",
            outcome="忆旧成立，跌落事实待续。",
            continuity_in="萧媚望定背影，人群喧闹为背景。",
            visible_opening_action="萧媚眉头轻蹙，思虑片刻。",
            visible_outgoing_action="她保持凝望，内心回忆落定。",
            continuity_out="忆旧结束，轻叹与跌落事实接续。",
            dialogue_bundle="萧媚内心声：当年的他，四岁练气，十岁便有九段斗之气，十一岁凝聚斗之气旋，是家族百年之内最年轻的斗者……",
            duration_basis="内心声约9秒＋思虑反应并行，合计10秒。",
        ),
        boundary=dict(
            reason_code="project_duration_cap",
            reason_detail="同一心绪事件内，视线转向段约八秒，内心忆旧段约十秒，合计约十三秒超出项目上限。",
            combined=13,
            merge_attempt="尝试把视线转向与内心回忆同段：望向背影的反应需约四秒，内心回忆约九秒，合计逾十三秒，只能在目光锁定背影处切开，让回忆独立成段保持语速自然。",
        ),
    ),
    dict(
        id="s15", dur=9, refs=["img-plaza", "img-xiaomei", "voice-xiaomei"], vis=["xiaomei"],
        dlg=[("l14", "diegetic", 0.6, 1.6, "轻叹般低声"),
             ("l15", "inner_voice", 2.2, 8.8, "内心声，惋惜而低")],
        events=[],
        visual="萧媚轻叹，内心补上三年前气旋一夜化为乌有的事实，随后收回视线。",
        camera="近景缓推，切面部近景。",
        soundscape="极轻的叹息混在人群底噪里。",
        detail="""[Shot 1] 现实真人影视实拍质感，萧媚近景，缓慢微推：«S:img-xiaomei»（外貌与襦裙取自 «P:img-xiaomei»）垂下眼帘，眉头依旧轻皱，发出一声莫名而低低的轻叹，使用 «A:voice-xiaomei» 的少女音色，演绎：轻叹般低声。«SN:xiaomei» says: <d>[Chinese] 唉……</d>
[Shot 2] At 00:02.000, the camera cuts to 她的面部近景：双唇完全闭合，以内声继续回想，使用 «A:voice-xiaomei» 的同一音色，语速放缓，演绎：惋惜而低。«SN:xiaomei» says: <d>[Chinese] 可三年前，一夜之间，斗之气旋化为乌有，连斗之气也在不断流失……</d>（内心声，嘴唇完全闭合、无口型动作）
她轻轻摇头，收回视线；身后是«S:img-plaza»（空间取自 «P:img-plaza»）压成模糊底噪的人声。""",
        plan=dict(
            dramatic_event="萧媚轻叹，以内声补全三年前斗之气旋一夜化为乌有、斗之气不断流失的跌落事实，随后收回视线，萧媚心绪事件告一段落。",
            source_scope="原文第27-31行核心事实：轻叹与三年前跌落（叙述转内心声，performance授权）。",
            trigger="忆旧的天才轨迹。",
            goal_or_conflict="萧媚为昔日天才的坠落感到怅然。",
            progression="低声轻叹（Beat1）→ 内心声补跌落事实（Beat2）→ 摇头收回视线（Beat3）。",
            turning_point="跌落事实补全，事件收束。",
            outcome="萧媚收回视线，为下一位测验让出叙事焦点。",
            continuity_in="忆旧落定，萧媚在碑前侧望。",
            visible_opening_action="萧媚垂下眼帘轻叹。",
            visible_outgoing_action="她摇头收回视线。",
            continuity_out="萧媚退回围观心态；测验员即将点名萧薰儿。",
            dialogue_bundle="萧媚：唉……（现场）；萧媚内心声：可三年前，一夜之间，斗之气旋化为乌有，连斗之气也在不断流失……",
            duration_basis="轻叹约1秒＋内心声约6.6秒＋摇头反应约1.4秒，合计9秒。",
        ),
        boundary=dict(
            reason_code="project_duration_cap",
            reason_detail="同一心绪事件内，忆旧段约十秒，轻叹与跌落事实段约九秒，合计约十七秒超出项目上限。",
            combined=17,
            merge_attempt="尝试把两段内心声并在一段：忆旧句约九秒、跌落句约六秒半，再加叹息与换气，合计逾十七秒，只能在叹息的气口处分段，语速不作压缩。",
        ),
    ),
    dict(
        id="s16", dur=8, refs=["img-plaza", "img-examiner", "img-xiaomei", "voice-examiner"],
        vis=["examiner", "xiaomei"],
        dlg=[("l16", "diegetic", 0.8, 2.8, "清声点名")],
        events=[],
        visual="测验员点名萧薰儿，喧闹骤然收束成安静，视线齐齐转移。",
        camera="碑侧中景起幅，摇向人群视线汇聚处。",
        soundscape="喧闹骤然收束成安静的呼吸声。",
        detail="""[Shot 1] 现实真人影视实拍质感，碑侧中景：«S:img-examiner»（外貌与执事袍取自 «P:img-examiner»）再次扬声点名，使用 «A:voice-examiner» 的音色，演绎：清声念出名字。«SN:examiner» says: <d>[Chinese] 下一个，萧薰儿！</d>
[Shot 2] At 00:03.000, the camera cuts to 人群摇镜：喧闹忽然收束成安静的呼吸声，所有视线豁然转移，朝着同一个方向望去；碑前的«S:img-xiaomei»（外貌取自 «P:img-xiaomei»）也抬起头循声望去，目光越过«S:img-plaza»（空间取自 «P:img-plaza»）攒动的人群。""",
        plan=dict(
            dramatic_event="测验员清声点名萧薰儿，喧闹的人群骤然安静，所有视线豁然转移，萧薰儿测验事件开始。",
            source_scope="原文第33-35行：点名与人群安静。",
            trigger="测验员点名。",
            goal_or_conflict="全场对薰儿出场的期待。",
            progression="清声点名（Beat1）→ 喧闹收束（Beat2）→ 视线齐转（Beat3）。",
            turning_point="叙事焦点移向薰儿。",
            outcome="安静与视线汇聚，为薰儿出场铺垫。",
            continuity_in="萧媚已收回视线；测验员在碑侧主持。",
            visible_opening_action="测验员清声念出名字。",
            visible_outgoing_action="人群安静下来，视线朝同一方向转移。",
            continuity_out="人群安静，薰儿即将淡雅出场。",
            dialogue_bundle="测验员：下一个，萧薰儿！（现场）。",
            duration_basis="点名句约2秒＋安静与视线转移约6秒，合计8秒。",
        ),
        boundary=dict(
            reason_code="previous_event_completed",
            reason_detail="萧媚测验与她关心萧炎的心绪事件已随她收回视线告一段落；薰儿测验是新的独立事件。",
            combined=None,
            merge_attempt="尝试让萧媚收回视线后直接接薰儿出场：两段的出场调度不同且叙述目标更换，合并后情绪弧线从怅然跳到惊艳期待无法自然完成，故按事件边界切开。",
            review=dict(same_scene=True, same_time=True, same_goal=False, causal_continuity=False,
                        dialogue_continuity=False, emotional_continuity=False),
        ),
    ),
    dict(
        id="s17", dur=10, refs=["img-plaza", "img-xuner"], vis=["xuner"],
        dlg=[],
        events=[(6.0, "walk", "萧薰儿莲步微移，从容行至魔石碑前，轻触碑面。",
                 [("characters.xuner.position", "碑前")])],
        visual="薰儿淡雅出场不受注目影响，莲步行至碑前轻触石碑。",
        camera="人群视线汇聚处远景缓推，切碑前近景。",
        soundscape="安静人群里压抑的惊叹与衣料轻响。",
        detail="""[Shot 1] 现实真人影视实拍质感，安静人群的视线汇聚处，远景缓推：«S:img-xuner»（外貌与紫裙取自 «P:img-xuner»），紫裙少女淡雅而立，平静的稚嫩俏脸未因众人的注目改变分毫；她莲步微移，从容行向«S:img-plaza»（空间取自 «P:img-plaza»）魔石碑。
[Shot 2] At 00:06.000, the camera cuts to 碑前近景：镶着黑金丝的紫袖滑落，露出一截雪白皓腕，指尖轻触漆黑碑面；她微微沉静，神色安静地等待碑面反应。""",
        plan=dict(
            dramatic_event="萧薰儿在全场注视下淡雅出场，不受注目影响，从容行至碑前轻触石碑，静待碑面反应。",
            source_scope="原文第36-40行前半：出场描写与触碑。",
            trigger="点名后全场的安静与注视。",
            goal_or_conflict="薰儿以平常心完成测验。",
            progression="淡雅而立（Beat1）→ 莲步行至碑前（Beat2）→ 皓腕轻触石碑（Beat3）。",
            turning_point="薰儿触碑，测验进入临界。",
            outcome="指尖触碑，碑面反应待发。",
            continuity_in="人群安静，视线汇聚。",
            visible_opening_action="薰儿淡雅而立，莲步微移。",
            visible_outgoing_action="她指尖触碑，微微沉静。",
            continuity_out="触碑成立，碑面即将亮起。",
            dialogue_bundle="本段无台词（纯动作段）。",
            duration_basis="出场与行进约6秒＋触碑与沉静约4秒，合计10秒。",
        ),
        boundary=dict(
            reason_code="project_duration_cap",
            reason_detail="同一薰儿测验事件内，点名安静段约八秒，出场触碑段约十秒，合计约十二秒超出项目上限。",
            combined=12,
            merge_attempt="尝试把点名安静与薰儿出场行至碑前并在一段：点名后人群安静约两秒，出场行进与触碑约八秒，合计逾十二秒，只能在视线转移的安静处切开。",
        ),
    ),
    dict(
        id="s18", dur=8, refs=["img-plaza", "img-xuner", "img-examiner", "voice-examiner"],
        vis=["xuner", "examiner"],
        dlg=[("l17", "diegetic", 4.0, 7.2, "扬声公布，格外清晰")],
        events=[],
        visual="碑面刺眼亮起，场中一静，测验员公布九段高级。",
        camera="碑面特写，切碑前中景。",
        soundscape="碑面亮光后的寂静，随后清晰的公布声。",
        detail="""[Shot 1] 现实真人影视实拍质感，碑面特写：刺眼的光芒再次绽放，亮字映在«S:img-xuner»（外貌取自 «P:img-xuner»）平静的侧脸上，«S:img-plaza»（空间取自 «P:img-plaza»）场中先是一静。
[Shot 2] At 00:03.800, the camera cuts to 碑前中景：«S:img-examiner»（外貌与执事袍取自 «P:img-examiner»）看清碑上信息，扬声公布，使用 «A:voice-examiner» 的音色，声音在安静的广场上格外清晰，演绎：扬声公布。«SN:examiner» says: <d>[Chinese] 斗之气：九段！级别：高级！</d>""",
        plan=dict(
            dramatic_event="魔石碑亮出九段高级，安静的场中先是一静，测验员扬声公布，薰儿的惊人成绩成为公开事实。",
            source_scope="原文第40-42行：碑面亮光与成绩公布。",
            trigger="薰儿触碑。",
            goal_or_conflict="测验结果揭晓。",
            progression="碑面刺眼亮起（Beat1）→ 场中一静（Beat2）→ 测验员公布九段高级（Beat3）。",
            turning_point="九段高级的顶尖成绩成立。",
            outcome="公布落定，敬畏蓄势。",
            continuity_in="薰儿指尖触碑沉静，人群安静。",
            visible_opening_action="碑面刺眼亮起，亮字映上薰儿侧脸。",
            visible_outgoing_action="公布声在安静广场上落定。",
            continuity_out="九段成绩成立，寂静即将被敬畏打破。",
            dialogue_bundle="测验员：斗之气：九段！级别：高级！（现场）。",
            duration_basis="亮字与一静约3.5秒＋公布句约3.2秒，合计8秒。",
        ),
        boundary=dict(
            reason_code="project_duration_cap",
            reason_detail="同一薰儿测验事件内，出场触碑段约十秒，亮字公布段约八秒，合计约十一秒超出项目上限。",
            combined=11,
            merge_attempt="尝试把触碑等待与碑面亮字、公布并在一段：触碑沉静需约五秒铺垫，亮光与公布句约六秒，合计逾十一秒，只能在指尖触碑后的沉静处切开。",
        ),
    ),
    dict(
        id="s19", dur=10, refs=["img-plaza", "img-xuner", "img-clanc", "voice-clanc"],
        vis=["xuner"], participants_extra=["clanc"],
        dlg=[("l18", "diegetic", 1.0, 9.2, "压低声音，由衷敬畏")],
        events=[],
        visual="寂静过后族人丙压低声音敬畏惊叹，称薰儿为年轻一辈第一人。",
        camera="人群近景，环摇敬畏面孔。",
        soundscape="压抑的低呼、咽唾沫声、屏息的安静。",
        detail="""[Shot 1] 现实真人影视实拍质感，寂静过后的人群近景：碑前，«S:img-xuner»（外貌取自 «P:img-xuner»）平静地立在«S:img-plaza»（空间取自 «P:img-plaza»）亮起的碑光旁；人群里，«S:img-clanc»（外貌与布衫取自 «P:img-clanc»）咽了口唾沫，压低声音开口，使用 «A:voice-clanc» 的少年音色，演绎：由衷的敬畏。«SN:clanc» says: <d>[Chinese] ……竟然到九段了，真是恐怖！家族年轻一辈的第一人，恐怕非薰儿小姐莫属了。</d>
周围的少年们屏着呼吸，眼神敬畏，镜头环摇过一张张安静下来的面孔。""",
        plan=dict(
            dramatic_event="寂静过后，族人丙咽着唾沫压低声音敬畏惊叹，断言薰儿是家族年轻一辈第一人，全场敬畏。",
            source_scope="原文第43行：族人敬畏（performance级精炼）。",
            trigger="九段成绩公布后的寂静。",
            goal_or_conflict="众人对顶尖天赋的震撼。",
            progression="咽唾沫（Beat1）→ 压低声音惊叹（Beat2）→ 环摇敬畏面孔（Beat3）。",
            turning_point="薰儿被确立为年轻一辈第一人。",
            outcome="敬畏成形，测验员即将恭声褒奖。",
            continuity_in="九段成绩已公布，场中寂静。",
            visible_opening_action="族人丙咽了口唾沫。",
            visible_outgoing_action="敬畏惊叹落定，少年们屏息环视。",
            continuity_out="敬畏声中测验员展露罕见笑意。",
            dialogue_bundle="族人丙：……竟然到九段了，真是恐怖！家族年轻一辈的第一人，恐怕非薰儿小姐莫属了。（现场）。",
            duration_basis="敬畏句约8秒＋咽唾沫与环摇反应并行，合计10秒。",
        ),
        boundary=dict(
            reason_code="project_duration_cap",
            reason_detail="同一薰儿受捧事件内，亮字公布段约八秒，敬畏长句段约十秒，合计约十二秒超出项目上限。",
            combined=12,
            merge_attempt="尝试把公布与族人丙的敬畏长叹同段：公布后场中需先静一拍，丙句约八秒，合计逾十二秒，只能在寂静成形处切开，敬畏声接在安静之后。",
        ),
    ),
    dict(
        id="s20", dur=10, refs=["img-plaza", "img-xuner", "img-examiner", "voice-examiner"],
        vis=["xuner", "examiner"],
        dlg=[("l19", "diegetic", 1.0, 9.5, "恭声放缓放软")],
        events=[],
        visual="测验员罕见展露笑意，恭声断言薰儿半年后可凝聚气旋、将成为萧家百年内第二人。",
        camera="碑前中景两人同框。",
        soundscape="广场安静，只剩恭声与衣料轻响。",
        detail="""[Shot 1] 现实真人影视实拍质感，碑前中景，两人同框：«S:img-examiner»（外貌与执事袍取自 «P:img-examiner»）漠然的脸上罕见地露出一丝笑意，朝着«S:img-xuner»（外貌与紫裙取自 «P:img-xuner»）略微躬身，恭声开口，使用 «A:voice-examiner» 的音色，演绎：放缓放软的恭敬。«SN:examiner» says: <d>[Chinese] 薰儿小姐，半年之后，您应能凝聚斗气之旋；若成功，以十四岁成为真正的斗者，您便是萧家百年内的第二人！</d>
«S:img-plaza»（空间取自 «P:img-plaza»）安静下来，只剩恭声与衣料轻响；少女平静地听完，没有因夸奖泛起喜悦。""",
        plan=dict(
            dramatic_event="测验员罕见露出笑意，恭声断言薰儿半年后可凝聚斗气之旋，若成功将以十四岁成为萧家百年内第二位真正的斗者，薰儿平静听完不喜不骄。",
            source_scope="原文第46-47行：测验员恭声褒奖与第二人设定。",
            trigger="敬畏声中测验员态度转变。",
            goal_or_conflict="测验员以恭声确认薰儿的前途。",
            progression="展露笑意、略微躬身（Beat1）→ 恭声褒奖长句（Beat2）→ 薰儿平静听完（Beat3）。",
            turning_point="百年内第二人的预期被当众说出。",
            outcome="褒奖落定，薰儿不喜不骄。",
            continuity_in="敬畏声落定，薰儿立于碑光旁。",
            visible_opening_action="测验员露出笑意并略微躬身。",
            visible_outgoing_action="薰儿平静听完，未泛喜悦。",
            continuity_out="薰儿即将平静致谢并转身。",
            dialogue_bundle="测验员：薰儿小姐，半年之后，您应能凝聚斗气之旋；若成功，以十四岁成为真正的斗者，您便是萧家百年内的第二人！（现场）。",
            duration_basis="褒奖句约8.5秒＋躬身与反应并行，合计10秒。",
        ),
        boundary=dict(
            reason_code="project_duration_cap",
            reason_detail="同一薰儿受捧事件内，敬畏段约十秒，恭声褒奖段约十秒，合计约十九秒超出项目上限。",
            combined=19,
            merge_attempt="尝试把族人丙的敬畏句与测验员的恭声褒奖并在一段：两句各约八到九秒，合计远超十秒，只能在敬畏声落定、测验员展露笑意处切开。",
        ),
    ),
    dict(
        id="s21", dur=5, refs=["img-plaza", "img-xuner", "voice-xuner"], vis=["xuner"],
        dlg=[("l20", "diegetic", 0.6, 1.8, "平淡礼貌")],
        events=[(3.5, "walk", "萧薰儿安静回转过身，朝队伍最后一排的颓废身影行去。",
                 [("characters.xuner.position", "队伍最后一排")])],
        visual="薰儿平静致谢后转身，走向队尾的颓废少年。",
        camera="近景起幅，随转身摇向行进方向。",
        soundscape="人群炽热的议论渐远，轻缓的脚步声。",
        detail="""[Shot 1] 现实真人影视实拍质感，«S:img-xuner»（外貌与紫裙取自 «P:img-xuner»）的近景：她微微点头，平淡的小脸波澜不惊，平静致谢，使用 «A:voice-xuner» 清冷柔润的少女音色，演绎：平淡而礼貌。«SN:xuner» says: <d>[Chinese] 谢谢。</d>
随后她安静地回转过身，在众人炽热的注目中，朝«S:img-plaza»（空间取自 «P:img-plaza»）人群最后面那道颓废的身影缓缓行去。""",
        plan=dict(
            dramatic_event="薰儿对褒奖平静致谢，不喜不骄，转身在众人炽热注目中走向队尾的萧炎，测验受捧事件收束。",
            source_scope="原文第48行：致谢与转身走向队尾。",
            trigger="褒奖落定。",
            goal_or_conflict="薰儿的选择：越过热闹走向被冷落的人。",
            progression="点头致谢（Beat1）→ 安静转身（Beat2）→ 行向队尾（Beat3）。",
            turning_point="她把方向从荣耀处转向冷落处。",
            outcome="她走向队尾，接近萧炎。",
            continuity_in="褒奖说完，薰儿立于碑前。",
            visible_opening_action="薰儿微微点头平静致谢。",
            visible_outgoing_action="她转身朝队尾行去，注目相随。",
            continuity_out="薰儿行至萧炎身旁，即将停步。",
            dialogue_bundle="萧薰儿：谢谢。（现场）。",
            duration_basis="致谢约1.2秒＋转身走向队尾约3.8秒，合计5秒。",
        ),
        boundary=dict(
            reason_code="project_duration_cap",
            reason_detail="同一薰儿收束事件内，褒奖段约十秒，致谢转身段约五秒，合计约十四秒超出项目上限。",
            combined=14,
            merge_attempt="尝试把恭声褒奖与致谢转身并在一段：褒奖句约八秒半，致谢与转身走向队尾另需约四秒，合计逾十二秒，只能在褒奖说完薰儿点头处切开。",
        ),
    ),
    dict(
        id="s22", dur=7, refs=["img-plaza", "img-xuner", "img-xiaoyan", "voice-xuner"],
        vis=["xuner", "xiaoyan"],
        dlg=[("l21", "diegetic", 3.1, 4.6, "柔声清雅")],
        events=[],
        visual="薰儿在萧炎身旁停步弯腰，清雅唤出萧炎哥哥，周围嫉妒起哄。",
        camera="双人中景，切双人近景。",
        soundscape="周围嫉妒的低声起哄，弯腰时衣料轻响。",
        detail="""[Shot 1] 现实真人影视实拍质感，双人中景，薰儿在画左、萧炎在画右，机位平视：«S:img-xuner»（外貌与紫裙取自 «P:img-xuner»）行到«S:img-xiaoyan»（外貌与布衣取自 «P:img-xiaoyan»）身旁顿下脚步，对着少年恭敬地弯了弯腰，美丽的俏脸上露出清雅的笑容；周围投来嫉妒的低声起哄。
[Shot 2] At 00:03.000, the camera cuts to 双人近景：«S:img-xuner» «SN:xuner» 柔声唤人，使用 «A:voice-xuner» 的少女音色，演绎：柔声清雅。«SN:xuner» says: <d>[Chinese] 萧炎哥哥。</d>
«S:img-xiaoyan»的睫毛动了动，抬眼望向她；背景是«S:img-plaza»（空间取自 «P:img-plaza»）压低的起哄声。""",
        plan=dict(
            dramatic_event="薰儿行至萧炎身旁停步，恭敬弯腰，清雅唤出萧炎哥哥，周围嫉妒的低声起哄四起，双人交流事件开场。",
            source_scope="原文第49行：停步弯腰与称呼。",
            trigger="薰儿走向队尾的选择。",
            goal_or_conflict="薰儿当众向落魄者保持尊敬，顶着旁人嫉妒。",
            progression="停步弯腰（Beat1）→ 柔声唤人（Beat2）→ 萧炎抬眼（Beat3）。",
            turning_point="落魄者被当众以敬称相待。",
            outcome="萧炎抬眼，对话将起。",
            continuity_in="薰儿行至队尾，萧炎立于队伍最后一排。",
            visible_opening_action="薰儿顿步弯腰。",
            visible_outgoing_action="萧炎抬眼望向薰儿。",
            continuity_out="两人对视，萧炎即将苦涩回应。",
            dialogue_bundle="萧薰儿：萧炎哥哥。（现场）。",
            duration_basis="停步弯腰与起哄约3秒＋唤人句约1.5秒＋抬眼反应约2.5秒，合计7秒。",
        ),
        boundary=dict(
            reason_code="project_duration_cap",
            reason_detail="同一接近与唤人事件内，致谢转身段约五秒，停步唤人段约七秒，合计约十二秒超出项目上限。",
            combined=12,
            merge_attempt="尝试把致谢转身与行至萧炎身旁唤人并在一段：走位约四秒加停步弯腰唤人约七秒，合计逾十二秒，只能在薰儿步入人群通道处切开，走位跨段连续。",
        ),
    ),
    dict(
        id="s23", dur=7, refs=["img-plaza", "img-xiaoyan", "img-xuner", "voice-xiaoyan"],
        vis=["xiaoyan", "xuner"],
        dlg=[("l22", "diegetic", 1.5, 5.5, "低哑缓慢，自嘲")],
        events=[],
        visual="萧炎苦涩反问自己是否还有资格被这样称呼。",
        camera="萧炎近景，薰儿侧影虚在前景。",
        soundscape="人群起哄声压低成背景。",
        detail="""[Shot 1] 现实真人影视实拍质感，萧炎近景，薰儿的侧影虚在前景：«S:img-xiaoyan»（外貌与布衣取自 «P:img-xiaoyan»）望着面前这颗已经成长为家族中最璀璨的明珠——«S:img-xuner»（外貌取自 «P:img-xuner»），唇角扯出一个苦涩的弧度。他低声开口，使用 «A:voice-xiaoyan» 中低偏哑的音色，语速缓慢，演绎：低哑而自嘲。«SN:xiaoyan» says: <d>[Chinese] 我现在还有资格让你怎么叫么？</d>
问完他眼神别向一旁，身后是«S:img-plaza»（空间取自 «P:img-plaza»）压低的嘈杂。""",
        plan=dict(
            dramatic_event="萧炎望着已是家族明珠的薰儿，苦涩反问自己如今是否还有资格被这样称呼。",
            source_scope="原文第50行：萧炎的苦涩反问（关键锁定句）。",
            trigger="薰儿当众的敬称。",
            goal_or_conflict="萧炎以自嘲推开好意，试探自己的位置。",
            progression="苦涩的唇角（Beat1）→ 低哑反问（Beat2）→ 眼神别开（Beat3）。",
            turning_point="萧炎把身份落差说出口。",
            outcome="反问悬置，等待薰儿回应。",
            continuity_in="两人对视，起哄压低。",
            visible_opening_action="萧炎望向薰儿，唇角扯出苦涩弧度。",
            visible_outgoing_action="他问完把眼神别向一旁。",
            continuity_out="薰儿将以他的旧话温和回应。",
            dialogue_bundle="萧炎：我现在还有资格让你怎么叫么？（现场）。",
            duration_basis="反问句约4秒＋苦涩对视与别开视线约3秒，合计7秒。",
        ),
        boundary=dict(
            reason_code="project_duration_cap",
            reason_detail="同一双人交流事件内，唤人段约七秒，苦涩反问段约七秒，合计约十一秒超出项目上限。",
            combined=11,
            merge_attempt="尝试把唤人弯腰与萧炎的苦涩反问并在一段：弯腰与起哄反应约七秒，反问句需四秒以上且要有情绪落点，合计逾十一秒，只能在萧炎抬眼处切开。",
        ),
    ),
    dict(
        id="s24", dur=10, refs=["img-plaza", "img-xuner", "img-xiaoyan", "voice-xuner"],
        vis=["xuner", "xiaoyan"],
        dlg=[("l23", "diegetic", 1.0, 8.5, "温和坚定，柔声认真")],
        events=[],
        visual="薰儿直起身，以萧炎当年说过的话温柔回应，能放下才能拿起。",
        camera="双人中景缓推。",
        soundscape="起哄声退远，风声轻拂。",
        detail="""[Shot 1] 现实真人影视实拍质感，双人中景缓推：«S:img-xuner»（外貌与紫裙取自 «P:img-xuner»）直起身，微笑着柔声回应，使用 «A:voice-xuner» 的少女音色，语气温和坚定，一字一句说得认真，目光始终落在«S:img-xiaoyan»（外貌取自 «P:img-xiaoyan»）脸上，演绎：温和坚定的柔声。«SN:xuner» says: <d>[Chinese] 萧炎哥哥，以前你曾经与薰儿说过，要能放下，才能拿起，提放自如，是自在人！</d>
略微稚嫩的嗓音落在两人之间，«S:img-plaza»（空间取自 «P:img-plaza»）的起哄声退远，风声轻拂。""",
        plan=dict(
            dramatic_event="薰儿直起身，以萧炎当年亲口说过的话温柔回应他的自嘲——能放下才能拿起，提放自如方是自在人。",
            source_scope="原文第51行：薰儿引述自在人（关键锁定句）。",
            trigger="萧炎的资格反问。",
            goal_or_conflict="薰儿用他自己的旧话把力量还给他。",
            progression="直起身的微笑（Beat1）→ 柔声引述（Beat2）→ 目光相接（Beat3）。",
            turning_point="萧炎的话被原样送回，自嘲被接住。",
            outcome="话落两人之间，等待萧炎反应。",
            continuity_in="萧炎反问后别开视线。",
            visible_opening_action="薰儿直起身微笑。",
            visible_outgoing_action="她一句句说完，目光未移。",
            continuity_out="萧炎即将自嘲回应。",
            dialogue_bundle="萧薰儿：萧炎哥哥，以前你曾经与薰儿说过，要能放下，才能拿起，提放自如，是自在人！（现场）。",
            duration_basis="引述句约7.5秒＋直身与风声反应并行，合计10秒。",
        ),
        boundary=dict(
            reason_code="project_duration_cap",
            reason_detail="同一双人交流事件内，反问段约七秒，引述自在人段约十秒，合计约十四秒超出项目上限。",
            combined=14,
            merge_attempt="尝试把反问与薰儿引述自在人并段：反问的苦涩落点约七秒，薰儿整句约七秒半，合计逾十四秒，只能在两人视线相接处切开。",
        ),
    ),
    dict(
        id="s25", dur=10, refs=["img-plaza", "img-xiaoyan", "img-xuner", "voice-xiaoyan"],
        vis=["xiaoyan", "xuner"],
        dlg=[("l24", "diegetic", 1.0, 9.7, "先干笑后渐低，颓然")],
        events=[],
        visual="萧炎自嘲自己只会说嘴，坦承这世界本就不属于自己。",
        camera="萧炎近景轻微缓推。",
        soundscape="安静下来的人群底噪与低哑的干笑。",
        detail="""[Shot 1] 现实真人影视实拍质感，萧炎近景，轻微缓推：«S:img-xiaoyan»（外貌与布衣取自 «P:img-xiaoyan»）自嘲地笑了笑，意兴阑珊，视线先落向脚下的青石板，又慢慢抬起来。他开口，使用 «A:voice-xiaoyan» 的音色，先干笑一声，随后声音渐低，演绎：先干笑后渐低，颓然。«SN:xiaoyan» says: <d>[Chinese] 呵呵，自在人？我也只会说而已，你看我现在的模样，象自在人吗？而且……这世界，本来就不属于我。</d>
说出最后半句时他几乎垂下了头，«S:img-xuner»（外貌取自 «P:img-xuner»）静静看着他，«S:img-plaza»（空间取自 «P:img-plaza»）安静下来的人群只剩底噪。""",
        plan=dict(
            dramatic_event="萧炎自嘲自在人只是嘴上说说，看看自己如今模样，坦承这世界本来就不属于自己。",
            source_scope="原文第52行：萧炎的自嘲回应（关键锁定句）。",
            trigger="薰儿引述他的旧话。",
            goal_or_conflict="萧炎拒绝被自己的旧话安慰。",
            progression="自嘲干笑（Beat1）→ 意兴阑珊的回应（Beat2）→ 说出世界不属于自己（Beat3）。",
            turning_point="萧炎说出最深的自我放逐。",
            outcome="颓然垂头，把回应的重量交回薰儿。",
            continuity_in="薰儿引述完，目光相接。",
            visible_opening_action="萧炎自嘲地笑，视线落向脚下。",
            visible_outgoing_action="他说完最后半句几乎垂下头。",
            continuity_out="薰儿将以信任与坦率回应。",
            dialogue_bundle="萧炎：呵呵，自在人？我也只会说而已，你看我现在的模样，象自在人吗？而且……这世界，本来就不属于我。（现场）。",
            duration_basis="回应句约8.5秒＋干笑与垂头反应并行，合计10秒。",
        ),
        boundary=dict(
            reason_code="project_duration_cap",
            reason_detail="同一双人交流事件内，引述段约十秒，自嘲坦承段约十秒，合计约十九秒超出项目上限。",
            combined=19,
            merge_attempt="尝试把薰儿的自在人句与萧炎的自嘲回应并在一段：两句各约七到九秒，合计远超十秒，只能在薰儿语意落定处切开。",
        ),
    ),
    dict(
        id="s26", dur=10, refs=["img-plaza", "img-xuner", "img-xiaoyan", "voice-xuner"],
        vis=["xuner", "xiaoyan"],
        dlg=[("l25", "diegetic", 1.0, 9.8, "认真恳切，末句放柔")],
        events=[],
        visual="薰儿认真表态：不知缘由仍相信他会重新站起来，取回荣耀与尊严。",
        camera="薰儿近景。",
        soundscape="广场嘈杂退成极远的背景。",
        detail="""[Shot 1] 现实真人影视实拍质感，萧薰儿近景：«S:img-xuner»（外貌与紫裙取自 «P:img-xuner»）纤细的眉毛微微皱起，望着«S:img-xiaoyan»（外貌取自 «P:img-xiaoyan»），眼神认真而明亮。她放慢语速开口，使用 «A:voice-xuner» 的少女音色，语气认真恳切，末句放柔，演绎：认真恳切。«SN:xuner» says: <d>[Chinese] 萧炎哥哥，虽然不知道你究竟是怎么回事，不过薰儿相信，你会重新站起来，取回属于你的荣耀与尊严……</d>
«S:img-plaza»（空间取自 «P:img-plaza»）的人群嘈杂退成极远的背景。""",
        plan=dict(
            dramatic_event="薰儿认真表态：虽然不知道萧炎究竟怎么回事，但薰儿相信他会重新站起来，取回属于他的荣耀与尊严。",
            source_scope="原文第53行前半：薰儿的信任表态（关键锁定句）。",
            trigger="萧炎的自我放逐之言。",
            goal_or_conflict="薰儿直面颓废，把信任摆在两人之间。",
            progression="眉微皱、眼神认真（Beat1）→ 恳切表态（Beat2）→ 末句放柔（Beat3）。",
            turning_point="无条件的信任被说出口。",
            outcome="信任落定，坦率告白将接续。",
            continuity_in="萧炎颓然垂头。",
            visible_opening_action="薰儿眉头微皱望向萧炎。",
            visible_outgoing_action="她放柔声音说完表态。",
            continuity_out="她微微一顿，绯红告白将起。",
            dialogue_bundle="萧薰儿：萧炎哥哥，虽然不知道你究竟是怎么回事，不过薰儿相信，你会重新站起来，取回属于你的荣耀与尊严……（现场）。",
            duration_basis="表态句约9秒＋反应并行，合计10秒。",
        ),
        boundary=dict(
            reason_code="project_duration_cap",
            reason_detail="同一双人交流事件内，自嘲段约十秒，信任表态段约十秒，合计约十八秒超出项目上限。",
            combined=18,
            merge_attempt="尝试把萧炎的自嘲坦承与薰儿的信任表态并在一段：两句各约八到九秒，中间还需情绪对视的气口，合计逾十八秒，只能在萧炎垂头处切开。",
        ),
    ),
    dict(
        id="s27", dur=7, refs=["img-plaza", "img-xuner", "img-xiaoyan", "voice-xuner"],
        vis=["xuner", "xiaoyan"],
        dlg=[("l26", "diegetic", 2.0, 5.5, "绯红放轻，坦率")],
        events=[],
        visual="薰儿微顿，俏脸第一次浮起绯红，坦率说出当年的萧炎哥哥很吸引人。",
        camera="薰儿面部近景柔光。",
        soundscape="安静的风声与远处人群的低语。",
        detail="""[Shot 1] 现实真人影视实拍质感，萧薰儿面部近景，柔光：«S:img-xuner»（外貌与紫裙取自 «P:img-xuner»）话到此处微微一顿，白皙的俏脸上头一次浮起淡淡绯红，声音放轻，坦率地把话说完，使用 «A:voice-xuner» 的少女音色，演绎：绯红而坦率。«SN:xuner» says: <d>[Chinese] 当年的萧炎哥哥，的确很吸引人……</d>
她目光依旧坦诚，直直望着面前的«S:img-xiaoyan»（外貌取自 «P:img-xiaoyan»）；风从«S:img-plaza»（空间取自 «P:img-plaza»）远处掠过。""",
        plan=dict(
            dramatic_event="薰儿微顿之后俏脸头一次浮起绯红，坦率说出当年的萧炎哥哥的确很吸引人。",
            source_scope="原文第53行后半：绯红坦率的告白（关键锁定句）。",
            trigger="信任表态后的停顿。",
            goal_or_conflict="薰儿把少年心意的坦率摆到明面上。",
            progression="微微一顿（Beat1）→ 绯红浮现（Beat2）→ 坦率说完（Beat3）。",
            turning_point="少女心意第一次当面说破。",
            outcome="告白落定，萧炎将尴尬回避。",
            continuity_in="信任表态说完，两人相望。",
            visible_opening_action="薰儿话到此处微微一顿。",
            visible_outgoing_action="她红着脸坦率说完，目光坦诚。",
            continuity_out="萧炎即将干笑转身。",
            dialogue_bundle="萧薰儿：当年的萧炎哥哥，的确很吸引人……（现场）。",
            duration_basis="顿与绯红约2秒＋告白句约3.5秒＋反应约1.5秒，合计7秒。",
        ),
        boundary=dict(
            reason_code="project_duration_cap",
            reason_detail="同一双人交流事件内，信任表态段约十秒，绯红告白段约七秒，合计约十四秒超出项目上限。",
            combined=14,
            merge_attempt="尝试把信任表态与绯红坦率句并在一段：表态句约九秒，告白句连同前顿与放轻约五秒，合计逾十四秒，只能在薰儿微顿处切开。",
        ),
    ),
    dict(
        id="s28", dur=6, refs=["img-plaza", "img-xiaoyan", "img-xuner", "voice-xiaoyan"],
        vis=["xiaoyan", "xuner"],
        dlg=[("l27", "diegetic", 0.6, 1.8, "尴尬干笑")],
        events=[(4.5, "walk", "萧炎落寞回转过身，朝广场之外缓缓行去。",
                 [("characters.xiaoyan.position", "广场出口方向")])],
        visual="萧炎尴尬干笑后不再多言，落寞转身朝广场外走去。",
        camera="萧炎近景，切中景跟拍。",
        soundscape="转身时的衣料摩擦与迟缓的脚步声。",
        detail="""[Shot 1] 现实真人影视实拍质感，萧炎近景：面对少女毫不掩饰的坦率，«S:img-xiaoyan»（外貌与布衣取自 «P:img-xiaoyan»）尴尬地干笑一声，使用 «A:voice-xiaoyan» 的音色，演绎：尴尬干笑。«SN:xiaoyan» says: <d>[Chinese] 呵呵……</d>
他没有再说什么。
[Shot 2] At 00:02.500, the camera cuts to 中景跟拍：他落寞地回转过身，朝着«S:img-plaza»（空间取自 «P:img-plaza»）广场之外缓缓行去，肩背微塌；«S:img-xuner»（外貌取自 «P:img-xuner»）立在原地，目光追着那道背影。""",
        plan=dict(
            dramatic_event="萧炎面对坦率告白尴尬干笑，不再多言，落寞转身朝广场之外缓缓行去，双人对话以回避收束。",
            source_scope="原文第54行：尴尬干笑与转身离场。",
            trigger="绯红坦率的告白。",
            goal_or_conflict="萧炎无力接住心意，选择离开。",
            progression="尴尬干笑（Beat1）→ 不再多言（Beat2）→ 转身离场（Beat3）。",
            turning_point="对话以回避终止。",
            outcome="萧炎走向广场外，薰儿留在原地。",
            continuity_in="薰儿告白落定，目光坦诚。",
            visible_opening_action="萧炎尴尬地干笑一声。",
            visible_outgoing_action="他转身朝广场外缓缓行去。",
            continuity_out="萧炎向出口方向走，薰儿在原地踌躇。",
            dialogue_bundle="萧炎：呵呵……（现场）。",
            duration_basis="干笑约1.2秒＋转身走位约4.8秒，合计6秒。",
        ),
        boundary=dict(
            reason_code="project_duration_cap",
            reason_detail="同一离场事件内，绯红告白段约七秒，干笑转身段约六秒，合计约十三秒超出项目上限。",
            combined=13,
            merge_attempt="尝试把绯红坦率与萧炎干笑转身并在一段：告白连同反应约七秒，干笑与转身走位约六秒，合计逾十三秒，只能在薰儿说完目光未移处切开。",
        ),
    ),
    dict(
        id="s29", dur=8, refs=["img-plaza", "img-xuner", "img-xiaoyan"], vis=["xuner", "xiaoyan"],
        dlg=[],
        events=[(3.0, "walk", "萧薰儿踌躇片刻，提裙快步追了上去。",
                 [("characters.xuner.position", "广场出口方向")]),
                (5.0, "walk", "两人并肩而行，走向广场尽头的天光。",
                 [("characters.xiaoyan.position", "广场尽头"),
                  ("characters.xuner.position", "广场尽头")])],
        visual="薰儿望着孤独背影踌躇片刻，不顾起哄快步追上，与萧炎并肩走向广场尽头。",
        camera="薰儿身后固定机位，切广场远景。",
        soundscape="嫉妒的起哄骤起又渐远，渐快的脚步声。",
        detail="""[Shot 1] 现实真人影视实拍质感，萧薰儿身后的固定机位：«S:img-xuner»（外貌与紫裙取自 «P:img-xuner»）站在原地，望着«S:img-xiaoyan»（外貌与布衣取自 «P:img-xiaoyan»）那道恍如与世隔绝的孤独背影；身后一干少年嫉妒的起哄声骤起。她踌躇片刻，提裙快步追了上去。
[Shot 2] At 00:04.000, the camera cuts to 广场远景：两人的身影并肩而行，步幅轻快，融进«S:img-plaza»（空间取自 «P:img-plaza»）尽头的天光里，喧闹留在身后。""",
        plan=dict(
            dramatic_event="薰儿望着萧炎孤独的背影踌躇片刻，不顾身后的嫉妒起哄，提裙快步追上，与少年并肩走向广场尽头。",
            source_scope="原文第55行：薰儿追上并肩而行。",
            trigger="萧炎的孤独背影与起哄声。",
            goal_or_conflict="薰儿在选择后选择追上。",
            progression="凝望踌躇（Beat1）→ 提裙快步追上（Beat2）→ 并肩走向尽头（Beat3）。",
            turning_point="她追上他，两人并肩。",
            outcome="并肩的背影融进天光，全章收束。",
            continuity_in="萧炎向出口方向行走，薰儿在原地。",
            visible_opening_action="薰儿凝望背影后提裙快步追上。",
            visible_outgoing_action="两人并肩走向广场尽头的天光。",
            continuity_out="全章结束，两道身影并肩远去。",
            dialogue_bundle="本段无台词（纯动作段）。",
            duration_basis="凝望与追赶约4秒＋并肩走远约4秒，合计8秒。",
        ),
        boundary=dict(
            reason_code="project_duration_cap",
            reason_detail="同一离场事件内，干笑转身段约六秒，凝望追赶段约八秒，合计约十四秒超出项目上限。",
            combined=14,
            merge_attempt="尝试把萧炎转身离开与薰儿追赶并肩并在一段：转身走位约五秒，薰儿凝望与追赶约八秒，合计逾十四秒，只能在背影远去、起哄骤起处切开。",
        ),
    ),
]

# ---------------------------------------------------------------- 组装
def write_text_exact(path, text):
    # 固定 \n 换行，避免 Windows 文本模式把换行写成 \r\n 导致源文偏移漂移
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)

def build():
    screen_text = render_screenplay()
    write_text_exact(SCREEN_PATH, screen_text)
    sha = hashlib.sha256(SCREEN_PATH.read_bytes()).hexdigest()

    # source_lines：从确认稿逐字切片
    source_lines, cursor = [], 0
    for lid, kind, audible, speaker, text in LINES:
        pos = screen_text.find(text, cursor)
        assert pos >= 0, "确认稿中找不到台词：%s" % lid
        start, end = pos, pos + len(text)
        entry = {"id": lid, "start": start, "end": end, "text": text,
                 "kind": kind, "audible": audible, "speaker_id": speaker}
        if lid == "ot1":
            entry["carrier"] = "碑面"
        source_lines.append(entry)
        cursor = end

    # 状态机 + 分镜
    assets_by_id = {a["id"]: a for a in ASSETS}
    identity_of = {a["character_id"]: a["id"] for a in IDENTITY_ASSETS}
    current_people = {cid: {k: (v[:] if isinstance(v, list) else v) for k, v in person.items()}
                      for cid, person in INIT_STATE.items()}
    segments = []
    for i, spec in enumerate(SEGS, 1):
        entry = wrap_state(current_people)
        events = []
        for at, kind, reason, changes in spec["events"]:
            change_list = []
            for path, to in changes:
                parts = path.split(".")
                assert parts[0] == "characters" and len(parts) == 3, path
                container = current_people[parts[1]]
                key = parts[2]
                frm = container[key]
                assert frm != to, (spec["id"], path, frm)
                change_list.append({"path": path, "from": frm, "to": to})
                container[key] = to
            events.append({"at": at, "kind": kind, "reason": reason, "changes": change_list})
        exit_ = wrap_state(current_people)
        assert spec["dur"] <= 10, spec["id"]

        participants = ["xiaoyan", "xiaomei", "xuner", "examiner"] + spec.get("participants_extra", [])
        refs = [{"asset_id": aid, "role": assets_by_id[aid]["role"]} for aid in spec["refs"]]
        for cid in spec["vis"]:
            assert identity_of[cid] in spec["refs"], (spec["id"], cid)
        vis_instances = [{"instance_id": "inst-%s-%s" % (spec["id"], cid),
                          "character_id": cid, "representation": "physical"}
                         for cid in spec["vis"]]

        dialogue = []
        for item in spec["dlg"]:
            lid, channel, start, end, delivery = item[:5]
            line = LINE_BY_ID[lid]
            d = {"line_id": lid, "text": line[4], "channel": channel,
                 "start": start, "end": end, "delivery": delivery}
            if channel != "on_screen_text":
                d["voice_id"] = CHARACTERS[line[3]]["voice_id"]
            else:
                d["carrier"] = "魔石碑碑面"
            dialogue.append(d)

        boundary = spec["boundary"]
        if boundary["reason_code"] == "scene_opening":
            bb = {"reason_code": "scene_opening",
                  "reason_detail": boundary["reason_detail"]}
        elif boundary["reason_code"] == "project_duration_cap":
            bb = {"reason_code": "project_duration_cap",
                  "reason_detail": boundary["reason_detail"],
                  "combined_estimated_seconds": boundary["combined"],
                  "merge_review": {
                      "same_scene": True, "same_time": True, "same_goal": True,
                      "causal_continuity": True, "dialogue_continuity": True,
                      "emotional_continuity": True,
                      "merge_attempt": boundary["merge_attempt"]}}
        else:
            bb = {"reason_code": boundary["reason_code"],
                  "reason_detail": boundary["reason_detail"],
                  "merge_review": dict(boundary["review"],
                                       merge_attempt=boundary["merge_attempt"])}

        plan = {"sequence_id": "seq-%02d" % i}
        plan.update(spec["plan"])
        plan["dialogue_line_ids"] = [d["line_id"] for d in dialogue]
        plan["boundary_before"] = bb

        segments.append({
            "id": spec["id"], "scene_id": "plaza", "duration": spec["dur"],
            "mode": "Ref2VA", "characters": participants, "references": refs,
            "transition": ({"kind": "new_scene", "reason": "测验广场场景起点，上午测验进行中。"}
                           if i == 1 else {"kind": "continuous"}),
            "occupancy_required": False,
            "entry_state": entry, "exit_state": exit_, "events": events,
            "visible_instances": vis_instances, "dialogue": dialogue,
            "sequence_plan": plan,
            "prompt": {"visual": spec["visual"], "camera": spec["camera"],
                       "soundscape": spec["soundscape"], "music": "N/A",
                       "h3_detailed_description": resolve_detail(spec, assets_by_id)},
        })

    characters = []
    for cid in CHAR_ORDER:
        c = dict(CHARACTERS[cid])
        c["id"] = cid
        c["portrait_asset_id"] = identity_of[cid]
        characters.append(c)

    project = {
        "schema_version": 1,
        "name": "第1章 陨落的天才·现实真人风格 16:9（tests）",
        "project_id": "doupo-ch01-liveaction-16x9-tests",
        "revision": 0,
        "source": {"path": str(SCREEN_PATH), "sha256": sha},
        "settings": {
            "aspect_ratio": "16:9",
            "video_model": "MiniMax H3",
            "supported_modes": ["Ref2VA"],
            "speaker_scope": "project",
            "creation_mode": "adaptation",
            "adaptation_level": "performance",
            "platform_verified": False,
            "generation_min_seconds": 3,
            "generation_max_seconds": 10,
            "style_words": STYLE,
            "source_note": "确认稿为本项目制作源快照；小说母版另存于 %s，来源映射见确认稿与分镜 sequence_plan.source_scope。" % NOVEL,
        },
        "characters": characters,
        "scenes": SCENES,
        "assets": ASSETS,
        "source_lines": source_lines,
        "segments": segments,
        "outputs": [],
        "change_log": [],
    }
    write_text_exact(PROJECT_PATH, json.dumps(project, ensure_ascii=False, indent=2) + "\n")
    print("确认稿：%s（%d 字符）" % (SCREEN_PATH, len(screen_text)))
    print("项目：%s（%d 段，%d 资产，%d 台词）"
          % (PROJECT_PATH, len(segments), len(ASSETS), len(source_lines)))


SLOT_RE = re.compile(r"«(SN|S|P|A):([^»]+)»")

def resolve_detail(spec, assets_by_id):
    refs = spec["refs"]
    visuals = [a for a in refs if assets_by_id[a]["role"] != "voice"]
    audios = [a for a in refs if assets_by_id[a]["role"] == "voice"]
    sl = {a: i + 1 for i, a in enumerate(visuals)}
    al = {a: i + 1 for i, a in enumerate(audios)}

    def repl(m):
        kind, key = m.group(1), m.group(2)
        if kind == "S":
            return "<Subject %d>" % sl[key]
        if kind == "P":
            return "<Picture %d>" % sl[key]
        if kind == "A":
            return "<Audio %d>" % al[key]
        if kind == "SN":
            return "(S%d)" % (CHAR_ORDER.index(key) + 1)
        raise KeyError(kind)

    detail = SLOT_RE.sub(repl, spec["detail"])
    # 预检：全部槽位必须被调用，且台词按序恰好一次
    declared = set()
    for key in visuals:
        declared.update(("<Subject %d>" % sl[key], "<Picture %d>" % sl[key]))
    for key in audios:
        declared.add("<Audio %d>" % al[key])
    used = set(re.findall(r"<(?:Subject|Picture|Audio) \d+>", detail))
    missing, extra = declared - used, used - declared
    assert not missing and not extra, (spec["id"], missing, extra)
    audio_dialogues = [d for d in spec["dlg"] if d[1] != "on_screen_text"]
    spoken = re.findall(r"<d>\s*\[[^\]]+\]\s*(.*?)</d>", detail, re.S)
    expect = [LINE_BY_ID[d[0]][4] for d in audio_dialogues]
    assert spoken == expect, (spec["id"], spoken, expect)
    return detail


if __name__ == "__main__":
    build()
