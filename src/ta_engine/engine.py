from pathlib import Path


def run_engine(pack_root: Path, mode: str = "play", debug: bool = False) -> None:
    # MVP skeleton: pack loading + command loop comes next.
    # For now, prove invocation works and parameters flow correctly.
    if debug:
        print(f"[DEBUG] pack_root={pack_root} mode={mode}")

    print("Engine MVP skeleton running (pack loaded stub).")
