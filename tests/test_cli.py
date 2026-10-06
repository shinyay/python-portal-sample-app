import os
import subprocess
import sys
from pathlib import Path

import pytest

from request_portal import __main__ as cli
from request_portal import storage


def test_seed_and_confirmed_reset_use_only_the_default_demo_path(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    path = tmp_path / "portal-demo.sqlite3"
    monkeypatch.setattr(cli, "DEFAULT_DATABASE", path)
    assert cli.main(["seed"]) == 0
    assert "12件" in capsys.readouterr().out
    assert storage.decide_request(path, 1, "approved")
    assert cli.main(["reset-demo", "--confirm", "request-portal-demo"]) == 0
    record = storage.get_request(path, 1)
    assert record is not None and record.status == "pending"


@pytest.mark.parametrize("confirmation", [[], ["--confirm", "wrong-database"]])
def test_reset_requires_specific_confirmation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    confirmation: list[str],
) -> None:
    path = tmp_path / "portal-demo.sqlite3"
    monkeypatch.setattr(cli, "DEFAULT_DATABASE", path)
    with pytest.raises(SystemExit) as error:
        cli.main(["reset-demo", *confirmation])
    assert error.value.code == 2
    assert not path.exists()


@pytest.mark.parametrize("port", ["0", "65536", "not-a-number"])
def test_invalid_port_is_rejected_before_starting(port: str) -> None:
    with pytest.raises(SystemExit) as error:
        cli.main(["serve", "--port", port])
    assert error.value.code == 2


def test_cli_outputs_utf8_even_when_redirected_with_ascii_encoding() -> None:
    environment = os.environ | {"PYTHONIOENCODING": "ascii"}
    result = subprocess.run(
        [sys.executable, "-m", "request_portal", "--help"],
        capture_output=True,
        env=environment,
        timeout=15,
        check=False,
    )
    assert result.returncode == 0, result.stderr.decode("utf-8")
    assert "架空の社内申請ポータル" in result.stdout.decode("utf-8")
