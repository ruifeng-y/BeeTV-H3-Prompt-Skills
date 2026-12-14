# -*- coding: utf-8 -*-
"""《陨落的天才》第一章 H3 生产项目构建脚本。

流程：写中文制作稿快照 → 计算原文切片与哈希 → 组装项目 JSON（含 sequence_plan
逐对合并审查）→ 调 canvas_bundle.py export 编译正式导入稿。
"""
from __future__ import annotations
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

BASE = Path(r"D:\AI\WorkSpace\WorkBuddy\ai短剧研究\h3-video-studio-zh_skill_20261209\tests")
SKILL_SCRIPTS = Path(r"C:\Users\13453\.workbuddy\skills\h3-video-studio-zh\scripts")
NOVEL = Path(r"D:\AI\WorkSpace\WorkBuddy\ai短剧研究\第1章 陨落的天才.txt")

MASTER = BASE / "小说母版_第1章_陨落的天才.txt"
SCRIPT_TXT = BASE / "制作稿_第1章_陨落的天才.txt"
PROJECT_JSON = BASE / "项目_陨落的天才_第1章.json"
EXPORT_TXT = BASE / "完整资产与H3分镜_第1章_陨落的天才.txt"

STYLE = ("实景质感仙侠电影，真人实拍质感，自然光影，古典东方服饰与建筑实景，"
         "写实皮肤质感，低饱和暖调色板，浅景深电影感")

# ---------------------------------------------------------------- 台词常量（制作稿与项目共用同一来源）
L = {
    "sl01": "斗之力，三段！",
    "sl02": "萧炎，斗之力，三段！级别：低级！",
    "sl03": "三段？嘿嘿，果然不出所料，这\"天才\"一年了还在原地踏步！",
    "sl04": "这废物，把萧家的脸都丢光了。",
    "sl05": "要不是族长是他爹，这废物早被赶出家族了。",
    "sl06": "唉，当年的天才少年，怎么落魄成这样了……",
    "sl07": "谁知道呢，许是做了亏心事，遭了报应吧……",
    "sl08": "三年前，他们还在我面前露出最谦卑的笑容……",
    "sl09": "如今，不过是想把这些，讨回去罢了。",
    "sl10": "下一个，萧媚！",
    "sl11": "斗之气：七段！",
    "sl12": "萧媚，斗之气：七段！级别：高级！",
    "sl13": "耶！",
    "sl14": "啧啧，七段斗之气，顶多三年就是真正的斗者了吧。",
    "sl15": "不愧是家族里种子级的人物……",
    "sl16": "三年前的他，十岁九段，十一岁凝聚斗之气旋，是家族百年内最年轻的斗者……",
    "sl17": "谁能想到，一夜之间，气旋尽失，跌得连普通人都不如了……",
    "sl18": "下一个，萧薰儿！",
    "sl19": "斗之气：九段！级别：高级！",
    "sl20": "竟然到九段了……年轻一辈的第一人，恐怕非薰儿小姐莫属了。",
    "sl21": "薰儿小姐，半年后你便能凝聚斗之气旋，以十四岁成为真正的斗者——萧家百年内的第二人。",
    "sl22": "谢谢。",
    "sl23": "萧炎哥哥。",
    "sl24": "我现在还有资格让你怎么叫么？",
    "sl25": "萧炎哥哥，你以前和薰儿说过——要能放下，才能拿起；提放自如，是自在人。",
    "sl26": "呵呵，自在人？你看我现在的模样，像自在人吗？而且……这个世界，本来就不属于我。",
    "sl27": "萧炎哥哥，薰儿不知道你究竟怎么回事。",
    "sl28": "但薰儿相信，你会重新站起来，取回你的荣耀与尊严。",
    "sl29": "当年的萧炎哥哥，的确很吸引人……",
}

# 声音登记：sl -> (speaker, kind, channel, delivery, carrier)
VOICE_PLAN = {
    "sl01": (None, "message", "on_screen_text", "碑面大字无声呈现，全场可见，停留约三秒供人读清。", "漆黑的测验魔石碑碑面"),
    "sl02": ("tester", "spoken", "diegetic", "漠然平直当众宣读，不带起伏。", None),
    "sl03": ("crowd", "spoken", "diegetic", "人群里带嗤笑的拖腔，语速轻快，近处先起。", None),
    "sl04": ("crowd", "spoken", "diegetic", "另一名族人接话嗤笑，音量压在前句余音上。", None),
    "sl05": ("crowd", "spoken", "diegetic", "人群中年长者的冷言，语速放缓，字字带刺。", None),
    "sl06": ("crowd", "spoken", "diegetic", "人群里的惋惜叹息，声音放低放缓。", None),
    "sl07": ("crowd", "spoken", "diegetic", "人群里压低的猜疑，带一丝幸灾乐祸。", None),
    "sl08": ("xiaoyan", "inner", "inner_voice", "气息偏短，音量收得很低。", None),
    "sl09": ("xiaoyan", "inner", "inner_voice", "承接上句，尾音下沉收住。", None),
    "sl10": ("tester", "spoken", "diegetic", "平淡点名，音量抬高一线让全场听清。", None),
    "sl11": (None, "message", "on_screen_text", "碑面大字无声呈现，全场可见，停留约三秒供人读清。", "漆黑的测验魔石碑碑面"),
    "sl12": ("tester", "spoken", "diegetic", "漠然宣读，与宣读萧炎成绩时同一腔调。", None),
    "sl13": ("xiaomei", "spoken", "diegetic", "清脆上扬的欢呼，短促带笑。", None),
    "sl14": ("crowd", "spoken", "diegetic", "人群里的热络夸赞，尾音带艳羡。", None),
    "sl15": ("crowd", "spoken", "diegetic", "另一名族人附和，短句收尾。", None),
    "sl16": ("xiaomei", "inner", "inner_voice", "回忆的语速放缓，字句清晰。", None),
    "sl17": ("xiaomei", "inner", "inner_voice", "承接回忆，语速再缓，收在轻叹般的尾音。", None),
    "sl18": ("tester", "spoken", "diegetic", "点名清晰上扬一线。", None),
    "sl19": (None, "message", "on_screen_text", "碑面大字无声呈现，全场可见，停留约三秒供人读清。", "漆黑的测验魔石碑碑面"),
    "sl20": ("crowd", "spoken", "diegetic", "敬畏压低的议论，先咽声再开口，字句间有停顿。", None),
    "sl21": ("tester", "spoken", "diegetic", "恭声褒奖，音阶略降、态度放软，仍克制平缓。", None),
    "sl22": ("xuner", "spoken", "diegetic", "清淡短句，平静无波。", None),
    "sl23": ("xuner", "spoken", "diegetic", "柔声轻唤，清雅温和。", None),
    "sl24": ("xiaoyan", "spoken", "diegetic", "苦涩低问，尾音下沉。", None),
    "sl25": ("xuner", "spoken", "diegetic", "柔声引用他当年的话，语速放缓，字字认真。", None),
    "sl26": ("xiaoyan", "spoken", "diegetic", "自嘲的低语，句间停顿多，越说越轻。", None),
    "sl27": ("xuner", "spoken", "diegetic", "认真柔声，先坦诚不知情。", None),
    "sl28": ("xuner", "spoken", "diegetic", "语气放稳，力度微增的鼓励。", None),
    "sl29": ("xuner", "spoken", "diegetic", "声音放轻，尾音带羞赧的暖意。", None),
}

# ---------------------------------------------------------------- 制作稿组装（同步记录切片偏移）
def build_script_text():
    lines = []
    records = {}  # sl -> (start, end)

    def plain(s):
        lines.append(s)

    def spoken(sl):
        speaker, kind, channel, _, _ = VOICE_PLAN[sl]
        if channel == "on_screen_text":
            plain("（画内文字·碑面，全场可见）")
        elif kind == "inner":
            names = {"xiaoyan": "萧炎", "xiaomei": "萧媚"}
            plain("（%s·内心声，闭唇无口型）" % names[speaker])
        else:
            plain({"tester": "（测验员·现场）", "crowd": "（人群·群声）",
                   "xiaoyan": "（萧炎·现场）", "xiaomei": "（萧媚·现场）",
                   "xuner": "（萧薰儿·现场）"}[speaker])
        plain(L[sl])
        text_offset = sum(len(s) + 1 for s in lines[:-1])
        records[sl] = (text_offset, text_offset + len(L[sl]))

    plain("《陨落的天才》第一章　制作稿")
    plain("（改编等级：performance；本稿为确认执行稿，供 H3 生产 source 切片使用）")
    plain("")
    plain("场景一　乌坦城·萧家测验广场·白昼")
    plain("")
    plain("场面基准：广场中央立着漆黑的测验魔石碑，队伍沿广场排开，围观族人挤在碑的四周；中年测验员立在碑旁主持。萧炎刚在碑前完成测验，萧媚与萧薰儿尚在队伍中段等候。")
    plain("")
    plain("——萧炎测验结果与广场嘲讽——")
    plain("")
    spoken("sl01")
    plain("")
    spoken("sl02")
    plain("")
    spoken("sl03")
    spoken("sl04")
    spoken("sl05")
    spoken("sl06")
    spoken("sl07")
    plain("")
    spoken("sl08")
    spoken("sl09")
    plain("")
    plain("萧炎落寞地转过身，安静地走回队伍最后一排；孤单的身影与周围的世界有些格格不入。")
    plain("")
    plain("——萧媚上场——")
    plain("")
    spoken("sl10")
    plain("")
    plain("萧媚快步跑出，停在魔石碑前，小手轻车熟路地按上碑面，缓缓闭上眼睛。")
    plain("")
    spoken("sl11")
    plain("")
    spoken("sl12")
    plain("")
    spoken("sl13")
    plain("")
    spoken("sl14")
    spoken("sl15")
    plain("")
    plain("萧媚与身旁几个姐妹笑谈着，视线忽然透过人群，停在人群外那道孤单的身影上；她皱眉思虑片刻，打消了走过去的念头，莫名轻叹。")
    plain("")
    spoken("sl16")
    spoken("sl17")
    plain("")
    plain("——萧薰儿上场——")
    plain("")
    spoken("sl18")
    plain("")
    plain("人群忽然安静下来；萧薰儿淡雅站立，莲步行至魔石碑前，镶着黑金丝的紫袖滑落，露出一截皓腕轻触石碑。")
    plain("")
    spoken("sl19")
    plain("")
    spoken("sl20")
    plain("")
    spoken("sl21")
    plain("")
    spoken("sl22")
    plain("")
    plain("萧薰儿安静回身，在众人炽热的注目中，缓缓行向人群最后面的颓废少年。")
    plain("")
    plain("——萧炎与萧薰儿——")
    plain("")
    spoken("sl23")
    plain("")
    spoken("sl24")
    plain("")
    spoken("sl25")
    plain("")
    spoken("sl26")
    plain("")
    spoken("sl27")
    spoken("sl28")
    spoken("sl29")
    plain("")
    plain("萧炎尴尬一笑，未再说什么，落寞转身向广场外走去；萧薰儿踌躇片刻，在身后嫉妒的起哄声中快步追上，与少年并肩而行。")
    plain("")
    return "\n".join(lines), records

# ---------------------------------------------------------------- 角色与资产
CHAR_ORDER = ["xiaoyan", "tester", "crowd", "xiaomei", "xuner"]  # S1..S5
CHAR_NAMES = {"xiaoyan": "萧炎", "tester": "中年测验员", "crowd": "围观人群",
              "xiaomei": "萧媚", "xuner": "萧薰儿"}

VOICES = {
    "xiaoyan": {
        "声音年龄": "十五岁少年的清薄声区，少年感清晰，不成年化",
        "语言": "标准自然普通话",
        "核心声音身份": "偏清薄干净的少年中低声区，共鸣位置浅、气息偏短，尾音习惯性下沉，带一点压抑后的微哑；是清瘦少年被磨平棱角后的声音，不是浑厚成熟男声，不能变成青年或成年声线；核心辨识特征：清薄少年音加下沉尾音的压抑感",
        "发声与语言习惯": "基础语速偏慢；咬字轻而含蓄；句尾多收得低而短；停顿多于语流；音量整体偏轻",
        "角色情绪表达边界": "平静时近乎木然；自嘲时尾音带轻笑意但不扬起；被刺痛时气息变浅、音量更低；情绪起伏时也只在少年声区里收放。所有变化属于表演变化，不得改变基础声纹",
        "声音一致性约束": "所有现场对白、内心声与画外声均使用同一声音身份；保持清薄少年音色、偏慢语速与下沉尾音；禁止成熟化、幼态化、过度沙哑、机械音、声纹漂移、背景音乐与混响",
        "初始参考音频生成要求": "从零建立该声音身份的单人纯人声干声；录音为单人独白，干净自然的近距离录音，无背景音乐、无环境音、无混响、无设备滤波，不添加其他人物声音，保留自然呼吸与真实口腔发声质感",
        "初始试听文本": "「魔石碑上的字，我早就猜到了。」\n「三年了，从十段跌回三段，像一场笑话。」\n「可我记住的，不只是这一巴掌。」\n表演要求：三句同一声音身份，逐句从平缓陈述走向压抑的不甘，语速不变，尾音逐句下沉",
    },
    "tester": {
        "声音年龄": "四十岁上下中年男声，中低声区沉稳",
        "语言": "标准自然普通话",
        "核心声音身份": "平直的中年男中音，共鸣位置居中，吐字利落公事公办，情绪起伏极小；是常年主持测验的冷淡嗓，不是高亢嘹亮的播音腔，也不能变成老迈沙哑；核心辨识特征：平直冷淡、断句规整的中年男中音",
        "发声与语言习惯": "语速平稳略慢；断句规整；句尾平收；音量中等偏平；极少语气词",
        "角色情绪表达边界": "宣读成绩时漠然平直；点名时清晰上扬一线；恭声褒奖时音阶略降、态度放软但仍克制。所有变化属于表演变化，不得改变基础声纹",
        "声音一致性约束": "所有现场对白使用同一声音身份；保持平直冷淡的中年男中音与规整断句；禁止情绪化变调、幼态化、机械音、声纹漂移、背景音乐与混响",
        "初始参考音频生成要求": "从零建立该声音身份的单人纯人声干声；录音为单人独白，干净自然的近距离录音，无背景音乐、无环境音、无混响、无设备滤波，不添加其他人物声音，保留自然呼吸与真实口腔发声质感",
        "初始试听文本": "「报名的族人，请依次到碑前来测验。」\n「成绩由我当场宣读，请大家不要喧哗。」\n「这一轮测验，到这里为止了。」\n表演要求：三句同一声音身份，逐句从例行通告走向收场宣告，语速平稳，情绪始终克制",
    },
    "crowd": {
        "声音年龄": "成年男女混杂的人群声场，以青年与中年为主，零星苍老与稚嫩声线点缀",
        "语言": "标准自然普通话",
        "核心声音身份": "多声线松散叠合的人群质感，男女声线分层，前后远近错落，没有人声独占画面；是真实嘈杂的族人议论，不是整齐合唱，也不是单一声线的独白；核心辨识特征：多声线松散叠合加真实广场距离感",
        "发声与语言习惯": "以短句、半句话和接话为主；此起彼伏；语速自然偏快；音量随远近起伏",
        "角色情绪表达边界": "嘲讽时带嗤笑与拖腔；惋惜时压低放缓；敬畏时屏息压声；羡慕时上扬热络；起哄时短促密集；各立场声线都落在同一个人群声场里，不改变整体质感",
        "声音一致性约束": "所有人群台词与人群反应声使用同一人群声音身份；保持多声线松散叠合与真实广场距离感；禁止变成单人独白、整齐合唱、机械音、声纹漂移、背景音乐与混响",
        "初始参考音频生成要求": "群体分层干声：男女多个声线分层录制后按人群远近叠合，最终作为单一稳定声音身份使用；无配乐、无环境音垫底、无混响；不添加剧情外的喊话",
        "初始试听文本": "「这成绩，啧，也就那样吧。」\n「可别这么说，人家从前风光过。」\n「风光？那都是多少年前的事喽。」\n表演要求：多个声线分层呈现，逐句从嘲讽走向接话再走向拖腔感慨，保持松散人群质感",
    },
    "xiaomei": {
        "声音年龄": "十四岁少女的清亮声区，稚气未脱",
        "语言": "标准自然普通话",
        "核心声音身份": "清亮偏甜的少女中高声区，共鸣浅、气息轻快，尾音自然上翘带娇俏感；是活泼爱俏的少女嗓，不是成熟女声，也不能变成幼声嗲音；核心辨识特征：清亮轻脆加上翘尾音的娇俏感",
        "发声与语言习惯": "语速偏快；咬字轻脆；句尾爱带小拖腔；笑意常挂在声音里；音量不大但存在感强",
        "角色情绪表达边界": "得意时音色放亮、尾音上扬；羡慕议论时轻快热络；面对萧炎时收敛成迟疑与轻叹，气息放软；内心声时音量收小、语速放缓。所有变化属于表演变化，不得改变基础声纹",
        "声音一致性约束": "所有现场对白与内心声使用同一声音身份；保持清亮少女音与轻脆咬字；禁止成熟化、幼态嗲音、机械音、声纹漂移、背景音乐与混响",
        "初始参考音频生成要求": "从零建立该声音身份的单人纯人声干声；录音为单人独白，干净自然的近距离录音，无背景音乐、无环境音、无混响、无设备滤波，不添加其他人物声音，保留自然呼吸与真实口腔发声质感",
        "初始试听文本": "「这一场，我肯定行。」\n「七段呢，姐妹们都看着呢。」\n「不过……有时候想想，也觉得有点没意思了。」\n表演要求：三句同一声音身份，逐句从得意走向热络再走向迟疑，语速前快后缓",
    },
    "xuner": {
        "声音年龄": "十四岁少女的清雅声区，稚嫩但自持",
        "语言": "标准自然普通话",
        "核心声音身份": "清冷干净的少女中声区，音色偏凉、共鸣轻，吐字柔和清晰，尾音平稳不飘；是清莲般自持的少女嗓，温起来只在尾音转暖，不是甜腻娇音，也不能变成成熟女声；核心辨识特征：清冷自持、尾音平稳的少女中声区",
        "发声与语言习惯": "语速偏缓；咬字轻柔规整；停顿从容；音量轻而稳",
        "角色情绪表达边界": "平静时近乎无波；对萧炎柔和时尾音转暖；认真鼓励时字句放稳、力度微增；羞赧时音量收小、气息变浅。所有变化属于表演变化，不得改变基础声纹",
        "声音一致性约束": "所有现场对白使用同一声音身份；保持清冷自持的少女音色与轻柔规整咬字；禁止甜腻化、成熟化、机械音、声纹漂移、背景音乐与混响",
        "初始参考音频生成要求": "从零建立该声音身份的单人纯人声干声；录音为单人独白，干净自然的近距离录音，无背景音乐、无环境音、无混响、无设备滤波，不添加其他人物声音，保留自然呼吸与真实口腔发声质感",
        "初始试听文本": "「测验的成绩，不过是数字。」\n「真正要紧的，是往后的路怎么走。」\n「这一点，薰儿从来没有怀疑过。」\n表演要求：三句同一声音身份，逐句从平静走向认真再走向坚定，语速始终偏缓",
    },
}

BASE_NEG = "Q版，巨头小身，人体畸形，多人物，多视图拼贴，重复面孔，水印"
CHAR_PROFILES = {
    "xiaoyan": {
        "性别": "男", "年龄感": "十五岁左右，少年感清晰，不成年化", "风格": STYLE,
        "外貌设定": "清秀偏俊的少年脸庞，脸型清瘦、线条柔和，眉目漆黑深邃，鼻梁挺直，唇色偏淡；眉宇间压着一层落魄后的沉郁，仍留昔日天才的轮廓底子；与同龄人靠清瘦骨相和深目可辨",
        "发型": "黑色短发略微凌乱，额前碎发自然垂落，发丝干爽无造型",
        "体型": "清瘦偏高，肩背薄，少年骨架未长开，站姿微含胸",
        "服装": "洗得发白的清灰色布袍，袖口磨损，腰间系同色布带，布鞋干净但旧",
        "情绪基调": "沉郁自嘲，落寞寡言，偶有压抑的不甘",
        "负面约束": BASE_NEG + "，成人化成熟面容，偶像油头",
    },
    "tester": {
        "性别": "男", "年龄感": "四十岁上下，成熟中年", "风格": STYLE,
        "外貌设定": "面容平平的中年男子，眼袋与法令纹自然，蓄短须，眉眼间是常年办差的淡漠；相貌自然可信，不刻意美化或丑化",
        "发型": "灰黑发束起的发髻，插一支木簪",
        "体型": "壮实偏厚，站姿端正",
        "服装": "灰褐色劲装外罩深色坎肩，腰间挂一本名册与笔墨",
        "情绪基调": "漠然公事公办，情绪起伏极小",
        "负面约束": BASE_NEG + "，年轻化，英气美化",
    },
    "xiaomei": {
        "性别": "女", "年龄感": "十四岁左右，稚气未脱", "风格": STYLE,
        "外貌设定": "圆润中带尖下颌的小脸，杏眼含笑，唇色红润，稚气未脱的小脸上蕴含淡淡妩媚；清纯与妩媚并存但并非绝色，相貌自然可信",
        "发型": "双环髻垂两条细辫，鬓边碎发自然",
        "体型": "娇小纤细，体态轻快",
        "服装": "鹅黄色衣裙，浅色绣花腰带，软底绣鞋",
        "情绪基调": "骄俏爱俏，虚荣心外露但本性不坏",
        "负面约束": BASE_NEG + "，绝色化，成人化",
    },
    "xuner": {
        "性别": "女", "年龄感": "十四岁左右，稚嫩但初具脱俗气质", "风格": STYLE,
        "外貌设定": "莹白的瓜子脸，眉如远山含黛，眼波清亮沉静，鼻梁秀挺，唇形薄而色淡；清冷淡然，已初具日后倾国倾城的底子；与萧媚靠清冷骨相和沉静眼波区分",
        "发型": "乌黑长发松松挽起，斜插一支素银簪，鬓发服帖",
        "体型": "纤秾合度，姿态挺拔如初绽青莲",
        "服装": "紫色衣裙，袖口镶黑金丝纹样，裙料垂坠有光泽，同色绣鞋",
        "情绪基调": "清冷淡然，平静自持，对萧炎柔和",
        "负面约束": BASE_NEG + "，甜腻化，成熟化",
    },
    "crowd": {
        "性别": "男女混排群像", "年龄感": "各年龄段族人混杂", "风格": STYLE,
        "外貌设定": "男女老少混排的族人人群，年龄跨度大，相貌各自普通自然，表情混杂嘲讽、好奇与惋惜；不出现重复面孔",
        "发型": "按年龄身份自然多样的束发、髻与短须",
        "体型": "高矮胖瘦自然分布",
        "服装": "萧家仆役与旁系族人的日常布衣布裙，灰蓝褐为主",
        "情绪基调": "看热闹的松散人群，情绪随事件起伏",
        "负面约束": "单一面孔重复，拼贴感，" + BASE_NEG,
    },
}

SCENE_PROFILE = {
    "风格": STYLE,
    "空间布局": "无人空镜。乌坦城萧家测验广场，白昼；广场中央立一座一人多高的漆黑测验魔石碑，碑面平整光洁；碑前留出空地，队伍通道从碑前延伸到广场后方，两侧留出走道；出口通道开在广场一侧",
    "材质陈设": "青石板地面略磨旧；碑体为整块黑曜石质感的深色石材，边缘刻简练古纹；广场边缘立数面深蓝绣金纹的家族旗；四周是萧家宅院白墙灰瓦回廊的轮廓",
    "光线机位": "白日自然光，阳光斜照，碑面反光明显；主机位视野覆盖碑前空地、队伍通道与四周人群区域，景深层次分明",
    "画面约束": "保留魔石碑、碑前空地、队伍通道与出口通道的位置关系；不引入人物或额外剧情物件",
    "负面约束": "人物，人群，路人，人脸，手，脚，人影，人物倒影，假人，多画面拼贴，四宫格，文字水印，外挂字幕",
}

def profile_prompt(p_type, p_use, profile, extra_short):
    lines = ["类型：" + p_type, "用途：" + p_use]
    lines += ["%s：%s" % (k, v) for k, v in extra_short.items()]
    for k, v in profile.items():
        lines.append(k + "：")
        lines.append(v)
    return "\n".join(lines)

def build_assets():
    assets = []
    assets.append({
        "id": "ast_plaza", "kind": "image", "role": "space", "status": "planned",
        "scene_id": "scene_plaza", "name": "萧家测验广场_白昼",
        "prompt": profile_prompt("场景资产", "场景", SCENE_PROFILE, {}),
        "asset_profile": dict(SCENE_PROFILE), "negative": SCENE_PROFILE["负面约束"],
        "depends_on": [],
    })
    ident_names = {"xiaoyan": "萧炎_测验当日布衣", "tester": "中年测验员_主持坎肩",
                   "xiaomei": "萧媚_测验当日黄裙", "xuner": "萧薰儿_紫裙",
                   "crowd": "围观人群_广场群像"}
    for cid in ["xiaoyan", "tester", "xiaomei", "xuner", "crowd"]:
        prof = dict(CHAR_PROFILES[cid])
        assets.append({
            "id": "ast_" + cid, "kind": "image", "role": "identity", "status": "planned",
            "character_id": cid, "name": ident_names[cid],
            "prompt": profile_prompt("人物资产", "形象", prof,
                                     {"性别": prof["性别"], "年龄感": prof["年龄感"], "风格": prof["风格"]}),
            "asset_profile": prof, "negative": prof["负面约束"], "depends_on": [],
        })
    voice_names = {"xiaoyan": "萧炎_主声", "tester": "测验员_主声", "crowd": "围观人群_群声",
                   "xiaomei": "萧媚_主声", "xuner": "薰儿_主声"}
    for cid in ["xiaoyan", "tester", "crowd", "xiaomei", "xuner"]:
        vp = dict(VOICES[cid])
        assets.append({
            "id": "v_" + cid, "kind": "audio", "role": "voice", "status": "planned",
            "character_id": cid, "name": voice_names[cid],
            "prompt": profile_prompt("声音资产", "声音参考", vp, {}),
            "asset_profile": vp, "depends_on": [],
        })
    return assets

CHARACTERS = [
    {"id": cid, "name": CHAR_NAMES[cid],
     "description": {"xiaoyan": "十五岁少年，三年前陨落的天才，清瘦落寞，清灰布袍",
                     "tester": "四十岁上下中年男子，主持测验，漠然公事公办",
                     "crowd": "围观测验的萧家族人人群，男女老少混杂",
                     "xiaomei": "十四岁少女，稚气未脱带淡淡妩媚，鹅黄衣裙",
                     "xuner": "十四岁紫裙少女，清冷淡然，家族重点培养的种子"}[cid],
     "voice_id": "v_" + cid,
     "voice_description": {"xiaoyan": "清薄少年中低声区，尾音下沉压抑",
                           "tester": "平直冷淡的中年男中音",
                           "crowd": "多声线松散叠合的人群声场",
                           "xiaomei": "清亮偏甜的少女中高声区",
                           "xuner": "清冷自持的少女中声区"}[cid],
     "asset_profile": CHAR_PROFILES[cid], "voice_profile": VOICES[cid]}
    for cid in CHAR_ORDER
]

SCENES = [{
    "id": "scene_plaza", "name": "萧家测验广场",
    "description": "乌坦城萧家测验广场，白昼；中央漆黑魔石碑，队伍沿广场排开，人群围在碑四周",
    "seats": {}, "asset_profile": dict(SCENE_PROFILE),
}]

# ---------------------------------------------------------------- 状态机与分镜
POS = {"crowd": "魔石碑四周", "tester": "魔石碑旁"}
STATE = {
    "xiaoyan": {"posture": "standing", "position": "魔石碑前", "seat": None, "holds": []},
    "tester": {"posture": "standing", "position": POS["tester"], "seat": None, "holds": []},
    "crowd": {"posture": "standing", "position": POS["crowd"], "seat": None, "holds": []},
    "xiaomei": {"posture": "standing", "position": "队伍中段", "seat": None, "holds": []},
    "xuner": {"posture": "standing", "position": "队伍中段", "seat": None, "holds": []},
}

def st(pos_over=None):
    out = {}
    for cid, val in STATE.items():
        item = dict(val)
        if pos_over and cid in pos_over:
            item["position"] = pos_over[cid]
        out[cid] = item
    return out

PUNCT = set("，。！？；：、\"\"''…—～·「」『』（）()!?;:,. \t")

def est_seconds(text, rate=3.8):
    pron = sum(1 for ch in text if ch not in PUNCT)
    return round(pron / rate, 1)

# 分镜规格：id, dur, participants, dialogue[(sl, start, end)], cuts, boundary
SEGS = [
    dict(id="seq-01", dur=9, parts=["xiaoyan", "tester", "crowd"],
         dlg=[("sl01", 0.2, 3.0), ("sl02", 2.8, 7.2)], cuts=[2.8, 7.2], boundary="opening"),
    dict(id="seq-02", dur=10, parts=["xiaoyan", "crowd"],
         dlg=[("sl03", 0.3, 6.4), ("sl04", 6.4, 10.0)], cuts=[6.4], boundary=19),
    dict(id="seq-03", dur=10, parts=["xiaoyan", "crowd"],
         dlg=[("sl05", 0.3, 5.2), ("sl06", 5.2, 10.0)], cuts=[5.2], boundary=19),
    dict(id="seq-04", dur=9, parts=["xiaoyan", "crowd"],
         dlg=[("sl07", 0.3, 4.7)], cuts=[4.7], boundary=19),
    dict(id="seq-05", dur=10, parts=["xiaoyan", "crowd"],
         dlg=[("sl08", 0.4, 5.4), ("sl09", 5.4, 9.4)], cuts=[5.6], boundary=19),
    dict(id="seq-06", dur=9, parts=["xiaoyan", "tester", "xiaomei", "crowd"],
         dlg=[("sl10", 4.2, 5.8)], cuts=[4.2, 5.8], boundary="event1"),
    dict(id="seq-07", dur=10, parts=["xiaomei", "tester", "crowd"],
         dlg=[("sl11", 0.5, 3.0), ("sl12", 2.8, 6.4), ("sl13", 6.8, 7.6)], cuts=[2.8, 6.4], boundary=19),
    dict(id="seq-08", dur=10, parts=["xiaomei", "crowd"],
         dlg=[("sl14", 0.3, 5.8), ("sl15", 5.8, 9.4)], cuts=[5.8], boundary=20),
    dict(id="seq-09", dur=6, parts=["xiaomei", "xiaoyan", "crowd"],
         dlg=[], cuts=[3.0], boundary=16),
    dict(id="seq-10", dur=10, parts=["xiaomei", "xiaoyan", "crowd"],
         dlg=[("sl16", 0.4, 8.4)], cuts=[], boundary=16),
    dict(id="seq-11", dur=8, parts=["xiaomei", "xiaoyan", "crowd"],
         dlg=[("sl17", 0.4, 6.4)], cuts=[6.4], boundary=18),
    dict(id="seq-12", dur=9, parts=["xuner", "tester", "crowd"],
         dlg=[("sl18", 0.3, 2.0)], cuts=[2.0, 4.5], boundary="event2"),
    dict(id="seq-13", dur=10, parts=["xuner", "crowd"],
         dlg=[("sl19", 0.3, 3.0), ("sl20", 3.5, 10.0)], cuts=[3.5], boundary=19),
    dict(id="seq-14", dur=10, parts=["xuner", "tester", "xiaomei", "crowd"],
         dlg=[("sl21", 0.3, 10.0)], cuts=[], boundary=20),
    dict(id="seq-15", dur=9, parts=["xiaoyan", "xuner", "crowd"],
         dlg=[("sl22", 0.4, 1.6)], cuts=[1.8, 5.0], boundary=19),
    dict(id="seq-16", dur=7, parts=["xiaoyan", "xuner", "crowd"],
         dlg=[("sl23", 0.6, 1.8), ("sl24", 2.3, 5.9)], cuts=[2.0, 6.0], boundary=16),
    dict(id="seq-17", dur=10, parts=["xiaoyan", "xuner", "crowd"],
         dlg=[("sl25", 0.4, 8.0)], cuts=[8.0], boundary=17),
    dict(id="seq-18", dur=10, parts=["xiaoyan", "xuner", "crowd"],
         dlg=[("sl26", 0.3, 8.6)], cuts=[8.6], boundary=20),
    dict(id="seq-19", dur=10, parts=["xiaoyan", "xuner", "crowd"],
         dlg=[("sl27", 0.3, 4.5), ("sl28", 4.5, 10.0)], cuts=[], boundary=20),
    dict(id="seq-20", dur=10, parts=["xiaoyan", "xuner", "crowd"],
         dlg=[("sl29", 0.5, 4.2)], cuts=[4.2, 8.6], boundary=20),
    dict(id="seq-21", dur=8, parts=["xiaoyan", "xuner", "crowd"],
         dlg=[], cuts=[3.0, 5.8], boundary=18),
]

# 事件（在视觉正文之外登记的可见状态变化；reason 与视觉正文句子刻意不同措辞）
EVENTS = {
    "seq-05": [(8.6, "turn_and_leave", "萧炎转身起步，离开碑前。",
                [("characters.xiaoyan.position", "魔石碑前", "队伍通道")])],
    "seq-06": [(4.0, "reach_queue_tail", "萧炎走回队伍最后一排站定。",
                [("characters.xiaoyan.position", "队伍通道", "队伍最后一排")]),
               (7.6, "xiaomei_arrive", "萧媚从人群中跑出，停到魔石碑前侧。",
                [("characters.xiaomei.position", "队伍中段", "魔石碑前侧")])],
    "seq-12": [(6.8, "xuner_arrive_stone", "萧薰儿莲步行至魔石碑前，轻触碑面。",
                [("characters.xuner.position", "队伍中段", "魔石碑前")])],
    "seq-15": [(8.4, "xuner_reach_xiaoyan", "萧薰儿行到萧炎身旁，停下脚步。",
                [("characters.xuner.position", "魔石碑前", "萧炎身旁")])],
    "seq-20": [(8.8, "xiaoyan_leave", "萧炎落寞转身，向广场外走去。",
                [("characters.xiaoyan.position", "队伍最后一排", "广场外方向通道")])],
    "seq-21": [(5.5, "xuner_catch_up", "萧薰儿快步追上，与萧炎并肩。",
                [("characters.xuner.position", "萧炎身旁", "广场出口通道")]),
               (6.5, "leave_plaza", "两人并肩走出测验广场。",
                [("characters.xiaoyan.position", "广场外方向通道", "广场出口通道")])],
}

# 段落级出口位置修正（在事件之后应用）
EXIT_POS = {
    "seq-06": {"xiaomei": "魔石碑前侧"},
    "seq-12": {"xuner": "魔石碑前"},
    "seq-15": {"xuner": "萧炎身旁"},
    "seq-20": {"xiaoyan": "广场外方向通道"},
    "seq-21": {"xiaoyan": "广场出口通道", "xuner": "广场出口通道"},
}

def build_segments():
    segs = []
    for spec in SEGS:
        sid = spec["id"]
        participants = spec["parts"]
        # ---- 引用与槽位
        refs = [{"asset_id": "ast_plaza", "role": "space"}]
        for cid in ["xiaoyan", "tester", "xiaomei", "xuner", "crowd"]:
            if cid in participants:
                refs.append({"asset_id": "ast_" + cid, "role": "identity"})
        speakers = []
        for sl, _, _ in spec["dlg"]:
            sp = VOICE_PLAN[sl][0]
            if sp and sp not in speakers:
                speakers.append(sp)
        for sp in speakers:
            refs.append({"asset_id": "v_" + sp, "role": "voice"})
        visuals = [r for r in refs if r["role"] != "voice"]
        LB, PIC = {}, {}
        for i, r in enumerate(visuals, 1):
            key = {"ast_plaza": "scene", "ast_xiaoyan": "xiaoyan", "ast_tester": "tester",
                   "ast_xiaomei": "xiaomei", "ast_xuner": "xuner", "ast_crowd": "crowd"}[r["asset_id"]]
            LB[key] = "<Subject %d>" % i
            PIC[key] = "<Picture %d>" % i
        LB["_scene_pic"] = PIC["scene"]

        # ---- 对白
        dialogue = []
        for sl, start, end in spec["dlg"]:
            speaker, kind, channel, delivery, _ = VOICE_PLAN[sl]
            entry = {"line_id": sl, "text": L[sl], "channel": channel,
                     "start": start, "end": end,
                     "delivery": delivery.rstrip("。")}
            est = est_seconds(L[sl]) if channel != "on_screen_text" else None
            if est is not None:
                window = round(end - start, 2)
                assert est <= window + 1e-9, "声音装不下：%s est=%s window=%s" % (sl, est, window)
                entry["estimated_seconds"] = est
            if channel != "on_screen_text":
                entry["speaker_id"] = speaker
                entry["voice_id"] = "v_" + speaker
            dialogue.append(entry)

        # ---- 状态与事件
        entry_state = {"characters": {cid: dict(STATE[cid]) for cid in participants},
                       "seats": {}, "props": {}}
        events = []
        for at, kind, reason, changes in EVENTS.get(sid, []):
            applied = []
            for path, frm, to in changes:
                cid, field = path.split(".")[1], path.split(".")[2]
                assert STATE[cid][field] == frm, "事件from不匹配：%s %s" % (sid, path)
                applied.append({"path": path, "from": frm, "to": to})
            events.append({"at": at, "kind": kind, "reason": reason, "changes": applied})
        for _, _, _, changes in EVENTS.get(sid, []):
            for path, _, to in changes:
                cid, field = path.split(".")[1], path.split(".")[2]
                STATE[cid][field] = to
        for cid, pos in EXIT_POS.get(sid, {}).items():
            STATE[cid]["position"] = pos
        exit_state = {"characters": {cid: dict(STATE[cid]) for cid in participants},
                      "seats": {}, "props": {}}

        visual, camera, soundscape, plan = SEGMENT_TEXT[sid](LB, PIC)
        segs.append({
            "id": sid, "scene_id": "scene_plaza", "duration": spec["dur"], "mode": "Ref2VA",
            "characters": participants, "references": refs, "depends_on": [],
            "transition": ({"kind": "new_scene", "reason": "开场即测验结果公布时刻。"}
                           if sid == "seq-01" else {"kind": "continuous"}),
            "occupancy_required": False,
            "entry_state": entry_state, "exit_state": exit_state,
            "events": events, "visible_instances": [],
            "dialogue": dialogue,
            "prompt": {"visual": visual, "camera": camera,
                       "soundscape": soundscape, "music": "无"},
            "sequence_plan": plan(spec, speakers),
        })
    return segs

def plan_fields(sid, dramatic, scope, trigger, goal, progression, turning, outcome,
                cin, opening, outgoing, cout, bundle, basis, spec, speakers):
    if spec["boundary"] == "opening":
        boundary = {"reason_code": "scene_opening"}
    elif spec["boundary"] == "event1":
        boundary = {
            "reason_code": "previous_event_completed",
            "reason_detail": "萧炎承受嘲讽并归队的事件已完整落点，萧媚测验是新的独立事件；两段合计约17秒超出项目10秒上限。",
            "merge_review": {"same_scene": True, "same_time": True, "same_goal": False,
                             "causal_continuity": True, "dialogue_continuity": True,
                             "emotional_continuity": False,
                             "merge_attempt": "尝试把归队与萧媚出场并作一段：目标不同且合计超上限，维持拆分。"},
        }
    elif spec["boundary"] == "event2":
        boundary = {
            "reason_code": "previous_event_completed",
            "reason_detail": "萧媚测验与她的心理段落已完整落点，萧薰儿测验是新的独立事件；两段合计约17秒超出项目10秒上限。",
            "merge_review": {"same_scene": True, "same_time": True, "same_goal": False,
                             "causal_continuity": True, "dialogue_continuity": True,
                             "emotional_continuity": False,
                             "merge_attempt": "尝试把萧媚收束与薰儿出场并作一段：目标不同且合计超上限，维持拆分。"},
        }
    else:
        combined = spec["boundary"]
        boundary = {
            "reason_code": "project_duration_cap",
            "reason_detail": "同一连续事件合并后约%d秒，超出项目单次生成上限10秒，须在自然节点拆分承接。" % combined,
            "combined_estimated_seconds": combined,
            "merge_review": {"same_scene": True, "same_time": True, "same_goal": True,
                             "causal_continuity": True, "dialogue_continuity": True,
                             "emotional_continuity": True,
                             "merge_attempt": "已尝试同构图调度与连续运镜整体承载：合计时长超上限，无法合并。"},
        }
    return {
        "sequence_id": sid, "dramatic_event": dramatic, "source_scope": scope,
        "trigger": trigger, "goal_or_conflict": goal, "progression": progression,
        "turning_point": turning, "outcome": outcome,
        "continuity_in": cin, "visible_opening_action": opening,
        "visible_outgoing_action": outgoing, "continuity_out": cout,
        "dialogue_bundle": bundle,
        "dialogue_line_ids": [sl for sl, _, _ in spec["dlg"]],
        "duration_basis": basis, "boundary_before": boundary,
    }

# ---------------------------------------------------------------- 逐段画面正文（视觉/机位/声场/规划）
def SEGMENT_TEXT_factory():
    T = {}

    def reg(sid, visual_fn, camera, soundscape, plan_fn):
        def wrapper(LB, PIC):
            return visual_fn(LB, PIC), camera, soundscape, lambda spec, speakers: plan_fn(spec, speakers)
        T[sid] = wrapper

    reg("seq-01",
        lambda LB, PIC: (
            "{s}为乌坦城萧家测验广场。开场是漆黑测验魔石碑的碑面大特写：粗糙的石面上亮起刺眼的白光，光里映出人人可见的五个大字。 "
            "At 00:02.800, the camera cuts to 碑旁中景：{t}——面容平淡的中年男子——垂眼看向碑上信息，语气漠然地当众宣读；{c}黑压压地围在碑的两侧。 "
            "At 00:07.200, the camera cuts to {y}的面部特写：清秀稚嫩的少年立在碑前，面无表情，唇角挂着一抹自嘲，紧握的手掌里指甲深深刺进掌心。"
        ).format(s=LB["scene"], t=LB["tester"], c=LB["crowd"], y=LB["xiaoyan"]),
        "机位：碑面特写起手，经碑旁中景收在萧炎特写，切点干净。",
        "广场上人群的低声嗡嗡作底，碑面亮起时四周骤然一静，随后议论声蠢蠢欲动。",
        lambda spec, speakers: plan_fields(
            "seq-01", "魔石碑亮出萧炎的测验结果，测验员当众公布低级评定，萧炎承受结果、指甲刺入掌心。",
            "原作第1-4行：碑面大字、测验员公布、少年反应。",
            "萧炎测验完成，碑面亮出成绩。",
            "测验员履行公布职责；萧炎直面三年垫底的结果。",
            "碑面大字亮起，测验员漠然宣读，萧炎特写指甲刺掌、自嘲苦笑。",
            "低级评定当众落定，嘲讽即将引爆。",
            "成绩公布完毕，全场注意力转向萧炎。",
            "场景起点：白昼测验广场，萧炎立于碑前，测验员在碑旁，人群围立。",
            "碑面亮起刺眼光亮与大字。",
            "萧炎攥掌刺痛、苦笑收在特写。",
            "成绩已公布，人群骚动将起，萧炎仍在碑前。",
            "碑面大字（无声画内文字）；测验员宣读成绩。",
            "宣读约2.9秒＋碑文展示约3秒＋反应收尾约3秒。", spec, speakers))

    reg("seq-02",
        lambda LB, PIC: (
            "承接碑前。{s}里，{c}带起一阵嘲讽的骚动：前景有人侧头嗤笑，中景有人抬手指向碑前，后景人群沿广场边缘层层站开；{y}像根木桩立在碑前，呼吸渐渐急促。 "
            "At 00:06.400, the camera cuts to {y}的近景：垂在身侧的手缓缓收紧，指节因用力而发白。"
        ).format(s=LB["scene"], c=LB["crowd"], y=LB["xiaoyan"]),
        "机位：人群层次中景起手，收在萧炎近景，保持碑前轴线。",
        "白日广场人声嗡嗡作底，嘲讽的哄笑压着碑前方向响起，话音落下后才骤然放大。",
        lambda spec, speakers: plan_fields(
            "seq-02", "人群第一波嘲讽砸向萧炎，他攥紧手掌承受。",
            "原作第5-8行（嘲讽前两句）。",
            "低级评定公布完毕。",
            "人群借嘲讽宣泄轻蔑；萧炎压抑承受。",
            "人群前中后景嘲讽骚动，萧炎攥拳指节发白。",
            "废物之称当众落下。",
            "第一波嘲讽落地，萧炎呼吸急促。",
            "上一段出口：成绩已公布，萧炎在碑前，人群围立。",
            "人群中响起第一句嘲讽。",
            "萧炎垂手收紧、指节发白。",
            "嘲讽仍在继续，萧炎立于碑前承受。",
            "人群群声两句（原地踏步、丢光萧家的脸）。",
            "两句群声约9.0秒＋切镜与反应余量1.0秒。", spec, speakers))

    reg("seq-03",
        lambda LB, PIC: (
            "{c}里的议论一波压着一波：近处几名族人交头接耳，稍远处有人摇头叹息，{s}的碑前被围得水泄不通。{y}垂着眼立在碑前，拳头攥得更紧。 "
            "At 00:05.200, the camera cuts to {y}的侧前方近景：少年喉结轻轻滚动，把涌上来的呼吸硬压回去。"
        ).format(c=LB["crowd"], s=LB["scene"], y=LB["xiaoyan"]),
        "机位：人群议论中景起手，落回萧炎侧前方近景。",
        "人群交头接耳的议论与衣料摩擦声持续，远处偶有嗤笑。",
        lambda spec, speakers: plan_fields(
            "seq-03", "人群第二波冷言与惋惜交替落下，萧炎把呼吸压回去。",
            "原作第8-9行（族长庇护、天才少年惋惜）。",
            "第一波嘲讽未歇。",
            "人群继续宣泄轻蔑与唏嘘；萧炎压抑承受。",
            "人群议论层层叠叠，萧炎垂眼攥拳、喉结滚动压呼吸。",
            "族长庇护之说把羞辱推到顶点。",
            "第二波议论落地，萧炎仍在碑前硬撑。",
            "上一段出口：萧炎立于碑前，人群嘲讽未散。",
            "人群中年长者冷言开口。",
            "萧炎侧前方近景压回呼吸。",
            "惋惜与猜疑交替，萧炎仍在碑前。",
            "人群群声两句（赶出家族、落魄成这样）。",
            "两句群声约8.9秒＋切镜反应余量1.1秒。", spec, speakers))

    reg("seq-04",
        lambda LB, PIC: (
            "{c}里最后一阵嗤笑落下，有人压低声音猜疑，有人摇头走开；白日的光斜照在{s}的魔石碑上。 "
            "At 00:04.700, the camera cuts to {y}的正面近景：少年缓缓抬起头来，漆黑的眸子木然扫过周围那些嘲讽的同龄人，嘴角的苦涩更重了一分。"
        ).format(c=LB["crowd"], s=LB["scene"], y=LB["xiaoyan"]),
        "机位：松散群像接萧炎正面近景，视线方向连贯。",
        "议论声渐歇，只剩广场上零星的低语与风吹衣料的轻响。",
        lambda spec, speakers: plan_fields(
            "seq-04", "人群第三波猜疑落下，萧炎抬眼扫过嘲讽者，苦涩更深。",
            "原作第9-12行（亏心事猜疑、利刺扎心、抬眼扫视）。",
            "惋惜声未落，猜疑接上。",
            "人群把陨落归咎于萧炎自身；萧炎寻找承受的支点。",
            "人群压低猜疑，萧炎缓缓抬头、漆黑眸子扫视同龄人。",
            "萧炎把嘲讽看在眼里，苦涩更深。",
            "扫视完毕，萧炎即将转入内心。",
            "上一段出口：萧炎立于碑前硬撑呼吸。",
            "人群里响起压低的猜疑。",
            "萧炎抬头扫视、嘴角苦涩更重。",
            "猜疑声渐歇，萧炎立于碑前。",
            "人群群声一句（亏心事、报应）。",
            "群声约4.2秒＋抬头扫视反应4.8秒。", spec, speakers))

    reg("seq-05",
        lambda LB, PIC: (
            "{y}的近景：他嘴唇轻轻抿紧，视线落在碑面尚未散尽的光上，胸口的起伏一点点平复。 "
            "At 00:05.600, the camera cuts to {y}的半身镜头：他把目光从碑面收回来，整个人像被抽走了力气，随后独自转身背对石碑，落寞地迈步踏进队伍旁的通道，{c}的视线若有若无地落在他背上。"
        ).format(y=LB["xiaoyan"], c=LB["crowd"]),
        "机位：近景起手，半身镜头承接转身，不摇不晃。",
        "广场人声退成很远的嗡嗡底噪，少年脚步踏在石板上的轻响清晰可辨。",
        lambda spec, speakers: plan_fields(
            "seq-05", "萧炎在内心确认嘲讽是三年前落差的讨还，随后独自转身离碑归队。",
            "原作第11-13行（利刺扎心、内心自嘲、落寞转身）。",
            "嘲讽声落在耳中如利刺。",
            "萧炎为众人的刻薄寻找解释，压下痛楚。",
            "闭唇内心声两段，收拢目光，独自转身起步。",
            "萧炎把嘲讽归因于讨还三年前的落差。",
            "萧炎转身踏上归队通道。",
            "上一段出口：萧炎抬头扫视完毕，立于碑前。",
            "萧炎抿唇，内心声响起。",
            "萧炎转身迈步踏进队伍通道。",
            "萧炎离开碑前走入队伍通道，人群视线追随。",
            "萧炎内心声两句。",
            "内心声约8.4秒＋转身动作并行收尾1.6秒。", spec, speakers))

    reg("seq-06",
        lambda LB, PIC: (
            "{s}里沿广场排开的队伍旁，{y}沿着队伍边缘安静地走回最后一排，脚步很轻。 "
            "At 00:04.200, the camera cuts to {t}的碑旁中景：中年测验员抬眼朝队伍方向点名，语气依旧平淡。 "
            "At 00:05.800, the camera cuts to 队伍中段：{m}——稚气未脱、小脸带着淡淡妩媚的少女——从{c}中快步跑出，附近的议论声明显小了下去，一双双目光锁向她。"
        ).format(s=LB["scene"], y=LB["xiaoyan"], t=LB["tester"], m=LB["xiaomei"], c=LB["crowd"]),
        "机位：跟拍归队，点名切碑旁中景，再接萧媚出场动势。",
        "队伍方向的脚步声与人群低嗡持续，点名话音落下后议论声明显变小。",
        lambda spec, speakers: plan_fields(
            "seq-06", "萧炎孤单归队，测验员点名萧媚，少女从人群中跑出聚焦全场。",
            "原作第13-15行（归队、点名、萧媚出场）。",
            "萧炎离开碑前，测验进程继续。",
            "测验按名册推进；萧媚登场成为新的焦点。",
            "萧炎走回队尾，测验员点名，萧媚跑出、议论声变小。",
            "萧媚出场接过全场视线。",
            "萧媚停在魔石碑前，测验继续。",
            "上一段出口：萧炎走入队伍通道。",
            "萧炎沿队伍边缘走回最后一排。",
            "萧媚跑到碑前站定。",
            "萧炎立于队尾，萧媚在碑前候测，测验员在碑旁。",
            "测验员点名一句。",
            "点名约1.3秒＋归队行走约4秒＋萧媚跑出约3秒与衔接余量。", spec, speakers))

    reg("seq-07",
        lambda LB, PIC: (
            "{m}快步停在漆黑的魔石碑前，小手轻车熟路地按上碑面，缓缓闭上眼睛；片刻后碑面亮起光。 "
            "At 00:02.800, the camera cuts to {t}的碑旁中景：测验员看向碑上信息，漠然地当众宣读。 "
            "At 00:06.400, the camera cuts to {m}的近景：少女脸颊扬起得意的笑容，脆生生地应了一声，{c}里响起一片压低的惊叹。"
        ).format(m=LB["xiaomei"], t=LB["tester"], c=LB["crowd"]),
        "机位：触碑近景、宣读中景与欢呼近景三段干净切换。",
        "人群安静下来的屏息感，碑面亮起时一圈轻微的吸气声，随后是低低的惊叹。",
        lambda spec, speakers: plan_fields(
            "seq-07", "萧媚触碑测验，七段高级成绩公布，她得意应声。",
            "原作第14-21行（触碑、碑面亮光、宣读、欢呼）。",
            "萧媚出场聚拢全场视线。",
            "萧媚争取一张漂亮的成绩单。",
            "触碑闭眼，碑面亮起七段大字，测验员宣读，萧媚扬声欢呼。",
            "七段高级当众落定。",
            "萧媚得意笑容扬起，人群惊叹将起。",
            "上一段出口：萧媚停在碑前候测。",
            "萧媚按碑闭眼。",
            "萧媚脆声欢呼、笑容得意。",
            "萧媚立于碑前带着得意笑容，人群惊叹未散。",
            "碑面大字（无声画内文字）；测验员宣读；萧媚欢呼。",
            "宣读约2.9秒＋欢呼0.4秒＋触碑与反应约6.7秒。", spec, speakers))

    reg("seq-08",
        lambda LB, PIC: (
            "{c}里的羡慕声接连响起：近处几名族人啧啧称赞，稍远处有人朝碑前张望，{s}的碑前围得里三层外三层。 "
            "At 00:05.800, the camera cuts to {m}的近景：少女下巴微微扬起，笑容更盛，与身旁的姐妹们笑作一团。"
        ).format(c=LB["crowd"], s=LB["scene"], m=LB["xiaomei"]),
        "机位：人群反应中景起手，收在萧媚近景。",
        "羡慕的赞叹与议论层层叠叠，广场白日的嘈杂人声作底。",
        lambda spec, speakers: plan_fields(
            "seq-08", "人群羡慕追捧萧媚，她虚荣心得到满足、笑容更盛。",
            "原作第22-24行（羡慕声、种子级人物、虚荣满足）。",
            "七段高级成绩落定。",
            "人群向新焦点献上艳羡；萧媚享受注视。",
            "人群热络夸赞接连响起，萧媚扬颌与姐妹笑作一团。",
            "种子级人物的评语坐实萧媚的地位。",
            "萧媚心满意足，视线即将被队尾牵走。",
            "上一段出口：萧媚立于碑前带着得意笑容。",
            "人群里响起热络夸赞。",
            "萧媚扬颌笑得更盛。",
            "萧媚在碑前侧与姐妹同站，人群赞叹未散。",
            "人群群声两句（三年成斗者、种子级人物）。",
            "两句群声约8.5秒＋切镜反应余量1.5秒。", spec, speakers))

    reg("seq-09",
        lambda LB, PIC: (
            "{s}的碑前，{m}正与身旁几个姐妹笑谈着，视线忽然透过人群，停在了人群外那道孤单的身影上——{y}独自站在队尾，与周围格格不入。 "
            "At 00:03.000, the camera cuts to {m}的近景：少女皱起浅眉，思虑片刻后打消了走过去的念头，莫名地轻轻叹了口气。"
        ).format(s=LB["scene"], m=LB["xiaomei"], y=LB["xiaoyan"]),
        "机位：碑前中景接萧媚近景，视线从姐妹们转向队尾，不越轴。",
        "近处姐妹们的低笑声与人群嗡嗡声持续，萧媚的轻叹清晰可辨。",
        lambda spec, speakers: plan_fields(
            "seq-09", "萧媚笑谈中视线被队尾的萧炎牵住，思虑后打消过去念头，轻叹。",
            "原作第25-26行（视线停住、打消念头）。",
            "羡慕声未散，萧媚目光扫过全场。",
            "萧媚衡量与萧炎之间已隔开的阶层。",
            "笑谈中断，视线停住，皱眉思虑后收回，轻叹。",
            "萧媚默默确认两人已不在同一阶层。",
            "萧媚收回视线，转入内心回忆。",
            "上一段出口：萧媚在碑前侧与姐妹同站。",
            "萧媚笑谈中视线忽然停住。",
            "萧媚皱眉打消念头、轻叹。",
            "萧媚立在碑前侧，目光落回眼前。",
            "无对白。",
            "无对白；视线牵引与皱眉轻叹的连续表演约6秒。", spec, speakers))

    reg("seq-10",
        lambda LB, PIC: (
            "{m}的近景特写：她的目光仍落在队尾方向，唇瓣轻轻抿住，没有口型；景深尽头，{y}孤单的身影虚化在{c}的边缘。她眼神微微失焦，像穿过眼前的人群看回了三年前。"
        ).format(m=LB["xiaomei"], y=LB["xiaoyan"], c=LB["crowd"]),
        "机位：面部特写固定，景深尽头虚化队尾。",
        "人群声压成很远的底噪，只剩萧媚轻微的呼吸声。",
        lambda spec, speakers: plan_fields(
            "seq-10", "萧媚内心回放三年前那个十岁九段、百年内最年轻的斗者天才。",
            "原作第27-28行（回忆转为知情者内心声）。",
            "萧媚收回视线时轻叹未落。",
            "萧媚追忆当年那个意气风发的少年。",
            "闭唇内心声回放十岁九段、十一岁凝聚气旋、百年内最年轻斗者的往事。",
            "当年天才的高度被明确立起。",
            "回忆落到巅峰定格，陨落的事实即将接上。",
            "上一段出口：萧媚立在碑前侧，目光落回眼前。",
            "萧媚眼神失焦，内心声响起。",
            "萧媚特写维持失焦余韵。",
            "萧媚仍立在碑前侧，回忆未尽。",
            "萧媚内心声一句。",
            "内心声约7.9秒＋失焦余韵2.1秒。", spec, speakers))

    reg("seq-11",
        lambda LB, PIC: (
            "承接{m}的近景：她眼底的光暗了暗，睫毛轻轻颤了一下。 "
            "At 00:06.400, the camera cuts to {m}的中景：少女收回望向队尾{y}方向的视线，神色复杂地站回碑前一侧，{c}的喧闹声重新涌回耳边。"
        ).format(m=LB["xiaomei"], y=LB["xiaoyan"], c=LB["crowd"]),
        "机位：特写承接后缓收回中景，视线随她落回碑前侧。",
        "人群喧闹声重新涌近，衣料与脚步的轻响穿插其间。",
        lambda spec, speakers: plan_fields(
            "seq-11", "萧媚内心确认天才一夜陨落的事实，收回视线。",
            "原作第29-31行（气旋化为乌有、不如普通人）。",
            "回忆在巅峰处中断。",
            "萧媚消化天才陨落的事实。",
            "闭唇内心声确认气旋尽失、跌得连普通人都不如，随后收回视线。",
            "天才陨落的落差被坐实。",
            "萧媚回到眼前，测验继续。",
            "上一段出口：萧媚特写维持失焦余韵。",
            "萧媚睫毛轻颤，内心声承接。",
            "萧媚收回视线站回碑前侧。",
            "萧媚立在碑前侧，人群喧闹恢复。",
            "萧媚内心声一句。",
            "内心声约5.8秒＋收势动作2.2秒。", spec, speakers))

    reg("seq-12",
        lambda LB, PIC: (
            "{t}的碑旁中景：中年测验员翻开名册，扬声点下一个名字。 "
            "At 00:02.000, the camera cuts to {c}的大全景：喧闹的人群忽然安静下来，所有视线豁然转向同一处——{s}的人群里，一位身着紫色衣裙的少女淡雅站立，平静的稚嫩俏脸未因注目改变分毫。 "
            "At 00:04.500, the camera cuts to {x}的跟拍中景：紫裙少女莲步微移，行到魔石碑前，镶着黑金丝的紫袖滑落而下，露出一截雪白皓腕，轻轻按上碑面。"
        ).format(t=LB["tester"], c=LB["crowd"], s=LB["scene"], x=LB["xuner"]),
        "机位：碑旁中景起手，接人群大全景，再跟拍薰儿走向石碑。",
        "喧闹的人群忽然安静，只剩衣料摩擦与莲步踏地的轻响。",
        lambda spec, speakers: plan_fields(
            "seq-12", "测验员点名萧薰儿，全场骤静，紫裙少女淡雅上前轻触石碑。",
            "原作第33-39行（点名、人群安静、紫裙少女、触碑）。",
            "萧媚段落收束，测验继续。",
            "萧薰儿登场应测。",
            "点名，人群骤静视线转移，紫裙少女淡雅上前、紫袖滑落轻触石碑。",
            "全场的期待从热闹转向静默。",
            "薰儿按上碑面，成绩即将揭晓。",
            "上一段出口：萧媚立在碑前侧，人群喧闹恢复。",
            "测验员扬声点名。",
            "薰儿轻按碑面站定。",
            "薰儿立于碑前按碑，人群屏息，测验员在碑旁。",
            "测验员点名一句。",
            "点名约1.6秒＋人群骤静与上前触碑约7.4秒。", spec, speakers))

    reg("seq-13",
        lambda LB, PIC: (
            "{x}按在碑面上的手微微沉静，漆黑的碑面上，刺眼的光芒再次绽放，静立的人群屏住了呼吸。 "
            "At 00:03.500, the camera cuts to {c}的中近景层次：寂静过后，近处几名少年不由自主地咽了咽唾沫，中景有人交换着敬畏的眼神，后景人群朝碑前围拢了半步。"
        ).format(x=LB["xuner"], c=LB["crowd"]),
        "机位：碑面光芒特写转人群层次中近景，保持碑前轴线。",
        "全场寂静一瞬后，咽唾沫与压低的敬畏议论陆续响起，人群围拢的脚步声轻而齐。",
        lambda spec, speakers: plan_fields(
            "seq-13", "碑面亮出九段成绩，全场寂静后敬畏议论压低响起。",
            "原作第40-43行（光芒绽放、寂静、敬畏议论）。",
            "薰儿按碑候测。",
            "全场等待萧薰儿的成绩。",
            "碑面刺眼光芒绽放九段大字，寂静一瞬，敬畏议论压低响起。",
            "九段成绩压住全场。",
            "敬畏议论中，褒奖即将到来。",
            "上一段出口：薰儿立于碑前按碑，人群屏息。",
            "碑面光芒绽放。",
            "人群咽唾沫、交换敬畏眼神。",
            "薰儿立于碑前，人群敬畏围拢。",
            "碑面大字（无声画内文字）；人群敬畏一句。",
            "碑文展示约3秒＋敬畏议论约6.3秒＋寂静余量。", spec, speakers))

    reg("seq-14",
        lambda LB, PIC: (
            "单镜从{x}的侧后方取景：前景里，{t}漠然的脸庞上露出一丝罕见的笑意，朝紫裙少女略微恭声开口；背景虚化处，{c}层层围拢，人群中的{m}皱着浅眉盯着碑前的紫裙少女，脸颊上闪过一抹嫉妒；{x}平静立着听完，小脸未因夸奖出现喜悦。"
        ).format(x=LB["xuner"], t=LB["tester"], c=LB["crowd"], m=LB["xiaomei"]),
        "机位：单镜纵深调度，前景测验员、背景萧媚，焦点在前景。",
        "广场屏息般的安静作底，测验员的话音清晰，远处人群偶有低呼。",
        lambda spec, speakers: plan_fields(
            "seq-14", "测验员罕见露出笑意恭声褒奖薰儿，人群中的萧媚嫉妒注视。",
            "原作第44-47行（斗之气规则由褒奖句承载、恭声褒奖、萧媚嫉妒）。",
            "九段成绩落定，全场敬畏。",
            "测验员向家族种子致意；萧媚在暗处较劲。",
            "测验员恭声褒奖半年后凝聚气旋、十四岁成斗者、百年内第二人，萧媚在背景嫉妒注视。",
            "第二人的评语把薰儿与陨落的萧炎并置。",
            "褒奖落定，薰儿即将回身离碑。",
            "上一段出口：薰儿立于碑前，人群敬畏围拢。",
            "测验员露出罕见笑意开口褒奖。",
            "薰儿平静听完，萧媚嫉妒注视收在背景。",
            "薰儿立于碑前被褒奖完毕，人群炽热注目。",
            "测验员恭声褒奖一句。",
            "褒奖约9.5秒＋纵深调度并行反应0.5秒。", spec, speakers))

    reg("seq-15",
        lambda LB, PIC: (
            "{x}在碑前微微点了点头，淡淡道谢，平静的小脸没有丝毫喜悦。 "
            "At 00:01.800, the camera cuts to {x}的转身中景：她安静地回转过身，在众人炽热的注目中，缓缓朝人群最后面走去，{c}的视线一路追随。 "
            "At 00:05.000, the camera cuts to 队尾方向：{y}独自立在{s}的队伍最后，孤独的背影近乎与世隔绝，{x}的身影渐渐走近。"
        ).format(x=LB["xuner"], y=LB["xiaoyan"], c=LB["crowd"], s=LB["scene"]),
        "机位：碑前近景起手，转身中景跟移，最后落在队尾方向。",
        "人群炽热的低呼与议论追随而行，石板上莲步轻响，队尾方向安静。",
        lambda spec, speakers: plan_fields(
            "seq-15", "薰儿平静道谢后回身，穿过炽热注目走向队尾的萧炎。",
            "原作第48行（道谢、回身、行向队尾）。",
            "褒奖落定。",
            "薰儿不受褒奖牵动，径直走向她在意的人。",
            "淡淡道谢，回身穿过注目走向队尾，萧炎孤独背影渐近。",
            "薰儿的选择与全场的目光方向相反。",
            "薰儿行至萧炎身旁。",
            "上一段出口：薰儿立于碑前被褒奖完毕。",
            "薰儿点头淡淡道谢。",
            "薰儿身影渐渐走近队尾。",
            "薰儿行至萧炎身旁停步，人群视线追随。",
            "萧薰儿道谢一句。",
            "道谢约0.5秒＋回身行走与注目约8.5秒。", spec, speakers))

    reg("seq-16",
        lambda LB, PIC: (
            "{x}在{y}身旁顿下脚步，恭恭敬敬地弯了弯腰，清雅的俏脸上露出笑容，柔声唤他。 "
            "At 00:02.000, the camera cuts to {y}的近景：少年望着面前这颗家族最璀璨的明珠，唇角泛起苦涩，缓缓开口。 "
            "At 00:06.000, the camera cuts to {x}的中景：少女微微一顿，笑意敛去，神情认真起来，{c}在他们身后远远围观。"
        ).format(x=LB["xuner"], y=LB["xiaoyan"], c=LB["crowd"]),
        "机位：薰儿行礼中景接萧炎近景，反打方向固定。",
        "队尾一带明显安静，远处广场人声作底，衣料随弯腰轻动。",
        lambda spec, speakers: plan_fields(
            "seq-16", "薰儿行礼唤萧炎哥哥，萧炎苦涩反问自己是否还有资格。",
            "原作第49-50行（行礼、清雅笑容、苦涩反问）。",
            "薰儿行至萧炎身旁。",
            "薰儿维持对萧炎的尊敬；萧炎自认已不配。",
            "薰儿顿步弯腰柔声呼唤，萧炎苦涩反问资格，薰儿敛笑认真起来。",
            "萧炎的反问把两人的落差摆上台面。",
            "薰儿转入认真，鼓励即将出口。",
            "上一段出口：薰儿行至萧炎身旁停步。",
            "薰儿顿步弯腰柔声呼唤。",
            "萧炎苦涩反问完毕。",
            "薰儿立在萧炎身旁神情转认真，萧炎望着她。",
            "萧薰儿轻唤一句；萧炎苦涩反问一句。",
            "轻唤约1.1秒＋反问约3.4秒＋行礼与反应约2.5秒。", spec, speakers))

    reg("seq-17",
        lambda LB, PIC: (
            "{x}的中近景：少女微笑着柔声开口，略微稚嫩的嗓音放得很暖，一字一句说得认真。 "
            "At 00:08.000, the camera cuts to {y}的近景：少年闻言眉梢微动，自嘲的笑意浮上嘴角，别过脸去。"
        ).format(x=LB["xuner"], y=LB["xiaoyan"]),
        "机位：薰儿中近景长拍，尾段切萧炎近景。",
        "广场远处人声嗡嗡作底，两人近处的呼吸与衣料轻响可辨。",
        lambda spec, speakers: plan_fields(
            "seq-17", "薰儿以萧炎当年的话温言相勉：放下拿起，提放自如，是自在人。",
            "原作第51行（原句核心保留）。",
            "萧炎反问资格，薰儿转入认真。",
            "薰儿用他自己说过的话给他支点。",
            "薰儿柔声引用当年的话，萧炎闻言自嘲笑意浮上、别过脸去。",
            "他自己的话被原样送回给他。",
            "自嘲即将出口。",
            "上一段出口：薰儿神情转认真，萧炎望着她。",
            "薰儿柔声开口引用。",
            "萧炎别过脸、自嘲笑意浮上。",
            "薰儿立于萧炎身旁，萧炎别脸未答。",
            "萧薰儿勉励一句。",
            "勉励约7.4秒＋反应切镜2.0秒。", spec, speakers))

    reg("seq-18",
        lambda LB, PIC: (
            "{y}的中近景：少年意兴阑珊地摇了摇头，自嘲的笑意还没散尽，缓缓开口，声音里没有起伏。 "
            "At 00:08.600, the camera cuts to {x}的近景：少女纤细的眉毛微微皱起，认真地看着他，{c}的哄闹声在远处低了下去。"
        ).format(y=LB["xiaoyan"], x=LB["xuner"], c=LB["crowd"]),
        "机位：萧炎中近景长拍，尾段反打薰儿近景。",
        "远处人群哄闹声压低，近处只有两人之间的安静与轻风。",
        lambda spec, speakers: plan_fields(
            "seq-18", "萧炎自嘲：只会说而已，这世界本就不属于我。",
            "原作第52行（精炼保留核心）。",
            "薰儿的话音刚落。",
            "萧炎推开递到手边的安慰。",
            "萧炎摇头自嘲如今模样、断言世界本不属于他，薰儿皱眉认真注视。",
            "萧炎把自我放逐说出口。",
            "薰儿的信任即将压上。",
            "上一段出口：萧炎别过脸、自嘲笑意浮上。",
            "萧炎摇头缓缓开口。",
            "萧炎自嘲说罢，薰儿皱眉注视。",
            "薰儿立于萧炎身旁眉头微皱，萧炎意兴阑珊。",
            "萧炎自嘲一句。",
            "自嘲约8.2秒＋反应切镜1.4秒。", spec, speakers))

    reg("seq-19",
        lambda LB, PIC: (
            "{x}的近景：少女神情认真，柔声而坚定地开口，说到后半句时目光亮了起来，始终落在{y}脸上。"
        ).format(x=LB["xuner"], y=LB["xiaoyan"]),
        "机位：薰儿近景单镜到底，焦点稳定。",
        "广场人声退成远景嗡嗡，少女柔声清晰，衣料随动作轻响。",
        lambda spec, speakers: plan_fields(
            "seq-19", "薰儿认真表达信任：不知原委仍相信他会重新站起来、取回荣耀与尊严。",
            "原作第53行前半（信任表白）。",
            "萧炎自我放逐的话音刚落。",
            "薰儿把信任直接放到萧炎面前。",
            "薰儿坦诚不知原委，仍断言他会重新站起来、取回荣耀与尊严。",
            "无条件的信任被说出。",
            "更私人的坦白即将出口。",
            "上一段出口：薰儿立于萧炎身旁眉头微皱。",
            "薰儿神情认真柔声开口。",
            "薰儿目光发亮说完整句。",
            "薰儿立于萧炎身旁，话音未散。",
            "萧薰儿信任表白两句（不知情仍相信；重新站起来取回荣耀尊严）。",
            "两句合计约9.4秒，占满单次上限，自然节点承接。", spec, speakers))

    reg("seq-20",
        lambda LB, PIC: (
            "{x}的近景：少女话音微顿，白皙的俏脸头一次浮起淡淡的绯红，声音放得很轻。 "
            "At 00:04.200, the camera cuts to {y}的近景：少年尴尬地笑了一声，别开视线，没有再说什么。 "
            "At 00:08.600, the camera cuts to {s}的中景：少年落寞地转过身，背对{x}朝广场外缓缓迈步，{c}让开一条通道。"
        ).format(x=LB["xuner"], y=LB["xiaoyan"], s=LB["scene"], c=LB["crowd"]),
        "机位：薰儿近景、萧炎近景与转身中景三段递进。",
        "近处安静，远处人群低嗡，少年转身时衣料与脚步声轻响。",
        lambda spec, speakers: plan_fields(
            "seq-20", "薰儿绯红坦言当年的萧炎很吸引人；萧炎尴尬一笑，落寞转身离开。",
            "原作第53-54行（绯红坦率、尴尬一笑、落寞转身）。",
            "薰儿的信任表白话音未散。",
            "薰儿说出压在心底的私话；萧炎无力承接。",
            "薰儿俏脸绯红坦言，萧炎尴尬一笑别开视线，随后落寞转身朝广场外迈步。",
            "坦白没有换来停留。",
            "萧炎起步离开，薰儿留在原地。",
            "上一段出口：薰儿话音未散立于萧炎身旁。",
            "薰儿俏脸绯红、声音放轻。",
            "萧炎落寞转身朝广场外迈步。",
            "萧炎走向广场外通道，薰儿立在原地，人群让开通道。",
            "萧薰儿绯红坦言一句。",
            "坦言约3.4秒＋尴尬反应与转身动作6.6秒。", spec, speakers))

    reg("seq-21",
        lambda LB, PIC: (
            "{x}站在原地，望着那道恍如与世隔绝的孤独背影，踌躇了片刻。 "
            "At 00:03.000, the camera cuts to {x}的动势中景：身后{c}里响起一阵压低的起哄声，她抿了抿唇，提起裙摆快步追了上去。 "
            "At 00:05.800, the camera cuts to {s}出口通道的全景：{x}追上{y}，与少年并肩而行，两个身影一同走出测验广场。"
        ).format(x=LB["xuner"], y=LB["xiaoyan"], c=LB["crowd"], s=LB["scene"]),
        "机位：原地中景起动，跟拍追上，收在出口通道全景。",
        "人群里压低的起哄声骤起又落，快步追上的脚步声与并肩后的轻缓步声。",
        lambda spec, speakers: plan_fields(
            "seq-21", "薰儿在起哄声中快步追上，与萧炎并肩走出广场。",
            "原作第55行（踌躇、嫉妒起哄、并肩而行）。",
            "萧炎起步离开，薰儿留在原地。",
            "薰儿在众人起哄的注视下选择追上去。",
            "薰儿踌躇片刻，起哄声响起，她提裙快步追上，与萧炎并肩走出广场。",
            "两人并肩离场，距离被她自己迈了过去。",
            "两人并肩走出测验广场。",
            "上一段出口：萧炎走向广场外通道，薰儿立在原地。",
            "薰儿原地踌躇、望着背影。",
            "薰儿追上并与萧炎并肩走出广场。",
            "两人并肩行在广场出口通道，人群留在广场。",
            "无对白。",
            "无对白；踌躇、追上与并肩三段动作约8秒。", spec, speakers))

    return T

SEGMENT_TEXT = SEGMENT_TEXT_factory()

# ---------------------------------------------------------------- 主流程
def main():
    BASE.mkdir(parents=True, exist_ok=True)
    # 1. 母版备份（保留原字节）
    shutil.copyfile(NOVEL, MASTER)

    # 2. 制作稿快照
    text, records = build_script_text()
    SCRIPT_TXT.write_bytes(text.encode("utf-8"))  # 按字节写入，避免 Windows 换行转换破坏切片偏移
    raw = SCRIPT_TXT.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    source_text = raw.decode("utf-8")
    for sl, (start, end) in records.items():
        assert source_text[start:end] == L[sl], "切片不匹配：%s" % sl
    print("制作稿切片校验通过：%d 条" % len(records))

    # 3. source_lines
    source_lines = []
    for sl, (start, end) in records.items():
        speaker, kind, channel, _, carrier = VOICE_PLAN[sl]
        entry = {"id": sl, "start": start, "end": end, "text": L[sl], "kind": kind}
        if channel == "on_screen_text":
            entry.update({"audible": False, "speaker_id": None, "carrier": carrier})
        else:
            entry.update({"audible": True, "speaker_id": speaker})
        source_lines.append(entry)

    project = {
        "schema_version": 1,
        "project_id": "yuluo-tiancai-c1-20261215",
        "name": "陨落的天才_第1章",
        "revision": 0,
        "source": {"path": SCRIPT_TXT.name, "sha256": sha},
        "settings": {
            "generation_min_seconds": 4,
            "generation_max_seconds": 10,
            "supported_modes": ["Ref2VA"],
            "platform_verified": False,
            "aspect_ratio": "16:9",
            "video_model": "MiniMax H3",
            "speaker_scope": "project",
            "style_words": STYLE,
            "adaptation_level": "performance",
            "creation_mode": "adaptation",
            "novel_master": MASTER.name,
        },
        "characters": CHARACTERS,
        "scenes": SCENES,
        "assets": build_assets(),
        "source_lines": source_lines,
        "segments": build_segments(),
        "outputs": [],
        "change_log": [],
    }
    PROJECT_JSON.write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding="utf-8")
    print("项目已写出：%s（%d 段，%d 条原文切片，%d 张资产卡）"
          % (PROJECT_JSON.name, len(project["segments"]), len(source_lines), len(project["assets"])))

    # 4. 导出
    import os
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    result = subprocess.run(
        [sys.executable, str(SKILL_SCRIPTS / "canvas_bundle.py"), "export",
         str(PROJECT_JSON), "-o", str(EXPORT_TXT)],
        capture_output=True, text=True, encoding="utf-8", env=env)
    print(result.stdout.strip())
    if result.stderr.strip():
        print("STDERR:", result.stderr.strip(), file=sys.stderr)
    return result.returncode

if __name__ == "__main__":
    raise SystemExit(main())
