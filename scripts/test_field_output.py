"""Asset cards keep a single template and protect authored project details."""
import copy
import unittest

from asset_prompt_frame import character_fields, character_prompt
from h3_full_reference import prepare_project
import canvas_assets as cb


class FieldOutputTest(unittest.TestCase):
    def cards(self, project):
        return '\n'.join(cb._asset_block(project, cb.build_numbering(project, {}), []))

    def test_concrete_profile(self):
        person = {'id': 'hero', 'name': '测试人物', 'age': 28, 'gender': '男', 'asset_profile': {
            '外貌设定': '窄长脸、弯眉、鼻梁挺直', '发型': '黑色露额短发',
            '服装': '灰色衬衫和黑裤', '体型': '正常成人体型'}}
        profile = character_fields(person, face_hint='宽方脸')
        self.assertEqual(profile['外貌设定'], '窄长脸、弯眉、鼻梁挺直')
        self.assertIn('服装：\n灰色衬衫和黑裤', character_prompt(person))

    def test_identity_card_exact_template(self):
        project = {'characters': [{'id': 'waiter', 'name': '服务员'}], 'assets': [{
            'id': 'portrait', 'role': 'identity', 'kind': 'image', 'character_id': 'waiter',
            'name': '服务员_欢乐饭店', 'asset_profile': {
                '性别': '女', '年龄感': '符合该角色', '风格': '具体风格',
                '外貌设定': '面容清晰；五官自然。', '发型': '低盘发。', '体型': '匀称。',
                '服装': '饭店制服。', '情绪基调': '礼貌。', '负面约束': '多人拼贴。'}}]}
        output = self.cards(project)
        self.assertEqual(output.split('## ', 1)[1].strip(), """C1_服务员_欢乐饭店

- 资产编号：C1
- 资产名称：C1_服务员_欢乐饭店
- 用途：角色参考
- 建议画幅：2:3

类型：人物资产
用途：形象
性别：女
年龄感：符合该角色
风格：具体风格
外貌设定：
面容清晰；
五官自然。
发型：
低盘发。
体型：
匀称。
服装：
饭店制服。
情绪基调：
礼貌。
负面约束：
多人拼贴。""")

    def test_scene_and_voice_fields(self):
        project = {'characters': [{'id': 'c', 'name': '人物'}], 'assets': [
            {'id': 'p', 'role': 'identity', 'kind': 'image', 'character_id': 'c', 'name': '人物'},
            {'id': 's', 'role': 'space', 'kind': 'image', 'name': '客房', 'asset_profile': {
                '风格': '写实风格', '空间布局': '东侧窗户；西侧木门。', '材质陈设': '木桌。',
                '光线机位': '窗侧光。', '画面约束': '无人空镜。', '负面约束': '人群。'}},
            {'id': 'v', 'role': 'voice', 'kind': 'audio', 'character_id': 'c', 'name': '人物_声音参考',
             'asset_profile': {'声音年龄': '二十岁。', '语言': '标准自然普通话',
                               '核心声音身份': '自然中音，稳定可辨识。', '发声与语言习惯': '语速平缓。',
                               '角色情绪表达边界': '情绪变化不改基础声纹。', '声音一致性约束': '全项目同一声纹。',
                               '初始参考音频生成要求': '干声。', '初始试听文本': '你好。'}}]}
        text = self.cards(project)
        scene = text.split('## SC1_', 1)[1].split('## V1_', 1)[0]
        voice = text.split('## V1_', 1)[1]
        self.assertIn('- 用途：场景参考\n- 建议画幅：16:9', scene)
        self.assertIn('类型：场景资产\n用途：场景\n风格：写实风格', scene)
        self.assertIn('空间布局：\n东侧窗户；\n西侧木门。', scene)
        self.assertIn('声音身份：S1\n对应人物：C1_人物', voice)
        for label in ('一、核心声音身份（不可随意改变）', '二、发声与语言习惯', '三、角色情绪表达边界',
                      '四、声音一致性约束', '五、初始参考音频生成要求', '六、初始试听文本'):
            self.assertIn('\n' + label + '：\n', voice)
        self.assertNotIn('建议画幅', voice)
        self.assertEqual(text.count('你好。'), 1)
        self.assertNotIn('\n\n', voice.split('类型：声音资产', 1)[1].strip())

    def test_confirmed_prompt_preserved(self):
        project = {'characters': [{'id': 'c', 'name': '人物'}], 'assets': [{
            'id': 'p', 'kind': 'image', 'role': 'identity', 'character_id': 'c',
            'status': 'accepted', 'prompt': '独特灰白卷发、深色眼睛与蓝色工作服。',
            'asset_profile': {'外貌设定': '不能覆盖已确认内容'}}]}
        original = copy.deepcopy(project)
        prepared = prepare_project(project)
        text = self.cards(prepared)
        self.assertEqual(project, original)
        self.assertEqual(prepared['assets'][0]['prompt'], original['assets'][0]['prompt'])
        self.assertIn('外貌设定：\n独特灰白卷发、深色眼睛与蓝色工作服。', text)
        self.assertNotIn('不能覆盖已确认内容', text)

    def test_authored_fields_keep_wording(self):
        body = '类型：人物资产\n用途：形象\n性别：女\n年龄感：中年\n\n风格：水彩\n\n外貌设定：\n圆脸；细眉。\n\n发型：\n银色卷发。'
        project = {'characters': [{'id': 'c', 'name': '人物'}], 'assets': [{
            'id': 'p', 'kind': 'image', 'role': 'identity', 'character_id': 'c',
            'status': 'accepted', 'prompt': body}]}
        text = self.cards(project)
        self.assertIn('性别：女\n年龄感：中年', text)
        self.assertIn('外貌设定：\n圆脸；\n细眉。', text)
        self.assertEqual(text.count('银色卷发。'), 1)

    def test_new_character_uses_own_description(self):
        project = {'characters': [{'id': 'c', 'name': '新人物', 'description': '少年，红发，圆脸'}],
                   'segments': [{'id': 'one', 'characters': ['c'], 'entry_state': {'characters': {
                       'c': {'posture': 'standing'}}}, 'dialogue': []}]}
        prepared = prepare_project(project)
        card = next(item for item in prepared['assets'] if item['role'] == 'identity')
        self.assertIn('少年，红发，圆脸', card['asset_profile']['外貌设定'])
        self.assertNotIn('主图构图', card['asset_profile'])


if __name__ == '__main__':
    unittest.main()
