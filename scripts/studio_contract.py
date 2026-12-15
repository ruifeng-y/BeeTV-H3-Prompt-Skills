"""Original, dependency-free structural checks for H3 project contract v1.

This module checks declared data. It cannot infer undeclared speech, interpret
narrative meaning, or verify the content of a generated picture or performance.
Offsets refer to Unicode code points in the UTF-8 source, with an exclusive end.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

MODES = {"Ref2VA"}
CREATION_MODES = {"original", "adaptation"}
VIDEO_MODEL = "MiniMax H3"
ROLES = {"identity", "group", "space", "style", "first_frame", "last_frame", "continuity", "voice"}
CHANNELS = {"diegetic", "voiceover", "inner_voice", "on_screen_text"}
AUDIO_CHANNELS = CHANNELS - {"on_screen_text"}
SHA256 = re.compile(r"^[a-fA-F0-9]{64}$")


def model_settings_issues(settings: dict, *, require_video: bool = True) -> list[dict[str, str]]:
    """Keep the video target H3 while allowing independent, deferred image choice."""
    issues = []
    if require_video or "video_model" in settings:
        video = settings.get("video_model")
        normalized = " ".join(video.replace("-", " ").split()).casefold() if isinstance(video, str) else ""
        if normalized not in {"h3", "minimax h3"}:
            issues.append({"code": "video_model", "path": "$.settings.video_model",
                           "message": "Video generation is fixed to MiniMax H3; other video models are not supported by this project workflow."})
    image = settings.get("image_model")
    if image is not None and not isinstance(image, str):
        issues.append({"code": "type", "path": "$.settings.image_model",
                       "message": "Image model must be text when specified; omit it, use null or leave it empty while undecided."})
    if settings.get("speaker_scope", "project") != "project":
        issues.append({"code": "speaker_scope", "path": "$.settings.speaker_scope",
                       "message": "Speaker identities are numbered once for the whole project."})
    return issues


def _integer(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _number(value: Any) -> bool:
    # Python integers are finite even when too large for float conversion.
    return _integer(value) or (isinstance(value, float) and math.isfinite(value))


def _same(left: Any, right: Any) -> bool:
    """JSON equality, without Python's bool/int equivalence."""
    try:
        return json.dumps(left, sort_keys=True, ensure_ascii=False, allow_nan=False) == json.dumps(
            right, sort_keys=True, ensure_ascii=False, allow_nan=False
        )
    except (TypeError, ValueError, RecursionError):
        return False


class _Checks:
    def __init__(self, base_dir: Path, ready: bool):
        self.base_dir = Path(base_dir)
        self.ready = ready
        self.errors: list[dict[str, str]] = []
        self.warnings: list[dict[str, str]] = []
        self.characters: dict[str, dict] = {}
        self.assets: dict[str, dict] = {}
        self.lines: dict[str, dict] = {}
        self.segments: dict[str, dict] = {}

    def error(self, code: str, path: str, message: str):
        self.errors.append({"code": code, "path": path, "message": message})

    def warning(self, code: str, path: str, message: str):
        self.warnings.append({"code": code, "path": path, "message": message})

    def obj(self, value: Any, path: str) -> dict:
        if not isinstance(value, dict):
            self.error("type", path, "Expected an object.")
            return {}
        return value

    def array(self, value: Any, path: str) -> list:
        if not isinstance(value, list):
            self.error("type", path, "Expected an array.")
            return []
        return value

    def string(self, value: Any, path: str, *, empty: bool = False) -> bool:
        if not isinstance(value, str) or (not empty and not value.strip()):
            self.error("type", path, "Expected text." if empty else "Expected nonempty text.")
            return False
        return True

    def enum(self, value: Any, options: set[str], path: str) -> bool:
        if not isinstance(value, str) or value not in options:
            self.error("enum", path, "Expected one of: " + ", ".join(sorted(options)))
            return False
        return True

    def boolean(self, value: Any, path: str) -> bool:
        if not isinstance(value, bool):
            self.error("type", path, "Expected a boolean.")
            return False
        return True

    def index(self, value: Any, path: str) -> tuple[list[dict], dict[str, dict]]:
        result, indexed = [], {}
        for i, raw in enumerate(self.array(value, path)):
            item = self.obj(raw, f"{path}[{i}]")
            result.append(item)
            identifier = item.get("id")
            if self.string(identifier, f"{path}[{i}].id"):
                if identifier in indexed:
                    self.error("duplicate_id", f"{path}[{i}].id", f"Duplicate ID: {identifier}")
                else:
                    indexed[identifier] = item
        return result, indexed

    def file(self, record: dict, path: str, *, required: bool, warn_only: bool = False) -> bytes | None:
        report = self.warning if warn_only else self.error
        raw_path, digest = record.get("path"), record.get("sha256")
        has_path = isinstance(raw_path, str) and bool(raw_path.strip())
        has_hash = isinstance(digest, str) and bool(SHA256.fullmatch(digest))
        if required or raw_path is not None:
            if not has_path:
                report("file_path", path + ".path", "A nonempty local file path is required.")
        if required or digest is not None:
            if not has_hash:
                report("file_hash", path + ".sha256", "A 64-digit SHA-256 is required.")
        if not has_path:
            return None
        try:
            target = Path(raw_path)
            if not target.is_absolute():
                target = self.base_dir / target
            data = target.read_bytes()
        except (OSError, ValueError, RuntimeError) as exc:
            report("file_missing", path + ".path", f"Cannot read local file: {exc}")
            return None
        if has_hash and hashlib.sha256(data).hexdigest() != digest.lower():
            report("hash_mismatch", path + ".sha256", "The file bytes do not match the recorded SHA-256.")
        return data

    def id_list(self, value: Any, path: str, known: dict, code: str = "unknown_id") -> list[str]:
        result = []
        seen = set()
        for i, item in enumerate(self.array(value, path)):
            if not self.string(item, f"{path}[{i}]"):
                continue
            if item in seen:
                self.error("duplicate_id", f"{path}[{i}]", f"Duplicate ID: {item}")
            seen.add(item)
            result.append(item)
            if item not in known:
                self.error(code, f"{path}[{i}]", f"Unknown ID: {item}")
        return result

    def dependencies(self, records: dict[str, dict], path: str):
        edges = {}
        for identifier, record in records.items():
            deps = self.id_list(record.get("depends_on", []), f"{path}.{identifier}.depends_on", records, "dependency_unknown")
            edges[identifier] = deps
            if identifier in deps:
                self.error("dependency_self", f"{path}.{identifier}.depends_on", "An item cannot depend on itself.")
        # Iterative DFS also handles large valid graphs without recursion limits.
        colors = {}
        reported = set()
        for start in records:
            if colors.get(start):
                continue
            stack = [(start, False)]
            while stack:
                current, leaving = stack.pop()
                if leaving:
                    colors[current] = 2
                    continue
                if colors.get(current) == 2:
                    continue
                if colors.get(current) == 1:
                    if current not in reported:
                        self.error("dependency_cycle", f"{path}.{current}.depends_on", "Dependency graph contains a cycle.")
                        reported.add(current)
                    continue
                colors[current] = 1
                stack.append((current, True))
                for dep in reversed(edges.get(current, [])):
                    if dep in records:
                        stack.append((dep, False))

    def state(self, raw: Any, path: str, participants: set[str], occupancy: bool) -> dict:
        state = self.obj(raw, path)
        people = self.obj(state.get("characters"), path + ".characters")
        seats = self.obj(state.get("seats"), path + ".seats")
        props = self.obj(state.get("props"), path + ".props")
        for person_id, raw_person in people.items():
            pp = f"{path}.characters.{person_id}"
            if person_id not in self.characters or person_id not in participants:
                self.error("state_character", pp, "State character must be a declared segment participant.")
            if not isinstance(person_id, str) or "." in person_id:
                self.error("state_id", pp, "State IDs must be strings without dots.")
            person = self.obj(raw_person, pp)
            self.string(person.get("posture"), pp + ".posture")
            self.string(person.get("position"), pp + ".position")
            seat = person.get("seat")
            if "seat" not in person:
                self.error("state_seat", pp + ".seat", "Explicit seat ID or null is required.")
            if seat is not None and not isinstance(seat, str):
                self.error("state_seat", pp + ".seat", "Seat must be an ID or null.")
            elif seat is not None:
                if seat not in seats or seats.get(seat) != person_id:
                    self.error("seat_consistency", pp + ".seat", "Character seat and seat occupant must agree.")
                if person.get("posture") != "seated":
                    self.error("seat_posture", pp + ".posture", "An occupied seat requires posture='seated'.")
            elif person.get("posture") == "seated":
                self.error("seat_posture", pp + ".seat", "Posture='seated' requires a declared seat.")
            held = self.id_list(person.get("holds"), pp + ".holds", props, "prop_unknown")
            for prop_id in held:
                if props.get(prop_id) != person_id:
                    self.error("prop_consistency", pp + ".holds", "Held props and prop holders must agree.")
        occupied_by = set()
        for seat_id, occupant in seats.items():
            sp = f"{path}.seats.{seat_id}"
            if not isinstance(seat_id, str) or not seat_id or "." in seat_id:
                self.error("state_id", sp, "State IDs must be nonempty strings without dots.")
            if occupant is None:
                if occupancy:
                    self.error("occupancy", sp, "A declared seat cannot be empty when occupancy_required is true.")
                continue
            if not isinstance(occupant, str) or occupant not in people:
                self.error("seat_occupant", sp, "Seat occupant must have a character state.")
                continue
            if occupant in occupied_by:
                self.error("seat_exclusion", sp, "A character cannot occupy multiple seats.")
            occupied_by.add(occupant)
            person = people[occupant]
            if not isinstance(person, dict) or person.get("seat") != seat_id:
                self.error("seat_consistency", sp, "Seat occupant and character seat must agree.")
        for prop_id, holder in props.items():
            pp = f"{path}.props.{prop_id}"
            if not isinstance(prop_id, str) or not prop_id or "." in prop_id:
                self.error("state_id", pp, "State IDs must be nonempty strings without dots.")
            if holder is None:
                continue
            if not isinstance(holder, str) or holder not in people:
                self.error("prop_holder", pp, "Prop holder must have a character state.")
                continue
            person = people[holder]
            if not isinstance(person, dict) or not isinstance(person.get("holds"), list) or prop_id not in person["holds"]:
                self.error("prop_consistency", pp, "Prop holder and character holds must agree.")
        return state

    def replay(self, segment: dict, path: str, participants: set[str], duration: Any):
        occupancy = segment.get("occupancy_required")
        self.boolean(occupancy, path + ".occupancy_required")
        entry = self.state(segment.get("entry_state"), path + ".entry_state", participants, occupancy is True)
        exit_state = self.state(segment.get("exit_state"), path + ".exit_state", participants, occupancy is True)
        current = copy.deepcopy(entry)
        previous_at = -1.0
        for i, raw_event in enumerate(self.array(segment.get("events"), path + ".events")):
            ep = f"{path}.events[{i}]"
            event = self.obj(raw_event, ep)
            at = event.get("at")
            if not _number(at) or at < 0 or (_number(duration) and at > duration):
                self.error("event_time", ep + ".at", "Event time must be inside the segment.")
            elif at < previous_at:
                self.error("event_order", ep + ".at", "Events must be in nondecreasing time order.")
            else:
                previous_at = at
            self.string(event.get("kind"), ep + ".kind")
            self.string(event.get("reason"), ep + ".reason")
            changes = self.array(event.get("changes"), ep + ".changes")
            if not changes:
                self.error("event_empty", ep + ".changes", "An event must declare concrete state changes.")
            touched = set()
            pending = []
            for j, raw_change in enumerate(changes):
                cp = f"{ep}.changes[{j}]"
                change = self.obj(raw_change, cp)
                target = change.get("path")
                if not isinstance(target, str):
                    self.error("event_path", cp + ".path", "Expected a state path.")
                    continue
                parts = target.split(".")
                permitted = (len(parts) == 3 and parts[0] == "characters" and parts[2] in {"posture", "position", "seat", "holds"}) or (len(parts) == 2 and parts[0] in {"seats", "props"})
                if not permitted:
                    self.error("event_path", cp + ".path", "Only explicit character fields, seat occupants, and prop holders can change.")
                    continue
                if target in touched:
                    self.error("event_duplicate_path", cp + ".path", "An atomic event may change a path only once.")
                touched.add(target)
                container = current
                for part in parts[:-1]:
                    container = container.get(part) if isinstance(container, dict) else None
                if not isinstance(container, dict) or parts[-1] not in container:
                    self.error("event_path", cp + ".path", "State path does not exist in the entry/replayed state.")
                    continue
                if "from" not in change or "to" not in change:
                    self.error("event_change", cp, "Both from and to are required.")
                    continue
                if not _same(container[parts[-1]], change["from"]):
                    self.error("event_precondition", cp + ".from", "The from value does not match the state before this event.")
                    continue
                if _same(change["from"], change["to"]):
                    self.error("event_noop", cp, "A declared change must change its value.")
                pending.append((container, parts[-1], copy.deepcopy(change["to"])))
            for container, key, value in pending:
                container[key] = value
            # Occupancy is an entry/exit constraint. Seat swaps may have an
            # intermediate standing state; all other consistency checks apply.
            self.state(current, ep + ".result", participants, False)
        if not _same(current, exit_state):
            self.error("event_replay", path + ".exit_state", "Replaying explicit event changes does not produce the declared exit state.")

    def run(self, project: Any):
        p = self.obj(project, "$")
        if not _integer(p.get("schema_version")) or p.get("schema_version") != 1:
            self.error("schema_version", "$.schema_version", "Expected schema_version=1.")
        self.string(p.get("project_id"), "$.project_id")
        if not _integer(p.get("revision")) or p.get("revision", -1) < 0:
            self.error("revision", "$.revision", "Revision must be a nonnegative integer.")
        source = self.obj(p.get("source"), "$.source")
        source_bytes = self.file(source, "$.source", required=True)
        source_text = None
        if source_bytes is not None:
            try:
                source_text = source_bytes.decode("utf-8")
            except UnicodeDecodeError:
                self.error("source_encoding", "$.source.path", "Source must be valid UTF-8; bytes are not normalized.")
        settings = self.obj(p.get("settings"), "$.settings")
        minimum, maximum = settings.get("generation_min_seconds"), settings.get("generation_max_seconds")
        for key, value in (("generation_min_seconds", minimum), ("generation_max_seconds", maximum)):
            if not _number(value) or value <= 0:
                self.error("duration_bounds", "$.settings." + key, "Generation bounds must be finite positive numbers.")
        if _number(minimum) and _number(maximum) and minimum > maximum:
            self.error("duration_bounds", "$.settings", "Minimum duration cannot exceed maximum duration.")
        supported = self.array(settings.get("supported_modes"), "$.settings.supported_modes")
        for i, mode in enumerate(supported):
            self.enum(mode, MODES, f"$.settings.supported_modes[{i}]")
        if supported != ["Ref2VA"]:
            self.error("supported_modes", "$.settings.supported_modes", "The supported mode list must be [Ref2VA].")
        self.boolean(settings.get("platform_verified"), "$.settings.platform_verified")
        if self.ready and settings.get("platform_verified") is not True:
            self.error("platform_unverified", "$.settings.platform_verified", "Ready validation requires verified platform capabilities.")
        self.string(settings.get("aspect_ratio"), "$.settings.aspect_ratio")
        self.errors.extend(model_settings_issues(settings))
        if "creation_mode" in settings:
            self.enum(settings["creation_mode"], CREATION_MODES, "$.settings.creation_mode")
        characters, self.characters = self.index(p.get("characters"), "$.characters")
        assets, self.assets = self.index(p.get("assets"), "$.assets")
        lines, self.lines = self.index(p.get("source_lines"), "$.source_lines")
        segments, self.segments = self.index(p.get("segments"), "$.segments")
        scenes, scene_index = self.index(p["scenes"], "$.scenes") if "scenes" in p else ([], {})
        props, prop_index = self.index(p["props"], "$.props") if "props" in p else ([], {})
        for i, scene in enumerate(scenes):
            self.string(scene.get("description"), f"$.scenes[{i}].description")
            if "seats" in scene:
                for seat_id, description in self.obj(scene["seats"], f"$.scenes[{i}].seats").items():
                    self.string(description, f"$.scenes[{i}].seats.{seat_id}")
        for i, prop in enumerate(props):
            self.string(prop.get("description"), f"$.props[{i}].description")
        if not segments:
            self.error("segments_empty", "$.segments", "At least one segment is required.")
        for i, character in enumerate(characters):
            cp = f"$.characters[{i}]"
            for key in ("name", "description", "voice_id"):
                self.string(character.get(key), cp + "." + key)
            entity_type = character.get("entity_type")
            if entity_type is not None and entity_type not in {"individual", "group"}:
                self.error("character_entity_type", cp + ".entity_type", "entity_type must be individual or group when supplied.")
            portrait = character.get("portrait_asset_id")
            if portrait is not None:
                asset = self.assets.get(portrait) if isinstance(portrait, str) else None
                if asset is None:
                    self.error("portrait_unknown", cp + ".portrait_asset_id", "Portrait must name an existing asset.")
                elif asset.get("character_id") != character.get("id") or asset.get("role") != "identity":
                    self.error("portrait_owner", cp + ".portrait_asset_id", "Portrait must be an identity asset belonging to this character.")
                elif asset.get("kind") != "image":
                    self.error("portrait_kind", cp + ".portrait_asset_id", "A portrait asset must be an image; video identity references can be declared separately.")
                elif character.get("entity_type") == "group":
                    self.error("portrait_group", cp + ".portrait_asset_id", "A collective group uses a group visual asset, not a single-person portrait.")
        # Only explicit segment references consume assets. A character's unused
        # portrait or voice asset is a registry candidate, not a hidden input.
        # The caller scopes selected exports by the segments in this project.
        consumed_assets = set()
        pending_assets = []
        for segment in segments:
            references = segment.get("references")
            if isinstance(references, list):
                pending_assets.extend(reference["asset_id"] for reference in references
                                      if isinstance(reference, dict) and isinstance(reference.get("asset_id"), str))
        while pending_assets:
            asset_id = pending_assets.pop()
            if asset_id in consumed_assets:
                continue
            consumed_assets.add(asset_id)
            asset = self.assets.get(asset_id, {})
            dependencies = asset.get("depends_on", [])
            if isinstance(dependencies, list):
                pending_assets.extend(dependency for dependency in dependencies if isinstance(dependency, str))
        for i, asset in enumerate(assets):
            ap = f"$.assets[{i}]"
            self.enum(asset.get("kind"), {"image", "video", "audio"}, ap + ".kind")
            self.enum(asset.get("role"), ROLES, ap + ".role")
            self.enum(asset.get("status"), {"planned", "accepted"}, ap + ".status")
            owner = asset.get("character_id")
            if owner is not None and (not isinstance(owner, str) or owner not in self.characters):
                self.error("asset_character", ap + ".character_id", "Asset character must be known.")
            if asset.get("role") == "identity" and owner is None:
                self.error("asset_character", ap + ".character_id", "An identity asset requires its character owner.")
            if asset.get("role") == "group":
                if asset.get("kind") != "image":
                    self.error("group_kind", ap + ".kind", "A group visual asset must be an image.")
                if owner is None:
                    self.error("group_owner", ap + ".character_id", "A group visual asset requires the collective character it represents.")
                elif self.characters.get(owner, {}).get("entity_type") != "group":
                    self.error("group_owner_type", ap + ".character_id", "A group visual asset must belong to a character declared with entity_type=group.")
            if asset.get("role") == "identity" and owner is not None and self.characters.get(owner, {}).get("entity_type") == "group":
                self.error("identity_group", ap + ".character_id", "A collective entity must use role=group, not a single-person identity asset.")
            scene_owner = asset.get("scene_id")
            if scene_owner is not None:
                if not isinstance(scene_owner, str) or scene_owner not in scene_index:
                    self.error("asset_scene", ap + ".scene_id", "Asset scene must be known.")
            elif asset.get("role") == "space" and scene_index and asset.get("id") not in scene_index:
                self.warning("asset_scene_unlinked", ap + ".scene_id",
                             "Space asset is not linked to a scene; set scene_id so the canvas export can use its display name.")
            accepted = asset.get("status") == "accepted"
            consumed = isinstance(asset.get("id"), str) and asset["id"] in consumed_assets
            self.file(asset, ap, required=accepted or (self.ready and consumed), warn_only=not consumed)
            if not accepted:
                if self.ready and consumed:
                    self.error("asset_not_accepted", ap + ".status", "Consumed ready assets must be accepted local files.")
                else:
                    message = ("Consumed planned asset must be generated and accepted before ready validation." if consumed
                               else "Unused planned asset does not block these segments; accept it before referencing it.")
                    self.warning("asset_planned", ap + ".status", message)
            if asset.get("role") in ("first_frame", "last_frame") and asset.get("kind") != "image":
                self.error("frame_kind", ap + ".kind", "Frame assets must be images.")
            if asset.get("role") == "voice" and asset.get("kind") != "audio":
                self.error("voice_kind", ap + ".kind", "Voice assets must be audio.")
        self.dependencies(self.assets, "$.assets")
        spans = []
        for i, line in enumerate(lines):
            lp = f"$.source_lines[{i}]"
            text_valid = self.string(line.get("text"), lp + ".text", empty=True)
            self.enum(line.get("kind"), {"spoken", "message", "narration", "inner", "system"}, lp + ".kind")
            self.boolean(line.get("audible"), lp + ".audible")
            speaker = line.get("speaker_id")
            if speaker is not None and (not isinstance(speaker, str) or speaker not in self.characters):
                self.error("speaker_unknown", lp + ".speaker_id", "Speaker must be a declared character.")
            if line.get("audible") is True and speaker is None:
                self.error("speaker_missing", lp + ".speaker_id", "An audible source unit requires a declared speaker.")
            start, end = line.get("start"), line.get("end")
            if not _integer(start) or not _integer(end) or start < 0 or end <= start:
                self.error("source_span", lp, "Source indices must be integers with 0 <= start < end.")
            elif source_text is not None:
                if end > len(source_text) or (text_valid and source_text[start:end] != line["text"]):
                    self.error("source_text", lp + ".text", "Declared text must exactly match the raw source slice, including punctuation.")
                spans.append((start, end, lp))
        furthest = -1
        for start, end, lp in sorted(spans):
            if start < furthest:
                self.error("source_overlap", lp, "Declared source units must not overlap.")
            furthest = max(furthest, end)
        self.dependencies(self.segments, "$.segments")
        audio_counts = {identifier: 0 for identifier in self.lines}
        last_audio_offset = -1
        previous = None
        for i, segment in enumerate(segments):
            sp = f"$.segments[{i}]"
            self.string(segment.get("scene_id"), sp + ".scene_id")
            if "scenes" in p and isinstance(segment.get("scene_id"), str) and segment["scene_id"] not in scene_index:
                self.error("scene_unknown", sp + ".scene_id", "Scene ID must exist in the supplied scene registry.")
            if "props" in p:
                for boundary in ("entry_state", "exit_state"):
                    state_props = segment.get(boundary, {}).get("props", {}) if isinstance(segment.get(boundary), dict) else {}
                    if isinstance(state_props, dict):
                        for prop_id in state_props:
                            if prop_id not in prop_index:
                                self.error("prop_unknown", f"{sp}.{boundary}.props.{prop_id}", "Prop ID must exist in the supplied prop registry.")
            duration = segment.get("duration")
            if not _number(duration) or duration <= 0:
                self.error("duration", sp + ".duration", "Duration must be a finite positive number.")
            elif (_number(minimum) and duration < minimum) or (_number(maximum) and duration > maximum):
                self.error("duration", sp + ".duration", "Duration falls outside configured generation limits.")
            mode = segment.get("mode")
            mode_valid = self.enum(mode, MODES, sp + ".mode")
            if mode_valid and mode not in supported:
                self.error("mode_unsupported", sp + ".mode", "Mode is not supported by the declared platform settings.")
            participants = set(self.id_list(segment.get("characters"), sp + ".characters", self.characters, "character_unknown"))
            references = self.array(segment.get("references"), sp + ".references")
            roles = []
            seen_refs = set()
            for j, raw_reference in enumerate(references):
                rp = f"{sp}.references[{j}]"
                reference = self.obj(raw_reference, rp)
                asset_id, role = reference.get("asset_id"), reference.get("role")
                if self.enum(role, ROLES, rp + ".role"):
                    roles.append(role)
                if not isinstance(asset_id, str) or asset_id not in self.assets:
                    self.error("reference_unknown", rp + ".asset_id", "Reference must name a declared asset.")
                    continue
                if asset_id in seen_refs:
                    self.error("reference_duplicate", rp + ".asset_id", "An asset may be referenced only once per segment.")
                seen_refs.add(asset_id)
                asset = self.assets[asset_id]
                if asset.get("role") != role:
                    self.error("reference_role", rp + ".role", "Reference role must match the declared asset role.")
                if role == "identity" and (not isinstance(asset.get("character_id"), str) or asset["character_id"] not in participants):
                    self.error("reference_identity", rp, "Identity reference must belong to a participant in this segment.")
                if role == "group":
                    group_owner = asset.get("character_id")
                    if group_owner not in participants or self.characters.get(group_owner, {}).get("entity_type") != "group":
                        self.error("reference_group", rp, "Group visual reference must belong to a collective participant in this segment.")
            if not references:
                self.error("mode_references", sp + ".references", "Ref2VA requires reference assets.")
            for role in ("first_frame", "last_frame"):
                count = roles.count(role)
                if count > 1:
                    self.error("mode_frame", sp + ".references", f"Only one {role} reference is permitted.")
            transition = self.obj(segment.get("transition"), sp + ".transition")
            kind = transition.get("kind")
            self.enum(kind, {"continuous", "cut", "time_jump", "new_scene"}, sp + ".transition.kind")
            if kind in ("time_jump", "new_scene"):
                self.string(transition.get("reason"), sp + ".transition.reason")
            if previous is not None and kind in ("continuous", "cut"):
                if segment.get("scene_id") != previous.get("scene_id"):
                    self.error("transition_scene", sp + ".transition", "A scene change requires new_scene or time_jump with a reason.")
                elif not _same(segment.get("entry_state"), previous.get("exit_state")):
                    self.error("continuity", sp + ".entry_state", "A continuous/cut segment must start in the previous same-scene exit state.")
            self.replay(segment, sp, participants, duration)
            physical, instance_ids = set(), set()
            entry_people = segment.get("entry_state", {}).get("characters", {}) if isinstance(segment.get("entry_state"), dict) else {}
            exit_people = segment.get("exit_state", {}).get("characters", {}) if isinstance(segment.get("exit_state"), dict) else {}
            for j, raw_instance in enumerate(self.array(segment.get("visible_instances"), sp + ".visible_instances")):
                ip = f"{sp}.visible_instances[{j}]"
                instance = self.obj(raw_instance, ip)
                instance_id = instance.get("instance_id")
                if self.string(instance_id, ip + ".instance_id"):
                    if instance_id in instance_ids:
                        self.error("duplicate_instance", ip + ".instance_id", "Visible instance IDs must be unique within a segment.")
                    instance_ids.add(instance_id)
                person = instance.get("character_id")
                if not isinstance(person, str) or person not in self.characters or person not in participants:
                    self.error("instance_character", ip + ".character_id", "Visible instance must name a declared participant.")
                    continue
                representation = instance.get("representation")
                self.enum(representation, {"physical", "phone_image", "memory", "group"}, ip + ".representation")
                entity_type = self.characters.get(person, {}).get("entity_type")
                if representation == "group":
                    if entity_type != "group":
                        self.error("instance_group_type", ip + ".representation", "representation=group requires a character declared with entity_type=group.")
                    if (not isinstance(entry_people, dict) or not isinstance(exit_people, dict)
                            or person not in entry_people or person not in exit_people):
                        self.error("instance_state", ip, "A visible group instance requires entry and exit group states.")
                    if not any(reference.get("role") == "group"
                               and self.assets.get(reference.get("asset_id"), {}).get("character_id") == person
                               for reference in references if isinstance(reference, dict)):
                        self.error("group_reference_missing", ip, "A visible group instance requires its matching role=group image in segment references.")
                elif entity_type == "group" and representation == "physical":
                    self.error("instance_group_representation", ip + ".representation", "A collective entity must use representation=group, not physical.")
                if representation == "physical":
                    if person in physical:
                        self.error("duplicate_physical", ip, "A character may have only one physical instance per segment.")
                    physical.add(person)
                    if not isinstance(entry_people, dict) or not isinstance(exit_people, dict) or person not in entry_people or person not in exit_people:
                        self.error("instance_state", ip, "A physical instance requires entry and exit character states.")
            audio_order = []
            for j, raw_dialogue in enumerate(self.array(segment.get("dialogue"), sp + ".dialogue")):
                dp = f"{sp}.dialogue[{j}]"
                dialogue = self.obj(raw_dialogue, dp)
                line_id = dialogue.get("line_id")
                line = self.lines.get(line_id) if isinstance(line_id, str) else None
                if line is None:
                    self.error("dialogue_line", dp + ".line_id", "Dialogue must refer to a declared source unit.")
                self.string(dialogue.get("text"), dp + ".text", empty=True)
                if line is not None and dialogue.get("text") != line.get("text"):
                    self.error("dialogue_text", dp + ".text", "Dialogue text must preserve the source unit verbatim, including punctuation.")
                channel = dialogue.get("channel")
                self.enum(channel, CHANNELS, dp + ".channel")
                self.string(dialogue.get("delivery"), dp + ".delivery")
                start, end = dialogue.get("start"), dialogue.get("end")
                window_ok = _number(start) and _number(end) and start >= 0 and start < end and _number(duration) and end <= duration
                if not window_ok:
                    self.error("dialogue_window", dp, "Dialogue needs a positive time window inside the segment.")
                estimated = dialogue.get("estimated_seconds")
                if estimated is not None:
                    if not _number(estimated) or estimated < 0:
                        self.error("dialogue_estimate", dp + ".estimated_seconds", "Estimate must be a finite nonnegative number.")
                    elif window_ok and estimated > end - start:
                        self.error("dialogue_fit", dp + ".estimated_seconds", "Estimated speech exceeds its allocated time window.")
                if isinstance(channel, str) and channel in AUDIO_CHANNELS and line is not None:
                    audio_counts[line_id] += 1
                    if _number(start) and _integer(line.get("start")):
                        audio_order.append((start, j, line["start"], dp))
                    if line.get("audible") is not True:
                        self.error("dialogue_not_audible", dp + ".channel", "This source unit was not declared audible.")
                    speaker_id = line.get("speaker_id")
                    speaker = self.characters.get(speaker_id) if isinstance(speaker_id, str) else None
                    if not isinstance(dialogue.get("voice_id"), str) or not dialogue.get("voice_id") or speaker is None or dialogue.get("voice_id") != speaker.get("voice_id"):
                        self.error("speaker_drift", dp + ".voice_id", "Audio voice must match the declared source speaker's voice.")
                    if channel == "diegetic" and speaker_id not in participants:
                        self.error("dialogue_speaker", dp, "Diegetic speaker must be a segment participant.")
                if channel == "on_screen_text" and dialogue.get("voice_id") not in (None, ""):
                    self.error("screen_voice", dp + ".voice_id", "On-screen text has no audio voice; declare a separate audio occurrence when intentional.")
            for _, _, source_offset, dp in sorted(audio_order):
                if source_offset < last_audio_offset:
                    self.error("dialogue_order", dp + ".line_id", "Audio source units must preserve their raw-source order.")
                last_audio_offset = max(last_audio_offset, source_offset)
            prompt = self.obj(segment.get("prompt"), sp + ".prompt")
            for field in ("visual", "camera", "soundscape", "music"):
                self.string(prompt.get(field), sp + ".prompt." + field)
            if "performance" in prompt:
                self.string(prompt.get("performance"), sp + ".prompt.performance")
            previous = segment
        for line_id, line in self.lines.items():
            if line.get("audible") is True and audio_counts[line_id] != 1:
                self.error("audible_coverage", "$.source_lines." + line_id, f"Audible source unit must occur once as audio; found {audio_counts[line_id]}.")


def validate(project: Any, base_dir: Path, ready: bool = False) -> dict:
    """Return structured issues; malformed JSON values never escape as exceptions.

    Draft mode permits planned assets with warnings. Ready mode requires all
    consumed assets and their transitive dependencies to be accepted, readable,
    hash-matching files and requires platform_verified=true. Unused asset file
    issues are warnings. Source integrity is mandatory in both modes.
    """
    try:
        checks = _Checks(base_dir, ready)
    except (TypeError, ValueError, OSError) as exc:
        return {"ok": False, "errors": [{"code": "base_dir", "path": "$", "message": str(exc)}], "warnings": []}
    try:
        checks.run(project)
    except (TypeError, ValueError, KeyError, AttributeError, IndexError, RecursionError, OverflowError, OSError) as exc:
        # A malformed nested value must fail closed, including excessively deep
        # input. This is a final guard; ordinary schema failures get exact paths.
        checks.error("malformed_project", "$", f"Malformed project data: {type(exc).__name__}: {exc}")
    return {"ok": not checks.errors, "errors": checks.errors, "warnings": checks.warnings}


def segment_fingerprint(project: dict, segment_id: str) -> str:
    """Hash semantic inputs plus transitive upstream segment/asset records.

    Revision and outputs are excluded: recording acceptance cannot invalidate
    itself. Asset bytes must separately be checked with validate(..., ready=True).
    Unknown/malformed references raise ValueError. Call validate first to reject
    dependency cycles and other invalid contracts.
    """
    if not isinstance(project, dict) or not isinstance(segment_id, str):
        raise ValueError("Project object and segment ID are required.")
    try:
        segments = {record["id"]: record for record in project["segments"]}
        characters = {record["id"]: record for record in project["characters"]}
        assets = {record["id"]: record for record in project["assets"]}
        if segment_id not in segments:
            raise ValueError(f"Unknown segment: {segment_id}")
        included_segments, included_assets, included_characters = {}, {}, {}
        pending = [segment_id]
        while pending:
            current = pending.pop()
            if current in included_segments:
                continue
            segment = segments[current]
            included_segments[current] = {key: value for key, value in segment.items() if key != "outputs"}
            pending.extend(segment.get("depends_on", []))
            for person_id in segment.get("characters", []):
                included_characters[person_id] = characters[person_id]
            # Voiceover speakers can be absent from the visible participants.
            line_ids = {d["line_id"] for d in segment.get("dialogue", [])}
            for line in project.get("source_lines", []):
                if line.get("id") in line_ids and line.get("speaker_id") is not None:
                    person_id = line["speaker_id"]
                    included_characters[person_id] = characters[person_id]
            for reference in segment.get("references", []):
                included_assets[reference["asset_id"]] = assets[reference["asset_id"]]
        # Portrait and voice assets enter the fingerprint only through explicit
        # references or their dependency closure, matching ready validation.
        pending_assets = list(included_assets)
        expanded = set()
        while pending_assets:
            current = pending_assets.pop()
            if current in expanded:
                continue
            expanded.add(current)
            for dependency in assets[current].get("depends_on", []):
                included_assets[dependency] = assets[dependency]
                pending_assets.append(dependency)
        used_line_ids = {d["line_id"] for segment in included_segments.values() for d in segment.get("dialogue", [])}
        used_scene_ids = {segment.get("scene_id") for segment in included_segments.values()}
        used_prop_ids = {prop_id for segment in included_segments.values()
                         for boundary in ("entry_state", "exit_state")
                         for prop_id in segment.get(boundary, {}).get("props", {})}
        payload = {
            "fingerprint_version": 1,
            "schema_version": project.get("schema_version"),
            "project_id": project.get("project_id"),
            "source": project.get("source"),
            "settings": project.get("settings"),
            "source_lines": {line["id"]: line for line in project.get("source_lines", []) if line.get("id") in used_line_ids},
            "scenes": {scene["id"]: scene for scene in project.get("scenes", []) if scene.get("id") in used_scene_ids},
            "props": {prop["id"]: prop for prop in project.get("props", []) if prop.get("id") in used_prop_ids},
            "characters": included_characters,
            "assets": included_assets,
            "segments": included_segments,
        }
        encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()
    except (TypeError, KeyError, AttributeError, RecursionError, OverflowError) as exc:
        raise ValueError(f"Cannot fingerprint malformed project: {exc}") from exc
