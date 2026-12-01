"""Start the lab's local llama.cpp server using paths configured in .env."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

from . import config


def main() -> int:
    paths = []
    for name in ("LLAMCCP_PATH", "GGUF_PATH"):
        value = os.getenv(name)
        if not value or not Path(value).is_file():
            raise SystemExit(f"Set {name} in .env to an existing file.")
        paths.append(Path(value).resolve())
    server, model = paths
    endpoint = urlsplit(os.getenv("OPENAI_BASE_URL", "http://127.0.0.1:9931/v1"))
    if endpoint.scheme != "http" or endpoint.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise SystemExit("OPENAI_BASE_URL must point to a local HTTP server.")
    command = [
        str(server), "--model", str(model), "--alias", config.MODEL_STRONG,
        "--host", endpoint.hostname, "--port", str(endpoint.port or 80),
        "--ctx-size", "32768", "--parallel", "1", "--reasoning", "off",
    ]
    try:
        return subprocess.call(command, cwd=server.parent)
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
