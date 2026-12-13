#!/usr/bin/env python3
"""Read local media evidence and validate a human-authored review (stdlib only).

Metadata and extracted frames are observations, never proof of visual quality,
audibility, speech content, speaker identity, or a successful creative result.
Call ``inspect_media`` immediately before ``check_review``. The caller must also
compare review.segment_fingerprint with its current canonical plan fingerprint.
No media is generated, uploaded, installed, or downloaded by this module.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import unicodedata


CHECK_NAMES = ("identity", "continuity", "performance", "dialogue")
_GENERIC_NOTES = {"pass", "passed", "ok", "okay", "good", "done", "yes", "n/a", "na", "not applicable", "todo", "tbd", "placeholder", "通过", "正常", "无", "没问题", "不适用", "待审核", "待复核", "待确认", "检查通过", "对白通过"}
_GENERIC_NOTE_CONTENT = {"".join(char for char in note if char.isalnum()) for note in _GENERIC_NOTES}


def _finite(value):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def _number(value):
    try:
        number = float(value)
    except (ValueError, TypeError, OverflowError):
        return None
    return number if math.isfinite(number) and number >= 0 else None


def find_media_tool(name: str) -> str | None:
    """Find an existing ffmpeg/ffprobe; never install or search whole drives."""
    if name not in {"ffmpeg", "ffprobe"}:
        raise ValueError("Only ffmpeg and ffprobe are supported")
    executable = name + (".exe" if os.name == "nt" else "")
    candidates = []
    configured = os.environ.get(name.upper() + "_BINARY")
    if configured:
        candidates.append(Path(configured))
    found = shutil.which(name)
    if found:
        candidates.append(Path(found))
    sibling = shutil.which("ffprobe" if name == "ffmpeg" else "ffmpeg")
    if sibling:
        candidates.append(Path(sibling).parent / executable)
    candidates.extend(Path(root) / executable for root in (
        "C:/ffmpeg/bin", "C:/Program Files/ffmpeg/bin", "C:/ProgramData/chocolatey/bin",
        "/usr/bin", "/usr/local/bin", "/opt/homebrew/bin",
    ))
    local_app = os.environ.get("LOCALAPPDATA")
    if local_app:
        packages = Path(local_app) / "Microsoft/WinGet/Packages"
        if packages.is_dir():
            for pattern in ("*FFmpeg*/bin/" + executable, "*FFmpeg*/*/bin/" + executable):
                candidates.extend(sorted(packages.glob(pattern)))
    candidates.append(Path.home() / "scoop/apps/ffmpeg/current/bin" / executable)
    for candidate in candidates:
        if candidate.is_file() and (os.name == "nt" or os.access(candidate, os.X_OK)):
            return str(candidate.resolve())
    return None


def _run(arguments):
    try:
        result = subprocess.run(arguments, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(f"Local media tool failed: {exc}") from exc
    if result.returncode:
        raise RuntimeError(f"Local media tool failed ({result.returncode}): {result.stderr[-1800:].strip()}")
    return result.stdout


def _sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _stream_summary(stream):
    fields = ("index", "codec_type", "codec_name", "codec_long_name", "duration", "width", "height", "pix_fmt", "r_frame_rate", "avg_frame_rate", "sample_rate", "channels", "channel_layout", "bit_rate", "nb_frames", "start_time")
    return {key: stream[key] for key in fields if key in stream}


def inspect_media(path, output_dir=None) -> dict:
    """Observe a local file; optionally extract first/near-last video frames.

    Raises FileNotFoundError for a missing file and RuntimeError for unavailable
    ffprobe, unreadable media, or a file changed during inspection. Frame failures
    are warnings. ``has_audio`` means a stream exists, not audible speech.
    """
    source = Path(path).expanduser().resolve(strict=True)
    if not source.is_file():
        raise FileNotFoundError(f"Media is not a regular file: {source}")
    before = source.stat()
    ffprobe = find_media_tool("ffprobe")
    if not ffprobe:
        raise RuntimeError("ffprobe is unavailable; use an existing local installation, no download was attempted")
    try:
        probe = json.loads(_run([ffprobe, "-v", "error", "-show_format", "-show_streams", "-of", "json", str(source)]))
    except (ValueError, TypeError) as exc:
        raise RuntimeError("ffprobe did not return readable JSON") from exc
    streams = probe.get("streams", [])
    videos = [_stream_summary(stream) for stream in streams if stream.get("codec_type") == "video" and not stream.get("disposition", {}).get("attached_pic")]
    audios = [_stream_summary(stream) for stream in streams if stream.get("codec_type") == "audio"]
    duration = _number(probe.get("format", {}).get("duration"))
    if duration is None:
        known = [_number(stream.get("duration")) for stream in streams]
        duration = max((value for value in known if value is not None), default=None)
    digest = _sha256(source)
    info = {
        "status": "observed", "path": str(source), "sha256": digest,
        "size_bytes": before.st_size, "duration_seconds": duration, "duration": duration,
        "video_streams": videos, "audio_streams": audios,
        "has_video": bool(videos), "has_audio": bool(audios),
        "format_name": probe.get("format", {}).get("format_name"),
        "frames": {}, "tool_paths": {"ffprobe": ffprobe}, "warnings": [],
        "audibility_automatically_verified": False,
        "dialogue_automatically_verified": False,
        "limits": "Stream metadata does not establish audible speech, silence, speaker identity, continuity, performance, or creative quality.",
    }
    if duration is None:
        info["warnings"].append("Duration is unavailable; review evidence bounds cannot be verified.")
    if output_dir is not None and videos:
        ffmpeg = find_media_tool("ffmpeg")
        info["tool_paths"]["ffmpeg"] = ffmpeg
        if not ffmpeg:
            info["warnings"].append("ffmpeg is unavailable; no frames were extracted.")
        else:
            destination = Path(output_dir).expanduser().resolve()
            destination.mkdir(parents=True, exist_ok=True)
            # Hash-based names prevent collisions between revisions of one file.
            first = destination / f"{source.stem}-{digest[:16]}-first.png"
            last = destination / f"{source.stem}-{digest[:16]}-last.png"
            try:
                _run([ffmpeg, "-v", "error", "-nostdin", "-y", "-i", str(source), "-map", f"0:{videos[0]['index']}", "-frames:v", "1", "-update", "1", str(first)])
                if first.is_file():
                    info["frames"]["first"] = str(first)
                # Seek to a short tail, then overwrite one PNG with each decoded
                # frame, retaining the actual last decoded frame in that tail.
                tail = min(duration, 2.0) if duration and duration > 0 else None
                if tail:
                    _run([ffmpeg, "-v", "error", "-nostdin", "-y", "-sseof", str(-tail), "-i", str(source), "-map", f"0:{videos[0]['index']}", "-an", "-update", "1", str(last)])
                    if last.is_file():
                        info["frames"]["last"] = str(last)
                    else:
                        info["warnings"].append("No last frame was decoded from the media tail.")
            except RuntimeError as exc:
                info["warnings"].append(f"Frame extraction incomplete: {exc}")
    after = source.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise RuntimeError("Media changed during inspection; inspect the stable file again")
    return info


def _specific_note(value):
    if not isinstance(value, str):
        return False
    # This rejects empty/generic placeholders. Whether an observation is true
    # still requires a human; text validation cannot establish that somebody
    # actually watched or listened to the file.
    content = "".join(char for char in value.casefold() if char.isalnum())
    return bool(content) and content not in _GENERIC_NOTE_CONTENT


def _expected_characters(segment):
    return segment.get("characters", segment.get("character_ids", []))


def _normalized_text(text, mode):
    if mode == "literal":
        return text
    return "".join(char for char in text if not char.isspace() and not unicodedata.category(char).startswith("P"))


def check_review(media_info, review, segment, project) -> dict:
    """Validate explicit human evidence against freshly observed local media.

    ``ok`` means the supplied review passes structural/evidence gates; it never
    means this module watched, listened, transcribed, or verified visual quality.
    Settings: duration_tolerance_seconds (default .25), duration_mismatch_policy
    ('error'/'warning', default 'error'), review_not_applicable_checks (default
    ['continuity', 'performance']), transcript_comparison ('literal' or
    'ignore_punctuation'). A transcript is human-supplied, optional, and compared
    only as text. Its speaker_id is not treated as voice identity evidence.
    """
    result = {"ok": False, "errors": [], "warnings": [], "observations": {
        "human_review_required": True,
        "quality_automatically_verified": False,
        "audibility_automatically_verified": False,
        "dialogue_automatically_verified": False,
        "voice_identity_automatically_verified": False,
    }}

    def issue(code, path, message, warning=False):
        result["warnings" if warning else "errors"].append({"code": code, "path": path, "message": message})

    for name, value in (("media_info", media_info), ("review", review), ("segment", segment), ("project", project)):
        if not isinstance(value, dict):
            issue("INVALID_OBJECT", name, f"{name} must be an object")
    if result["errors"]:
        return result
    settings = project.get("settings", {})
    if not isinstance(settings, dict):
        issue("INVALID_SETTINGS", "project.settings", "settings must be an object")
        settings = {}
    duration = media_info.get("duration_seconds", media_info.get("duration"))
    valid_duration = _finite(duration) and duration > 0
    if not valid_duration:
        issue("MEDIA_DURATION_UNAVAILABLE", "media_info.duration_seconds", "A positive actual duration is required to verify evidence bounds")
    if not media_info.get("video_streams"):
        issue("MEDIA_VIDEO_MISSING", "media_info.video_streams", "The reviewed output needs an observed video stream")
    observed_hash = media_info.get("sha256")
    if not isinstance(observed_hash, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", observed_hash):
        issue("MEDIA_HASH_INVALID", "media_info.sha256", "A freshly observed SHA-256 is required")
    if not isinstance(review.get("media_sha256"), str) or review["media_sha256"] != observed_hash:
        issue("REVIEW_MEDIA_MISMATCH", "review.media_sha256", "Review hash must match this exact media file")
    if not isinstance(review.get("segment_fingerprint"), str) or not review["segment_fingerprint"].strip():
        issue("REVIEW_FINGERPRINT_MISSING", "review.segment_fingerprint", "Include the current segment fingerprint; the caller must verify it against the plan")
    expected_duration = segment.get("duration", segment.get("duration_seconds"))
    if not _finite(expected_duration) or expected_duration <= 0:
        issue("INVALID_SEGMENT_DURATION", "segment.duration", "Planned duration must be a positive finite number")
    tolerance = settings.get("duration_tolerance_seconds", .25)
    if not _finite(tolerance) or tolerance < 0:
        issue("INVALID_TOLERANCE", "project.settings.duration_tolerance_seconds", "Tolerance must be a nonnegative finite number")
        tolerance = .25
    policy = settings.get("duration_mismatch_policy", "error")
    if not isinstance(policy, str) or policy not in {"error", "warning", "fail", "warn"}:
        issue("INVALID_DURATION_POLICY", "project.settings.duration_mismatch_policy", "Use error or warning")
        policy = "error"
    if valid_duration and _finite(expected_duration) and abs(duration - expected_duration) > tolerance + 1e-9:
        issue("MEDIA_DURATION_MISMATCH", "media_info.duration_seconds", f"Observed {duration:g}s; planned {expected_duration:g}s; tolerance {tolerance:g}s", warning=policy in {"warning", "warn"})
    dialogue = segment.get("dialogue", [])
    if not isinstance(dialogue, list):
        issue("INVALID_DIALOGUE", "segment.dialogue", "Dialogue must be a list")
        dialogue = []
    for index, line in enumerate(dialogue):
        if not isinstance(line, dict) or not isinstance(line.get("channel"), str) or not isinstance(line.get("text"), str):
            issue("INVALID_DIALOGUE_ENTRY", f"segment.dialogue[{index}]", "Dialogue entries need explicit text and channel")
    if not isinstance(_expected_characters(segment), list):
        issue("INVALID_SEGMENT_CHARACTERS", "segment.characters", "Expected characters must be a list")
    spoken = [line for line in dialogue if isinstance(line, dict) and line.get("channel") != "on_screen_text"]
    audio_exists = bool(media_info.get("audio_streams"))
    result["observations"].update({"expected_spoken_dialogue": bool(spoken), "audio_stream_present": audio_exists})
    if spoken and not audio_exists:
        issue("SPOKEN_AUDIO_MISSING", "media_info.audio_streams", "Spoken dialogue requires an actual audio stream; subtitles do not supply audio")

    def check_evidence(evidence, path):
        if not isinstance(evidence, list) or not evidence:
            issue("EVIDENCE_REQUIRED", path, "Provide nonempty timestamped human observations")
            return
        for index, item in enumerate(evidence):
            item_path = f"{path}[{index}]"
            if not isinstance(item, dict):
                issue("INVALID_EVIDENCE", item_path, "Evidence must be an object")
                continue
            start, end = item.get("start"), item.get("end")
            if not (_finite(start) and _finite(end) and 0 <= start < end):
                issue("INVALID_EVIDENCE_TIME", item_path, "Use finite times with 0 <= start < end")
            elif valid_duration and end > duration + 1e-6:
                issue("EVIDENCE_OUT_OF_BOUNDS", item_path, f"Evidence ends after actual duration {duration:g}s")
            if not _specific_note(item.get("note")):
                issue("EVIDENCE_NOTE_REQUIRED", item_path + ".note", "Describe a specific observed detail, not just pass or OK")

    checks = review.get("checks")
    if not isinstance(checks, dict):
        issue("REVIEW_CHECKS_REQUIRED", "review.checks", "Provide identity, continuity, performance, and dialogue check objects")
        checks = {}
    allowed_na = settings.get("review_not_applicable_checks", ["continuity", "performance"])
    if not isinstance(allowed_na, list) or any(name not in CHECK_NAMES for name in allowed_na):
        issue("INVALID_NA_POLICY", "project.settings.review_not_applicable_checks", "Use a list of check names")
        allowed_na = []
    for name in CHECK_NAMES:
        check = checks.get(name)
        check_path = "review.checks." + name
        if not isinstance(check, dict):
            issue("REVIEW_CHECK_MISSING", check_path, "An explicit check object is required")
            continue
        status = check.get("status")
        if not isinstance(status, str) or status not in {"pass", "fail", "not_applicable"}:
            issue("INVALID_CHECK_STATUS", check_path + ".status", "Use pass, fail, or not_applicable")
        elif status == "fail":
            issue("HUMAN_CHECK_FAILED", check_path + ".status", "Human review reports a failure")
        elif status == "not_applicable":
            permitted = (name == "identity" and not _expected_characters(segment)) or (name == "dialogue" and not spoken) or (name in {"continuity", "performance"} and name in allowed_na)
            if not permitted:
                issue("CHECK_NOT_APPLICABLE_FORBIDDEN", check_path + ".status", "This planned segment requires the check")
            if not _specific_note(check.get("reason")):
                issue("NA_REASON_REQUIRED", check_path + ".reason", "Explain specifically why the check does not apply")
        check_evidence(check.get("evidence"), check_path + ".evidence")

    if "transcript" in review:
        transcript = review["transcript"]
        mode = review.get("transcript_comparison", settings.get("transcript_comparison", "literal"))
        if not isinstance(mode, str) or mode not in {"literal", "ignore_punctuation"}:
            issue("INVALID_TRANSCRIPT_COMPARISON", "review.transcript_comparison", "Only literal and ignore_punctuation text comparisons are supported")
            mode = "literal"
        if not isinstance(transcript, list) or (spoken and not transcript):
            issue("INVALID_TRANSCRIPT", "review.transcript", "Supply a nonempty timestamped transcript for spoken dialogue, or omit transcript and review manually")
        else:
            transcribed = []
            for index, item in enumerate(transcript):
                path = f"review.transcript[{index}]"
                if not isinstance(item, dict):
                    issue("INVALID_TRANSCRIPT_ENTRY", path, "Transcript entry must be an object")
                    continue
                start, end = item.get("start"), item.get("end")
                if not (_finite(start) and _finite(end) and 0 <= start < end):
                    issue("INVALID_TRANSCRIPT_TIME", path, "Use finite times with 0 <= start < end")
                elif valid_duration and end > duration + 1e-6:
                    issue("TRANSCRIPT_OUT_OF_BOUNDS", path, "Transcript extends beyond actual media duration")
                text = item.get("text")
                if not isinstance(text, str) or not text.strip():
                    issue("TRANSCRIPT_TEXT_REQUIRED", path + ".text", "Supply observed words")
                else:
                    transcribed.append(text)
                if "speaker_id" in item and not isinstance(item["speaker_id"], str):
                    issue("INVALID_TRANSCRIPT_SPEAKER", path + ".speaker_id", "Speaker label must be text; it is not automatic voice identity evidence")
            expected = "".join(str(line.get("text", "")) for line in spoken)
            actual = "".join(transcribed)
            matches = _normalized_text(expected, mode) == _normalized_text(actual, mode)
            result["observations"]["transcript_text_comparison"] = {"mode": mode, "matches": matches, "source": "supplied_transcript", "voice_identity_verified": False}
            if not matches:
                issue("DIALOGUE_TRANSCRIPT_MISMATCH", "review.transcript", "Supplied transcript text differs from planned spoken dialogue")
    elif spoken:
        issue("MANUAL_DIALOGUE_EVIDENCE", "review.checks.dialogue", "No transcript supplied; acceptance depends on the specific human listening observations", warning=True)
    result["ok"] = not result["errors"]
    return result
