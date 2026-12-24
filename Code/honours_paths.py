"""Where data, Blender assets and tools live on this machine.

Imported by the simulation tools, the preprocess python and Blender's bundled
python, so stdlib only.

Precedence: environment variable > local_paths.json next to this file
(gitignored; write it with sobol/setup_paths.py) > the defaults below. With
nothing set, outputs go to data/ in this repository, preprocessing uses the
python that started the tool, and Blender is searched for (blender_locate.py).
Paths are stored as the TUI host sees them (WSL/Linux POSIX paths);
host_path() turns one into what the current interpreter can open.
"""
import functools
import json
import os
import re
import shutil
import sys
from pathlib import Path

from blender_locate import MIN_VERSION, BlenderInstall, find_blenders, is_supported, probe_version, version_from_path, version_text

CONFIG_NAME = "local_paths.json"

DEFAULT_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
_DEFAULTS = {
    "data_dir": None,  # None = DEFAULT_DATA_DIR
    "assets_dir": None,  # None = <data_dir>/BlenderConvert
    "blender_exe": None,  # None or "auto" = search for it
    "preprocess_python": None,  # None = the running python
    "cycles_device": "gpu",
    "wsl_distro": "Ubuntu",
}
KEYS = tuple(_DEFAULTS)
# HONOURS_BLENDER_ASSETS_DIR predates this module; keep its name.
_ENV = {
    "data_dir": "HONOURS_DATA_DIR",
    "assets_dir": "HONOURS_BLENDER_ASSETS_DIR",
    "blender_exe": "HONOURS_BLENDER_EXE",
    "preprocess_python": "HONOURS_PREPROCESS_PYTHON",
    "cycles_device": "HONOURS_CYCLES_DEVICE",
    "wsl_distro": "WSL_DISTRO_NAME",
}
_DEVICES = ("gpu", "cpu")
_MNT_DRIVE_RE = re.compile(r"^/mnt/([a-zA-Z])(/.*)?$")
_WIN_DRIVE_RE = re.compile(r"^([a-zA-Z]):[\\/](.*)$")
_PATH_KEYS = ("data_dir", "assets_dir", "blender_exe", "preprocess_python")

AUTO = "auto"

_cache = None
_found_blender = None  # the automatic choice, once it has been searched for


class ConfigError(ValueError):
    pass


def config_file() -> Path:
    env = os.environ.get("HONOURS_PATHS_FILE")
    return Path(env) if env else Path(os.path.dirname(os.path.abspath(__file__))) / CONFIG_NAME


def _read_file(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise ConfigError(f"{path}: not valid JSON ({exc})") from None
    if not isinstance(data, dict):
        raise ConfigError(f"{path}: expected a JSON object")
    unknown = sorted(set(data) - set(KEYS))
    if unknown:
        raise ConfigError(f"{path}: unknown key(s) {unknown}; allowed: {list(KEYS)}")
    bad = sorted(k for k, v in data.items() if v is not None and not isinstance(v, str))
    if bad:
        raise ConfigError(f"{path}: {bad} must be strings (paths or names)")
    return data


def load(reload: bool = False) -> dict:
    global _cache, _found_blender
    if _cache is not None and not reload:
        return _cache
    path = config_file()
    cfg = dict(_DEFAULTS)
    cfg.update({k: v for k, v in _read_file(path).items() if v is not None})
    for key, var in _ENV.items():
        if os.environ.get(var):
            cfg[key] = os.environ[var]
    if os.name != "nt":  # "C:/x" as typed on a Windows-minded machine -> /mnt/c/x for WSL python
        for key in _PATH_KEYS:
            cfg[key] = _from_windows_drive(cfg[key])
    if cfg["blender_exe"] == AUTO:
        cfg["blender_exe"] = None
    if cfg["data_dir"] is None:
        cfg["data_dir"] = DEFAULT_DATA_DIR
    cfg["data_dir"] = cfg["data_dir"].rstrip("/\\")
    if cfg["assets_dir"] is None:
        cfg["assets_dir"] = cfg["data_dir"] + "/BlenderConvert"
    if cfg["preprocess_python"] is None:
        cfg["preprocess_python"] = sys.executable
    cfg["cycles_device"] = str(cfg["cycles_device"]).lower()
    if cfg["cycles_device"] not in _DEVICES:
        raise ConfigError(f"{path}: cycles_device must be one of {_DEVICES}, got {cfg['cycles_device']!r}")
    _cache, _found_blender = cfg, None
    return cfg


def _from_windows_drive(p):
    m = _WIN_DRIVE_RE.match(p) if isinstance(p, str) else None
    if not m:
        return p
    return f"/mnt/{m.group(1).lower()}/" + m.group(2).replace("\\", "/")


def data_dir() -> str:
    return load()["data_dir"]


def assets_dir() -> str:
    return load()["assets_dir"]


def _automatic_blender() -> BlenderInstall:
    # Searched for on first use: Blender's own python imports this module too.
    global _found_blender
    if _found_blender is None:
        installs = find_blenders(probe=True)
        _found_blender = installs[0] if installs else BlenderInstall("blender", None)
    return _found_blender


def blender_exe() -> str:
    return load()["blender_exe"] or _automatic_blender().path


def blender_source() -> str:
    """Who chose blender_exe(): "environment", "config" or "automatic"."""
    if load()["blender_exe"] is None:
        return "automatic"
    return "environment" if os.environ.get(_ENV["blender_exe"]) else "config"


_SETUP = "python3 sobol/setup_paths.py"


@functools.lru_cache(maxsize=None)
def _probed(exe: str) -> "tuple[int, ...] | None":
    return probe_version(exe)


def blender_problem(exe=None, probe: bool = True) -> "str | None":
    """Why this Blender (default: the configured one) cannot be used, with the
    remedy; None when nothing is known to be wrong. A path that somebody chose is
    reported, never replaced. probe=False: do not start a chosen Blender to ask its version."""
    need = f"Blender {version_text(MIN_VERSION)} or newer is needed"
    source = blender_source() if exe is None or exe == blender_exe() else "argument"
    exe = exe or blender_exe()
    if source == "automatic":
        version = _automatic_blender().version
    else:
        version = version_from_path(str(exe)) or (_probed(str(exe)) if probe else None)
    if is_supported(BlenderInstall(str(exe), version)) is False:
        return (f"{exe} is Blender {version_text(version)}; {need}. Install one from "
                f"https://www.blender.org/download/ or choose another with: {_SETUP} --blender <path>")
    if exe_available(exe):
        return None
    if source == "automatic":
        return (f"Blender not found. {need}: install it from https://www.blender.org/download/ "
                f"or give its path with: {_SETUP} --blender <path>")
    lines = [f"Blender not found at {exe}" + {
        "environment": f" (set by {_ENV['blender_exe']}).", "config": f" (set in {config_file()}).", "argument": "."}[source]]
    installs = find_blenders(probe=True)
    others = [b for b in installs if is_supported(b) is not False]
    if not others:
        if installs:
            lines.append("Found instead, but too old:")
            lines += [f"  {version_text(b.version)}  {b.path}" for b in installs]
        else:
            lines.append("No other install was found.")
        lines.append(f"{need}: install it from https://www.blender.org/download/ "
                     f"or give its path with: {_SETUP} --blender <path>")
        return "\n".join(lines)
    lines.append("Found instead:")
    lines += [f"  {version_text(b.version)}  {b.path}" for b in others]
    lines.append({"environment": f"To use the best of these: unset {_ENV['blender_exe']}",
                  "config": f"To use the best of these: {_SETUP} --blender auto",
                  "argument": f"Pass one of these, or search again: {_SETUP} --blender auto"}[source])
    return "\n".join(lines)


def preprocess_python() -> str:
    return load()["preprocess_python"]


def cycles_device() -> str:
    return load()["cycles_device"]


def to_windows_path(p, distro=None) -> str:
    """WSL path -> path string a Windows program can open.

    /mnt/<drive>/... -> <DRIVE>:/...; any other POSIX-absolute path (e.g. the
    code under /home) -> \\\\wsl.localhost\\<distro>\\... . On WSL, POSIX-absolute
    inputs are resolved first (so "/mnt/c/foo/../bar" normalizes before the
    swap); a string that doesn't start with "/" -- e.g. an already
    Windows-style "C:/Users/..." -- is returned unchanged.
    """
    s = str(p)
    if not s.startswith("/"):
        return s
    if os.name != "nt":  # resolve() on Windows would mangle a POSIX path
        s = str(Path(s).resolve())
    m = _MNT_DRIVE_RE.match(s)
    if m:
        return f"{m.group(1).upper()}:{m.group(2) or '/'}"
    # env read here too, not only via load(): load() is cached, so a later env change would be missed
    distro = distro or os.environ.get("WSL_DISTRO_NAME") or load()["wsl_distro"]
    return "\\\\wsl.localhost\\" + distro + s.replace("/", "\\")


def host_path(p) -> str:
    """A configured (POSIX) path as this interpreter can open it."""
    return to_windows_path(p) if os.name == "nt" else str(p)


def is_windows_tool(exe) -> bool:
    """A Windows .exe launched from a POSIX host (WSL): needs Windows-form paths
    and WSLENV-forwarded env vars, and can't follow WSL symlinks."""
    return os.name != "nt" and str(exe).lower().endswith(".exe")


def exe_available(exe) -> bool:
    """A path to an existing file, or a bare name found on PATH."""
    return Path(exe).is_file() or shutil.which(str(exe)) is not None


def tool_path(p, exe) -> str:
    """Path argument for a child process: Windows form only when a POSIX host
    (WSL) launches a Windows .exe; native tools get the path unchanged."""
    if is_windows_tool(exe):
        return to_windows_path(p)
    return str(p)


# Overrides a Windows child (blender.exe, .venv python.exe) must see. WSL only
# passes env vars named in WSLENV; /p converts a WSL path to a Windows one.
_CHILD_VARS = {
    "HONOURS_PATHS_FILE": "/p",
    "HONOURS_DATA_DIR": "/p",
    "HONOURS_BLENDER_ASSETS_DIR": "/p",
    "HONOURS_CODE_DIR": "/p",
    "HONOURS_CYCLES_DEVICE": "",
}


def child_env(exe, environ=None):
    """Env for launching exe, or None (= inherit unchanged). Only a Windows .exe
    started from a POSIX host (WSL) needs HONOURS_* overrides listed in WSLENV."""
    environ = dict(os.environ if environ is None else environ)
    if not is_windows_tool(exe):
        return None
    # /p only for a WSL path: it mangles one already in Windows form (D:/x -> D;\\wsl...)
    wanted = [k + (flag if environ[k].startswith("/") else "")
              for k, flag in _CHILD_VARS.items() if environ.get(k)]
    if not wanted:
        return None
    have = [v for v in environ.get("WSLENV", "").split(":") if v]
    names = {v.split("/")[0] for v in have}
    environ["WSLENV"] = ":".join(have + [w for w in wanted if w.split("/")[0] not in names])
    return environ
