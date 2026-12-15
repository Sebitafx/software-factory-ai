from datetime import UTC, datetime, timedelta
from unittest.mock import Mock

import pytest

from factory.check import directory
from infra.watchdog import expired


def test_only_owned_running_instances_at_one_hour():
    now = datetime.now(UTC)

    def vm(key, seconds, state="running", owner="software-factory-ai"):
        return {
            "InstanceId": key,
            "State": {"Name": state},
            "LaunchTime": now - timedelta(seconds=seconds),
            "Tags": [{"Key": "Factory", "Value": owner}],
        }

    mock = Mock()
    items = [
        vm("fresh", 3599),
        vm("due", 3600),
        vm("stopped", 8000, "stopped"),
        vm("foreign", 7000, owner="otro"),
        vm("restart", 30),
    ]
    mock.get_paginator.return_value.paginate.return_value = [
        {"Reservations": [{"Instances": items}]}
    ]
    assert list(expired(mock, now)) == ["due"]


@pytest.mark.parametrize("bad", ["../mal", "$shell", "a b", "A", "app;run", ""])
def test_reject_path(bad):
    with pytest.raises(ValueError):
        directory(bad)
