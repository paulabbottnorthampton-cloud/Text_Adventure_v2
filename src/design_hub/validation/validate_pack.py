import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

PACK_ID_PATTERN = re.compile(r"^[a-z0-9]+(?:_[a-z0-9]+)*$")


class ValidatePackError(Exception):
    """Raised when validation cannot run (e.g., unreadable path)."""


@dataclass
class ValidationIssue:
    file: Path
    path: str
    message: str


def _add_issue(issues: list[ValidationIssue], file: Path, path: str, message: str) -> None:
    issues.append(ValidationIssue(file=file, path=path, message=message))


def _load_yaml(file_path: Path, issues: list[ValidationIssue]) -> Any:
    try:
        text = file_path.read_text(encoding="utf-8")
    except OSError as exc:
        _add_issue(issues, file_path, "", f"unreadable file: {exc}")
        return None, True
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        _add_issue(issues, file_path, "", f"invalid YAML: {exc}")
        return None, True
    return data, False


def _validate_top_level_blocks(pack_data: dict, issues: list[ValidationIssue], pack_file: Path) -> None:
    required_blocks = {"identity", "modules", "start", "meta", "intro"}
    optional_blocks = {"settings", "room_groups"}
    allowed_blocks = required_blocks | optional_blocks

    present_blocks = set(pack_data.keys())
    missing = required_blocks - present_blocks
    for block in sorted(missing):
        _add_issue(issues, pack_file, block, "missing required block")

    for block in sorted(present_blocks - allowed_blocks):
        _add_issue(issues, pack_file, block, "unexpected block")


def _validate_identity(block: Any, issues: list[ValidationIssue], pack_file: Path) -> None:
    path_prefix = "identity"
    required_fields = ["pack_id", "title", "author", "version", "description", "release_status"]
    if not isinstance(block, dict):
        _add_issue(issues, pack_file, path_prefix, "must be a mapping")
        return

    for field in required_fields:
        if field not in block:
            _add_issue(issues, pack_file, f"{path_prefix}.{field}", "missing required field")

    pack_id = block.get("pack_id")
    if pack_id is not None and not isinstance(pack_id, str):
        _add_issue(issues, pack_file, f"{path_prefix}.pack_id", "must be a string")
    elif isinstance(pack_id, str) and not PACK_ID_PATTERN.fullmatch(pack_id):
        _add_issue(issues, pack_file, f"{path_prefix}.pack_id", "must be lowercase snake_case")

    release_status = block.get("release_status")
    if release_status is not None:
        if release_status not in {"draft", "playable", "published"}:
            _add_issue(
                issues,
                pack_file,
                f"{path_prefix}.release_status",
                "must be one of draft, playable, published",
            )


def _validate_modules(block: Any, issues: list[ValidationIssue], pack_file: Path) -> dict[str, str]:
    path_prefix = "modules"
    required_modules = {
        "rooms": "rooms.yaml",
        "objects": "objects.yaml",
        "interactions": "interactions.yaml",
        "responses": "responses.yaml",
    }
    module_map: dict[str, str] = {}

    if not isinstance(block, dict):
        _add_issue(issues, pack_file, path_prefix, "must be a mapping")
        return module_map

    for key, expected_file in required_modules.items():
        if key not in block:
            _add_issue(issues, pack_file, f"{path_prefix}.{key}", "missing required module entry")
        else:
            value = block.get(key)
            if not isinstance(value, str):
                _add_issue(issues, pack_file, f"{path_prefix}.{key}", "must be a string file path")
            else:
                module_map[key] = value
                if value != expected_file:
                    _add_issue(
                        issues,
                        pack_file,
                        f"{path_prefix}.{key}",
                        f"must reference {expected_file}",
                    )

    # Capture any additional modules without blocking validation (allowed for reserved/future modules).
    for key, value in block.items():
        if key in module_map or key in required_modules:
            continue
        if not isinstance(value, str):
            _add_issue(issues, pack_file, f"{path_prefix}.{key}", "must be a string file path")
        else:
            module_map[key] = value

    return module_map


def _validate_start(block: Any, issues: list[ValidationIssue], pack_file: Path) -> None:
    path_prefix = "start"
    if not isinstance(block, dict):
        _add_issue(issues, pack_file, path_prefix, "must be a mapping")
        return
    if "starting_room" not in block:
        _add_issue(issues, pack_file, f"{path_prefix}.starting_room", "missing required field")
    else:
        if not isinstance(block.get("starting_room"), str):
            _add_issue(issues, pack_file, f"{path_prefix}.starting_room", "must be a string")
    if "starting_score" in block and not isinstance(block.get("starting_score"), int):
        _add_issue(issues, pack_file, f"{path_prefix}.starting_score", "must be an integer")
    if "max_score" in block and not isinstance(block.get("max_score"), int):
        _add_issue(issues, pack_file, f"{path_prefix}.max_score", "must be an integer")


def _validate_meta(block: Any, issues: list[ValidationIssue], pack_file: Path) -> None:
    path_prefix = "meta"
    if not isinstance(block, dict):
        _add_issue(issues, pack_file, path_prefix, "must be a mapping")
        return
    if "genre" not in block:
        _add_issue(issues, pack_file, f"{path_prefix}.genre", "missing required field")
    elif not isinstance(block.get("genre"), str):
        _add_issue(issues, pack_file, f"{path_prefix}.genre", "must be a string")


def _validate_intro(block: Any, issues: list[ValidationIssue], pack_file: Path) -> None:
    path_prefix = "intro"
    if not isinstance(block, dict):
        _add_issue(issues, pack_file, path_prefix, "must be a mapping")
        return
    if "title_text" not in block:
        _add_issue(issues, pack_file, f"{path_prefix}.title_text", "missing required field")
    elif not isinstance(block.get("title_text"), str):
        _add_issue(issues, pack_file, f"{path_prefix}.title_text", "must be a string")


def _validate_module_file(
    module_key: str,
    file_path: Path,
    issues: list[ValidationIssue],
) -> None:
    data, had_error = _load_yaml(file_path, issues)
    if had_error:
        return
    if data is None:
        expected_top = {
            "rooms": "rooms",
            "objects": "objects",
            "interactions": "interactions",
            "responses": "responses",
        }.get(module_key)
        if expected_top:
            _add_issue(
                issues,
                file_path,
                expected_top,
                f"expected a mapping with top-level key '{expected_top}'",
            )
        return
    expected_top = {
        "rooms": ("rooms", list),
        "objects": ("objects", list),
        "interactions": ("interactions", list),
        "responses": ("responses", dict),
    }.get(module_key)

    if expected_top is None:
        return

    key_name, expected_type = expected_top
    if not isinstance(data, dict):
        _add_issue(
            issues,
            file_path,
            key_name,
            f"expected a mapping with top-level key '{key_name}'",
        )
        return

    if key_name not in data:
        _add_issue(issues, file_path, key_name, f"missing required top-level key '{key_name}'")
        return

    if not isinstance(data[key_name], expected_type):
        human_type = "list" if expected_type is list else "mapping"
        _add_issue(issues, file_path, key_name, f"must be a {human_type}")


def validate_pack(pack_path: Path) -> list[ValidationIssue]:
    pack_root = Path(pack_path).expanduser()

    if not pack_root.exists():
        raise ValidatePackError("Pack path does not exist.")
    if not pack_root.is_dir():
        raise ValidatePackError("Pack path must be a directory containing pack.yaml.")

    issues: list[ValidationIssue] = []

    pack_file = pack_root / "pack.yaml"
    if not pack_file.exists():
        _add_issue(issues, pack_file, "", "missing pack.yaml")
        return issues

    pack_data, had_error = _load_yaml(pack_file, issues)
    if had_error:
        return issues
    if not isinstance(pack_data, dict):
        _add_issue(issues, pack_file, "", "pack.yaml must be a mapping")
        return issues

    _validate_top_level_blocks(pack_data, issues, pack_file)
    _validate_identity(pack_data.get("identity"), issues, pack_file)
    modules_map = _validate_modules(pack_data.get("modules"), issues, pack_file)
    _validate_start(pack_data.get("start"), issues, pack_file)
    _validate_meta(pack_data.get("meta"), issues, pack_file)
    _validate_intro(pack_data.get("intro"), issues, pack_file)

    # Required module files existence and structure.
    for module_key in ("rooms", "objects", "interactions", "responses"):
        module_file_name = modules_map.get(module_key)
        if module_file_name is None:
            continue
        module_file_path = pack_root / module_file_name
        if not module_file_path.exists():
            _add_issue(issues, module_file_path, "", "missing module file")
            continue
        _validate_module_file(module_key, module_file_path, issues)

    return issues
