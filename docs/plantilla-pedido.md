# Cómo pedir una web y su APK nativa

Abre **software-factory-ai** en Codex. Puedes abrir el [formulario local](pedido.html) en tu navegador o copiar uno de los siguientes mensajes y reemplazar los corchetes. Si ya tienes la lista de funcionalidades, usa la versión corta. No incluyas claves ni datos personales.

## 1. Pedido corto para la demostración

```text
$software-factory Crea una web y su APK nativa Android para [quién la usará] que permita
[función 1], [función 2] y [función 3].
Debe impedir [error importante].
Usa datos ficticios y resuelve los detalles menores.
Publícala en AWS y devuélveme solo la URL cuando esté verificada.
```

## 2. Si todavía estás definiendo la idea

```text
$software-factory Quiero una web y su APK nativa Android para [idea o problema].
Antes de construir, hazme hasta cinco preguntas breves, una por vez.
Pregunta solo por decisiones que cambien lo que podrá hacer el usuario.
Para cada pregunta sugiere una respuesta que pueda aceptar o cambiar.
Cuando tengas suficiente información, construye y prueba la app,
publícala en AWS y devuelve únicamente la URL verificada.
Si algo impide publicarla, dime qué falló.
```

## 3. Si quieres definir las reglas tú mismo

Omite lo que no aplique. Las dos primeras respuestas suelen bastar para empezar.

| Pregunta | Ejemplo |
|---|---|
| ¿Quién usará la web y para qué? | El encargado de una biblioteca quiere controlar préstamos. |
| ¿Qué acciones son imprescindibles? | Registrar libros, prestar ejemplares y recibir devoluciones. |
| ¿Qué datos debe conservar? | Título, código del ejemplar, alias del lector y fechas. |
| ¿Qué debe impedir? | Prestar dos veces el mismo ejemplar sin una devolución. |
| ¿Cómo comprobarías que funciona? | Tras devolver el libro, vuelve a estar disponible incluso al recargar. |
| ¿Qué te gustaría ver en pantalla? | Una búsqueda por título y una lista de préstamos vencidos. |

```text
$software-factory Crea [nombre de la web] para [usuario y objetivo].
Quiero poder
- [acción principal y resultado esperado]
- [segunda acción y resultado]
- [tercera acción y resultado]

Guarda [datos necesarios].
Aplica esta regla importante [regla o límite].
Probaré el resultado haciendo [pasos] y espero [resultado].
Preferencias de diseño [opcionales].
Usa datos ficticios. Documenta lo que asumas, ejecuta QA, crea
su repositorio privado y publícala en AWS. Si todo pasa, responde
solo con la URL HTTPS verificada. Si falla, explica el bloqueo.
```

## 4. Ejemplo listo para pegar en clase

```text
$software-factory Crea una web de préstamos para una biblioteca.
Permite registrar libros con varios ejemplares, buscar por título,
prestar un ejemplar a un alias y registrar su devolución.
Muestra los préstamos vencidos y cuántas copias hay disponibles.
Si solo queda una copia y la presto, bloquea el siguiente préstamo.
Al devolverla, debe poder prestarse otra vez, incluso después de recargar.
Usa datos ficticios. Despliega la web en AWS y devuelve solo la URL.
```

## Para cambiar una aplicación existente

```text
$software-factory En la aplicación inventario agrega un filtro
que muestre solo los productos que necesitan reposición.
Conserva los datos y usa el mismo repositorio y la misma instancia.
Prueba el filtro y devuélveme la URL actualizada.
```

Para ensayar sin publicar, sustituye la última instrucción de despliegue por «Solo prueba localmente y entrégame el informe. No publiques en GitHub ni en AWS». Para una demo en AWS hay dos plazas, incluidas las máquinas detenidas. Cada encendido dura una hora y puede asignar una dirección nueva.
