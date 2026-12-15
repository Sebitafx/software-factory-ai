# Diseño técnico

FastAPI y SQLite con operaciones parametrizadas y actualización atómica. El volumen /data contiene la base por aplicación. React calcula el resumen y filtra en memoria. GET /health incluye versión. GET y POST /api/products listan o registran. POST /api/products/{id}/movements recibe delta entero. Validación 422, conflicto 409 y producto inexistente 404. Una instancia por aplicación y acceso HTTPS público solo para datos de prueba.
