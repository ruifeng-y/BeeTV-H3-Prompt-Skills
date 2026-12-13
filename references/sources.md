# 来源、组成与许可

本目录的执行规则由 [主入口](../SKILL.md) 和包内对应规范确定。H3 视频提示词使用六字段全参考格式；生图模型由项目独立选择。

## 组成与来源

| 组成 | 来源 | 包内内容 |
| --- | --- | --- |
| GoodCase 查询方法 | [LearnPrompt/goodcase-lite](https://github.com/LearnPrompt/goodcase-lite/tree/0f92f667e9afc73f115c37f3452473e1061e3eef) 的 skills/goodcase | [GoodCase 查询](goodcase-search.md) |
| H3 全参考提示词规范 | [MiniMax-AI/MiniMax-H3](https://github.com/MiniMax-AI/MiniMax-H3/tree/d21241f0a4b3acbb34c97dae47fa417b7065e438) 的 skills/h3-prompt-writing | [六字段全参考指南](h3-ref-cn.txt)，按本技能的全参考输出约定编写 |
| 制作流程及 QA 方法 | [LearnPrompt/awesome-seedance](https://github.com/LearnPrompt/awesome-seedance/tree/d4d036284ed6994efc398c2765f1ecbbeff74936) 的 seedance-production-workflow | H3 制作规划与 [成片检查标准](qa-rubric.md) |
| 运镜 | 用户提供《70套AI视频运镜提示词.docx》 | [叙事运镜](narrative-camera.md)，不收录整套提示词及原配图 |
| 动作节拍 | 用户提供的武侠、大片动作提示词 | [动作节拍框架](action-beat-framework.md) |
| 短剧生产与滤镜 | 用户提供的 short-drama-h3-prompt 资料 | [短剧生产](short-drama-production.md) |
| 人物定妆模板 | 用户指定的 KREA2《人物设定图提示词模板》 | [人物设定图](character-sheet-prompt.md)；模板来源与实际生图模型分别记录 |
| 自然表演、手机自拍与 DV | 用户提供的“真实手机自拍导演”“复古DV日常导演”资料 | [自然表演](natural-direction.md) |
| 短剧改编、世界与资产、风格、声音和时长方法 | 用户提供的 egss AI Studio“eggs-drama-studio”相关资料与方法记录，包括 `01-rules-and-prompts.js`、`02-planner.js` 及台本保存方法 | 包内短剧参考规范；仅使用实际提供内容，不代表收录相关私有技能全文 |
| 原创开发与分集台本 | 用户提供的 short-drama-development 中 08-original-development.md 与 04-outline.md | [原创开发](short-drama-original-development.md) 与 [分集台本](short-drama-outline.md) |
| 主入口与专业协作的组织方法 | [Acheng琢影视频](https://www.bilibili.com/video/BV1s2a16nEbH/) 及 [acheng-director-skill](https://github.com/AharaOoO/acheng-director-skill/tree/287b5ac27c3790c665029eb4fdf94628070b2ac8) | 按需专业建议与交付组织；项目记录、媒体证据和生产脚本为本地独立实现 |

## 许可与归属

- LearnPrompt 仓库代码保留 [awesome-seedance MIT](licenses/awesome-seedance-MIT.txt) 与 [GoodCase MIT](licenses/goodcase-MIT.txt) 版权及许可原文。
- 案例分类、标签、整理、翻译及策展按来源的 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 声明署名 GoodCase.ai / awesome-seedance；本技能的查询与流程内容有改编。
- 原案例 Prompt、图片和视频保留各自作者及许可，网站代码采用 MIT 不代表媒体也采用 MIT。
- H3 资料保留 [MiniMax H3 Community License](licenses/MiniMax-H3-Community.txt) 与 [源许可链接](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/LICENSE)，不重新标为 MIT。
- eggs-drama-studio 资料声明版权为 `Copyright © 2026 egss AI Studio. All rights reserved.`，所有者为本技能用户野火eggs。包内保留该归属，不扩展为对其他资料的授权。
- 原创开发与分集台本保留 short-drama-development 的 [组件 NOTICE](licenses/short-drama-development-NOTICE.txt) 及本目录 [NOTICE](../NOTICE) 中的作者归属。
- 用户提供的运镜、动作、短剧、人物模板和自拍/DV资料按其实际来源归属；未另有许可声明的内容不标为开源、MIT 或 MiniMax 官方内容。
- 本目录中的方法整理与提示词指南不提供源应用的软件实现、模型权重或生成服务，也不代表实际模型效果或成片已经验收。
