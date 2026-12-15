"""Directorio de solo lectura para demos Android. Nunca arranca instancias."""

import ipaddress
import json
import re
from datetime import UTC, datetime, timedelta

import boto3


def locate(ec2, app, now):
    if not re.fullmatch("[a-z][a-z0-9-]{0,30}", app):
        return None
    response = ec2.describe_instances(
        Filters=[
            {"Name": "tag:Factory", "Values": ["software-factory-ai"]},
            {"Name": "tag:App", "Values": [app]},
            {"Name": "tag:Android", "Values": ["v1"]},
            {"Name": "instance-state-name", "Values": ["running"]},
        ]
    )
    machines = [vm for group in response["Reservations"] for vm in group["Instances"]]
    if len(machines) != 1 or response.get("NextToken"):
        return None
    vm = machines[0]
    tags = {tag["Key"]: tag["Value"] for tag in vm["Tags"]}
    if (
        tags.get("App") != app
        or tags.get("Factory") != "software-factory-ai"
        or tags.get("Android") != "v1"
        or vm["State"]["Name"] != "running"
        or not vm.get("PublicIpAddress")
    ):
        return None
    expires = vm["LaunchTime"] + timedelta(hours=1)
    ip = ipaddress.IPv4Address(vm["PublicIpAddress"])
    if expires <= now or not ip.is_global:
        return None
    return {"app": app, "url": f"https://{ip}", "expires": expires.isoformat()}


def handler(event, context):
    app = (event.get("pathParameters") or {}).get("app", "")
    record = locate(boto3.client("ec2"), app, datetime.now(UTC))
    return {
        "statusCode": 200 if record else 404,
        "headers": {"content-type": "application/json", "cache-control": "no-store"},
        "body": json.dumps(record or {"status": "offline"}),
    }
