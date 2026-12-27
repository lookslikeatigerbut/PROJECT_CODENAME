#!/usr/bin/env python3
"""Zero-token content validator and static bundle generator for PROJECT_CODENAME."""

from __future__ import annotations

import argparse
import json
import sys
from collections import deque
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
SCHEMA_PATH = REPO_ROOT / "04_CONTENT" / "schema" / "card_schema_v1.json"
CHAPTERS_DIR = REPO_ROOT / "04_CONTENT" / "chapters"
BUNDLE_PATH = REPO_ROOT / "03_ENGINE" / "generated" / "content_bundle.js"

RESOURCE_KEYS = ("funds", "exposure", "trust", "morale")


def is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def is_non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and len(value.strip()) > 0


def check_unknown_keys(obj: dict[str, Any], allowed: set[str], ctx: str, errors: list[str]) -> None:
    extra = sorted(set(obj.keys()) - allowed)
    if extra:
        errors.append(f"{ctx}: 허용되지 않은 필드 {extra}")


def load_schema_enums(schema_path: Path) -> dict[str, Any]:
    if not schema_path.is_file():
        raise FileNotFoundError(f"스키마 파일을 찾을 수 없습니다: {schema_path}")
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    card_props = schema["$defs"]["card"]["properties"]
    voice_props = schema["$defs"]["voice_comment"]["properties"]
    collapse_props = schema["$defs"]["collapse_ending"]["properties"]
    return {
        "schema_version": schema["properties"]["schema_version"]["const"],
        "day_min": card_props["day"]["minimum"],
        "day_max": card_props["day"]["maximum"],
        "time_slots": set(card_props["time_slot"]["enum"]),
        "kinds": set(card_props["kind"]["enum"]),
        "speakers": set(card_props["speaker"]["enum"]),
        "voices": set(voice_props["voice"]["enum"]),
        "collapse_ops": set(collapse_props["op"]["enum"]),
        "resources": set(RESOURCE_KEYS),
    }


def validate_condition(
    cond: Any,
    ctx: str,
    enums: dict[str, Any],
    errors: list[str],
    referenced_flags: set[str],
) -> None:
    if not isinstance(cond, dict):
        errors.append(f"{ctx}: 객체(object)여야 합니다.")
        return

    allowed = {"require_flags", "forbid_flags", "min_resources", "max_resources"}
    check_unknown_keys(cond, allowed, ctx, errors)

    for key in ("require_flags", "forbid_flags"):
        if key in cond:
            val = cond[key]
            if not isinstance(val, list) or not all(is_non_empty_str(x) for x in val):
                errors.append(f"{ctx}.{key}: 비어 있지 않은 문자열 배열이어야 합니다.")
            else:
                referenced_flags.update(val)

    for key in ("min_resources", "max_resources"):
        if key in cond:
            val = cond[key]
            if not isinstance(val, dict):
                errors.append(f"{ctx}.{key}: 객체(object)여야 합니다.")
                continue
            check_unknown_keys(val, enums["resources"], f"{ctx}.{key}", errors)
            for rk, rv in val.items():
                if rk in enums["resources"] and (not is_strict_int(rv) or rv < 0 or rv > 100):
                    errors.append(f"{ctx}.{key}.{rk}: 0~100 범위의 정수여야 합니다.")


def validate_ui_labels(ui_labels: Any, ctx: str, enums: dict[str, Any], errors: list[str]) -> None:
    if not isinstance(ui_labels, dict):
        errors.append(f"{ctx}: 객체(object)여야 합니다.")
        return
    section_keys = {
        "resources": enums["resources"],
        "voices": enums["voices"],
        "speakers": enums["speakers"],
        "time_slots": enums["time_slots"],
    }
    check_unknown_keys(ui_labels, set(section_keys.keys()), ctx, errors)
    for sec, valid_keys in section_keys.items():
        if sec not in ui_labels:
            continue
        sec_obj = ui_labels[sec]
        if not isinstance(sec_obj, dict):
            errors.append(f"{ctx}.{sec}: 객체(object)여야 합니다.")
            continue
        check_unknown_keys(sec_obj, valid_keys, f"{ctx}.{sec}", errors)
        for k, v in sec_obj.items():
            if not is_non_empty_str(v):
                errors.append(f"{ctx}.{sec}.{k}: 비어 있지 않은 문자열이어야 합니다.")


def validate_chapter(path: Path, enums: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    rel = path.relative_to(REPO_ROOT)

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return None, [f"{rel}: JSON 파싱 실패 ({exc})"], []

    if not isinstance(data, dict):
        return None, [f"{rel}: 최상위 구조가 JSON 객체가 아닙니다."], []

    top_allowed = {
        "schema_version",
        "chapter_id",
        "title",
        "start_card_id",
        "initial_resources",
        "ui_labels",
        "collapse_endings",
        "cards",
    }
    check_unknown_keys(data, top_allowed, str(rel), errors)

    if data.get("schema_version") != enums["schema_version"]:
        errors.append(f"{rel}: schema_version은 '{enums['schema_version']}'이어야 합니다.")
    for req_str in ("chapter_id", "title", "start_card_id"):
        if not is_non_empty_str(data.get(req_str)):
            errors.append(f"{rel}: '{req_str}'는 비어 있지 않은 문자열이어야 합니다.")

    init_res = data.get("initial_resources")
    if not isinstance(init_res, dict):
        errors.append(f"{rel}: 'initial_resources' 객체가 필요합니다.")
    else:
        check_unknown_keys(init_res, enums["resources"], f"{rel}.initial_resources", errors)
        for rk in RESOURCE_KEYS:
            if rk not in init_res:
                errors.append(f"{rel}.initial_resources: '{rk}' 누락")
            elif not is_strict_int(init_res[rk]) or init_res[rk] < 0 or init_res[rk] > 100:
                errors.append(f"{rel}.initial_resources.{rk}: 0~100 정수여야 합니다.")

    if "ui_labels" in data:
        validate_ui_labels(data["ui_labels"], f"{rel}.ui_labels", enums, errors)

    cards = data.get("cards")
    if not isinstance(cards, list) or len(cards) == 0:
        errors.append(f"{rel}: 'cards'는 1개 이상의 카드 배열이어야 합니다.")
        return None, errors, warnings

    card_map: dict[str, dict[str, Any]] = {}
    defined_flags: set[str] = set()
    referenced_flags: set[str] = set()
    unset_only_flags: set[str] = set()
    transitions: list[tuple[str, str, str]] = []

    card_allowed = {
        "id",
        "day",
        "time_slot",
        "kind",
        "speaker",
        "title",
        "body",
        "voices",
        "choices",
        "conditions",
    }

    for idx, card in enumerate(cards):
        cctx = f"{rel}.cards[{idx}]"
        if not isinstance(card, dict):
            errors.append(f"{cctx}: 카드가 객체가 아닙니다.")
            continue
        check_unknown_keys(card, card_allowed, cctx, errors)

        cid = card.get("id")
        if not is_non_empty_str(cid):
            errors.append(f"{cctx}.id: 비어 있지 않은 문자열이어야 합니다.")
            cid_label = f"#{idx}"
        else:
            cid_label = cid
            if cid in card_map:
                errors.append(f"{rel}: 중복된 카드 ID '{cid}'")
            else:
                card_map[cid] = card
        cctx = f"{rel}[{cid_label}]"

        day = card.get("day")
        if not is_strict_int(day) or not (enums["day_min"] <= day <= enums["day_max"]):
            errors.append(f"{cctx}.day: {enums['day_min']}~{enums['day_max']} 정수여야 합니다.")

        if card.get("time_slot") not in enums["time_slots"]:
            errors.append(f"{cctx}.time_slot: 허용값 {sorted(enums['time_slots'])} 중 하나여야 합니다.")

        kind = card.get("kind")
        if kind not in enums["kinds"]:
            errors.append(f"{cctx}.kind: 허용값 {sorted(enums['kinds'])} 중 하나여야 합니다.")

        if card.get("speaker") not in enums["speakers"]:
            errors.append(f"{cctx}.speaker: 허용되지 않은 화자 태그 '{card.get('speaker')}'")

        if not is_non_empty_str(card.get("title")):
            errors.append(f"{cctx}.title: 비어 있지 않은 문자열이어야 합니다.")

        body = card.get("body")
        if not isinstance(body, list) or len(body) == 0 or not all(is_non_empty_str(line) for line in body):
            errors.append(f"{cctx}.body: 1줄 이상의 비어 있지 않은 문자열 배열이어야 합니다.")

        if "conditions" in card:
            validate_condition(card["conditions"], f"{cctx}.conditions", enums, errors, referenced_flags)

        voices = card.get("voices")
        if not isinstance(voices, list):
            errors.append(f"{cctx}.voices: 배열이어야 합니다.")
        else:
            for vidx, vobj in enumerate(voices):
                vctx = f"{cctx}.voices[{vidx}]"
                if not isinstance(vobj, dict):
                    errors.append(f"{vctx}: 객체여야 합니다.")
                    continue
                check_unknown_keys(vobj, {"voice", "text", "show_if"}, vctx, errors)
                if vobj.get("voice") not in enums["voices"]:
                    errors.append(f"{vctx}.voice: 허용되지 않은 목소리 태그 '{vobj.get('voice')}'")
                if not is_non_empty_str(vobj.get("text")):
                    errors.append(f"{vctx}.text: 비어 있지 않은 문자열이어야 합니다.")
                if "show_if" in vobj:
                    validate_condition(vobj["show_if"], f"{vctx}.show_if", enums, errors, referenced_flags)

        choices = card.get("choices")
        if not isinstance(choices, list):
            errors.append(f"{cctx}.choices: 배열이어야 합니다.")
        else:
            if kind == "ending" and len(choices) > 0:
                errors.append(f"{cctx}: ending 카드는 choices가 비어 있어야 합니다.")
            if kind in ("event", "dilemma") and len(choices) == 0:
                errors.append(f"{cctx}: {kind} 카드는 최소 1개의 choice가 필요합니다.")
            if kind == "dilemma" and len(choices) < 2:
                warnings.append(f"{cctx}: dilemma 카드에 선택지가 2개 미만입니다.")

            seen_choice_ids: set[str] = set()
            for ch_idx, ch in enumerate(choices):
                ch_ctx = f"{cctx}.choices[{ch_idx}]"
                if not isinstance(ch, dict):
                    errors.append(f"{ch_ctx}: 객체여야 합니다.")
                    continue
                check_unknown_keys(ch, {"id", "label", "require", "effects", "aftermath"}, ch_ctx, errors)

                ch_id = ch.get("id")
                if not is_non_empty_str(ch_id):
                    errors.append(f"{ch_ctx}.id: 비어 있지 않은 문자열이어야 합니다.")
                elif ch_id in seen_choice_ids:
                    errors.append(f"{cctx}: 중복된 선택지 ID '{ch_id}'")
                else:
                    seen_choice_ids.add(ch_id)

                if not is_non_empty_str(ch.get("label")):
                    errors.append(f"{ch_ctx}.label: 비어 있지 않은 문자열이어야 합니다.")

                if "require" in ch:
                    validate_condition(ch["require"], f"{ch_ctx}.require", enums, errors, referenced_flags)

                if "aftermath" in ch and not is_non_empty_str(ch["aftermath"]):
                    errors.append(f"{ch_ctx}.aftermath: 비어 있지 않은 문자열이어야 합니다.")

                effects = ch.get("effects")
                if not isinstance(effects, dict):
                    errors.append(f"{ch_ctx}.effects: 객체여야 합니다.")
                    continue
                eff_allowed = {"funds", "exposure", "trust", "morale", "set_flags", "unset_flags", "next_card_id"}
                check_unknown_keys(effects, eff_allowed, f"{ch_ctx}.effects", errors)

                for rk in RESOURCE_KEYS:
                    if rk in effects and not is_strict_int(effects[rk]):
                        errors.append(f"{ch_ctx}.effects.{rk}: 정수여야 합니다.")

                if "set_flags" in effects:
                    sf = effects["set_flags"]
                    if not isinstance(sf, list) or not all(is_non_empty_str(x) for x in sf):
                        errors.append(f"{ch_ctx}.effects.set_flags: 비어 있지 않은 문자열 배열이어야 합니다.")
                    else:
                        defined_flags.update(sf)

                if "unset_flags" in effects:
                    uf = effects["unset_flags"]
                    if not isinstance(uf, list) or not all(is_non_empty_str(x) for x in uf):
                        errors.append(f"{ch_ctx}.effects.unset_flags: 비어 있지 않은 문자열 배열이어야 합니다.")
                    else:
                        unset_only_flags.update(uf)

                nxt = effects.get("next_card_id")
                if not is_non_empty_str(nxt):
                    errors.append(f"{ch_ctx}.effects.next_card_id: 비어 있지 않은 문자열이어야 합니다.")
                elif is_non_empty_str(cid):
                    transitions.append((cid, ch_id or f"#{ch_idx}", nxt))

    # Validate collapse_endings (optional)
    collapse_targets: set[str] = set()
    if "collapse_endings" in data:
        ce_list = data["collapse_endings"]
        if not isinstance(ce_list, list):
            errors.append(f"{rel}.collapse_endings: 배열이어야 합니다.")
        else:
            for ce_idx, rule in enumerate(ce_list):
                rctx = f"{rel}.collapse_endings[{ce_idx}]"
                if not isinstance(rule, dict):
                    errors.append(f"{rctx}: 객체여야 합니다.")
                    continue
                check_unknown_keys(rule, {"resource", "op", "value", "ending_card_id"}, rctx, errors)
                if rule.get("resource") not in enums["resources"]:
                    errors.append(f"{rctx}.resource: 허용값 {sorted(enums['resources'])} 중 하나여야 합니다.")
                if rule.get("op") not in enums["collapse_ops"]:
                    errors.append(f"{rctx}.op: 허용값 {sorted(enums['collapse_ops'])} 중 하나여야 합니다.")
                rval = rule.get("value")
                if not is_strict_int(rval) or rval < 0 or rval > 100:
                    errors.append(f"{rctx}.value: 0~100 정수여야 합니다.")
                ecid = rule.get("ending_card_id")
                if not is_non_empty_str(ecid):
                    errors.append(f"{rctx}.ending_card_id: 비어 있지 않은 문자열이어야 합니다.")
                elif ecid not in card_map:
                    errors.append(f"{rctx}.ending_card_id: 존재하지 않는 카드 '{ecid}'")
                elif card_map[ecid].get("kind") != "ending":
                    errors.append(f"{rctx}.ending_card_id: '{ecid}'는 ending 카드여야 합니다.")
                else:
                    collapse_targets.add(ecid)

    # Graph integrity: broken next_card_id & reachability
    start_id = data.get("start_card_id")
    if is_non_empty_str(start_id) and start_id not in card_map:
        errors.append(f"{rel}: start_card_id '{start_id}'가 cards에 존재하지 않습니다.")

    adj: dict[str, list[str]] = {cid: [] for cid in card_map}
    for src, ch_id, dst in transitions:
        if dst not in card_map:
            errors.append(f"{rel}[{src}].choices[{ch_id}]: 끊긴 참조 next_card_id '{dst}'")
        else:
            adj[src].append(dst)

    if is_non_empty_str(start_id) and start_id in card_map:
        visited: set[str] = {start_id}
        queue: deque[str] = deque([start_id])
        while queue:
            curr = queue.popleft()
            for nxt in adj.get(curr, []):
                if nxt not in visited:
                    visited.add(nxt)
                    queue.append(nxt)
        visited.update(collapse_targets)
        unreachable = sorted(set(card_map.keys()) - visited)
        if unreachable:
            errors.append(f"{rel}: 시작 카드 '{start_id}'에서 도달 불가한 카드 {unreachable}")

    # Flag integrity: undefined (error) vs unused (warning)
    undefined_flags = sorted((referenced_flags | unset_only_flags) - defined_flags)
    if undefined_flags:
        errors.append(f"{rel}: set_flags에 정의되지 않은 플래그 참조 {undefined_flags}")

    unused_flags = sorted(defined_flags - referenced_flags)
    if unused_flags:
        warnings.append(f"{rel}: 설정되었으나 조건에서 참조되지 않은 플래그 {unused_flags}")

    return data, errors, warnings


def write_bundle(chapters: list[dict[str, Any]], bundle_path: Path) -> None:
    bundle_path.parent.mkdir(parents=True, exist_ok=True)
    primary = next(
        (ch["chapter_id"] for ch in chapters if "smoke_test" not in ch["chapter_id"]),
        chapters[0]["chapter_id"],
    )
    payload = {
        "schema_version": "1.0",
        "chapters": {ch["chapter_id"]: ch for ch in chapters},
        "default_chapter_id": primary,
    }
    serialized = json.dumps(payload, ensure_ascii=False, indent=2)
    content = (
        "// Auto-generated by 05_TOOLS/validate_content.py --bundle. Do not edit manually.\n"
        f"globalThis.__CONTENT_BUNDLE__ = {serialized};\n"
    )
    bundle_path.write_text(content, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="PROJECT_CODENAME 0토큰 콘텐츠 검증기 및 번들러")
    parser.add_argument(
        "--bundle",
        action="store_true",
        help="검증 통과 시 03_ENGINE/generated/content_bundle.js 정적 번들 생성",
    )
    args = parser.parse_args(argv)

    try:
        enums = load_schema_enums(SCHEMA_PATH)
    except Exception as exc:
        print(f"[ERROR] 스키마 로드 실패: {exc}", file=sys.stderr)
        return 1

    chapter_files = sorted(CHAPTERS_DIR.glob("*.json"))
    if not chapter_files:
        print(f"[ERROR] 검증할 챕터 JSON 파일이 없습니다: {CHAPTERS_DIR}", file=sys.stderr)
        return 1

    all_errors: list[str] = []
    all_warnings: list[str] = []
    valid_chapters: list[dict[str, Any]] = []
    seen_chapter_ids: set[str] = set()

    for path in chapter_files:
        data, errors, warnings = validate_chapter(path, enums)
        all_errors.extend(errors)
        all_warnings.extend(warnings)
        if data is not None and not errors:
            ch_id = data["chapter_id"]
            if ch_id in seen_chapter_ids:
                all_errors.append(f"{path.relative_to(REPO_ROOT)}: 중복된 chapter_id '{ch_id}'")
            else:
                seen_chapter_ids.add(ch_id)
                valid_chapters.append(data)

    for warn in all_warnings:
        print(f"[WARN] {warn}")
    for err in all_errors:
        print(f"[ERROR] {err}", file=sys.stderr)

    total_cards = sum(len(ch["cards"]) for ch in valid_chapters)
    if all_errors:
        print(
            f"[FAIL] chapters={len(chapter_files)} errors={len(all_errors)} warnings={len(all_warnings)}",
            file=sys.stderr,
        )
        return 1

    print(
        f"[PASS] chapters={len(valid_chapters)} cards={total_cards} "
        f"errors=0 warnings={len(all_warnings)}"
    )

    if args.bundle:
        write_bundle(valid_chapters, BUNDLE_PATH)
        print(f"[BUNDLE] wrote {BUNDLE_PATH.relative_to(REPO_ROOT)}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
