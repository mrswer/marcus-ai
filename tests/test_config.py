import os
import pytest

from marcus.config import Config
from marcus import config as global_config


def test_defaults_present():
    # zero-config: values resolve from marcus/defaults.py
    assert global_config.URL == "http://localhost:8121"
    assert isinstance(global_config.DEBUG, bool)
    assert isinstance(global_config.JWT_EXPIRE_MINUTES, int)


def test_derived_paths_under_project():
    assert global_config.PLUGINS_PATH == os.path.join(global_config.PROJECT_PATH, "plugins")
    assert global_config.DATA_PATH == os.path.join(global_config.PROJECT_PATH, "data")
    assert global_config.UPLOADS_PATH == os.path.join(global_config.DATA_PATH, "uploads")


def test_read_only_at_runtime():
    with pytest.raises(AttributeError):
        global_config.URL = "http://nope"


def test_missing_attribute_raises():
    with pytest.raises(AttributeError):
        _ = global_config.DOES_NOT_EXIST


def test_no_config_file_uses_defaults(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # no config.py present
    cfg = Config()
    assert cfg.URL == "http://localhost:8121"
    assert cfg.HOST == "127.0.0.1"


def test_secrets_are_generated_once_and_private(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    first, second = Config(), Config()

    for key in ("API_KEY", "JWT_SECRET"):
        assert len(getattr(first, key)) >= 32
        assert getattr(first, key) == getattr(second, key)
    assert first.API_KEY != first.JWT_SECRET
    assert (tmp_path / "secrets.json").stat().st_mode & 0o077 == 0


def test_no_secrets_file_when_config_defines_both(tmp_path, monkeypatch):
    (tmp_path / "config.py").write_text("API_KEY = None\nJWT_SECRET = 'x' * 32\n")
    monkeypatch.chdir(tmp_path)

    assert Config().API_KEY is None
    assert not (tmp_path / "secrets.json").exists()


def test_override_from_project_config(tmp_path, monkeypatch):
    (tmp_path / "config.py").write_text(
        "URL = 'http://0.0.0.0:9000'\n"
        "API_KEY = 'secret'\n"
    )
    monkeypatch.chdir(tmp_path)
    cfg = Config()
    # overridden values win
    assert cfg.URL == "http://0.0.0.0:9000"
    assert cfg.API_KEY == "secret"
    # a secret not set in config.py is still generated
    assert len(cfg.JWT_SECRET) >= 32


def test_path_override_from_project_config(tmp_path, monkeypatch):
    custom = str(tmp_path / "my_plugins")
    (tmp_path / "config.py").write_text(f"PLUGINS_PATH = {custom!r}\n")
    monkeypatch.chdir(tmp_path)
    cfg = Config()
    assert cfg.PLUGINS_PATH == custom


def test_env_not_read_by_core(tmp_path, monkeypatch):
    # core must never parse the environment for settings
    monkeypatch.setenv("URL", "http://from-env:1234")
    monkeypatch.setenv("MARCUS_URL", "http://from-env:1234")
    monkeypatch.chdir(tmp_path)  # no config.py to read it in
    cfg = Config()
    assert cfg.URL == "http://localhost:8121"


def test_project_config_may_read_env(tmp_path, monkeypatch):
    # config.py is plain Python, so the project itself can opt into env reading
    monkeypatch.setenv("MY_URL", "http://from-env:4321")
    (tmp_path / "config.py").write_text(
        "import os\n"
        "URL = os.environ['MY_URL']\n"
    )
    monkeypatch.chdir(tmp_path)
    cfg = Config()
    assert cfg.URL == "http://from-env:4321"
