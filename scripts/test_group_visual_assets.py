#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Regression tests for first-class collective/group visual assets."""

import copy
import json
import unittest
from pathlib import Path

import canvas_assets as support
import h3_full_reference as full
import studio_contract

BASE = Path(__file__).resolve().parents[1]
EXAMPLE_DIR = BASE / "assets" / "project-example"


class GroupVisualAssetTests(unittest.TestCase):
    def setUp(self):
        self.original = json.loads(
            (EXAMPLE_DIR / "project.json").read_text(encoding="utf-8")
        )

    def _project_with_visible_group(self):
        project = copy.deepcopy(self.original)
        group = {
            "id": "crowd",
            "name": "围观族人",
            "entity_type": "group",
            "gender": "男女混合人群",
            "description": "萧家测验广场上围观测验的族中子弟与族人；男女、年龄和身份层次不同，作为一个群体出现，不合并成单人。",
            "voice_id": "crowd-voice",
            "voice_description": "多名男女族人的独立声线自然错落叠合，具有真实人群的高低参差与先后错落；不是单人独白或整齐合唱。",
        }
        project["characters"].append(group)

        segment = project["segments"][0]
        segment["characters"].append("crowd")
        segment["visible_instances"].append({
            "instance_id": "visible-crowd-ensemble",
            "character_id": "crowd",
            "representation": "group",
        })
        for boundary in ("entry_state", "exit_state"):
            state = segment[boundary]
            state["characters"]["crowd"] = {
                "posture": "standing in loose clusters",
                "position": "广场两侧与队伍后方的环形围观区域",
                "seat": None,
                "holds": [],
            }
        return project

    def test_visible_group_generates_g_asset_and_explicit_segment_reference(self):
        prepared = full.prepare_project(self._project_with_visible_group())
        groups = [
            asset for asset in prepared["assets"]
            if asset.get("role") == "group" and asset.get("character_id") == "crowd"
        ]
        self.assertEqual(len(groups), 1)
        group_asset = groups[0]
        self.assertEqual(group_asset["kind"], "image")
        self.assertEqual(group_asset["status"], "planned")
        self.assertIn("个体辨识", group_asset["asset_profile"])
        self.assertIn("前景", group_asset["asset_profile"]["构图与景深"])
        self.assertIn("重复面孔", group_asset["asset_profile"]["负面约束"])
        self.assertIn("不得把", group_asset["prompt"]) if "不得把" in group_asset["prompt"] else self.assertIn("同脸复制", group_asset["prompt"])

        references = prepared["segments"][0]["references"]
        self.assertTrue(any(
            item.get("role") == "group" and item.get("asset_id") == group_asset["id"]
            for item in references
        ))
        resolved = full._get_references(prepared, prepared["segments"][0])
        self.assertTrue(any(item["id"] == group_asset["id"] for item in resolved))

        numbering = support.build_numbering(prepared, {})
        self.assertEqual(numbering["asset_numbering"][group_asset["id"]], "G1")
        cards = "\n".join(support._asset_block(prepared, numbering, []))
        self.assertIn("G1_围观族人_群像", cards)
        self.assertIn("- 用途：群像参考", cards)
        self.assertIn("- 建议画幅：16:9", cards)
        self.assertIn("个体辨识：", cards)
        self.assertIn("构图与景深：", cards)

    def test_group_reference_is_compiled_as_visual_subject_not_person_portrait(self):
        prepared = full.prepare_project(self._project_with_visible_group())
        numbering = support.build_numbering(prepared, {})
        rendered = full.render_full(prepared, numbering)
        self.assertIn("G1_围观族人_群像", rendered)
        self.assertIn("群体视觉身份", rendered)
        self.assertIn("群像参考", rendered)
        self.assertIn("前景重点成员", rendered)
        self.assertEqual(
            full.structural_check(rendered, prepared, numbering),
            (len(prepared["segments"]), len(prepared["assets"])),
        )

    def test_contract_requires_matching_group_reference_for_visible_group(self):
        prepared = full.prepare_project(self._project_with_visible_group())
        valid = studio_contract.validate(prepared, EXAMPLE_DIR, ready=False)
        group_codes = {
            "group_kind", "group_owner", "group_owner_type", "identity_group",
            "reference_group", "instance_group_type", "instance_group_representation",
            "group_reference_missing",
        }
        valid_group_errors = {
            issue["code"] for issue in valid["errors"] if issue["code"] in group_codes
        }
        self.assertEqual(valid_group_errors, set())

        broken = copy.deepcopy(prepared)
        broken["segments"][0]["references"] = [
            item for item in broken["segments"][0]["references"]
            if item.get("role") != "group"
        ]
        invalid = studio_contract.validate(broken, EXAMPLE_DIR, ready=False)
        invalid_codes = {issue["code"] for issue in invalid["errors"]}
        self.assertIn("group_reference_missing", invalid_codes)

    def test_group_voice_prompt_requires_layered_multi_voice_recording(self):
        group = self._project_with_visible_group()["characters"][-1]
        prompt = full._voice_prompt(group, "人都到齐了么？快看，测验开始了。")
        self.assertIn("独立群体声音资产", prompt)
        self.assertIn("分层干声", prompt)
        self.assertIn("不是单人独白", prompt)
        self.assertIn("不是整齐齐声合唱", prompt)
        self.assertIn("不得把不同独立露脸角色的台词都伪装成群声", prompt)

    def test_auto_created_group_voice_has_layered_audition_and_reference(self):
        project = self._project_with_visible_group()
        segment = project["segments"][0]
        segment["dialogue"].append({
            "line_id": "crowd-test-line",
            "text": "大家都看见了！",
            "channel": "diegetic",
            "start": 6.5,
            "end": 7.5,
            "delivery": "多人中有一人率先喊出，周围人声随即附和",
            "estimated_seconds": 1.0,
            "voice_id": "crowd-voice",
            "speaker_id": "crowd",
        })
        prepared = full.prepare_project(project)
        voices = [
            asset for asset in prepared["assets"]
            if asset.get("role") == "voice" and asset.get("character_id") == "crowd"
        ]
        self.assertEqual(len(voices), 1)
        voice = voices[0]
        self.assertIn("群体分层干声", voice["asset_profile"]["初始参考音频生成要求"])
        self.assertIn("不使用单人独白模板", voice["asset_profile"]["初始参考音频生成要求"])
        self.assertGreaterEqual(voice["asset_profile"]["初始试听文本"].count("\n"), 2)
        resolved = full._get_references(prepared, segment)
        self.assertTrue(any(asset["id"] == voice["id"] for asset in resolved))


if __name__ == "__main__":
    unittest.main()
