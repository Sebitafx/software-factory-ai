import hashlib
import io
import json
from datetime import UTC, datetime, timedelta
from email.message import Message
from unittest.mock import Mock

import pytest

from factory import mobile, new
from infra import discovery


def test_new_and_existing_apps(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    for app in ["inventario", "reservas"]:
        assert not mobile.enabled(app)
        mobile.validate_sources(app)
    path = new.scaffold("libros-1")
    assert mobile.secret_name("libros-1") == "ANDROID_LIBROS_1"
    assert "pe.factory.libros_1" in (path / "android/build.gradle.kts").read_text()
    assert not (path / "android/src/main/java/Library.kt").exists()
    assert "WebView" not in (path / "android/src/main/java/MainActivity.kt").read_text(
        encoding="utf8"
    )
    with pytest.raises(ValueError, match="instrumentadas"):
        mobile.validate_sources("libros-1")
    test = path / "android/src/androidTest/java/Example.kt"
    test.parent.mkdir(parents=True)
    test.touch()
    mobile.validate_sources("libros-1")


def test_discovery_filters():
    ec2 = Mock()
    now = datetime.now(UTC)
    vm = {
        "Tags": [
            {"Key": k, "Value": v}
            for k, v in {
                "Factory": "software-factory-ai",
                "App": "demo",
                "Android": "v1",
            }.items()
        ],
        "State": {"Name": "running"},
        "PublicIpAddress": "54.20.30.40",
        "LaunchTime": now,
    }
    machines = [vm]
    ec2.describe_instances.return_value = {"Reservations": [{"Instances": machines}]}

    def find(app="demo", at=now):
        return discovery.locate(ec2, app, at)

    assert find("../") is None
    ec2.describe_instances.assert_not_called()
    assert find()["url"] == "https://54.20.30.40"
    assert find("otra") is None
    assert find(at=now + timedelta(hours=1)) is None
    machines.append(vm)
    assert find() is None
    machines.pop()
    vm["State"]["Name"] = "stopped"
    assert find() is None
    vm["State"]["Name"] = "running"
    vm["PublicIpAddress"] = "127.0.0.1"
    assert find() is None
    vm["PublicIpAddress"] = "54.30.40.50"
    assert find()["url"] == "https://54.30.40.50"
    vm["Tags"].pop()
    assert find() is None
    ec2.start_instances.assert_not_called()


def test_verified_apk_and_directory(monkeypatch):
    origin = "https://54.20.30.40"
    route = mobile.directory_url("https://example.execute-api.us-east-1.amazonaws.com")
    with pytest.raises(ValueError):
        mobile.directory_url("http://untrusted")
    link = "/android/demo.apk"
    endpoints = {
        origin + "/health": {"app": "demo", "api": 1},
        origin + "/api/android": {"download": link},
        route + "/apps/demo": {"app": "demo", "url": origin},
    }

    def response(url, timeout):
        if url in endpoints:
            return io.BytesIO(json.dumps(endpoints[url]).encode())
        assert url == origin + link
        stream = io.BytesIO(b"apk")
        stream.headers = Message()
        stream.headers["Content-Type"] = "application/vnd.android.package-archive"
        stream.geturl = lambda: url
        return stream

    monkeypatch.setattr(mobile.urllib.request, "urlopen", response)
    sha = hashlib.sha256(b"apk").hexdigest()
    assert mobile.verify_delivery("demo", origin, sha, route) == sha
    with pytest.raises(ValueError, match="difiere"):
        mobile.verify_delivery("demo", origin, "other")
    endpoints[route + "/apps/demo"]["url"] = "https://54.20.30.41"
    with pytest.raises(ValueError, match="directorio"):
        mobile.verify_delivery("demo", origin, sha, route)
