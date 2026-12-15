---
name: software-factory
description: Convierte una lista de funcionalidades en una aplicación web académica de gestión, modifica una app o administra sus instancias EC2 en este proyecto. Úsala para crear, probar, publicar, encender, detener, listar o retirar demos. Excluye consultas conceptuales y trabajos de otros repositorios.
---

# Fábrica desde Codex

Trabaja en la raíz de software-factory-ai. La entrada puede ser únicamente el conjunto de funcionalidades. La IA redacta y programa, los scripts ejecutan controles reproducibles. No necesitas otra API de IA. Usa datos ficticios. Resuelve detalles ordinarios con supuestos en spec.md. Si la solicitud exige datos sensibles, pagos, integraciones con secretos o permisos no concedidos, delimita lo que se puede probar y no publiques una simulación como integración real.

## Crear o cambiar

Si el usuario pide ayuda para definir la idea, usa docs/plantilla-pedido.md y pregunta de una en una por el objetivo, las acciones, los datos, las reglas y el resultado esperado. Omite preguntas ya resueltas. Una lista suficiente permite comenzar directamente.

1. Identifica por nombre y especificación si la app es nueva o existente. Elige un identificador de hasta 31 caracteres, minúsculas ASCII, dígitos y guiones, empezando por letra. Para una nueva ejecuta `python -m factory.new <id>`. Si existe en GitHub y falta localmente usa `python -m factory.projects clone <id>`. Trabaja únicamente en su repositorio independiente apps/<id>. Respeta cambios locales previos. En una modificación usa migraciones aditivas y compatibles con la versión anterior.
2. Usa las plantillas de GitHub Spec Kit en `.specify/templates` y la constitución local. Completa en español `apps/<id>/specs/{spec,plan,tasks}.md` con historias, requisitos numerados, aceptación medible, arquitectura, contrato HTTP, decisiones, supuestos y pruebas trazables. Adapta las secciones al tamaño del encargo. Conserva historial de cambios. Trabaja dentro de la carpeta por aplicación sin ejecutar scripts de Spec Kit que cambien de rama.
3. La plantilla incluye dependencias, Docker, documentación y CI. Genera index.html con #root, app.tsx, style.css con Tailwind, lógica TypeScript con pruebas *.test.ts, backend/main.py con FastAPI, test_api.py y browser.py. Guarda SQLite según DB_PATH bajo /data, expón GET /health con status ok y release de RELEASE y sirve archivos estáticos desde public. La primera vista consulta /api/. No incluyas secretos. Prueba reglas válidas e inválidas, persistencia e interacción real en browser.py con check(page, public). Mantén README.md actualizado.
4. Ejecuta `.venv/Scripts/python.exe -m factory.qa <id>` y `.venv/Scripts/python.exe -m factory.report <id>` en Windows. En Linux usa el Python del entorno virtual. En un clon inicial sigue README.md. Corrige errores de implementación hasta tres ciclos, sin silenciar pruebas, rebajar umbrales ni cambiar restricciones. Si QA no pasa, informa qué requisito falló y detente.
5. Para pruebas solo locales termina con la ruta al informe. Para publicación, revisa `git -C apps/<id> status`, prepara solo archivos pertinentes y confirma el commit en main del repositorio hijo. No incluyas trabajo ajeno ni reescribas historial. Ejecuta desde la raíz `python -m factory.projects publish <id>` para crear o actualizar el repositorio privado. Revisa el CI del commit en GitHub. Cuando pase, ejecuta `python -m factory.github deploy <id>` y espera el resultado. El cliente empaqueta el commit en GitHub privado y Actions usa OIDC. Si falla comprueba los registros antes de reintentar. No crees otra EC2 para resolver una incidencia.
6. Verifica el resultado en reports/<run-id>/result.json, la versión desplegada y HTTPS. Si todo funciona devuelve únicamente la URL verificada en la respuesta final. Si falla, identifica el bloqueo con el enlace a la ejecución, sin inventar una URL.

## Operar

Para listar aplicaciones combina `python -m factory.projects list` (repositorios privados y copias locales) con `python -m factory.github list` (instancias). Relaciona por identificador y distingue «sin instancia», «detenida» y «encendida». Si solo te piden los repositorios, basta el primer comando. Un repositorio nuevo puede tardar en aparecer en el índice de GitHub.

Si se interrumpe la conexión local, recupera el informe de la ejecución original con `python -m factory.github recover <número-de-ejecución>`. No repitas el envío por un error de lectura. Una URL de un informe histórico solo es válida tras verificar que la instancia conserva esa IP y que el certificado y la versión siguen correspondiendo a la aplicación.

Ejecuta `python -m factory.github list`, o sustituye list por `start <id>` o `stop <id>` según la petición. Cada encendido permite 60 minutos, con IP potencialmente distinta. Un despliegue en caliente no reinicia ese plazo. Una máquina detenida conserva el disco y ocupa uno de los dos cupos. Para eliminar pide confirmación explícita de la pérdida de datos y solo entonces usa `delete <id> --confirm <id>`. No reutilices un identificador de aplicación ajeno.
