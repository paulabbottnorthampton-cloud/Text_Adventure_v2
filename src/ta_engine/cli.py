import argparse
from pathlib import Path

from ta_engine.engine import run_engine


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ta_engine",
        description="Text Adventure v2 - Game Engine MVP",
    )
    parser.add_argument(
        "--pack",
        required=True,
        help="Path to pack root directory (must contain pack.yaml)",
    )
    parser.add_argument(
        "--mode",
        choices=["play", "test"],
        default="play",
        help="Runtime mode (default: play)",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable diagnostic output (kept separate from narrative output)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    pack_root = Path(args.pack).expanduser().resolve()
    if not pack_root.exists() or not pack_root.is_dir():
        print(f"ERROR: pack path does not exist or is not a directory: {pack_root}")
        return 2

    pack_yaml = pack_root / "pack.yaml"
    if not pack_yaml.exists():
        print(f"ERROR: pack.yaml not found in pack root: {pack_root}")
        return 2

    try:
        run_engine(pack_root=pack_root, mode=args.mode, debug=args.debug)
        return 0
    except Exception as exc:
        # MVP: fail explicitly and clearly
        print(f"ERROR: {exc}")
        return 1
