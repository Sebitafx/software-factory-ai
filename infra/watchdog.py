"""Independent backstop. EC2 LaunchTime changes on every stop/start."""

from datetime import UTC, datetime, timedelta

import boto3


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
                    and now - item["LaunchTime"] >= timedelta(hours=1)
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
