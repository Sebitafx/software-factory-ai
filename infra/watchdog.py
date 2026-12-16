"""Independent backstop. EC2 LaunchTime changes on every stop/start."""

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


def expired(ec2, now):
    pages = ec2.get_paginator("describe_instances").paginate(
        Filters=[
            {"Name": "tag:Factory", "Values": ["software-factory-ai"]},
            {"Name": "instance-state-name", "Values": ["running"]},
        ]
    )
    for page in pages:
        for group in page["Reservations"]:
            for item in group["Instances"]:
                if (
                    item["State"]["Name"] == "running"
                    and any(
                        t["Key"] == "Factory" and t["Value"] == "software-factory-ai"
                        for t in item.get("Tags", [])
                    )
                    and now >= deadline_for(item)
                ):
                    yield item["InstanceId"]


def handler(event, context):
    if event.get("Records"):
        print("Presupuesto mensual al 80% o superior")
        return []
    ec2 = boto3.client("ec2")
    ids = list(expired(ec2, datetime.now(UTC)))
    if ids:
        ec2.stop_instances(InstanceIds=ids)
    print("Stopped", ids)
    return ids
