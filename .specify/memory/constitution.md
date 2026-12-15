# Constitución de la fábrica de aplicaciones
Versión 2.0 · 2026-12-15

1. Cada solicitud conserva una especificación con criterios de aceptación verificables, plan y tareas por aplicación.
2. La entrega requiere validación de entradas, pruebas positivas y negativas, cobertura de backend de al menos 80 %, compilación y prueba de navegador sobre la imagen Docker.
3. Solo se publica por GitHub Actions en la cuenta configurada, con roles temporales y sin claves en código ni informes. Los entornos públicos de aula solo admiten datos de prueba.
4. Máximo dos instancias administradas, una por aplicación y apagado al cumplirse una hora desde el encendido. Toda actualización respeta la persistencia y permite revertir el código.
5. Cada proyecto nuevo incluye web y Android nativo. La publicación requiere pruebas instrumentadas, instalación de la APK firmada y verificación del archivo servido. Inventario y Reservas mantienen su alcance original.
6. La URL se devuelve después de verificar TLS, versión, base de datos e interfaz. Los fallos son resultados verificables y nunca se presentan como éxitos.
