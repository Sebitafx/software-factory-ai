# Diseño

React presenta una agenda por fecha con turnos de una hora. FastAPI valida en America/Lima. SQLite evita carreras con UNIQUE en día, sala y hora. GET /api/bookings?day=YYYY-MM-DD, POST /api/bookings para reservar y DELETE /api/bookings/{id} para cancelar. Los intentos simultáneos reciben 409. Esta demo usa datos ficticios, sin cuentas. El reloj del navegador solo sugiere la fecha.
