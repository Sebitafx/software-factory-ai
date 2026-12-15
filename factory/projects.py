"""Registro idempotente de una aplicación privada sin compartir credenciales de AWS."""

import argparse
import subprocess
import urllib.error

from factory import github as gh
from factory.check import directory

MARKER = "Software Factory AI · "


def lookup(path):
    try:
        return gh.api(path)
    except urllib.error.HTTPError as exc:
        if exc.code != 404:
            raise
        return None


def git(path, *args):
    return subprocess.check_output(["git", "-C", str(path), *args], text=True).strip()


def register(app):
    path = directory(app)
    name = "app-" + app
    url = f"https://github.com/{gh.OWNER}/{name}.git"
    if not (path / ".git").is_dir() or git(path, "branch", "--show-current") != "main":
        raise ValueError("Se requiere el repositorio independiente en main.")
    if git(path, "status", "--porcelain"):
        raise ValueError(
            "Revisa y confirma los cambios de la aplicación antes de publicar."
        )
    remotes = git(path, "remote").splitlines()
    if "origin" in remotes and git(path, "remote", "get-url", "origin") != url:
        raise ValueError("El origen de la aplicación pertenece a otro proyecto.")
    endpoint = f"/repos/{gh.OWNER}/{name}"
    repo = lookup(endpoint)
    if repo is None:
        repo = gh.api(
            "/user/repos",
            {
                "name": name,
                "private": True,
                "auto_init": False,
                "description": MARKER + app,
            },
        )
    if (
        not repo["private"]
        or repo["full_name"] != gh.OWNER + "/" + name
        or repo["description"] != MARKER + app
    ):
        raise RuntimeError(
            "Nombre ocupado por un proyecto no gestionado. No se modificó."
        )
    if "origin" not in remotes:
        git(path, "remote", "add", "origin", url)
    git(path, "push", "--set-upstream", "origin", "main")
    if gh.api(endpoint + "/commits/main")["sha"] != git(path, "rev-parse", "HEAD"):
        raise RuntimeError("El commit remoto difiere")
    print(repo["html_url"])


def clone(app):
    dest = directory(app)
    if dest.exists():
        raise FileExistsError(dest)
    repo = gh.api(f"/repos/{gh.OWNER}/app-{app}")
    if not repo["private"] or repo["description"] != MARKER + app:
        raise RuntimeError("Repositorio ajeno")
    subprocess.run(
        ["git", "clone", "--branch", "main", repo["clone_url"], str(dest)], check=True
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["publish", "clone"])
    parser.add_argument("app")
    args = parser.parse_args()
    gh.connect(False)
    (register if args.action == "publish" else clone)(args.app)
