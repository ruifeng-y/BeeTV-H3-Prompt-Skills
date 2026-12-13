# Narrative camera selection and continuity

## Scope and precedence

Read this reference when choosing missing camera direction, improving repetitive or unclear shots, or diagnosing spatial continuity. Do not load it for asset extraction alone. It supplements, not replaces, the canvas production profile, natural performance rules, actual H3 input-mode guide, and the user's authored shots.

Preserve specified plot, dialogue, shot timing, style, identity, and reference bindings. Fill gaps within the existing task authorization; flag a substantive conflict rather than silently rewriting it. A complete authored shot needs no mandatory camera rewrite unless the user explicitly asks for a cinematic redesign or improvement. For live-action film style with single-generation output, the more specific [cinematic single-generation directing profile](cinematic-single-generation.md) takes precedence on shot budgeting, composition, acting coordination and edit grammar. Do not add a separate model request per asset, a full-document camera review loop, or a manual confirmation gate merely to apply these rules.

## Choose by narrative purpose

| Purpose | Useful starting option | Keep visible or stable |
| --- | --- | --- |
| Establish location or relationships | Stable wide/medium-wide; modest reveal if needed | Exits, seats, relative positions and relevant geography |
| Dialogue or reaction | Stable medium, two-shot or motivated over-shoulder view | Speaker identity, listener attention and established screen direction |
| Emotional change | Stable close view or restrained approach | The actual stimulus and response; no invented tears or smile |
| Physical action or transfer | Medium/wide view with stable camera or limited follow | Hands, object support, contact, release and destination |
| Important object or information | Legible detail view; motivated reveal to the person | The authored object and its owner; enough reading time |
| Movement through space | Side-follow or following view when useful | Travel direction, obstacles and destination |
| Intentional atmosphere or transition | Authored environment insert or editorial transition | Existing location, time and mood; do not invent an insert automatically |

These are alternatives, not mandatory formulas. Static framing can be the best choice. Deliberate repetition may support dialogue, tension or a visual motif; do not diversify every shot mechanically.

## Describe an executable camera path

Use only the detail needed to resolve the shot:

`Narrative purpose -> starting framing/angle -> main movement and pace -> ending framing -> required action visibility and continuity locks`

For newly planned short shots, prefer one main movement with a clear endpoint. A motivated multi-beat shot is allowed if it fits the actual duration and request. Do not add orbit, zoom, shake and focus changes merely to sound cinematic.

- Distinguish camera translation from rotation and focal-length changes. A sideways camera move is not interchangeable with turning a stationary camera; approaching a subject is not automatically a zoom.
- State the subject and direction of movement instead of relying only on a camera-technique label. For focus changes, identify the initial and final focus targets.
- Match starting and ending framing to the described motion. Do not request a tighter approach and an unexplained expansion from clothing detail to full body at the same time.
- Describe pace relative to the authored action and allotted time. Do not make ordinary movement slow motion by default or invent precise distances that the scene does not establish.
- Keep important hands, contact points and readable objects in frame. Shake, blur, extreme close framing or an orbit must not conceal the action the audience needs to understand.
- Keep the camera path plausible for the setting. In a cramped bus, a small move or fixed angle may serve the action better than a full orbit through seats and passengers.
- Preserve the chosen look. Do not append universal shallow focus, grain, epic lighting, national-style imagery, or generic quality-keyword blocks. Resolution and frame rate are workflow settings, not guarantees created by prompt wording.

## Keep asset planning separate

Asset cards describe reusable identity, clothing, appearance, layout and relevant static spatial information. Do not propagate video camera motion, temporal transitions, motion blur or action effects into character four-views or scene reference images.

Preserve existing character-sheet layout and face-treatment instructions. An asset-sheet face mask does not become a video instruction. An empty scene reference does not imply an empty final scene when the script includes passengers or extras.

Composition/keyframe references may encode a planned static view. Label that role rather than replacing the reusable character or environment asset with the keyframe. Do not add new prop cards or placeholder references solely to satisfy a camera template.

## Compile into the actual H3 input

- Keep purpose and continuity notes in planning context unless they contribute useful visible instructions to the prompt.
- Put relevant camera direction alongside the subject action in the actual visual-description field accepted by the chosen mode and canvas adapter. This module introduces no new required submission fields or camera tags.
- Keep dialogue, soundscape and music in their existing roles. Do not turn planning annotations into spoken narration.
- Use only supplied media and actual bound reference numbers. A planned start/end composition is not an uploaded start/end frame.
- Respect the current shot's existing time range. Additional inserts, reordered shots or duration changes require the corresponding editing scope, not just authorization to improve camera wording.

## Cross-shot continuity and repetition

During requested multi-shot planning or diagnosis, compare adjacent shots using the available plan or footage:

| Check | Preserve or explain |
| --- | --- |
| Geography | Relative seat, aisle, window, doorway and character positions |
| Screen direction | Gaze and travel direction; a motivated re-establishing view if direction changes |
| Physical state | Which hand holds the item; contact/support; standing/sitting and unfinished movement |
| Visual identity | Confirmed face, clothes, time and lighting rather than template-driven changes |
| Camera variety | Change only when it improves storytelling; retain intentional repeated framing |
| Generation handoff | Actual reference/frame availability and the engine's supported continuation path |

Do not infer continuity success from text alone. A same-location cut is not necessarily an action continuation. If a real boundary frame is unavailable, report the limitation or use an already authorized independent-shot path; do not invent prior-frame context. This reference adds no requirement to generate earlier shots first.

## Optional effects and editing ownership

Large orbits, fly-throughs, strong subjective shake, dolly-zoom effects, time freezing, fantasy flight and extreme-speed movement are optional candidates. Use them when requested or justified by the authored scene, not as default repairs for an ordinary scene. Their availability and reliability in the local H3 workflow are unverified here.

Separate effects from camera movement. For dissolves, flash transitions or vignettes, first determine whether the actual multitrack editor supports the desired operation. If it does, prefer an editable post-production effect where that serves the task; otherwise describe it as a proposal, not an implemented editor capability. Do not both bake in and apply the same effect again unintentionally. Account for transition overlap without silently shortening authored dialogue or total timing.

When complex motion is unnecessary, propose a stable view or simpler motivated move. Do not silently remove an explicitly requested effect. Never trigger regeneration or paid execution just to test this reference.

## Adaptation examples, not global story rules

- Bus seat transfer: a stable medium-wide view can retain the seat and aisle while showing standing, clearing the seat and the other person sitting. A face-only close-up or large orbit would hide the important transfer.
- Reading a phone: keep the authored phone, holding hand and attention consistent. If message legibility matters, plan the appropriate detail view within the allowed timing; do not invent dialogue, a second phone or unrelated gestures.
- A character looking through a window: reveal only the exterior subject actually established by the story. Camera variation is not permission to introduce a new vehicle or move an exterior object into the bus.

## Evidence and completion boundary

This is an original operational adaptation of camera ideas in the user's supplied 70-item document, filtered through existing H3/canvas constraints. It is not a copied prompt catalog, an official H3 camera capability list, or evidence of successful generation.

For a requested text-planning task, completion means that the selected camera direction serves the scene, has coherent start/end framing, preserves authored content and reference bindings, and fits the actual output format. Distinguish these text-level checks from actual visual/audio evaluation. Only report tested model behavior after an authorized generation and review of its output.
