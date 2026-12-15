import io
import zipfile
from unittest.mock import Mock
from urllib.error import URLError

import pytest

from factory import github


def test_retry_only_reads(monkeypatch):
    call = Mock(side_effect=[URLError("offline"), {"status": "ok"}])
    monkeypatch.setattr(github, "request", call)
    monkeypatch.setattr(github.time, "sleep", lambda _: None)
    assert github.api("/runs")["status"] == "ok"
    assert call.call_count == 2
    call.reset_mock()
    call.side_effect = URLError("offline")
    with pytest.raises(URLError):
        github.api("/dispatches", {"ref": "main"})
    assert call.call_count == 1


def test_recovery_does_not_launch_or_extract_other_files(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        archive.writestr("index.html", "informe")
        archive.writestr("result.json", '{"status":"ok"}')
        archive.writestr("../unexpected", "extra")
    callback = Mock(
        side_effect=[
            {"id": 105, "status": "completed", "conclusion": "success"},
            {"artifacts": [{"id": 1, "name": "evidencia"}]},
            stream.getvalue(),
        ]
    )
    monkeypatch.setattr(github, "api", callback)
    github.follow(run_id=105)
    assert (tmp_path / "reports/105/index.html").read_text() == "informe"
    assert not (tmp_path / "reports/unexpected").exists()
    assert all(
        len(call.args) == 1 and "dispatches" not in call.args[0]
        for call in callback.call_args_list
    )
