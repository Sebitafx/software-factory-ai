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
    if body is not None or method is not None:
        return request(path, body, method)
    for attempt in range(5):
        try:
            return request(path, None, None)
        except OSError as exc:
            if isinstance(exc, urllib.error.HTTPError) and exc.code not in (
                408,
                429,
                500,
                502,
                503,
                504,
            ):
                raise
            if attempt == 4:
                raise
            time.sleep(2**attempt)


def request(path, body, method):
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


def delivery(app, deploy=False):
    from factory.check import directory
    from factory.package import bundle
    from factory.projects import MARKER, git

    path = directory(app)
    if (
        not (path / ".git").is_dir()
        or git(path, "status", "--porcelain")
        or git(path, "branch", "--show-current") != "main"
    ):
        raise SystemExit(
            "La aplicación debe estar en su propio main con los cambios confirmados."
        )
    repo_path = f"/repos/{OWNER}/app-{app}"
    repo = api(repo_path)
    if not repo["private"] or repo["description"] != MARKER + app:
        raise SystemExit("Repositorio ajeno a la fábrica.")
    revision = git(path, "rev-parse", "HEAD")
    if api(repo_path + "/commits/main")["sha"] != revision:
        raise SystemExit("Publica el commit de la app antes de continuar.")
    from factory.mobile import directory_url, enabled, validate_sources

    validate_sources(app)
    if enabled(app) and deploy:
        from factory.signing import provision

        directory_url(api(REPO + "/actions/variables/DISCOVERY_URL")["value"])
        runs = api(repo_path + "/actions/runs?event=push&head_sha=" + revision)[
            "workflow_runs"
        ]
        for workflow in (".github/workflows/qa.yml", ".github/workflows/android.yml"):
            latest = next(
                (
                    run
                    for run in runs
                    if run["path"] == workflow and run["head_branch"] == "main"
                ),
                None,
            )
            if not latest or latest["conclusion"] != "success":
                raise SystemExit("CI pendiente o fallido en " + workflow)
        provision(app)
    payload, digest = bundle(app, revision)
    tag = "sf-packages-v1"
    try:
        release = api(REPO + "/releases/tags/" + tag)
    except urllib.error.HTTPError as err:
        if err.code != 404:
            raise
        release = api(
            REPO + "/releases",
            {
                "tag_name": tag,
                "name": "Paquetes privados para CI",
                "prerelease": True,
                "make_latest": "false",
            },
        )
    filename = f"{app}-{revision}-{digest[:16]}.zip"
    asset = next((a for a in release["assets"] if a["name"] == filename), None)
    if asset is None:
        url = f"https://uploads.github.com{REPO}/releases/{release['id']}/assets?name={filename}"
        req = urllib.request.Request(
            url, data=payload, headers={"Content-Type": "application/zip"}
        )
        req.add_unredirected_header("Authorization", "Bearer " + token)
        with urllib.request.urlopen(req, timeout=90) as response:
            asset = json.load(response)
    if (
        asset["state"] != "uploaded"
        or asset["size"] != len(payload)
        or asset.get("digest") not in (None, "sha256:" + digest)
    ):
        raise SystemExit("El paquete registrado no coincide.")
    return {"asset": str(asset["id"]), "revision": revision, "checksum": digest}


def dispatch(app, action):
    import uuid

    trace = uuid.uuid4().hex
    follow(trace=trace, app=app, action=action)


def follow(trace=None, app=None, action=None, run_id=None):
    workflow = REPO + "/actions/workflows/factory.yml"
    if run_id is None:
        api(
            workflow + "/dispatches",
            {
                "ref": "main",
                "inputs": {
                    "app": app,
                    "operation": action,
                    "trace": trace,
                    "confirm": app if action == "delete" else "",
                    **(
                        delivery(app, action == "deploy")
                        if action in ("deploy", "qa")
                        else {}
                    ),
                },
            },
        )
    run = {"id": run_id} if run_id is not None else None
    for attempt in range(660):
        if attempt:
            time.sleep(8)
        if run:
            run = api(REPO + f"/actions/runs/{run['id']}")
        else:
            runs = api(workflow + "/runs?event=workflow_dispatch&per_page=30")
            run = next(
                (x for x in runs["workflow_runs"] if trace in x["display_title"]), None
            )
            if run:
                print("Actions", run["html_url"], flush=True)
        if run and run["status"] == "completed":
            path = Path("reports") / str(run["id"])
            path.mkdir(parents=True, exist_ok=True)
            downloaded = False
            for obj in api(REPO + f"/actions/runs/{run['id']}/artifacts")["artifacts"]:
                if obj["name"] != "evidencia":
                    continue
                archive = api(REPO + f"/actions/artifacts/{obj['id']}/zip")
                with zipfile.ZipFile(io.BytesIO(archive)) as z:
                    downloaded = (
                        "result.json" in z.namelist() and "index.html" in z.namelist()
                    )
                    for file in (
                        "index.html",
                        "result.json",
                        "screen.png",
                        "cloud.png",
                        "android.png",
                        "qa.json",
                    ):
                        if file in z.namelist():
                            (path / file).write_bytes(z.read(file))
            if run["conclusion"] != "success":
                raise SystemExit("Falló la ejecución " + run["html_url"])
            if not downloaded:
                raise SystemExit("Falta evidencia descargable en " + run["html_url"])
            result = json.loads((path / "result.json").read_text(encoding="utf-8"))
            print(
                path / "index.html"
                if run_id is not None
                else result.get("url") or result
            )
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
            "recover",
        ],
    )
    p.add_argument("app", nargs="?", default="inventario")
    p.add_argument("--confirm")
    args = p.parse_args()
    repo = connect(args.action == "init")
    if args.action in ("init", "info"):
        print(repo["html_url"], repo["id"], repo["owner"]["id"], repo["private"])
    elif args.action == "recover":
        follow(run_id=int(args.app))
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
                "DISCOVERY_URL",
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
