# __TITLE__

Aplicación de gestión generada por [Software Factory AI](https://github.com/Sebitafx/software-factory-ai). Su funcionalidad y sus reglas se detallan en la [especificación](specs/spec.md), el [diseño](specs/plan.md) y las [tareas](specs/tasks.md).

## Uso local

```sh
docker build -t app-__SLUG__ .
docker run --rm -p 127.0.0.1:8080:8000 -v sf-__SLUG__:/data app-__SLUG__
```

Visita http://127.0.0.1:8080. El volumen conserva SQLite. Usa solo datos de prueba. La demo está abierta y carece de autenticación.

## Pruebas y despliegue

Cada push o pull request ejecuta Ruff, pytest, Vitest, TypeScript, Docker y Playwright en GitHub Actions. El artefacto incluye cobertura del backend, especificación y captura. Para reproducir las pruebas usa Python 3.13, Node 24 y los comandos del [workflow](.github/workflows/qa.yml). Las pruebas de navegador escriben datos en un contenedor desechable.

La publicación se solicita desde el proyecto central con «Despliega __SLUG__». La fábrica empaqueta el commit verificado de main en privado, repite los controles y despliega la imagen verificada con permisos OIDC. La EC2 de esta app se detiene a los 60 minutos de cada encendido.
