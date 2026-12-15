---
name: software-factory
description: Convierte una lista de funcionalidades en una aplicación web académica de gestión, modifica una app o administra sus instancias EC2 en este proyecto. Úsala para crear, probar, publicar, encender, detener, listar o retirar demos. Excluye consultas conceptuales y trabajos de otros repositorios.
---

# Fábrica desde Codex

Trabaja en la raíz de software-factory-ai. La entrada puede ser únicamente el conjunto de funcionalidades. La IA redacta y programa, los scripts ejecutan controles reproducibles. No necesitas otra API de IA. Usa datos ficticios. Resuelve detalles ordinarios con supuestos en spec.md. Si la solicitud exige datos sensibles, pagos, integraciones con secretos o permisos no concedidos, delimita lo que se puede probar y no publiques una simulación como integración real.

## Crear o cambiar

1. Identifica por nombre y especificación si es nueva o existente. Elige un identificador ASCII corto con minúsculas y guiones. Para una nueva ejecuta `python -m factory.new <id>`. Si ya existe, edita solo su directorio. Respeta los cambios locales previos. En una modificación usa migraciones aditivas y compatibles con la versión anterior.
2. Usa las plantillas de GitHub Spec Kit en `.specify/templates` y la constitución local. Completa en español `apps/<id>/specs/{spec,plan,tasks}.md` con historias, requisitos numerados, aceptación medible, arquitectura, contrato HTTP, decisiones, supuestos y pruebas trazables. Adapta las secciones al tamaño del encargo. Conserva historial de cambios. Trabaja dentro de la carpeta por aplicación sin ejecutar scripts de Spec Kit que cambien de rama.
3. Sustituye el ejemplo de inventario por el dominio solicitado en toda la interfaz, API, persistencia y pruebas. Mantén index.html, React/TS, Tailwind, FastAPI en backend/main.py, DB_PATH bajo /data, GET /health con status ok y release de RELEASE, y archivos estáticos en public. La primera vista consulta /api/. No incluyas secretos ni operaciones administrativas. Prueba reglas válidas e inválidas, persistencia, interacción real y aceptación de cada requisito. Implementa browser.py con check(page, public), sin escribir datos en la vista pública. Asegura que las pruebas de Vitest y pytest correspondan a esta app.
4. Ejecuta `.venv/Scripts/python.exe -m factory.qa <id>` y `.venv/Scripts/python.exe -m factory.report <id>` en Windows. En Linux usa el Python del entorno virtual. En un clon inicial sigue README.md. Corrige errores de implementación hasta tres ciclos, sin silenciar pruebas, rebajar umbrales ni cambiar restricciones. Si QA no pasa, informa qué requisito falló y detente.
5. Para pruebas solo locales termina con la ruta al informe. Para el flujo de publicación autorizado en este proyecto, revisa los cambios, agrega solo apps/<id>, confirma el commit en main y sube al origen privado sin reescribir historial. Si hay trabajo ajeno pendiente de publicar, no lo incluyas. Ejecuta `python -m factory.github deploy <id>` y espera su resultado. Usa GitHub Actions con OIDC, sin perfil AWS local. En un error revisa Actions y el estado real antes de un reintento. Nunca eludas los controles de acceso ni crees otra EC2 para resolver una incidencia.
6. Verifica el resultado en reports/<run-id>/result.json, la versión desplegada y HTTPS. Si todo funciona devuelve únicamente la URL verificada en la respuesta final. Si falla, identifica el bloqueo con el enlace a la ejecución, sin inventar una URL.

## Operar

Si se interrumpe la conexión local, recupera el informe de la ejecución original con `python -m factory.github recover <número-de-ejecución>`. No repitas el envío por un error de lectura. Una URL de un informe histórico solo es válida tras verificar que la instancia conserva esa IP y que el certificado y la versión siguen correspondiendo a la aplicación.

Ejecuta `python -m factory.github list`, o sustituye list por `start <id>` o `stop <id>` según la petición. Cada encendido permite 60 minutos, con IP potencialmente distinta. Un despliegue en caliente no reinicia ese plazo. Una máquina detenida conserva el disco y ocupa uno de los dos cupos. Para eliminar pide confirmación explícita de la pérdida de datos y solo entonces usa `delete <id> --confirm <id>`. No reutilices un identificador de aplicación ajeno.
