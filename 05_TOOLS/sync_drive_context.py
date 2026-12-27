#!/usr/bin/env python3
"""One-way, best-effort sync: GitHub repo allowlist -> Google Drive Project_Context."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
MAP_PATH = SCRIPT_DIR / "drive_sync_map.json"
CACHE_PATH = SCRIPT_DIR / ".drive_sync_cache.json"
CLI_TIMEOUT_SEC = 60


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_cache(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        hashes = data.get("hashes", {})
        return hashes if isinstance(hashes, dict) else {}
    except (OSError, json.JSONDecodeError) as exc:
        print(f"[WARN] 캐시 읽기 실패(전체 재비교로 진행): {exc}", file=sys.stderr)
        return {}


def save_cache(path: Path, folder_id: str, hashes: dict[str, str]) -> None:
    payload = {
        "drive_folder_id": folder_id,
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "hashes": dict(sorted(hashes.items())),
    }
    tmp_path = path.with_name(path.name + ".tmp")
    try:
        tmp_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        os.replace(tmp_path, path)
    except OSError as exc:
        print(f"[WARN] 캐시 저장 실패: {exc}", file=sys.stderr)
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass


def validate_mapping(raw: object, repo_root: Path) -> tuple[str, list[tuple[str, str, Path]], list[str]]:
    errors: list[str] = []
    if not isinstance(raw, dict):
        return "", [], ["매핑 JSON 최상위 구조가 객체가 아닙니다."]

    folder_id = str(raw.get("drive_folder_id") or "").strip()
    if not folder_id:
        errors.append("drive_folder_id가 비어 있습니다.")

    files = raw.get("files")
    if not isinstance(files, dict) or not files:
        errors.append("files 허용 목록이 비어 있거나 올바르지 않습니다.")
        return folder_id, [], errors

    entries: list[tuple[str, str, Path]] = []
    seen_ids: set[str] = set()
    resolved_root = repo_root.resolve()

    for rel, file_id in files.items():
        rel_str = str(rel).strip()
        id_str = str(file_id or "").strip()
        if not id_str:
            errors.append(f"file_id 누락: {rel_str}")
            continue
        if id_str in seen_ids:
            errors.append(f"file_id 중복: {id_str} ({rel_str})")
            continue
        seen_ids.add(id_str)

        rel_path = Path(rel_str)
        if rel_path.is_absolute() or ".." in rel_path.parts:
            errors.append(f"허용되지 않는 경로: {rel_str}")
            continue

        abs_path = (resolved_root / rel_path).resolve()
        try:
            abs_path.relative_to(resolved_root)
        except ValueError:
            errors.append(f"레포 경계 이탈 경로: {rel_str}")
            continue

        if not abs_path.is_file():
            errors.append(f"로컬 파일 누락: {rel_str}")
            continue

        entries.append((rel_str, id_str, abs_path))

    return folder_id, entries, errors


def update_drive_file(gdrive_bin: str, file_id: str, local_path: Path) -> tuple[bool, str]:
    cmd = [gdrive_bin, "mutate", "update", file_id, str(local_path)]
    if local_path.suffix.lower() == ".md":
        cmd.extend(["--mime-type", "text/markdown"])
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=CLI_TIMEOUT_SEC,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, str(exc)

    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or f"exit {proc.returncode}").strip()
        return False, detail
    return True, (proc.stdout or "").strip()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="GitHub 레포 허용 목록 -> Google Drive Project_Context 단방향 동기화"
    )
    parser.add_argument("--dry-run", action="store_true", help="업로드 없이 검증 및 대상 확인만 수행")
    parser.add_argument("--force", action="store_true", help="SHA-256 캐시와 무관하게 허용 목록 전체 갱신")
    args = parser.parse_args(argv)

    try:
        raw_map = json.loads(MAP_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"[WARN] 매핑 파일 로드 실패({MAP_PATH.name}): {exc}", file=sys.stderr)
        return 1 if args.dry_run else 0

    folder_id, entries, errors = validate_mapping(raw_map, REPO_ROOT)
    for err in errors:
        print(f"[WARN] 매핑 검증 오류: {err}", file=sys.stderr)

    cache = load_cache(CACHE_PATH)
    updated_hashes = dict(cache)
    to_sync: list[tuple[str, str, Path, str]] = []
    skipped = 0

    for rel_str, file_id, abs_path in entries:
        digest = sha256_file(abs_path)
        if not args.force and cache.get(rel_str) == digest:
            print(f"[SKIP] {rel_str} (unchanged)")
            skipped += 1
            continue
        to_sync.append((rel_str, file_id, abs_path, digest))

    mode = "DRY-RUN" if args.dry_run else "SYNC"
    print(
        f"[{mode}] folder={folder_id} valid={len(entries)} "
        f"skip={skipped} target={len(to_sync)} errors={len(errors)}"
    )

    if args.dry_run:
        for rel_str, file_id, _, _ in to_sync:
            reason = "forced" if args.force else "changed/uncached"
            print(f"[WOULD UPDATE] {rel_str} -> {file_id} ({reason})")
        return 1 if errors else 0

    if not to_sync:
        return 0

    gdrive_bin = shutil.which("gdrive")
    if not gdrive_bin:
        print("[WARN] gdrive CLI를 찾을 수 없습니다. 동기화를 건너뜁니다.", file=sys.stderr)
        return 0

    succeeded = 0
    failed = 0
    for rel_str, file_id, abs_path, digest in to_sync:
        ok, message = update_drive_file(gdrive_bin, file_id, abs_path)
        if ok:
            print(f"[UPDATED] {rel_str} -> {file_id}")
            updated_hashes[rel_str] = digest
            succeeded += 1
        else:
            print(f"[WARN] 업데이트 실패 {rel_str} -> {file_id}: {message}", file=sys.stderr)
            failed += 1

    if succeeded:
        save_cache(CACHE_PATH, folder_id, updated_hashes)

    print(f"[DONE] updated={succeeded} skipped={skipped} failed={failed}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
