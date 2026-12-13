# 内部时间表与按需检查

复杂多镜头任务可建立临时 plan.json，用于单次生成内的时间与引用编排；不是每个用户任务都需交付此文件。

默认一次完成时间与引用编排。只有用户明确要求质检、复核或检查时，才运行 `validate_plan.py` 或其他独立检查；具体修订直接修改指定项，不因此全篇复检。

这份时间表只覆盖单次生成内部的数字检查。已明确要求的检查涉及原文覆盖、真实素材文件、跨段座位与持物状态、成片返工时，改用 [项目协作与验证](project-collaboration.md) 的 `studio_project.py`，不能把本脚本通过当作这些检查已经完成。

```json
{
  "duration_seconds": 8,
  "references": [{"id": "Picture1", "role": "first-frame"}],
  "shots": [
    {"id": 1, "start": 0, "end": 4, "action": "她推开房门。", "camera": "固定中景。", "audio": "门把手转动与脚步。", "entry_state": "门外；门关着。", "exit_state": "门口；门已开。", "references": ["Picture1"]},
    {"id": 2, "start": 4, "end": 8, "action": "她进门并带上门。", "camera": "室内全景。", "audio": "脚步与关门声。", "entry_state": "门口；门已开。", "exit_state": "室内；门关着。", "references": []}
  ]
}
```

内部 ID `Picture1` 编译成实际 H3 标签 `<Picture 1>`。所有引用必须对应已提供素材，不能只因示例有 Picture1 就虚构它。

编排时保持相邻区间连续，第一镜从 0 开始，最后结束时间等于 duration_seconds，镜头序号从 1 连续，引用必须已声明且实际使用。按上述检查授权运行 `python scripts/validate_plan.py <plan.json>` 时，返回 0 为数字与引用检查通过，1 为规划不符合约定，2 为输入或解析失败。

脚本不检查模型时长范围、单段项目上限、语音完成时间、语意衔接或画面质量，不能由本脚本通过推定这些项目也已通过；仅在明确要求的相应范围内检查，未检查时如实说明。全片多段生成应各建独立时间表，不能用一个长时间表掩盖单次生成过长。
