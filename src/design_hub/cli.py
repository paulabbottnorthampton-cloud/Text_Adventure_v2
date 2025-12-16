import argparse
from pathlib import Path

from design_hub.validation.validate_pack import ValidatePackError, validate_pack
from design_hub.workflows.create_pack import CreatePackError, CreatePackResult, create_pack


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="design_hub",
        description="Text Adventure v2 - Design Hub MVP",
    )
    p.add_argument("--version", action="store_true", help="Show version and exit")

    subparsers = p.add_subparsers(dest="command")

    create = subparsers.add_parser("create-pack", help="Create a new game pack")
    create.add_argument("--output-dir", required=True, help="Destination folder for the new pack")
    create.add_argument("--pack-id", help="Pack identifier (lowercase snake_case)")
    create.add_argument("--title", help="Pack title")
    create.add_argument("--author", help="Pack author")
    create.add_argument("--description", help="Short description")
    create.add_argument("--genre", help="Pack genre")

    validate = subparsers.add_parser("validate-pack", help="Validate an existing game pack")
    validate.add_argument("--pack", required=True, help="Path to pack folder (containing pack.yaml)")

    return p


def _handle_create_pack(args: argparse.Namespace) -> int:
    output_dir = Path(args.output_dir)

    try:
        result = create_pack(
            output_dir=output_dir,
            pack_id=args.pack_id,
            title=args.title,
            author=args.author,
            description=args.description,
            genre=args.genre,
        )
    except CreatePackError as exc:
        print(f"Error: {exc}")
        return 1

    print(f"Pack created at: {result.pack_path}")
    print("Created files:")
    for path in result.created_files:
        print(f"- {path}")

    return 0


def _handle_validate_pack(args: argparse.Namespace) -> int:
    pack_path = Path(args.pack)
    try:
        issues = validate_pack(pack_path)
    except ValidatePackError as exc:
        print(f"Error: {exc}")
        return 2
    except Exception as exc:  # noqa: BLE001
        print(f"Unexpected error: {exc}")
        return 2

    if issues:
        print("FAIL")
        for issue in issues:
            path_fragment = f"{issue.path} " if issue.path else ""
            print(f"- {issue.file}: {path_fragment}{issue.message}")
        return 1

    print("PASS")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.version:
        print("design_hub 0.1.0")
        return 0

    if args.command == "create-pack":
        return _handle_create_pack(args)
    if args.command == "validate-pack":
        return _handle_validate_pack(args)

    print("Design Hub MVP scaffold running. Use --help to see options.")
    return 0
