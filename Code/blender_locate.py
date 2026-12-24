"""Find the Blender installs on this machine and rank them.

Standard library only. Knows nothing about configuration: honours_paths.py
decides whether an automatic choice is wanted at all.
"""
import glob
import os
import re
import shutil
import subprocess
from dataclasses import dataclass, replace

MIN_VERSION = (5, 2)
TESTED_VERSION = (5, 3, 0)

_IN_PATH_RE = re.compile(r"blender[ _-]?v?(\d+(?:\.\d+)+)", re.IGNORECASE)
_BANNER_RE = re.compile(r"^Blender (\d+(?:\.\d+)+)", re.MULTILINE)


@dataclass(frozen=True)
class BlenderInstall:
    path: str
    version: "tuple[int, ...] | None"  # None = unknown
    on_path: bool = False


def version_text(version) -> str:
    return ".".join(map(str, version)) if version else "unknown version"


def _numbers(text: str) -> "tuple[int, ...]":
    return tuple(int(n) for n in text.split("."))


def _padded(version) -> "tuple[int, ...]":
    """(5, 3) and (5, 3, 0) are the same release."""
    return tuple(version) + (0,) * (3 - len(version))


def version_from_path(path: str) -> "tuple[int, ...] | None":
    found = _IN_PATH_RE.findall(path)
    return _numbers(found[-1]) if found else None


def probe_version(path: str, timeout: float = 30) -> "tuple[int, ...] | None":
    """Ask the program itself: "<path> --version". None when it does not answer."""
    try:
        r = subprocess.run([path, "--version"], capture_output=True, text=True,
                           errors="replace", timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None
    m = _BANNER_RE.search(r.stdout or "")
    return _numbers(m.group(1)) if m else None


def default_patterns() -> "list[str]":
    """Glob patterns for the folders that Blender's installers and archives use."""
    foundation = ("Blender Foundation", "Blender*", "blender.exe")
    steam = ("Steam", "steamapps", "common", "Blender", "blender.exe")
    if os.name == "nt":
        roots = [os.environ.get("ProgramFiles", r"C:\Program Files"),
                 os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")]
        return [os.path.join(roots[0], *foundation), os.path.join(roots[1], *steam)]
    home = glob.escape(os.path.expanduser("~"))
    return [
        "/mnt/[a-z]/Program Files/" + "/".join(foundation),  # Windows drives seen from WSL
        "/mnt/[a-z]/Program Files (x86)/" + "/".join(steam),
        f"{home}/blender*/blender",
        "/opt/blender*/blender",
        "/usr/local/blender*/blender",
        "/snap/bin/blender",
        "/Applications/Blender*.app/Contents/MacOS/Blender",
    ]


def is_supported(b: BlenderInstall) -> "bool | None":
    """None = unknown version."""
    return None if b.version is None else _padded(b.version) >= _padded(MIN_VERSION)


def _rank(b: BlenderInstall):
    group = {True: 0, None: 1, False: 2}[is_supported(b)]
    newest_first = tuple(-n for n in _padded(b.version or (0,)))
    # Same version twice: from WSL, Windows Blender is the tested route.
    return group, not b.on_path, newest_first, not b.path.lower().endswith(".exe")


def find_blenders(probe: bool = False, patterns: "list[str] | None" = None,
                  which=shutil.which) -> "list[BlenderInstall]":
    """Installs on PATH and in the usual folders, best first.

    A version that the folder name does not give is asked from the program only
    with probe=True, except on PATH: a Linux package there is often too old.
    """
    paths = []
    on_path = which("blender") or which("blender.exe")
    if on_path:
        paths.append((on_path, True))
    for pattern in default_patterns() if patterns is None else patterns:
        paths += [(p, False) for p in sorted(glob.glob(pattern)) if os.path.isfile(p)]
    found, seen = [], set()
    for path, from_path in paths:
        real = os.path.realpath(path)
        if real in seen:
            continue
        seen.add(real)
        b = BlenderInstall(path, version_from_path(path) or version_from_path(real), from_path)
        if b.version is None and (probe or from_path):
            b = replace(b, version=probe_version(path))
        found.append(b)
    return sorted(found, key=_rank)
