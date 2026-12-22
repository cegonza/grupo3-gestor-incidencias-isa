# Respuestas a las Preguntas de Comprensión — Módulo 3 (Grupo 3)

**Integrantes:** Julio César González Benítes y Mónica Elvira González Zeballos (Grupo N.º 3)

---

## Laboratorio 1 · Desarrollo e Integración

### 1. ¿Por qué la validación de prioridad debe existir en el servidor?
Porque el navegador y los controles HTML (`<select>`) están completamente bajo el control del cliente y pueden eludirse fácilmente usando `curl`, Swagger, Postman o editando el DOM. El servidor es la única frontera confiable que protege el contrato de la API y la integridad de los datos: al validar `priority: Literal["low", "normal", "high"]` con Pydantic (`extra="forbid"`) en `main.py` y reforzarlo con `CHECK(priority IN ('low','normal','high'))` en SQLite (`db.py`), cualquier valor inválido (como `"urgente"`) es rechazado consistentemente con `HTTP 422` sin importar desde qué cliente llegue la petición.

### 2. ¿Qué distingue una migración de recrear la base?
Recrear la base implica borrar el archivo o las tablas existentes y crearlas desde cero, destruyendo todos los registros históricos acumulados. Una **migración versionada** (como la evolución `v1 -> v2` en `db.py`) aplica cambios incrementales sobre el esquema existente dentro de una transacción explícita (`BEGIN IMMEDIATE`), registra la versión aplicada en `schema_version` para ejecutarse exactamente una vez y **conserva intactos los datos previos** (mismo `id`, `title` y `status`, asignando `DEFAULT 'normal'` a la nueva columna `priority`).

### 3. ¿Por qué SQL parametrizado evita interpretar una entrada como instrucción?
Porque al usar marcadores de posición (`?`) y pasar los valores en una tupla separada (`conn.execute("SELECT * FROM tickets WHERE priority=?", (priority,))`), el motor SQLite compila primero la estructura sintáctica fija de la sentencia SQL y luego vincula los parámetros estrictamente como **datos literales**. Así, caracteres especiales como comillas simples o punto y coma (por ejemplo, `"O'Reilly; test"`) nunca alteran la estructura de la consulta ni pueden inyectar comandos SQL.

### 4. ¿Qué ocurre si la API devuelve 403 y la interfaz no verifica `res.ok`?
En JavaScript, `fetch()` solo rechaza la promesa ante errores de red, **no** ante respuestas HTTP de error como `401`, `403`, `409` o `422`. Si la interfaz omite comprobar `if (!res.ok) throw new Error(...)`, el código continuará ejecutándose como si la operación hubiese tenido éxito: intentará leer el cuerpo de error como si fuera un ticket válido o mostrará engañosamente `"Operación correcta"` al usuario lector, cuando en realidad el servidor rechazó la escritura y no guardó ningún cambio.

---

## Laboratorio 2 · Calidad, Seguridad y DevOps

### 1. ¿Cuál es la diferencia entre verificación y validación?
* **Verificación** responde a *"¿estamos construyendo el producto correctamente?"*: comprueba que el software cumple las especificaciones técnicas, reglas de contrato y requisitos definidos (por ejemplo, que `pytest` confirme códigos `201`/`422`/`403`/`409`, migración `v2` y consultas parametrizadas).
* **Validación** responde a *"¿estamos construyendo el producto correcto?"*: comprueba que la solución realmente satisface la necesidad del usuario final en su contexto de uso (por ejemplo, confirmar en la interfaz que un administrador puede clasificar urgencias y filtrar rápidamente incidencias `high` para priorizar la mesa de ayuda).

### 2. ¿Por qué una prueba 403 debe comprobar también ausencia de efectos?
Porque un código de estado `403 Forbidden` por sí solo solo garantiza la respuesta HTTP, no la integridad interna del sistema. Si existiera un error de orden de ejecución (por ejemplo, insertar el registro antes de verificar el rol o lanzar el error tras modificar parcialmente la base), el servidor devolvería `403` pero dejaría datos corruptos o no autorizados persistidos. Por eso `test_t05_reader_cannot_write_and_list_unchanged` compara la lista de incidencias **antes y después** del intento de escritura para demostrar que no hubo efectos secundarios.

### 3. ¿Qué distingue una prueba de integración de una unitaria?
* Una **prueba unitaria** evalúa una función o componente aislado en memoria (frecuentemente usando dobles o *mocks*), verificando su lógica interna con máxima velocidad y sin depender de capas externas.
* Una **prueba de integración** (como las de `tests/test_api.py` con `TestClient(app)` y SQLite temporal en `tmp_path`) verifica la colaboración real entre múltiples capas juntas: enrutamiento HTTP FastAPI, validación Pydantic, autorización Bearer, lógica de `service.py`, migraciones y restricciones `CHECK` reales de SQLite en `db.py`.

### 4. ¿Qué significa un pipeline verde y qué no garantiza?
Un **pipeline verde** significa que, sobre ese commit exacto y en un entorno limpio reproducible, la instalación de dependencias y todas las verificaciones automatizadas definidas en el workflow (en este caso, `python -m pytest -q` con las 15 pruebas) se ejecutaron sin errores. **No garantiza** ausencia total de defectos, cobertura de escenarios no contemplados en las pruebas, usabilidad visual perfecta, rendimiento bajo carga masiva ni seguridad absoluta en producción (por ejemplo, no detecta por sí solo riesgos de diseño como `RISK-01`).
