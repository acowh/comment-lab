"""Run the copied application's tests with DNS and outbound sockets blocked."""
from pathlib import Path
import os
import runpy
import socket
import sys
from unittest.mock import patch

here = Path(__file__).resolve().parent


def deny_network(*_args, **_kwargs):
    raise RuntimeError("Network disabled for offline verification.")


def run_django(path, args):
    os.chdir(path.parent)
    sys.path.insert(0, str(path.parent))
    sys.argv = [str(path), *args]
    runpy.run_path(str(path), run_name="__main__")


if __name__ == "__main__":
    os.environ.pop("GMS_KEY", None)
    with patch.object(socket.socket, "connect", deny_network), patch.object(socket, "getaddrinfo", deny_network):
        run_django(here / "manage.py", ["test"])
