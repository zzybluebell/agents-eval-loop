from pathlib import Path

import pytest

from harness import sandbox


def _argv(**kwargs):
    box = sandbox.Sandbox(image="img", **kwargs)
    return sandbox.build_argv(box, ["echo", "hi"], "ael-test")


def test_default_box_is_offline_read_only_and_capped():
    argv = _argv()
    assert argv[:3] == ["docker", "run", "--rm"]
    assert "--read-only" in argv and "--cap-drop" in argv
    assert argv[argv.index("--network") + 1] == "none"
    assert argv[argv.index("--memory") + 1] == "1g"
    assert argv[-3:] == ["img", "echo", "hi"]


def test_network_only_when_asked():
    assert "--network" not in _argv(network=True)


def test_mounts_are_read_only_unless_marked(tmp_path: Path):
    argv = _argv(mounts=(sandbox.Mount(tmp_path, "/in"), sandbox.Mount(tmp_path, "/out", read_only=False)))
    volumes = [argv[i + 1] for i, a in enumerate(argv) if a == "-v"]
    assert volumes == [f"{tmp_path.resolve()}:/in:ro", f"{tmp_path.resolve()}:/out"]


def test_secret_values_never_appear_in_argv():
    argv = _argv(secret_env=("ANTHROPIC_API_KEY",))
    assert "ANTHROPIC_API_KEY" in argv
    assert not any("=" in a and a.startswith("ANTHROPIC_API_KEY") for a in argv)


def test_run_refuses_missing_secret_values():
    box = sandbox.Sandbox(image="img", secret_env=("ANTHROPIC_API_KEY",))
    with pytest.raises(ValueError, match="ANTHROPIC_API_KEY"):
        sandbox.run(box, ["true"], secrets={})
