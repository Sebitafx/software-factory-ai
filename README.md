# Software Factory AI

[Plantillas de petición y preguntas](docs/plantilla-pedido.md) · [Formulario descargable](docs/pedido.html) · [Diagrama para clase](docs/flujo-software-factory.png) · [Versión vectorial editable](docs/flujo-software-factory.svg)

Abre `docs/pedido.html` en tu navegador local. Escribe la idea o selecciona el ejemplo, elige cómo continuar y copia el mensaje en Codex. El formulario funciona sin conexión.

[![Codex genera las specs y desarrolla la web y la app Android. Si fallan las pruebas, corrige y vuelve a probar. Cuando pasan, la fábrica firma la APK, valida el contenedor y entrega una URL HTTPS en AWS con un código QR.](docs/flujo-software-factory.png)](docs/flujo-software-factory.png)

Fábrica académica de aplicaciones de gestión. Abre **esta carpeta** como proyecto en Codex. En un chat nuevo escribe, por ejemplo,

> Necesito una web de préstamos de libros. Registra libros con varias copias, presta y devuelve ejemplares, impide prestar sin disponibilidad y muestra préstamos vencidos. Usa datos ficticios.

La skill local `$software-factory` interpreta el pedido. Si se abrió la carpeta superior del curso, indica a Codex que lea el AGENTS.md de software-factory-ai. Codex redacta, programa y corrige. GitHub Actions aplica los controles y publica la imagen. No hace falta ejecutar un proceso de IA adicional en AWS. Los permisos del cliente de Codex pueden exigir autorizaciones puntuales.

## Android nativo

Cada petición nueva incluye una web y una aplicación nativa con Kotlin, Jetpack Compose y Room, en el mismo repositorio privado. La web de entrega incluye el enlace temporal y QR de la APK. Consulta el [contrato, firma, pruebas y operación](docs/android.md).

```mermaid
flowchart LR
  A[Funcionalidades] --> B[Codex y Spec Kit]
  B --> C[React]
  B --> D[Kotlin y Compose]
  B --> E[FastAPI]
  C --> F[Docker y Playwright]
  E --> F
  D --> G[JUnit y emulador]
  G --> H[Firma e instalación]
  F --> I[Imagen validada]
  H --> I
  I --> J[EC2 · Web y QR]
  D -. Directorio HTTPS .-> K[API Gateway y Lambda]
  K -. Ubicación actual .-> J
```

## Para la clase

Las aplicaciones tienen repositorios privados independientes. [Biblioteca](https://github.com/Sebitafx/app-biblioteca) es la primera con web y Android nativo. [Inventario](https://github.com/Sebitafx/app-inventario) gestiona existencias, mínimos y movimientos. [Reservas](https://github.com/Sebitafx/app-reservas) gestiona turnos de estudio con prevención de conflictos, zona horaria de Lima y cancelaciones. Cada uno incluye su propio historial, CI, documentación, Dockerfile y dependencias. Las copias locales de apps/ se excluyen del Git central.

1. Prueba **«Enciende inventario»** con varios minutos de anticipación y abre el enlace nuevo. La IP cambia al volver a encender y se renueva HTTPS. Un enlace histórico puede pertenecer después a otra máquina.
2. Escribe una lista de funcionalidades distinta. Revisa la ejecución en [Actions](https://github.com/Sebitafx/software-factory-ai/actions/workflows/factory.yml). Cada aplicación ocupa una de las dos plazas, incluso apagada.
3. Abre `reports/<número de ejecución>/index.html` para defender los requisitos, tiempos, pruebas de navegador, versión, EC2 y resultado HTTPS. Las capturas son de ese momento. El código y los informes permanecen aunque se apague EC2.
4. Prueba «Agrega un filtro por fecha a préstamos». Cambiar una aplicación activa mantiene su IP, disco y hora de apagado.
5. Pide «Detén inventario» al terminar. «Lista las aplicaciones» informa del estado. Eliminar una aplicación destruye su volumen. Solicita esta operación solo si ya no necesitas los datos.

**Solo datos ficticios.** El ejemplo permite escritura pública, sin autenticación. El almacenamiento es SQLite en un volumen local EBS cifrado, fuera de la imagen. No usar para producción ni datos de alumnos.

## Cómo funciona

- Codex usa las plantillas de [GitHub Spec Kit 1.5.1](https://github.com/github/spec-kit/tree/v1.5.1) y adapta cada app dentro de `apps/<id>`. Las plantillas, scripts y skills de Spec Kit están bajo licencia MIT en `.specify/LICENSE`.
- Ruff, pruebas de la fábrica, pytest con cobertura mínima del 80 % del backend, Vitest, TypeScript, Vite, Docker y Chromium con Playwright validan la aplicación. Hasta tres ciclos de corrección dirigidos por Codex. Las pruebas aisladas usan datos descartables.
- El trabajo de QA de Actions carece de acceso AWS. Solo el trabajo de nube de main solicita credenciales temporales OIDC. ECR recibe la imagen probada. Boto3 comprueba el límite de instancias y la regla de apagado. Systems Manager instala Docker, Nginx y Certbot sin puertos SSH. El contenedor escucha solo en loopback. Certbot emite un certificado de corta duración para la IPv4.
- Al actualizar, el código anterior permanece disponible hasta superar salud, versión y navegador externos. Ante fallos se intenta restaurarlo. No se revierten cambios de datos. Una creación fallida intenta retirar únicamente su nueva instancia. Un corte abrupto de Actions puede exigir revisar el inventario.
- Las máquinas se apagan con un temporizador systemd a los 60 minutos del arranque. El respaldo EventBridge + Lambda comprueba cada minuto el último encendido de las instancias de la fábrica en us-east-1. Detener conserva el disco y libera la IP pública dinámica. Reiniciar el sistema operativo no prolonga el plazo de AWS. No se suspende el temporizador durante QA.
- El presupuesto de cuenta de USD 5 mensuales genera un aviso en los registros de /aws/lambda/sf-demo-hour al superar el 80 %. No es un límite de facturación ni envía correos. EBS, ECR y otros recursos pueden seguir generando cargos. ECR conserva las seis imágenes recientes y los informes de Actions duran siete días.

## Ejecución por terminal

En este equipo las dependencias ya están preparadas. Para un clon nuevo en Windows usa Python 3.13, Node 24, Git autenticado y Docker Desktop en modo Linux.

```powershell
uv venv --python 3.13
uv pip install -r requirements.txt
.venv/Scripts/python -m playwright install chromium --only-shell
python -m factory.projects clone inventario
.venv/Scripts/python -m factory.qa inventario
.venv/Scripts/python -m factory.report inventario
```

Para ver una demo solo local tras pasar QA ejecuta `docker run --rm -p 127.0.0.1:8080:8000 -v sf-local:/data factory-inventario:local` y visita http://127.0.0.1:8080. Detén el proceso con Ctrl+C.

```powershell
python -m factory.projects list
python -m factory.github list
python -m factory.github start inventario
python -m factory.github stop inventario
```

El primer listado muestra los repositorios privados de las aplicaciones y si ya tienes una copia local. El segundo consulta qué instancias existen en AWS. Una aplicación puede tener repositorio y pruebas completas sin ocupar un cupo de EC2.

Si se pierde internet o el equipo se suspende durante la demostración, la ejecución remota sigue en GitHub. Revisa Actions y usa `python -m factory.github recover 49620535302` con el número de la ejecución correspondiente. Solo descarga su informe. Para comprobar una dirección histórica pide primero el estado y vuelve a verificar la app activa.

Ejecuta clone solo si la aplicación falta en tu equipo. El cliente usa Git Credential Manager o GH_TOKEN con permisos sobre los repositorios privados y Actions. No incluyas contraseñas en el prompt ni en el repositorio.

## Una aplicación por repositorio

1. `python -m factory.new <id>` inicia Git en apps/<id> y prepara la plantilla independiente más los documentos de Spec Kit. Codex escribe las funciones y pruebas. Para cambios usa la carpeta existente.
2. Tras pasar QA, confirma los cambios con Git dentro de la aplicación. `python -m factory.projects publish <id>` crea o actualiza el repositorio privado Sebitafx/app-<id>. El cliente comprueba propietario, privacidad, descripción de gestión, origen y versión remota. Conserva la descripción automática del repositorio.
3. Verifica el CI propio de la app. Desde la raíz, `python -m factory.github qa <id>` repite QA central o `python -m factory.github deploy <id>` ejecuta QA y publica. El cliente empaqueta el commit confirmado de main en la versión preliminar privada sf-packages-v1. Los ZIP permanecen en Releases, fuera del historial principal. El trabajo de QA verifica nombre, commit y SHA-256 antes de extraerlos. El trabajo de nube solo recibe la imagen y evidencias, sin importar código Python de la app.
4. Las operaciones de nube se serializan. Los repositorios hijos carecen de acceso a AWS. La fábrica conserva las especificaciones en los informes. Las copias históricas de las apps anteriores a la migración se conservan en los commits antiguos del proyecto central.

## Administración inicial

La infraestructura ya configurada se administra con Terraform desde el equipo que conserva el estado local en infra. Mantén el estado privado y respaldado fuera de Git. No vuelvas a inicializar recursos en otro clon sobre la misma cuenta sin recuperar el estado. El perfil de administración solo es necesario para cambios de infraestructura. Prefiere una identidad de administración limitada con MFA. Conectar-AWS.cmd requiere AWS CLI reciente en PATH o en la instalación local .tools.

```powershell
$env:AWS_PROFILE = 'factory'
terraform -chdir=infra init
terraform -chdir=infra plan
```

Tras revisar y aplicar cambios autorizados, actualiza las referencias sin secretos con `terraform -chdir=infra output -json | Set-Content -Encoding utf8 .local/outputs.json` y `python -m factory.github configure`. La identidad OIDC, el repositorio y la región están restringidos a esta instalación. Para retirar todo al final del curso, comprueba primero las aplicaciones de la fábrica, exporta datos necesarios, retira exclusivamente sus instancias y las imágenes de sf-demo y revisa el plan de destrucción de Terraform. Nunca retires el apagado automático si quedan máquinas administradas.
