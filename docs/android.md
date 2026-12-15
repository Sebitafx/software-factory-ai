# Una entrega para web y Android

Una petición crea un repositorio privado con React en la raíz, FastAPI en `backend/` y Kotlin en `android/`. La fábrica genera el soporte común y Codex desarrolla las reglas, pantallas y pruebas de la nueva app a partir de sus especificaciones. Inventario y Reservas siguen su flujo web.

## Demostración con Biblioteca

1. Pide «Despliega biblioteca» o «Enciende biblioteca» si ya está instalada. El plazo de 60 minutos empieza al encender. Abre la URL recién verificada.
2. Usa el QR o el botón de descarga. Para una demostración sin teléfono, copia la URL de la APK. En [BrowserStack App Live](https://www.browserstack.com/docs/app-live/app-source/upload-apps) elige cargar por URL y selecciona un Android 8 o superior. Esto entrega el binario a un tercero y puede requerir un plan de pago. La fábrica no hace ese envío.
3. Registra un libro en Android y pulsa Actualizar en la web. Presta el mismo ejemplar en la web a un alias ficticio y actualiza en Android. Comprueba la devolución desde Android.
4. Detén la demo. Al actualizar la APK conservará la última consulta con su fecha y bloqueará las escrituras. En un teléfono nuevo sin copia aparecerá un aviso. Pide encenderla otra vez. La APK resolverá la nueva IP al actualizar o volver a primer plano. La web y la descarga necesitan el enlace nuevo.

## Contrato de implementación

- Sigue `python -m factory.new <id>` y completa especificación, plan y pruebas en ambos clientes. Usa el identificador generado por el módulo Gradle. Las entregas del mismo proyecto deben conservarlo junto con su clave de firma. Los guiones se transforman en guiones bajos.
- En FastAPI incluye `from .mobile import router` y `app.include_router(router)` antes de montar los estáticos. Implementa GET /health con status ok, release, app y api de valor entero 1. GET /api/state y cada POST válido devuelven el estado JSON completo, adecuado para demos pequeñas. Los conflictos usan 409 con detail legible y la validación usa 422. Actualiza el estado dentro de una transacción SQLite.
- En React renderiza `<AndroidDownload />` y consulta el API al entrar. La URL del QR se genera en el navegador a partir del origen actual. La descarga se oculta en builds sin APK.
- En android/src/main/java implementa `@Composable fun AppScreen(state: JSONObject, store: Store)` y `fun validateSnapshot(json: JSONObject)`. Consume `store.sync("ruta", cuerpo) { ... }` y protege las acciones con `canEdit(store.online, store.busy)`. Evita escrituras pendientes. Conserva compatibilidad con el último estado guardado. Usa el diseño y reglas de la especificación. No uses WebView.
- Cubre casos positivos y negativos. Agrega pruebas instrumentadas en android/src/androidTest/java con `createAndroidComposeRule<MainActivity>()` y pruebas JVM en src/test. Prueba la comunicación en ambos sentidos, la pérdida de conectividad, el almacenamiento local y la recuperación.

## CI y firma

Para un alta desde Windows instala las dependencias locales además de requirements.txt con `.venv/Scripts/python.exe -m pip install -r requirements-signing.txt`. Usa la instalación original con el estado local de Terraform. El valor DISCOVERY_URL de Terraform se registra en las variables de Actions del repositorio central. La Lambda de consulta solo puede describir instancias de la región. Devuelve la dirección HTTPS de una sola EC2 activa etiquetada para esa app y Android v1. El cliente verifica identidad y versión antes de leer o escribir. La API limita solicitudes. El directorio persiste con la EC2 apagada y puede generar cargos por uso.

Prueba localmente con `.venv/Scripts/python.exe -m factory.qa biblioteca`. Para Android local usa JDK 17, SDK 35 y Gradle 8.11.1, el contenedor del README de la aplicación y `adb reverse tcp:8080 tcp:8080`. Desde el repositorio de la app ejecuta `gradle -p android lintDebug testDebugUnitTest connectedDebugAndroidTest` con una base temporal. El modo debug apunta solo al puerto local. Las ejecuciones de GitHub usan un emulador limpio y no requieren Android Studio en el equipo.

La publicación con `python -m factory.github deploy biblioteca` comprueba ambos flujos de main para el mismo commit, guarda la identidad de firma si es la primera vez y transfiere el paquete privado verificado. La fábrica repite la compilación y pruebas en Linux. Un trabajo aislado sin acceso al código fuente firma la APK. Otro la instala en Android, compara el SHA-256 y prueba la imagen con Chromium. El trabajo con OIDC publica la imagen y verifica el directorio, la web y el hash de la descarga. Los informes incluyen las capturas y la revisión. Los binarios intermedios caducan en Actions.

El nombre del secreto en el repositorio central es ANDROID_ seguido del identificador en mayúsculas con guiones bajos. La copia de respaldo de .local/signing está cifrada con DPAPI para el usuario de Windows que creó la clave. Conserva el perfil y el respaldo. No reemplaces ni borres la identidad de una app ya distribuida. La pérdida del secreto y el respaldo impide actualizar instalaciones existentes con la misma firma. Nunca adjuntes claves o estados al proyecto.
