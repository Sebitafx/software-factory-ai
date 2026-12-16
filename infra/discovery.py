"""Directorio de solo lectura para demos Android. Nunca arranca instancias."""

import ipaddress
import json
import re
from datetime import UTC, datetime, timedelta

import boto3


def deadline_for(vm):
    # Excepción de la demostración de FoodExpress. Caduca el 19/12 a las 23:59 de Lima.
    launch = vm["LaunchTime"]
    until = datetime(2026, 12, 20, 4, 59, tzinfo=UTC)
    tags = {t["Key"]: t["Value"] for t in vm.get("Tags", [])}
    if (
        tags.get("Factory") == "software-factory-ai"
        and tags.get("App") == "foodexpress"
        and tags.get("Android") == "v1"
        and launch < until
    ):
        return until
    return launch + timedelta(hours=1)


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
    expires = deadline_for(vm)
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
