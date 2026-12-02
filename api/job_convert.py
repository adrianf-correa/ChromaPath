"""Single disposable conversion process, PRIVATE experimental entrypoint."""
from pathlib import Path
import sys


def convert(input_path, output_path, profile):
    from src.preprocess import preprocess_and_vectorize
    if profile == "legacy":
        return preprocess_and_vectorize(input_path, output_path)
    if profile != "frozen-oracle":
        raise ValueError("Unknown conversion profile.")
    # Reuse the validated stripe implementation; do not duplicate the oracle.
    from unittest.mock import patch
    from src.oracle import transport
    original = transport.Session
    class Stripes(original):
        def __init__(self, *args, **kwargs):
            kwargs.update(mode="band-pipe", strip_native_rows=128, renderer_cache=False)
            super().__init__(*args, **kwargs)
    with patch.object(transport, "Session", Stripes):
        return preprocess_and_vectorize(input_path, output_path, use_oracle=True)


if __name__ == "__main__":
    # Parent attaches Windows Job before allowing pipeline descendants to start.
    print("READY", flush=True)
    if sys.stdin.readline().strip() != "go":
        raise SystemExit(1)
    convert(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
