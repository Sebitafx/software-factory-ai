"""Operaciones ejecutadas por Actions con un rol OIDC limitado."""

import argparse
import ipaddress
import os
import re
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import boto3
from botocore.exceptions import ClientError

from factory import mobile
from factory.check import browser, directory, record, verify

FACTORY = "software-factory-ai"
REGION = "us-east-1"
HERE = Path(__file__).parent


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


def inventory(ec2):
    pages = ec2.get_paginator("describe_instances").paginate(
        Filters=[
            {"Name": "tag:Factory", "Values": [FACTORY]},
            {
                "Name": "instance-state-name",
                "Values": [
                    "pending",
                    "running",
                    "stopping",
                    "stopped",
                    "shutting-down",
                ],
            },
        ]
    )
    return [
        instance
        for page in pages
        for group in page["Reservations"]
        for instance in group["Instances"]
    ]


def slug(vm):
    return next((t["Value"] for t in vm["Tags"] if t["Key"] == "App"), None)


def select(items, app, action):
    found = [x for x in items if slug(x) == app]
    if len(found) > 1:
        raise RuntimeError("Hay más de una máquina para la aplicación")
    if not found:
        if action != "deploy":
            raise RuntimeError("No hay instancia de esta aplicación")
        if len(items) >= 2:
            raise RuntimeError("Límite de dos instancias, incluidas las detenidas")
        return None
    return found[0]


def launch(ec2, app):
    images = ec2.describe_images(
        Owners=["099720109477"],
        Filters=[
            {
                "Name": "name",
                "Values": [
                    "ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"
                ],
            },
            {"Name": "state", "Values": ["available"]},
        ],
    )["Images"]
    image = max(images, key=lambda im: im["CreationDate"])
    tags = [
        {"Key": "Factory", "Value": FACTORY},
        {"Key": "App", "Value": app},
        {"Key": "Name", "Value": "sf-" + app},
    ]
    if mobile.enabled(app):
        tags.append({"Key": "Android", "Value": "v1"})
    boot = (HERE / "boot.sh").read_text(encoding="utf-8")
    if app == "foodexpress":
        launched = datetime.now(UTC)
        cutoff = deadline_for({"Tags": tags, "LaunchTime": launched})
        if cutoff > launched + timedelta(hours=1):
            # Override en memoria, limitado a este arranque y a una fecha absoluta.
            boot += f"""
mkdir -p /run/systemd/system/sf-hour.timer.d
cat >/run/systemd/system/sf-hour.timer.d/demo.conf <<'DEMO'
[Timer]
OnBootSec=
OnCalendar={cutoff:%Y-%m-%d %H:%M:%S} UTC
DEMO
systemctl daemon-reload
systemctl restart sf-hour.timer
"""
    return ec2.run_instances(
        ImageId=image["ImageId"],
        MinCount=1,
        MaxCount=1,
        ClientToken="sf-"
        + app
        + "-"
        + os.environ["GITHUB_RUN_ID"]
        + "-"
        + os.environ["GITHUB_RUN_ATTEMPT"],
        InstanceType="t3.micro",
        CreditSpecification={"CpuCredits": "standard"},
        InstanceInitiatedShutdownBehavior="stop",
        IamInstanceProfile={"Name": os.environ["INSTANCE_PROFILE"]},
        NetworkInterfaces=[
            {
                "DeviceIndex": 0,
                "SubnetId": os.environ["SUBNET_ID"],
                "Groups": [os.environ["SECURITY_GROUP"]],
                "AssociatePublicIpAddress": True,
                "DeleteOnTermination": True,
            }
        ],
        UserData=boot,
        MetadataOptions={"HttpTokens": "required", "HttpPutResponseHopLimit": 1},
        BlockDeviceMappings=[
            {
                "DeviceName": image["RootDeviceName"],
                "Ebs": {
                    "VolumeSize": 12,
                    "VolumeType": "gp3",
                    "Encrypted": True,
                    "DeleteOnTermination": True,
                },
            }
        ],
        TagSpecifications=[
            {"ResourceType": kind, "Tags": tags} for kind in ["instance", "volume"]
        ],
    )["Instances"][0]["InstanceId"]


def remote(iid, ip, mode, image="-", release="-"):
    ssm = boto3.client("ssm", region_name=REGION)
    for _ in range(60):
        nodes = ssm.describe_instance_information(
            Filters=[{"Key": "InstanceIds", "Values": [iid]}]
        )["InstanceInformationList"]
        if nodes and nodes[0]["PingStatus"] == "Online":
            break
        time.sleep(5)
    else:
        raise TimeoutError("SSM no disponible")
    script = (HERE / "host.sh").read_text(encoding="utf-8")
    command = (
        f"bash -s -- {ip} {image} {release} {mode} <<'SF_SCRIPT'\n{script}\nSF_SCRIPT"
    )
    cid = ssm.send_command(
        InstanceIds=[iid],
        DocumentName="AWS-RunShellScript",
        TimeoutSeconds=90,
        Parameters={"commands": [command], "executionTimeout": ["600"]},
    )["Command"]["CommandId"]
    for _ in range(155):
        time.sleep(4)
        try:
            state = ssm.get_command_invocation(CommandId=cid, InstanceId=iid)
        except ClientError as exc:
            if exc.response["Error"]["Code"] != "InvocationDoesNotExist":
                raise
            continue
        if state["Status"] == "Success":
            return cid
        if state["Status"] not in {"InProgress", "Pending", "Delayed"}:
            raise RuntimeError(state["StandardErrorContent"][-1600:] or state["Status"])
    raise TimeoutError("SSM excedió el tiempo de espera")


def guard():
    ev = boto3.client("events", region_name=REGION)
    name = os.environ["WATCHDOG"]
    rule = ev.describe_rule(Name=name)
    targets = ev.list_targets_by_rule(Rule=name)["Targets"]
    if (
        rule["State"] != "ENABLED"
        or rule["ScheduleExpression"] != "rate(1 minute)"
        or not any(t["Arn"].endswith(":function:sf-demo-hour") for t in targets)
    ):
        raise RuntimeError("Sin control de apagado. Encendido bloqueado.")


def change_state(ec2, iid, operation):
    ids = {"InstanceIds": [iid]}
    if operation == "stop":
        ec2.stop_instances(**ids)
        waiter = "instance_stopped"
    else:
        ec2.terminate_instances(**ids)
        waiter = "instance_terminated"
    ec2.get_waiter(waiter).wait(**ids, WaiterConfig={"Delay": 5, "MaxAttempts": 60})


def execute(app, action, image):
    directory(app)
    ec2 = boto3.client("ec2", region_name=REGION)
    items = inventory(ec2)
    if action == "list":
        return {
            "instances": [
                {
                    "app": slug(i),
                    "id": i["InstanceId"],
                    "state": i["State"]["Name"],
                    "ip": i.get("PublicIpAddress"),
                }
                for i in items
            ]
        }
    vm = select(items, app, action)
    if action in ("delete", "stop"):
        iid = vm["InstanceId"]
        if not (action == "stop" and vm["State"]["Name"] == "stopped"):
            change_state(ec2, iid, action)
        return {
            "app": app,
            "id": iid,
            "state": "stopped" if action == "stop" else "terminated",
        }
    if action == "deploy" and not re.fullmatch(
        r"[0-9]{12}\.dkr\.ecr\.us-east-1\.amazonaws\.com/sf-demo@sha256:[a-f0-9]{64}",
        image,
    ):
        raise ValueError("Digest ECR inválido")
    release = os.environ.get("APP_SHA") or os.environ["GITHUB_SHA"]
    if not re.fullmatch("[0-9a-f]{40}", release):
        raise ValueError("SHA inválido")
    guard()
    new = vm is None
    restarting = not new and vm["State"]["Name"] == "stopped"
    iid = launch(ec2, app) if new else vm["InstanceId"]
    ids = {"InstanceIds": [iid]}
    candidate = False
    try:
        if restarting:
            ec2.start_instances(**ids)
        ec2.get_waiter("instance_running").wait(
            **ids, WaiterConfig={"Delay": 5, "MaxAttempts": 50}
        )
        info = ec2.describe_instances(**ids)["Reservations"][0]["Instances"][0]
        ip = str(ipaddress.IPv4Address(info["PublicIpAddress"]))
        deadline = deadline_for(info)
        if datetime.now(UTC) + timedelta(minutes=3) > deadline:
            raise RuntimeError("Sesión próxima a finalizar. Detén y enciende de nuevo.")
        url = "https://" + ip
        cid = remote(iid, ip, action, image, release)
        candidate = action == "deploy"
        version = verify(url, release if candidate else None)
        apk = {}
        if mobile.enabled(app):
            digest = os.getenv("APK_SHA")
            if candidate and not digest:
                raise ValueError("Falta el hash firmado")
            apk["apkSha256"] = mobile.verify_delivery(
                app, url, digest, mobile.directory_url(os.getenv("DISCOVERY_URL", ""))
            )
        browser(app, url, True)
        if candidate:
            remote(iid, ip, "commit")
        return {
            "app": app,
            "id": iid,
            "url": url,
            "release": version,
            "ssm": cid,
            "image": image,
            **apk,
            "autoStopUTC": deadline.isoformat(),
        }
    except Exception:
        if new:
            change_state(ec2, iid, "delete")
        else:
            try:
                if candidate:
                    remote(iid, ip, "rollback")
            finally:
                if restarting:
                    change_state(ec2, iid, "stop")
        raise


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("app")
    p.add_argument("action", choices=["deploy", "start", "stop", "delete", "list"])
    p.add_argument("--image", default="-")
    a = p.parse_args()
    record("result.json", execute(a.app, a.action, a.image))
