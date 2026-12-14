# 第三轮修复说明：中文原生 H3 与连续 Sequence 质量

## 决策边界

- 六字段正文继续使用中文；字段名、Ref2VA 引用槽位、声音身份编号、镜头锚点和项目约定枚举保留原样。
- 不把 MiniMax 官方英文指南中的示例语言误写成“模型只支持英文”或“中文提示词禁止使用”。
- 中文提示词是本项目的创作与交付约束。模型在具体提示词上的表现仍需以真实生成结果验证，不宣称官方对中文六字段质量作出保证。
- BeefTV 的 `@素材名称` 仍属于平台素材绑定契约，不宣称它是 MiniMax 官方 Ref2VA 语法。
- 一个 Sequence 仍对应一次 H3 生成；Shot / Beat 不拆成独立生成任务。

## 官方资料与本项目解释

1. MiniMax H3 官方仓库及提示指南：
   - https://github.com/MiniMax-AI/MiniMax-H3
   - https://github.com/MiniMax-AI/MiniMax-H3/blob/main/.agents/skills/h3-prompt-writing/references/ref-en.txt
   - https://github.com/MiniMax-AI/MiniMax-H3/blob/main/.agents/skills/h3-prompt-writing/references/base-en.txt

   英文 Ref2VA 指南可作为六字段职责、引用标签、镜头组织和声音字段区分的参考；它的英文示例不自动构成对中文提示词的禁令。

2. MiniMax H3 官方发布说明：
   - https://www.minimax.io/news/minimax-h3-open-source

   发布资料介绍了 H3 的多模态参考能力与语言/音频能力。应将“支持中文交互/音频”与“官方是否逐项保证中文六字段提示质量”分开陈述。

## 本轮代码行为

### 摘要

`summary` 使用 `sequence_plan.dramatic_event` 描述本段实际发生的事件，不再使用“本次为一个连续戏剧事件的单次生成”作为通用摘要。

### 素材保留分析

`retention_analysis` 按引用逐项生成。在对应的 `segments[i]` 对象内，可通过：

```json
{
  "reference_retention": {
    "asset-id": {
      "status": "partially_preserved",
      "rationale": "保留人物身份与面部特征，本段服装按剧情更换。"
    }
  }
}
```

指定该 Sequence 内的素材级关系。视觉引用允许 `fully_preserved`、`partially_preserved`、`attribute_transfer`、`weak_reference`；音频引用允许 `fully_copy`、`partially_copy`、`reference`、`weak_reference`。

### 播放顺序与对白

新项目优先提供 `segments[].prompt.h3_detailed_description`，以完整中文正文编排 Shot、动作、环境声落点与对白。导出器不会在此路径下把对白再次追加到所有镜头之后，并校验：
- 每条原对白原文且只出现一次；
- H3 `<d>` 台词抽取结果与项目台词数组逐项完全一致，因此顺序颠倒、重复或漏句均会失败；
- 每句对白具有正确的稳定说话人编号；
- 每位说话人有对应的声音资产引用。

旧项目仍保留兼容回退路径；该回退路径不能证明对白与动作已经正确交错。新生成项目不得依赖该回退路径作为高质量成片提示词。

### 声音字段空值

- `overall_soundscape` 只有在项目明确设置 `prompt.complete_silence=true` 时才输出 `N/A`；该状态不能同时存在环境声、对白、音频资产引用或非空配乐。 
- `non_diegetic_music` 没有非叙事配乐时输出 `N/A`。
- `N/A` 不是未知或待补占位。

### Sequence 规划门禁

导出器新增一致性检查：
- 相邻 Sequence 的 `dramatic_event` 不能完全重复；
- `previous_event_completed` 不能同时声称目标相同且因果连续；
- 相邻边界的 `merge_attempt` 不得重复模板化；
- 合并尝试必须有具体内容，项目时长边界还须说明尝试过的调度/内部切镜及失败原因；
- 项目自定义时长上限不得冒充 H3 平台实测上限。

这些是机械防退化检查，不等于自动理解完整剧情。语义判断仍需结合台本和实际生成视频复核。

## 未被本轮宣称解决的事项

- 尚未证明 BeefTV 实际导入器能解析每个项目的 `@素材名称`。
- 尚未证明 H3 生成视频在跨 Sequence 的人物、服装、位置和动作上连续。
- 未将中文提示词的效果宣称为已通过真实生成 A/B 测试。
- 用户 `tests/` 下的原始测试产物保持只读，不由导出器或本轮修复改写。
