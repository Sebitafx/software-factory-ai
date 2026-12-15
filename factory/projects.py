"""Registro idempotente de una aplicación privada sin compartir credenciales de AWS."""

import argparse
import json
import re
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


def catalog():
    """Solo incluye proyectos privados con la marca de creación de la fábrica."""
    page = 1
    items = []
    while True:
        results = gh.api(
            f"/search/repositories?q=user:{gh.OWNER}+app-+in:name+is:private&per_page=100&page={page}"
        )
        if results.get("incomplete_results"):
            raise RuntimeError("GitHub no terminó la búsqueda, vuelve a consultar.")
        for repo in results["items"]:
            name = repo["name"]
            if not re.fullmatch("app-[a-z][a-z0-9-]{0,30}", name):
                continue
            app = name[4:]
            if (
                not repo["private"]
                or repo["full_name"] != gh.OWNER + "/" + name
                or repo["description"] != MARKER + app
            ):
                continue
            items.append(
                {
                    "app": app,
                    "github": repo["html_url"],
                    "local": (directory(app) / ".git").is_dir(),
                }
            )
        if page * 100 >= results["total_count"]:
            return sorted(items, key=lambda item: item["app"])
        page += 1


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
    parser.add_argument("action", choices=["publish", "clone", "list"])
    parser.add_argument("app", nargs="?")
    args = parser.parse_args()
    if args.action != "list" and not args.app:
        parser.error("Indica el identificador de la aplicación.")
    gh.connect(False)
    if args.action == "list":
        print(json.dumps(catalog(), indent=2))
    else:
        (register if args.action == "publish" else clone)(args.app)
