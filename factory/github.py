"""Operaciones privadas de la fábrica mediante el gestor de Git del propietario."""

import argparse
import io
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

OWNER = "Sebitafx"
NAME = "software-factory-ai"
REPO = f"/repos/{OWNER}/{NAME}"
BASE = "https://api.github.com"


def api(path, body=None, method=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_unredirected_header("Authorization", "Bearer " + token)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=60) as res:
        raw = res.read()
        if path.endswith("/zip"):
            return raw
        return json.loads(raw or b"{}")


def connect(create):
    global token
    token = os.environ.get("GH_TOKEN")
    if not token:
        result = subprocess.run(
            ["git", "credential", "fill"],
            env=dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never"),
            input=f"protocol=https\nhost=github.com\nusername={OWNER}\n\n",
            capture_output=True,
            text=True,
            check=True,
        )
        token = dict(
            line.split("=", 1) for line in result.stdout.splitlines() if "=" in line
        )["password"]
    if api("/user")["login"].lower() != OWNER.lower():
        raise SystemExit("La cuenta de GitHub no coincide.")
    try:
        repo = api(REPO)
    except urllib.error.HTTPError as exc:
        if exc.code != 404 or not create:
            raise
        repo = api(
            "/user/repos",
            {
                "name": NAME,
                "private": True,
                "auto_init": False,
                "description": "Fábrica de aplicaciones web · Codex, QA y EC2",
            },
        )
    if not repo["private"] or repo["full_name"].lower() != REPO[7:].lower():
        raise SystemExit("Se requiere el repositorio privado de la fábrica.")
    return repo


def dispatch(app, action):
    import uuid

    trace = uuid.uuid4().hex
    workflow = REPO + "/actions/workflows/factory.yml"
    api(
        workflow + "/dispatches",
        {
            "ref": "main",
            "inputs": {
                "app": app,
                "operation": action,
                "trace": trace,
                "confirm": app if action == "delete" else "",
            },
        },
    )
    run = None
    for _ in range(180):
        time.sleep(8)
        if run:
            run = api(REPO + f"/actions/runs/{run['id']}")
        else:
            runs = api(workflow + "/runs?event=workflow_dispatch&per_page=30")
            run = next(
                (x for x in runs["workflow_runs"] if trace in x["display_title"]), None
            )
        if run and run["status"] == "completed":
            path = Path("reports") / str(run["id"])
            path.mkdir(parents=True, exist_ok=True)
            for obj in api(REPO + f"/actions/runs/{run['id']}/artifacts")["artifacts"]:
                if obj["name"] != "evidencia":
                    continue
                archive = api(REPO + f"/actions/artifacts/{obj['id']}/zip")
                with zipfile.ZipFile(io.BytesIO(archive)) as z:
                    for file in (
                        "index.html",
                        "result.json",
                        "screen.png",
                        "cloud.png",
                        "qa.json",
                    ):
                        if file in z.namelist():
                            (path / file).write_bytes(z.read(file))
            if run["conclusion"] != "success":
                raise SystemExit("Falló la ejecución " + run["html_url"])
            result = json.loads((path / "result.json").read_text(encoding="utf-8"))
            print(result.get("url") or result)
            return
    raise SystemExit("Tiempo de espera agotado. Verifica Actions antes de reintentar.")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument(
        "action",
        choices=[
            "init",
            "info",
            "qa",
            "deploy",
            "start",
            "stop",
            "list",
            "delete",
            "configure",
        ],
    )
    p.add_argument("app", nargs="?", default="inventario")
    p.add_argument("--confirm")
    args = p.parse_args()
    repo = connect(args.action == "init")
    if args.action in ("init", "info"):
        print(repo["html_url"], repo["id"], repo["owner"]["id"], repo["private"])
    elif args.action == "configure":
        variables = json.loads(
            Path(".local/outputs.json").read_text(encoding="utf-8-sig")
        )
        for key, value in variables.items():
            if key not in {
                "AWS_ROLE_ARN",
                "INSTANCE_PROFILE",
                "SECURITY_GROUP",
                "SUBNET_ID",
                "ECR_URL",
                "WATCHDOG",
            }:
                raise SystemExit(key)
            endpoint = REPO + "/actions/variables"
            payload = {"name": key, "value": value["value"]}
            try:
                api(endpoint + "/" + key, payload, "PATCH")
            except urllib.error.HTTPError as e:
                if e.code != 404:
                    raise
                api(endpoint, payload)
    else:
        if args.action == "delete" and args.confirm != args.app:
            raise SystemExit("Confirma con --confirm <app>.")
        dispatch(args.app, args.action)
