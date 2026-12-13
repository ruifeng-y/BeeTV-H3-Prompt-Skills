# Video review rubric

Use only when the user explicitly requests review of the current generated-video scope; generation or import alone does not trigger this rubric. 仅在用户明确要求当前范围的成片质检、复核或检查时使用；默认一次交付，不自动评分、审核或修复，具体授权边界见 [主入口](../SKILL.md)。

> **Scope / 分工**：This rubric reviews **generated video** (after rendering). To review the **prompt text before delivery**, use [分镜成稿检查清单](short-drama-shot-finishing-checklist.md) instead — the two are not interchangeable. 本文检查**已生成的成片**；交付前检查**提示词本身**请改用 [分镜成稿检查清单](short-drama-shot-finishing-checklist.md)，两者不互相替代。

Inspect the generated video, not only its prompt or poster. Record model, run ID, overall state, and a timestamp for each failure. Grade each applicable dimension: `2` passes; `1` mostly works with a visible flaw; `0` fails the requested behavior. Mark `N/A` only when the brief makes the dimension irrelevant.

| Dimension | Observable check |
| --- | --- |
| Shot sequence | Every required beat occurs once, in order, within a reasonable share of runtime |
| Identity/product lock | Distinguishing face, clothing, geometry, colors and logos do not switch across cuts |
| State handoff | Props, hands, positions, doors, weather and time of day change only through visible or plausible actions |
| Motion/physics | Main action completes; limbs/objects do not teleport, merge, or change count |
| Spatial continuity | Camera changes preserve the persistent set, subject side of a threshold, hinge/handle location, and direction of travel or swing |
| Audio | Dialogue/voice, ambient sound and effects match the relevant shot; lip sync when requested |
| Output hygiene | Duration, aspect ratio, resolution, subtitles, watermark and unwanted text match the brief |

For each `0` or `1`, give the exact timestamp, frame or short observation, likely controlling input, and one bounded repair suggestion. Apply only the specific repairs the user authorized; do not automatically retest or repeat repair rounds without separate authorization for that loop. A pass on prompt syntax alone is not a pass on the video. A single strong sample is not evidence that the workflow is generally better; that claim requires evidence from matched briefs and settings.
