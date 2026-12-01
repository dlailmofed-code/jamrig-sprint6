from __future__ import annotations

import argparse
from pathlib import Path
import sys


def missing_config_files(dist_dir: str | Path, source_config_dir: str | Path) -> list[Path]:
    dist_root = Path(dist_dir)
    source_root = Path(source_config_dir)
    if not source_root.is_dir():
        raise FileNotFoundError(f"Source configs directory was not found: {source_root}")
    internal_configs = dist_root / "_internal" / "configs"
    return sorted(
        relative
        for source in source_root.rglob("*")
        if source.is_file()
        for relative in [source.relative_to(source_root)]
        if not (internal_configs / relative).is_file()
    )


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(
        description="Check that all source configs were included in the PyInstaller onedir bundle."
    )
    parser.add_argument(
        "--dist-dir",
        type=Path,
        default=repo_root / "dist" / "jamrig",
        help="PyInstaller onedir output directory (default: dist/jamrig)",
    )
    parser.add_argument(
        "--source-config-dir",
        type=Path,
        default=repo_root / "configs",
        help="Source configs directory to compare against (default: configs)",
    )
    args = parser.parse_args()
    missing = missing_config_files(args.dist_dir, args.source_config_dir)
    if missing:
        print(f"Missing bundled config files under {args.dist_dir / '_internal' / 'configs'}:", file=sys.stderr)
        for relative in missing:
            print(f"  - {relative.as_posix()}", file=sys.stderr)
        return 1
    print(f"Verified all config files are present under {args.dist_dir / '_internal' / 'configs'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
