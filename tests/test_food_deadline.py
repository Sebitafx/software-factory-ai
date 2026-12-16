from datetime import UTC, datetime, timedelta

from factory import cloud
from infra import discovery, watchdog


def test_foodexpress_only_until_saturday():
    end = datetime(2026, 12, 20, 4, 59, tzinfo=UTC)
    for module in (cloud, discovery, watchdog):

        def cutoff(app, start, module=module):
            return module.deadline_for(
                {
                    "LaunchTime": start,
                    "Tags": [
                        {"Key": "Factory", "Value": "software-factory-ai"},
                        {"Key": "Android", "Value": "v1"},
                        {"Key": "App", "Value": app},
                    ],
                }
            )

        launch = end - timedelta(days=3)
        assert cutoff("foodexpress", launch) == end
        assert cutoff("biblioteca", launch) == launch + timedelta(hours=1)
        assert cutoff("foodexpress", end) == end + timedelta(hours=1)
