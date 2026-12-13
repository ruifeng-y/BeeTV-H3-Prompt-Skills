# Video review rubric

Use only when the user explicitly requests review of the current generated-video scope; generation or import alone does not trigger this rubric. 仅在用户明确要求当前范围的成片质检、复核或检查时使用；默认一次交付，不自动评分、审核或修复，具体授权边界见 [主入口](../SKILL.md)。

> **Scope / 分工**：本文检查已生成的成片；交付前检查提示词本身请使用 [分镜成稿检查清单](short-drama-shot-finishing-checklist.md)。两者不互相替代。

Inspect the actual generated video and audio, not only its prompt, poster or storyboard. Record model, run ID, segment duration, overall state, and a timestamp for each failure. Grade each applicable dimension: 2 = passes the requested behavior; 1 = mostly works with a visible flaw; 0 = fails the requested behavior. Mark N/A only when the brief makes the dimension irrelevant.

## Review dimensions

| Dimension | Observable check |
| --- | --- |
| Composition | Main subject is readable and correctly placed; foreground/midground/background support the story; headroom, eyeline space and spatial anchors are coherent; framing does not hide the required action. |
| Camera movement | Movement has a visible narrative purpose; direction, pace and endpoint match the prompt; no unintended zoom, drift, shake, orbit, focus hunting or impossible camera path. |
| Editing / shot sequence | Required beats occur once and in order; each cut adds a subject, spatial, state, viewpoint or emotional change; dialogue reaches its intended semantic/emotional landing before a reaction cut unless an intentional overlap is clear; reactions do not precede their stimulus. |
| Acting / blocking | Reactions follow visible or audible stimuli; gaze, facial expression, body movement and hand use are plausible; the primary reaction subject is visually obvious; foreground/midground/background performers show motivated differences in behavior, intensity and onset rather than synchronized generic reactions; dialogue delivery and lip movement match. |
| Identity continuity | Face, age impression, hair, clothing and distinguishing features remain stable across cuts, except for story-authorized changes. |
| Spatial / state continuity | Screen direction, axis, relative positions, body orientation, props, hands, doors, lighting and time of day remain coherent or change through visible actions. |
| Motion / physics | Main action completes; contact, support, transfer and release are visible where required; limbs and objects do not teleport, merge or change count. |
| Audio | Dialogue/voice, ambient sound and effects match the relevant shot; speaker identity, sound channel, timing and lip sync are correct when requested. |
| Output hygiene | Duration, aspect ratio, resolution, subtitles, watermark and unwanted text match the brief. |

### Crowd-reaction and dialogue-cut diagnosis

When a crowd or reaction shot is present, record separately:
- Primary reaction subject: can the viewer identify whom to watch immediately?
- Secondary/background behavior: are reactions distinct but restrained, or do performers repeat the same smile, head turn, mouth movement or gaze?
- Reaction timing: do visible reactions begin only after the relevant stimulus reaches that character?
- Dialogue landing: does the speaker finish the key line and establish its emotional endpoint before the cut, or is an intentional audio carry-over used clearly?
- Speaker attribution: during any off-screen continuation, is the voice still clearly attributable to the correct speaker?

Do not label a crowd shot defective merely because background people are still. A quiet, varied crowd can be more credible than a uniformly animated one. Score only against the intended dramatic brief.

## Failure report

For every 0 or 1, record:

- Exact segment and timestamp (or frame range).
- What is visibly or audibly wrong; describe the observed result, not an inferred model intention.
- The most likely controlling input: composition, camera path, cut point, acting instruction, continuity state, reference mapping, timing or audio.
- One bounded repair suggestion that changes the smallest relevant set of controls.

Do not prescribe a complete prompt rewrite when one shot instruction is responsible. Do not change plot, dialogue, asset identity or total duration to repair an unrelated camera problem.

## Interpretation boundary

A text-level checklist can identify prompt risks but cannot prove generated-video quality. A prompt syntax pass is not a video pass. Do not claim that the workflow generally improves quality from one successful sample; that requires matched briefs, comparable generation settings and multiple reviewed outputs. Apply only repairs the user authorized; do not automatically retest, regenerate or repeat repair rounds without separate authorization.


## Sequence boundary and continuity diagnosis

For continuous-scene / single-generation projects, review at the **Sequence** boundary, not by assuming each Shot is a separate generated clip. Record:
- Whether the clip starts with an active narrative action, dialogue, or meaningful change rather than repeated setup/standing/looking.
- Whether any opening action repeats an action already completed in the preceding Sequence.
- Whether the ending contains an unnecessary static hold, pose, gaze, or camera pull-away.
- Whether the actual outgoing state (position, facing, hands, props, gaze, movement, dialogue/audio) can connect to the next Sequence's visible opening.
- Whether multiple internal Shots remain part of one continuous dramatic event and preserve axis, screen direction, identity and action state.
- Whether the joined clips reset emotion, re-establish the same space, or make a character repeat a movement.

Record exact timestamps and observed behavior. Do not infer a prompt cause without evidence. A prompt-level continuity declaration does not prove actual media continuity; only review of the generated clips and their edit can establish that.
