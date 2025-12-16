import os
import re
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path

import yaml

PACK_ID_PATTERN = re.compile(r"^[a-z0-9]+(?:_[a-z0-9]+)*$")


class CreatePackError(Exception):
    'Raised when pack creation fails.'


class _Quoted(str):
    """Marker for forcing quoted YAML scalars."""


def _quoted_str_representer(dumper: yaml.Dumper, data: _Quoted) -> yaml.ScalarNode:
    return dumper.represent_scalar("tag:yaml.org,2002:str", data, style='"')


yaml.add_representer(_Quoted, _quoted_str_representer)
yaml.add_representer(_Quoted, _quoted_str_representer, Dumper=yaml.SafeDumper)


@dataclass
class CreatePackResult:
    pack_path: Path
    created_files: list[Path]


def _validate_pack_id(value: str) -> str:
    if not value:
        raise CreatePackError("pack_id is required.")
    if not PACK_ID_PATTERN.fullmatch(value):
        raise CreatePackError("pack_id must be lowercase snake_case.")
    return value


def _prompt_until_valid(prompt_text: str, allow_empty: bool = False, validator=None) -> str:
    while True:
        candidate = input(prompt_text).strip()
        if not candidate and allow_empty:
            return ""
        if not candidate:
            print("A value is required.")
            continue
        if validator:
            try:
                validator(candidate)
            except CreatePackError as exc:
                print(f"Error: {exc}")
                continue
        return candidate


def _normalise_required(value: str | None, prompt_text: str, validator=None) -> str:
    if value is not None:
        value = value.strip()
        if not value:
            raise CreatePackError("Required value is missing.")
        if validator:
            validator(value)
        return value
    return _prompt_until_valid(prompt_text, validator=validator)


def _normalise_optional(value: str | None, prompt_text: str) -> str:
    if value is not None:
        return value.strip()
    return _prompt_until_valid(prompt_text, allow_empty=True)


def _write_yaml_file(path: Path, payload: dict) -> None:
    text = yaml.safe_dump(payload, sort_keys=False, default_flow_style=False, indent=2)
    path.write_text(text, encoding="utf-8")


def create_pack(
    *,
    output_dir: Path,
    pack_id: str | None = None,
    title: str | None = None,
    author: str | None = None,
    description: str | None = None,
    genre: str | None = None,
) -> CreatePackResult:
    base_output_dir = Path(output_dir).expanduser()

    if not base_output_dir.exists():
        raise CreatePackError("Parent directory does not exist.")

    pack_id_value = _normalise_required(
        pack_id, prompt_text="Pack ID (lowercase snake_case): ", validator=_validate_pack_id
    )
    title_value = _normalise_required(title, prompt_text="Title: ")
    author_value = _normalise_required(author, prompt_text="Author: ")
    description_value = _normalise_optional(description, prompt_text="Description (optional): ")

    genre_value = (genre or "").strip() or "unknown"

    pack_manifest = {
        "identity": {
            "pack_id": pack_id_value,
            "title": title_value,
            "author": author_value,
            "version": _Quoted("0.1.0"),
            "description": description_value,
            "release_status": "draft",
        },
        "modules": {
            "rooms": "rooms.yaml",
            "objects": "objects.yaml",
            "interactions": "interactions.yaml",
            "responses": "responses.yaml",
        },
        "start": {
            "starting_room": "",
            "starting_score": 0,
            "max_score": 0,
        },
        "meta": {"genre": genre_value},
        "intro": {"title_text": title_value},
    }

    pack_root = base_output_dir / pack_id_value
    if pack_root.exists():
        raise CreatePackError("Destination folder already exists.")

    temp_dir = Path(tempfile.mkdtemp(prefix=".tmp_pack_", dir=base_output_dir))

    try:
        _write_yaml_file(temp_dir / "pack.yaml", pack_manifest)
        _write_yaml_file(temp_dir / "rooms.yaml", {"rooms": []})
        _write_yaml_file(temp_dir / "objects.yaml", {"objects": []})
        _write_yaml_file(temp_dir / "interactions.yaml", {"interactions": []})
        _write_yaml_file(temp_dir / "responses.yaml", {"responses": {}})

        os.replace(temp_dir, pack_root)
    except Exception as exc:  # noqa: BLE001
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise CreatePackError(f"Failed to create pack: {exc}") from exc

    created_files = [
        pack_root / "pack.yaml",
        pack_root / "rooms.yaml",
        pack_root / "objects.yaml",
        pack_root / "interactions.yaml",
        pack_root / "responses.yaml",
    ]

    return CreatePackResult(pack_path=pack_root, created_files=created_files)
