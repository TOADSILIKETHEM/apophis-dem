import pytest

from honours_code import paths as hp


@pytest.fixture
def found(monkeypatch):
    """found([BlenderInstall(...), ...]) replaces the search of this machine."""
    def _set(installs):
        monkeypatch.setattr(hp, "find_blenders", lambda *a, **k: list(installs))
        hp.load(reload=True)
    return _set
