#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Protect the authored H3 soundscape contract from noisy default crowd beds."""
import unittest
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
H3_GUIDE = (BASE / "references" / "h3-ref-cn.txt").read_text(encoding="utf-8")
SOUND_GUIDE = (BASE / "references" / "short-drama-speech-and-sound.md").read_text(encoding="utf-8")
ASSET_CONTRACT = (BASE / "references" / "h3-full-reference-asset-contract.md").read_text(encoding="utf-8")
CINEMATIC_GUIDE = (BASE / "references" / "cinematic-single-generation.md").read_text(encoding="utf-8")
SKILL = (BASE / "SKILL.md").read_text(encoding="utf-8")


class SoundscapeContractTest(unittest.TestCase):
    def test_h3_guide_no_longer_teaches_continuous_murmur_plus_laughter(self):
        self.assertNotIn("话音落下前人群只有低低的嗡声，随后议论与哄笑骤起", H3_GUIDE)
        self.assertIn("对白后确有群体反应的示例", H3_GUIDE)
        self.assertIn("不叠加哄笑、惊呼或持续人群嗡声", H3_GUIDE)

    def test_sound_guide_defines_quiet_default_and_dialogue_priority(self):
        self.assertIn("默认不推导群声", SOUND_GUIDE)
        self.assertIn("对白优先", SOUND_GUIDE)
        self.assertIn("群体反应只选必要的一种", SOUND_GUIDE)
        self.assertIn("G 群像资产只锁定视觉身份", SOUND_GUIDE)

    def test_visual_group_does_not_automatically_trigger_audio(self):
        self.assertIn("群像视觉资产不代表群体必须发声", ASSET_CONTRACT)
        self.assertIn("只有剧本/项目明确登记可听的群体声音事件时", ASSET_CONTRACT)
        self.assertIn("视觉反应与声音反应分开决定", CINEMATIC_GUIDE)
        self.assertIn("群像 G 资产只代表可见集体", SKILL)

    def test_silent_visual_state_must_not_conflict_with_continuous_crowd_talk(self):
        self.assertIn("安静、屏息、等待、凝视等画面状态", H3_GUIDE)
        self.assertIn("持续可辨认的人群交谈", H3_GUIDE)
        self.assertIn("屏息、等待或凝视", SOUND_GUIDE)


if __name__ == "__main__":
    unittest.main()
