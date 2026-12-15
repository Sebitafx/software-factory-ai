import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from factory import cloud
from factory.new import scaffold
from factory.qa import qa
from factory.report import report


def vm(app):
    return {
        "InstanceId": "i-" + app,
        "Tags": [{"Key": "App", "Value": app}],
        "State": {"Name": "stopped"},
    }


def test_limit_and_reuse():
    machines = [vm("uno"), vm("dos")]
    assert cloud.select(machines, "dos", "deploy") == machines[1]
    assert cloud.select(machines[:1], "tres", "deploy") is None
    with pytest.raises(RuntimeError, match="Límite"):
        cloud.select(machines, "tres", "deploy")
    with pytest.raises(RuntimeError, match="más de una"):
        cloud.select([vm("uno"), vm("uno")], "uno", "deploy")
    with pytest.raises(RuntimeError, match="No hay"):
        cloud.select([], "uno", "start")


def test_no_launch_without_guard(monkeypatch):
    events = Mock()
    events.describe_rule.return_value = {"State": "DISABLED"}
    events.list_targets_by_rule.return_value = {"Targets": []}
    monkeypatch.setenv("WATCHDOG", "test")
    monkeypatch.setattr(cloud.boto3, "client", lambda *a, **kw: events)
    with pytest.raises(RuntimeError, match="bloqueado"):
        cloud.guard()


def test_scaffold_and_failed_qa(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    source = Path("apps/inventario")
    (source / "backend").mkdir(parents=True)
    for name in (
        "backend/main.py",
        "app.tsx",
        "browser.py",
        "index.html",
        "stats.test.ts",
        "stats.ts",
        "style.css",
        "test_api.py",
        ".env",
        "local.pem",
    ):
        (source / name).touch()
    templates = Path(".specify/templates")
    templates.mkdir(parents=True)
    for kind in ("plan", "spec", "tasks"):
        (templates / (kind + "-template.md")).write_text("$ARGUMENTS")
    generated = scaffold("prestamos")
    assert not (generated / ".env").exists()
    assert not (generated / "local.pem").exists()
    with pytest.raises(FileExistsError):
        scaffold("prestamos")
    folder = Path("reports/current")
    folder.mkdir(parents=True)
    (folder / "screen.png").touch()
    (folder / "result.json").write_text('{"status":"OK","app":"otro"}')
    with pytest.raises(ValueError):
        report("prestamos")
    with pytest.raises(ValueError):
        qa("prestamos")
    assert not (folder / "screen.png").exists()
    assert json.loads((folder / "result.json").read_text())["status"] == "QA fallido"


def test_failed_release(monkeypatch):
    ec2 = Mock()
    ec2.describe_instances.return_value = {
        "Reservations": [
            {
                "Instances": [
                    {
                        "PublicIpAddress": "192.0.2.1",
                        "LaunchTime": cloud.datetime.now(cloud.UTC),
                    }
                ]
            }
        ]
    }
    monkeypatch.setattr(cloud.boto3, "client", lambda *args, **kw: ec2)
    monkeypatch.setenv("GITHUB_SHA", "f" * 40)
    monkeypatch.setattr(cloud, "guard", lambda: None)
    monkeypatch.setattr(cloud, "inventory", lambda _: [vm("uno")])
    remote = Mock()
    monkeypatch.setattr(cloud, "remote", remote)
    monkeypatch.setattr(cloud, "verify", Mock(side_effect=RuntimeError("sin salud")))
    image = "123456789012.dkr.ecr.us-east-1.amazonaws.com/sf-demo@sha256:" + "a" * 64
    with pytest.raises(RuntimeError, match="sin salud"):
        cloud.execute("uno", "deploy", image)
    assert remote.call_args.args[2] == "rollback"
    ec2.stop_instances.assert_called_once_with(InstanceIds=["i-uno"])
    ec2.terminate_instances.assert_not_called()
    monkeypatch.setattr(cloud, "inventory", lambda _: [])
    monkeypatch.setattr(cloud, "launch", lambda *_: "i-new")
    with pytest.raises(RuntimeError, match="sin salud"):
        cloud.execute("dos", "deploy", image)
    ec2.terminate_instances.assert_called_once_with(InstanceIds=["i-new"])
