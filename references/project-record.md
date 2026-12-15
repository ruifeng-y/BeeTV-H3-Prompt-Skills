# 项目记录字段字典

与 `scripts/studio_contract.py`、`studio_project.py`、`studio_media.py` 及 `canvas_bundle.py` 对齐。以下是本地记录约定和校验边界，不是生成平台的 API schema。未标注可选的计划字段应显式填写；空列表与空状态允许，但不能省略其必需结构。

按[交付与项目记录](../SKILL.md#交付与项目记录)使用本字典：需要相应项目记录时才读取字段，不把字段说明变成普通出稿的逐项审查流程。独立 `validate`、`check`、媒体观察与验收只在用户明确要求相应检查时执行；保存和导出函数已有的内置结构保护继续生效，未审素材不标成已接受。

这是确认稿进入制作后的记录。小说改编第一阶段的独立场次、原文去向和局部修订使用 [剧本场次记录](screenplay-record.md)，不为本文件的 `segments` 要求建立占位镜头。表演改编包对新改编草稿的默认路由不改变生产 CLI 的 `locked` 缺省；确认稿的实际文字与渠道始终锁定，权限元数据不能给下游重新改编授权。

## 顶层及设置

| 字段 | 类型及约束 |
|---|---|
| `schema_version` | 整数 `1`，布尔值不算整数。 |
| `project_id` | 非空字符串。 |
| `revision` | 非负整数；初始化为 `0`，后续由工具递增。 |
| `source` | `{path, sha256}`；真实确认制作稿快照路径、该文件原始字节的 64 位十六进制 SHA-256。原创与改编均使用该制作稿；改编小说母版另存，不能用其哈希给改写稿背书。相对路径按项目 JSON 所在目录解析。 |
| `settings` | 见下表；`init` 仅建立不完整草稿，不表示配置已核实。 |
| `characters`、`assets`、`source_lines`、`segments` | 对象列表；各列表内 `id` 必须是唯一非空字符串。`segments` 至少一项，其他可以为空。 |
| `scenes`、`props` | 可选对象列表；建议显式建立。若提供，片段使用的场景、道具 ID 必须在相应表中。场景可选 `name` 作为画布资产卡的显示名。 |
| `outputs` | 工具维护的实际媒体记录列表，初始 `[]`；见后文。 |
| `change_log` | 工具维护的修改记录：`revision`、`reason`、`previous_hash`、`invalidated_outputs`、`utc`。保存时的项目快照另存至同级 `<项目名>.history`。 |

| `settings` 字段 | 类型及含义 |
|---|---|
| `generation_min_seconds`、`generation_max_seconds` | 有限正数，最小值 ≤ 最大值；每段 `duration` 必须在闭区间内。草稿可填写明确标注待核实的项目假设；ready 前必须依据本项目约束及实际平台核实结果更新。工具没有默认上下限，其他项目、示例或模型名称不能证明本项目平台支持的范围。 |
| `supported_modes` | 数组 `["Ref2VA"]`，对应 H3 全参考制作。草稿可记录待核实的接收端状态；ready 前必须核实实际平台支持。 |
| `platform_verified` | 布尔值；草稿可为 `false`，`--ready` 要求 `true`。该声明不替代真实平台核实。 |
| `aspect_ratio` | 非空字符串，按用户或项目画幅填写。 |
| `video_model` | 固定 H3，`init` 写入 `MiniMax H3`。校验接受同模型的 `H3` / `MiniMax H3` / `MiniMax-H3` 名称（忽略大小写及多余空白），拒绝其他视频模型。模型名称不证明当前接口、全参考模式和时长可用。 |
| `image_model` | 可选字符串；省略、`null` 或空字符串表示未指定，不为项目验证或 H3 ready 强行选择生图模型。`init --image-model` 可记录本次手动指定，未给时留空。按主入口规则复用同项目配置或在实际生图时选择并如实记录；仅交付提示词或使用现有图片不需要先补型号。此字段不提供生图接口，H3 ready 仍核实际消费素材及平台。 |
| `character_prompt_template` | 可选元数据；例如 `krea2` 表示用户选用包内 KREA2 人物提示词规范，未指定的新项目用通用结构。与实际 `image_model` 分开，当前校验器不执行模板或校验此字段语义，也不能用它证明图像已生成。 |
| `creation_mode` | 可选来源记录；填写时仅接受 `original` / `adaptation`。`init --creation-mode` 按明确任务来源记录，未给不写入且不猜来源。不是创作授权、阶段状态或原创性证明，不改变源文逐字、素材、时长及其他生产校验。 |
| `adaptation_level` | 可选元数据，约定 `locked` / `performance` / `structural`；`init --adaptation-level` 记录已有原作改编授权，缺省 locked。原创第一阶段按创作简报开发，不受此防改写等级限制；原创确认稿进入制作默认 locked。所有确认稿的镜头制作均不得借权限记录自行改写，修稿须按已有授权更新相应版本。当前 schema 不自动判文学忠实度；此字段不能代替用户授权。 |
| 创作依据/改编对应路径 | 可在 `settings` 中登记依据位置作为元数据：原创为用户简报、设定与剧本版本；改编为真实母版和对应记录。没有自动文学比对能力，不称额外字段已受 schema 语义校验；不为原创伪造小说章节或偏移。 |
| `speaker_scope` | 固定为 `project`，同一声音主人跨段使用同一 S 编号。省略时使用项目范围；稳定身份由角色 `id`、`voice_id` 与侧车中的声音编号映射共同记录。 |
| `duration_tolerance_seconds` | 媒体审核可选设置，默认 `0.25`；有限非负数。 |
| `duration_mismatch_policy` | 媒体审核可选，默认 `error`；取值 `error` / `warning`。 |
| `review_not_applicable_checks` | 可选字符串数组，默认 `["continuity", "performance"]`。控制这两项能否有理由地不适用；不能绕过有角色时的身份检查或有口播时的对白检查。允许填写四个检查名称，但身份、对白仍受专门条件约束。 |
| `transcript_comparison` | 可选，默认 `literal`；另一值 `ignore_punctuation` 忽略 Unicode 标点及空白。只比较提交的转写文字，不分析音轨。 |

## 原文范围与台词

本节的“原文”指当前生产项目的确认制作 `source`，原创和改编采用同样精确切片纪律。原创另存创作简报、设定与剧本决策；不存在小说母版时不创建虚假母版或原文映射。改编的小说母版单独保留原字节，经授权的对白、删并及数字读法另有来源对应，制作快照不能覆盖小说。两类项目都不能通过更换快照掩盖对已锁定原句/渠道的删改。阶段一只需正常剧本文档与适用的依据记录，确认后才建立这里要求至少一个片段的完整生产项目。

`init` 将原文 `read_bytes()` 原样保存为同级 `.source.txt`。项目 JSON 的读取用 `utf-8-sig`；**原文校验实际用 `source_bytes.decode("utf-8")`**，并保留原始字节哈希。计算原文索引应使用同样读法：

```python
raw = source_path.read_bytes()
source_text = raw.decode("utf-8")
assert source_text[start:end] == line_text
```

`start` / `end` 是 Python 字符串的 **Unicode 代码点偏移**，左闭右开，不是字节位置、UTF-16 单元或视频秒数。若文件有 BOM，开头 U+FEFF 占一个代码点；CRLF 占两个代码点；组合字符分别计数。不要先 `strip()`、改标点、归一化换行或用默认 `read_text()` 的换行转换结果计算范围，也不要对原文改用 `utf-8-sig` 去掉 BOM 后再计算。

| `source_lines[]` 字段 | 类型及约束 |
|---|---|
| `id` | 唯一非空字符串。 |
| `start`、`end` | 整数，`0 ≤ start < end ≤ len(source_text)`；不同声明范围不得重叠。 |
| `text` | 必须逐字等于上述原文切片，包括标点和空白。 |
| `kind` | `spoken` / `message` / `narration` / `inner` / `system`。这是内容分类，不自动决定发声渠道。 |
| `audible` | 布尔值；是否计划让该原文单元作为声音出现。 |
| `speaker_id` | 有声单元必须指向已声明角色。无声书面单元填写 `null`，不参与声音映射。 |
| `language` | 可选语言描述字符串；导出器省略时使用 `Chinese`，实际语言应按原文填写。 |

`source_lines` **只声明本项目选定的原文范围**。程序验证已声明范围及台词安排，不自动找出整篇原文所有对白，也不证明未声明内容没有遗漏。每个 `audible=true` 单元必须在所有片段中恰好出现一次音频渠道，且按原文顺序排列；同一单元同时显示为屏幕文字时，仍须单独安排那一次音频。不能通过将台词错误标为不可听来声称完整保留。

长句跨生成任务时，将制作源文索引为不重叠的连续子串，保留字句及标点，每个内容单元只引用一次；不让两段重复整句，也不删除尾句凑时长。改编后的源文还须与小说对应记录人工核对；原创核对确认剧本与已定设定，不凭空索取小说。

## 角色、场景、道具、资产

`props` 是内部状态登记，不等于独立道具资产卡；用户未要求时不输出道具卡。角色同一肉身/阶段换装通常复用角色与声音 ID，通过造型资产区分；不把服装变化自动建成新声音主人。

| 对象 | 字段及约束 |
|---|---|
| `characters[]` | 必填 `id`、`name`、`description`、`voice_id`，均非空字符串；`voice_id` 是稳定逻辑声音身份，不证明已获得声音素材。可选 `entity_type` 为 `individual` 或 `group`；集体角色必须填 `group`。可选 `voice_description` 供导出描述声音；省略时导出使用一般自然说话声描述。可选 `portrait_asset_id` 仅指向个人角色所属、`role=identity`、`kind=image` 的资产；集体角色使用 `role=group` 群像资产，不使用单人肖像。 |
| `scenes[]` | `id`、非空 `description`；可选 `name` 为画布资产卡的显示名（省略时导出会按描述首句生成并提示）；可选 `seats` 为 `{座位ID: 非空空间描述}`。`validate --ready` 检查额外要求每段有真实场景描述，每个跟踪座位都有空间描述。 |
| `props[]` | `id`、非空 `description`；`validate --ready` 检查要求每个跟踪道具有描述。 |
| `assets[]` | 必填 `id`、`kind`、`role`、`status`。`kind`: `image` / `video` / `audio`；`role`: `identity` / `group` / `space` / `style` / `first_frame` / `last_frame` / `continuity` / `voice`；`group` 必须为 `kind=image` 并归属于 `entity_type=group` 的集体角色；`status`: `planned` / `accepted`。 |
| 资产显示名 | `assets[].name` 可选非空单行字符串；新建资产应填写。同人多图用“人物名·简短区别”，如“角色名·大学日常”“角色名·高中回忆”；标题与资产名称字段一致，不同资产全项目唯一。后缀选择有依据的阶段、造型或用途，声音名需带声音用途并与人物形象名区分。人物本名、角色 ID 和声音身份不随资产后缀变化。编号和显示名由侧车稳定记录，详见 [资产分类与名称](canvas-production-profile.md#资产分类与名称)。 |
| 资产归属 | `character_id` 可选，填写时必须是已声明角色；`identity` 资产必须归属个人角色；`group` 资产必须归属集体角色。`scene_id` 可选，填写时必须是已声明场景；`space` 资产建议填写，否则画布导出只能按同名 id 猜测场景、资产名称会回落成内部 id（校验器会给警告）。首尾帧资产必须为 `image`，`voice` 资产必须为 `audio`。 |
| 资产文件 | `path`、`sha256` 对 `accepted` 资产必需；应由实际本地文件绑定获得，不能编造。`planned` 可暂不填写。文件路径相对项目目录解析；声明哈希须与真实字节相符。 |
| 资产依赖 | 可选 `depends_on: [资产ID]`，默认 `[]`；引用须存在、不得重复、自依赖或成环。 |

### 逐字段资产正文

结构化导出读取 `assets[].asset_profile` 对象，键为下表中的中文标签，值为该资产的具体中文内容。人物还可填写 `characters[].asset_profile`，群像可填写集体角色的 `characters[].group_profile`，场景可填写 `scenes[].asset_profile`，声音可填写 `characters[].voice_profile`。新建资产应填齐对应长字段，避免用通用回退文字代替设计。卡片的类型、用途由资产职责确定；图号、声音身份及对应人物由项目映射生成。

| 资产 | `asset_profile` 字段 |
| --- | --- |
| 人物 | 性别、年龄感、风格、外貌设定、发型、体型、服装、情绪基调、负面约束 |
| 群像 | 风格、群体身份、人群规模、人群构成、个体辨识、服饰差异、空间分布、表情与动作、构图与景深、连续性锚点、画面约束、负面约束 |
| 场景 | 风格、空间布局、材质陈设、光线机位、画面约束、负面约束 |
| 声音 | 声音年龄、语言、核心声音身份、发声与语言习惯、角色情绪表达边界、声音一致性约束、初始参考音频生成要求、初始试听文本 |

已接受且带有已确认 `prompt` 的资产继承该具体正文；不通过新增 profile 覆盖它。文本排版统一遵守[资产卡框架](asset-prompt-frame.md)。

只有片段显式 `references` 及其传递资产依赖算作被消费的输入。角色登记中的未使用肖像不是隐藏输入。草稿允许计划资产并警告；`--ready` 要求被消费资产及其依赖均已接受、可读取、哈希匹配。未使用资产的文件问题只警告，不会阻止无关片段。

真实素材准备度检查使用 `python scripts/studio_project.py validate 项目.json --ready`；这是项目检查参数，不是 `canvas_bundle.py export/check` 的选项。

## Sequence 生成单元与项目片段

本项目的 `segments[]` 不是任意剪辑镜头列表，而是 H3 生成任务列表：**一个 segment = 一个 Sequence = 默认一次 MiniMax H3 单次生成**。一个 segment 内可包含多条 `dialogue[]`、多个 `events[]` 和多个内部 Shot/Beat。不得按台本行、`source_lines[]`、说话人轮次或反应动作逐条创建 segment。创建第二个相邻 segment 前，必须完成合并审查并记录真实拆分理由；项目约定的时长上限与平台实测能力必须分开记录。Sequence Map 的字段、逐对合并审查和允许的边界原因见 [Sequence规划门禁](sequence-planning-gate.md)。

## Sequence 片段字段与模式

| `segments[]` 字段 | 类型及约束 |
|---|---|
| `id`、`scene_id` | 非空字符串；`scene_id` 若有场景表则必须登记。数组顺序就是 Sequence 生成顺序，不代表剪辑镜头列表。每项必须承载完整连续戏剧事件，不得仅承载单句对白或单个反应。 |
| `sequence_plan` | 必填对象，保存本段 Sequence 的戏剧事件、源台本覆盖范围、连续目标、Beat 发展、转折/结果、入口/出口动作、时长预算、与本段 `dialogue[].line_id` 顺序完全一致的 `dialogue_line_ids`，以及 `boundary_before` 的逐对合并审查。首段使用 `reason_code=scene_opening`；其余段必须提供逐项合并判断、尝试过的合并方式和允许的具体拆分原因。字段定义见 [Sequence规划门禁](sequence-planning-gate.md)。缺失时不得导出正式导入稿。 |
| `duration` | 实际生成秒数，有限正数，并满足项目已配置的上下限；所有事件和对白区间以它为界，画布导入段头按原值导出。 |
| `target_duration` | 可选的成片镜头计划参考秒数，填写时须为有限正数；独立记录计划用途，不作为片段生成边界或必填条件。不表示实际媒体足够长。 |
| `mode` | 固定 `Ref2VA`，且在 `settings.supported_modes` 内。 |
| `characters` | 本段参与者 ID 数组，可空；不得重复，角色必须登记。画外音人物可以不在此数组中。 |
| `references` | 非空 `{asset_id, role}` 数组；资产须登记，`role` 须与资产自身角色一致，同一资产每段只引用一次。身份参考归属须为本段参与者。 |
| `depends_on` | 可选上游片段 ID 数组，默认 `[]`；不得重复、自依赖或成环。它负责依赖传播，不能用数组相邻关系代替。 |
| `transition` | `{kind, reason?}`；`kind` 为 `continuous` / `cut` / `time_jump` / `new_scene`。后两种必须有非空 `reason`。前两种从第二段起要求与上一段同场景，且本段入口状态等于上一段计划出口状态；切镜本身不能移动人或物。 |
| `occupancy_required` | 显式布尔值；为 `true` 时入口和出口中声明的座位都必须有人，不要求无关场景一律满座。 |
| `entry_state`、`exit_state` | 下节状态对象，都是计划；不能冒充成片实测状态。 |
| `events` | 原子状态变化列表，可空；重放必须从入口准确得到出口。 |
| `visible_instances` | `{instance_id, character_id, representation}` 数组，可空。实例 ID 段内唯一；角色须为参与者。`representation`: `physical` / `phone_image` / `memory` / `group`。集体角色在画面中以群体形式出现时使用 `group`，并在本段 references 中明确引用归属于该集体角色的 `role=group` 图片。个人实体每段最多一个实体实例；实体实例必须有入口和出口状态。手机影像、记忆不能被当成额外实体人物。 |
| `dialogue` | 台词安排数组，可空；字段见下表。 |
| `prompt` | 必填非空 `visual`、`camera`、`soundscape`、`music`；可选非空 `performance`。不要用空串表示无配乐，应明确写出无配乐意图。 |

`Ref2VA` 至少包含一个参考资产，每种首帧或尾帧角色至多一个。以上是本地结构要求；接收端实际支持的参考类型、数量与时长仍须核实，不能因本地校验通过而推断平台支持。

导出器根据 `prompt`、状态、逐句声音与参考映射组装六字段；`sequence_plan` 只用于证明生成边界的规划依据，不编译进 H3 六字段。`prompt.visual` 等是内部创作数据，不是另一种 H3 交付格式。已经写好的完整六字段稿可直接按[画布格式](canvas-production-profile.md)交付并进行所请求的结构检查，不将整套六字段塞进 `prompt.visual` 再次拼接。

| `dialogue[]` 字段 | 类型及约束 |
|---|---|
| `line_id`、`text` | 指向已声明原文单元，`text` 与该单元完全相同。 |
| `channel` | `diegetic` / `voiceover` / `inner_voice` / `on_screen_text`。前三种计入有声覆盖；最后一种不发声。 |
| `voice_id` | 有声时必须等于原文 `speaker_id` 对应角色的 `voice_id`；现场对白说话人须为本段参与者。屏幕文字省略、`null` 或 `""`，不得绑定声音。 |
| `start`、`end` | 本段内秒数，`0 ≤ start < end ≤ duration`。 |
| `delivery` | 非空表演/说话方式描述；屏幕文字条目也需填写符合其用途的说明。 |
| `estimated_seconds` | 可选有限非负数；不得超过分配的 `end-start`。估计不等于实测说话时长。 |

## 状态与原子事件

状态始终有三个对象键；合法空状态是：

```json
{"characters": {}, "seats": {}, "props": {}}
```

空镜可以使用此结构和空 `events`、空 `visible_instances`，无须伪造角色、座位或道具。`{}`、省略键或 `null` 不能替代已完成的合法状态。

- `state.characters`: `{角色ID: {posture, position, seat, holds}}`。`posture`、`position` 是非空字符串；`seat` 显式为座位 ID 或 `null`；`holds` 是已跟踪道具 ID 数组。人物必须是本段参与者。人物/座位/道具状态 ID 不使用点号。
- `state.seats`: `{座位ID: 角色ID或null}`。座位占用与人物 `seat` 双向一致；有座位时 `posture` 必须精确为 `seated`，`seated` 也必须有座位；一人不能占多个座位。其他姿态是自由文本，不是固定枚举。
- `state.props`: `{道具ID: 持有角色ID或null}`。持有人与其 `holds` 双向一致；`null` 只表示无人持有，不自动声明道具具体落点。
- `events[]`: `{at, kind, reason, changes}`。`at` 为段内秒数 `0..duration`，事件按非递减时间排列；`kind`、`reason` 为非空字符串，**kind 无固定枚举**。`reason` 写出可见动作，`changes` 必须非空。
- `changes[]`: `{path, from, to}`。仅支持 `characters.<ID>.posture/position/seat/holds`、`seats.<ID>`、`props.<ID>`；目标路径必须已存在，一个事件中同一路径只能改一次。所有 `from` 对照事件前状态，所有 `to` 同时应用；不得写无变化的 from=to。空值 `null`、列表和布尔值按实际 JSON 类型比较。

例如，下列动作假定入口中 cA 站在门边、`seat=null`，seatA 已声明且为空；关联字段必须在同一个原子事件更新：

```json
{
  "at": 1.2,
  "kind": "sit",
  "reason": "人物走到窗边座位并坐下。",
  "changes": [
    {"path": "characters.cA.posture", "from": "standing", "to": "seated"},
    {"path": "characters.cA.position", "from": "门边", "to": "窗边座位"},
    {"path": "characters.cA.seat", "from": null, "to": "seatA"},
    {"path": "seats.seatA", "from": null, "to": "cA"}
  ]
}
```

该示例入口存在空座，故自身不适用于 `occupancy_required=true` 的入口。满座场景换位时可在事件间出现站起、座位短暂为空，但每个原子事件结束仍须满足人物—座位、人物—道具一致性；最终须恢复所声明的出口占用，并与 `exit_state` 完全一致。

## 实际媒体记录与审核 JSON

本节仅用于用户明确要求的媒体检查或验收，不因生成任务已经完成就自动启动。只生成文字时不创建待审模板或追加审片关卡。

`observe` 从实际文件产生 `outputs[]`：`id`（片段 ID 加媒体哈希前 12 位）、`segment_id`、绝对 `path`、真实 `sha256`、当前 `segment_fingerprint`、`status=observed`、`media`。状态由工具维护，可变为 `accepted`、`stale`、`superseded`；过期原因写 `stale_reason`。`status` 命令还可能显示 `blocked_invalid_inputs`、`blocked_media_changed`，它们是诊断状态，不应手填成验收结果。

`media` 是观察结果：`status=observed`、`path`、`sha256`、`size_bytes`、`duration_seconds`、`video_streams`、`audio_streams`、`has_video`、`has_audio`、`format_name`、`frames`（提取成功时含 `first`/`last` 路径）、`tool_paths`、`warnings`、`limits`。`audibility_automatically_verified` 和 `dialogue_automatically_verified` 始终为 `false`。音轨存在可能只是静音或其他声音；元数据不是对白证据。

审核文件不需要 `schema_version`。以下为待审模板：`pending` 不是可接受的最终状态，`null` 和空证据保留到获得真实观察后再填，不能批量填写 pass。

```json
{
  "media_sha256": null,
  "segment_fingerprint": null,
  "observed_exit_state": null,
  "checks": {
    "identity": {"status": "pending", "evidence": []},
    "continuity": {"status": "pending", "evidence": []},
    "performance": {"status": "pending", "evidence": []},
    "dialogue": {"status": "pending", "evidence": []}
  }
}
```

| 审核字段 | 提交验收时的要求 |
|---|---|
| `media_sha256` | 从被审核的真实文件观察结果取得，与登记文件及再次读取的文件一致；不能填写示例哈希。 |
| `segment_fingerprint` | 取当前 `status` 的片段 `fingerprint` 或当前导出/观察记录中的有效指纹。它绑定计划、相关资产和传递上游已接受媒体的哈希；不能拿 `project_hash`、单纯媒体哈希或内部裸计划指纹替代。过期计划的审核不能复用。 |
| `observed_exit_state` | 人工查看实际成片出口后记录的状态，结构同上述 State；必须真实且与当前计划 `exit_state` 相等。不同则先处理实际差异，不能复制计划冒充观察。此项由 `accept_output` 额外检查。 |
| `checks` | `identity`、`continuity`、`performance`、`dialogue` 四项均需显式对象。最终 `status` 只接受 `pass` / `fail` / `not_applicable`；任何 `fail` 阻止验收。 |
| 每项 `evidence` | 非空数组，每条 `{start, end, note}`；时间是**实际媒体内秒数**，满足 `0 ≤ start < end ≤ 实际时长`。`note` 写具体观察，空串、纯标点、OK/通过/待复核等占位内容不接受。 |
| 每项 `reason` | `not_applicable` 时必需的具体理由，同时仍要有时间证据。身份仅在片段无角色时允许不适用；对白仅在无有声条目时允许；连续性/表演由项目允许列表决定。 |
| `transcript` | 可选；真实人工或外部转写结果列表，每条 `{start, end, text, speaker_id?}`，时间同样受实际时长限制。`text` 非空；可选 `speaker_id` 仅为文本标签，不构成声纹证据。有口播但无转写时省略此字段，用具体人工听音证据；不能以空数组伪装已转写。 |
| `transcript_comparison` | 可选，覆盖项目同名设置；仅 `literal` / `ignore_punctuation`。转写文字与计划有声台词不匹配会失败；文字匹配仍不是自动听音或声音身份通过。 |

计划有声对白而媒体没有音轨时，即使有字幕或人工填写 pass 也不能通过。有音轨仍须真实听音复核；工具不识别静音、实际台词、声纹或表演。`check_review().ok` 仅表示提交的证据通过结构门槛。接受后，工具保存 `review`、新鲜 `media` 和 `observed_exit_state`；同段先前接受结果变为 `superseded`。计划、资产或已接受上游结果变化会使相关旧输出过期。

## 局部修改记录

补丁对象字段为 `base_revision`、`base_hash`、`owner`、非空 `edits`、可选 `reason`。前两项必须来自当前完整项目；每条 edit 为 `{segment_id, field, value}`，替换指定片段字段的完整值。工具拒绝旧版本写入，校验整体后保存历史。

| `owner` | 可修改的 `field` |
|---|---|
| `direction` | `prompt.visual`、`prompt.camera` |
| `performance` | `prompt.performance`、`dialogue` |
| `assets` | `references` |
| `continuity` | `entry_state`、`events`、`exit_state`、`visible_instances`、`transition`、`depends_on`、`occupancy_required` |
| `director` | 上述全部，另加 `duration`、`mode`、`characters`、`scene_id`、`prompt.soundscape`、`prompt.music` |

此补丁接口只改既有片段，不支持借它改原文、设置或顶层角色/资产表，也不支持直接写 outputs。可选 `target_duration` 尚不在此局部字段白名单内，需通过 `revise` 的完整 `segments` 更新；更新设置同样走 `revise`。`revision`、项目哈希、媒体哈希及指纹均由实际记录/工具取得，不能用手填版本号或随机字符串声称绑定已成立。

## 编号与名称侧车文件

画布编号和已发资产显示名保存在与项目同级的侧车文件 `<项目名>.canvas-export.json`，**不写进 `project.json`**：

```json
{
  "asset_numbering": {"资产ID": "C1"},
  "asset_names": {"资产ID": "楚阳_大学日常"},
  "speaker_numbering": {"角色ID": "S1"}
}
```

- 侧车由 `canvas_bundle.py export` 在首次六字段导出时建立，之后追加新资产/新角色的编号与新资产名称，已发过的编号永不改动；重排资产、增量续作及重复导出均沿用同一映射。
- `assets[].name` 用于首次命名；已发名称与新的显式名称冲突会由画布预检阻断，获授权改名时统一更新侧车和受影响导入稿。不得把两个不同资产写成同名，也不通过改角色本名或重建声音编号来区分图片。
- 侧车记录的是已分配的画布显示编号，可能仍对应 planned 资产，属于交付缓存，**不参与** `project.json` 的 `revision` / `change_log` / 指纹纪律：`canvas_bundle.py` 从不改写项目文件本身。
- 编号用于资产显示名（`编号_主体_区别`）与 `S编号` 的稳定映射，同一声音主人跨段沿用同一 S 编号，不改变角色 `id` 与 `voice_id`。
- 侧车不替代素材证据：它不表示图片已生成或已接受，仍需按 `assets[].path` / `sha256` 登记真实文件。

## 六字段完整导出与连续编号

`canvas_bundle.py export` 将全部资产卡及视频段按项目顺序输出到一份完整 TXT，视频段号从 1 连续递增。资产卡遵循 [统一资产卡模板](asset-prompt-frame.md)：标题后空一行，顶部导入元信息保留列表并连续成行，元信息后空一行；正文短字段及风格连续成行，长字段标签与正文分行，正文字段之间不留空行。不同卡之间可空一行。内容不重复，人物 2:3 只限定比例，声音不写画幅。

每段使用 `subject_definitions`、`summary`、`retention_analysis`、`detailed_description`、`overall_soundscape`、`non_diegetic_music` 六字段，顺序固定；在引用资产行列出全局 `@编号_名称`，建立该段 `<Picture N>`、`<Subject N>`、`<Audio N>` 映射并在正文实际调用。`*.canvas-export.json` 保存稳定资产编号、显示名与声音主人 S 编号，不包含已生成媒体。

```bash
python scripts/canvas_bundle.py export 项目.json -o 完整.txt
python scripts/canvas_bundle.py check 完整.txt --project 项目.json
```

用户明确要求文本结构检查时执行 `check`。结构通过不证明媒体已生成、上传或被画布消费；文学事实、实际媒体与接收端解析各按相应证据和用户授权范围处理。
