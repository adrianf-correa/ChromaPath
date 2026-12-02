"""Ongoing probe uses the production core; historical frozen probes stay read-only."""
import argparse
from pathlib import Path
from src.oracle.pipeline import convert
from src.vectorize import preprocess_image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prepared_image", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--speckle", type=int, default=4)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Use uma pasta nova para não sobrescrever evidências.")
    text, report = convert(preprocess_image(args.prepared_image), args.speckle, directory=args.output)
    if text is not None:
        (args.output / "selected.svg").write_text(text, encoding="utf-8")
    print(report["status"], report["winner"])


if __name__ == "__main__":
    main()
