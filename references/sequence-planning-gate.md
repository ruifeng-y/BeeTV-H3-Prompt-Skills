# Sequence 规划门禁（第二轮修复）

本文件把连续场景式生成从“写在规则里的原则”变成生成前必须完成的规划步骤。它解决的不是段数少不少，而是 **segments 是否真的代表完整、可连续表演的戏剧事件**。

本协议优先于任何按台词、台本编号、source_lines 或镜头数量拆分的旧习惯；与 [连续场景式生成契约](continuous-sequence-generation.md) 配套使用。保留真人电影风格、MiniMax H3 每个 Sequence 单次生成、六字段顺序及 BeefTV `@素材名称` 绑定。

## 1. 先区分四种内容单位

- **台本场次**：地点、时段和持续戏剧情境的组织单位。
- **戏剧事件**：由触发、目标/压力、行动发展、变化及结果组成的完整事件。
- **Beat**：戏剧事件内部的动作、对白、反应、信息揭示或情绪变化。
- **Sequence**：一次 H3 任务承载的连续表演单元；可以包含多个 Beat、多个说话人和多个 Shot。

台本中的编号条目、自然段、对白行、source_lines 条目、角色轮次，默认都只是源材料定位或 Beat，不是 Sequence 编号。**禁止将台本第 N 条直接转换成第 N 个 segment；禁止先按对白行切段再把相邻段合并包装成 Sequence。**

## 2. 必须按顺序完成的内部规划

以下规划在一次创作流程中内部完成，不要求用户逐步审批，也不把规划表塞进 H3 六字段正文。

### A. 建立 Scene Continuity Sheet

每个 Scene 只建立一份连续性基准：地点/时段、空间锚点、轴线、人物起始位置、造型、持物、光线，以及已经发生且影响后续的事实。

### B. 识别完整戏剧事件

从完整场次读取所有台词和动作，按因果关系组织事件。每个事件至少回答：

1. 什么触发了这段行动？
2. 人物此刻要做什么，或承受什么冲突/压力？
3. 行动、对白和反应如何连续发展？
4. 哪个信息、行动或情绪发生了实质变化？
5. 事件以什么结果或自然交接结束？

一句话说不清“这一段连续发生了什么变化”，就还没有识别出 Sequence。

### C. 形成候选 Sequence Map

每个候选 Sequence 在内部规划中记录：

| 字段 | 必须说明 |
|---|---|
| `sequence_id` | 稳定的内部 ID；不得复用台本行号冒充 |
| `scene_id` | 所属连续场景 |
| `dramatic_event` | 一句话写清触发 → 连续行动/冲突 → 变化/结果 |
| `source_scope` | 覆盖的台本事件/段落范围；允许包含多条对白及多个说话人 |
| `continuity_in` | 开始前已成立的状态 |
| `visible_opening_action` | 视频开始后观众实际看到的第一个有效动作/对白/变化 |
| `dramatic_progression` | 按播放顺序排列的 Beat；不得把每个 Beat 自动变成 segment |
| `turning_point` | 本段发生的关键变化；没有明显转折时写明持续动作如何推进 |
| `visible_outgoing_action` | 结尾自然交给下一段的动作/对白/反应 |
| `continuity_out` | 本段结束后成立、供后续继承的状态 |
| `dialogue_bundle` | 本 Sequence 包含的全部台词，保留来源顺序、说话人和渠道 |
| `dialogue_line_ids` | 字符串数组，必须与本段 `dialogue[].line_id` 完全一致且顺序相同；无台词时为空数组 |
| `duration_budget` | 对白自然时长 + 不可并行动作/反应 + 必要切镜预算；注明估算依据 |
| `boundary_before` | 与前一候选 Sequence 的逐项合并审查及不合并理由；首个 Sequence 标记为场景起点 |

### D. 对每一对相邻候选 Sequence 做合并审查

逐对检查，不得抽查或只写一句笼统的“已审查”：

- 是否同地点、同一连续时间？
- 是否仍服务于同一目标、冲突或人物行动？
- 前一段动作是否自然引出后一段？
- 后一段对白是否回应前一段的台词、动作或信息？
- 人物情绪是否仍处于同一发展弧线？
- 能否通过同一构图、前中后景调度、连续运镜或 Sequence 内部切镜自然完成？

若属于同一连续事件，且时长可承载，**必须合并**。换说话人、换台词、群众插话、人物反应、视线变化、景别变化、镜头切换都不是独立拆分理由。

只有以下边界允许保留为两个 Sequence：

1. 真实地点跳跃；
2. 真实时间跳跃；
3. 前一戏剧事件已经完成，后一独立目标/事件才开始；
4. 完整事件超过本项目明确设置的单次时长上限，且在自然语意/动作节点无法整体承载；
5. 有证据的 H3 平台单次生成能力边界。

每个不合并的边界必须记录 `reason_code`、具体事实、被尝试过的合并方式，以及为什么无法合并。`reason_code` 仅允许：`scene_opening`、`time_jump`、`location_jump`、`previous_event_completed`、`project_duration_cap`、`verified_platform_limit`。不得用“台词结束”“换人说话”“需要反应镜头”“方便生成”“节奏更好”作为理由。

非首个 Sequence 的 `boundary_before` 必须包含 `reason_detail` 和 `merge_review`。`merge_review` 必须逐项填写布尔值 `same_scene`、`same_time`、`same_goal`、`causal_continuity`、`dialogue_continuity`、`emotional_continuity`，并以 `merge_attempt` 记录尝试过的合并方式。`project_duration_cap` 还必须填写 `combined_estimated_seconds`，且严格大于项目 `settings.generation_max_seconds`；`verified_platform_limit` 必须有 `settings.platform_verified=true` 和 `platform_evidence`。首个 Sequence 的 `boundary_before.reason_code` 固定为 `scene_opening`。

**项目约定上限与平台实测能力必须分开：**例如项目设置 10 秒上限，只能记为 `project_duration_cap`，不能写成“H3 平台最多 10 秒”。只有真实平台测试证据才能记为 `verified_platform_limit`。如果超出项目上限，应按自然戏剧节点拆分，不得逐句拆分。

### E. Sequence 定稿后才设计 Shot / Beat

在每个 Sequence 内安排连续动作、多人对白、反应和必要切镜。优先考虑同构图调度、视线引导、连续运镜、前中后景关系；只有新视点/新信息值得切镜时才增加 Shot。

Shot 数量不决定 Sequence 数量。一个 Sequence 可只有一个 Shot，也可有多个 Shot；Shot 不独立生成、不后期拼接。

### F. 从 Sequence Map 派生项目数据

完成规划和相邻合并审查后，才建立 `segments[]`：

- 每个 Sequence 恰好生成一个 segment。
- 一个 segment 可包含多条 `dialogue[]`、多个 `events[]`、多个说话人及多个 Shot/Beat。
- `source_lines[]` 只用于原文来源、对白完整性与声音归属，不得作为切段驱动器。
- 不得为了让台词条目各自拥有时间窗而先拆 segment；先分配 Sequence 时长，再给内部台词安排不重叠、自然的时间窗。
- 相邻 segment 的 `transition`、`entry_state`、`exit_state` 必须与 Sequence Map 一致。

### `sequence_plan` 持久化结构

每个 `segments[]` 都必须保存同名 `sequence_plan` 对象，字段名与上文 Sequence Map 一致。以下为边界对象示例（仅示意字段，不是可复制的剧情事实）：

```json
{
  "sequence_id": "seq-002",
  "dramatic_event": "完整事件的一句话描述",
  "source_scope": "所覆盖的台本事件范围",
  "trigger": "触发本段行动的事实",
  "goal_or_conflict": "人物目标或冲突",
  "progression": "按顺序概述连续Beat",
  "turning_point": "关键变化",
  "outcome": "本段结果",
  "continuity_in": "开始前已成立的状态",
  "visible_opening_action": "视频开始后第一个可见动作",
  "visible_outgoing_action": "自然交给后段的动作",
  "continuity_out": "结束后成立的状态",
  "dialogue_bundle": "包含的对白、说话人及顺序",
  "dialogue_line_ids": ["source-line-id-1", "source-line-id-2"],
  "duration_basis": "对白/动作/反应时长预算及估算依据",
  "boundary_before": {
    "reason_code": "project_duration_cap",
    "reason_detail": "合并后超过项目上限的具体事实",
    "combined_estimated_seconds": 14,
    "merge_review": {
      "same_scene": true,
      "same_time": true,
      "same_goal": true,
      "causal_continuity": true,
      "dialogue_continuity": true,
      "emotional_continuity": true,
      "merge_attempt": "尝试过的同构图/连续运镜/内部切镜方案及失败原因"
    }
  }
}
```

导出器只验证结构化规划证据，不会替模型判断戏剧意义是否正确；语义仍须由完整场景和源台本审查。相邻 Sequence 的 `dramatic_event` 不得完全重复；`previous_event_completed` 不得同时声称目标相同且因果连续。`project_duration_cap` 的 `merge_attempt` 必须写明实际尝试的构图/调度/内部切镜方案及失败原因，不能用重复模板填充。结构字段齐全也不代表自动证明合并决定正确。

## 3. 防止“看起来减少了段数，实际仍按台词切段”

以下情况均判定规划失败，必须回到 Sequence Map 重做：

- 一个连续对话场景中，每次说话人轮换就新建 segment；
- 同一群体嘲讽/议论事件被拆成“甲说一句、乙说一句、丙说一句”多个 segment；
- 一个动作的起势、执行、结果和角色反应被拆成多个 segment；
- 只有一条对白的 segment 连续出现，且没有真实事件边界或时长边界依据；
- 每个 segment 的 `dramatic_event` 只是“某人说出某句台词”或“某人做一个反应”；
- 声称做过相邻合并审查，却没有逐边界的具体审查结果和拆分理由。

单句对白或单一动作可以构成 Sequence，但必须由完整戏剧事件确实在此完成来证明，不能仅因它短、容易生成或在台本中独立编号就成立。

## 4. 本章测试的特别防误用规则

《陨落的天才》当前测试台本只有一个连续的萧家测验广场场景。台本中的 22 条编号动作是场景内事件/Beat 的来源索引，不是 22 个 Sequence，也不应机械映射成 21 个 Sequence。

规划时至少要整体审视以下连续戏剧过程，而不是逐对白切分：

- 萧炎测验结果公布、承受广场嘲讽并回到队尾；
- 萧媚测验、成绩公布及她对萧炎的态度变化；
- 萧薰儿测验、众人反应、测验员褒奖；
- 萧薰儿走向萧炎后发生的完整双人情感交流，直到两人离开广场。

这些是**需要整体评估的事件范围，不是预设必须各自成为一个 Sequence**。项目 10 秒上限、对白自然时长和真实动作预算可能要求在事件内部拆分；每个拆分都必须落在自然节点并通过相邻合并审查。不得为了遵循上述四个分组而强行合并，也不得把每句台词拆开。

## 5. 正式导出门禁

正式可导入 TXT 必须由项目 JSON 经仓库导出器生成：

```bash
python scripts/canvas_bundle.py export 项目.json -o 完整资产与H3分镜.txt
```

不得绕过项目数据，直接让模型手写另一份“看起来像六字段”的最终 TXT。原因是手写路径会绕过项目级对白来源、声音身份、资产映射、Shot 切点和结构校验。若当前环境无法执行导出器，必须明确报告导出受阻，不得把未经编译的文本称为正式导入稿。

导出后保留对应的项目 JSON（及其侧车编号文件）作为唯一数据源，以便审查 segment 的来源、对白集合、Sequence 边界和资产绑定。测试时不得只留下 TXT 而删除项目 JSON；没有项目 JSON，只能审查呈现结果，不能确认模型如何构造 `segments[]`。

最终 TXT 仍只包含原定六字段和 `@素材名称` 资产引用，不增加 Sequence Map、规划清单或审批说明到 H3 正文。
