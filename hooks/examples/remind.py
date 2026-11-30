"""Opt-in Claude FileChanged reminder; no file writes or provider calls."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--watched-file", required=True)
    arguments = parser.parse_args()
    result: dict[str, str] = {}
    try:
        raw = sys.stdin.buffer.read(65537)
        payload = json.loads(raw) if len(raw) <= 65536 else None
        if (
            isinstance(payload, dict)
            and payload.get("hook_event_name") == "FileChanged"
            and payload.get("event") in ("add", "change")
            and isinstance(payload.get("cwd"), str)
            and isinstance(payload.get("file_path"), str)
        ):
            cwd = Path(payload["cwd"])
            changed = Path(payload["file_path"])
            watched = Path(arguments.watched_file)
            if cwd.is_absolute() and changed.is_absolute() and not watched.is_absolute():
                # Lexical paths avoid reading a changed file or following a network symlink.
                target = Path(os.path.abspath(cwd / watched))
                target.relative_to(Path(os.path.abspath(cwd)))
                if Path(os.path.abspath(changed)) == target:
                    result = {
                        "systemMessage": (
                            "A watched prompt changed. Run /prompt-review:review with its path "
                            "when you want a review."
                        )
                    }
    except (ValueError, OSError, RuntimeError):
        pass
    print(json.dumps(result))


if __name__ == "__main__":
    main()
