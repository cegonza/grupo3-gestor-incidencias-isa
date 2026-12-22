# Gestor de Incidencias — Módulo 3 (Grupo 3) | FP-UNA · UNP

Aplicación web del **Diplomado en Ingeniería de Software Aplicada (Módulo 3: Desarrollo, Calidad, Seguridad Básica y DevOps Aplicado)** desarrollada de manera grupal sobre un repositorio único reutilizable para el Módulo 4.

## 1. Integrantes y Distribución de Aportes (Grupo N.º 3)
* **Julio César González Benítes:** Preparación de línea base Git (`chore: baseline`), migración versionada v1→v2 en SQLite (`db.py`), ampliación del contrato REST y lógica de servicio parametrizada (`main.py`, `service.py`), automatización de pruebas `T01–T09` en `pytest` (`tests/test_api.py`), verificación de entorno y configuración DevOps/CI.
* **Mónica Elvira González Zeballos:** Integración de interfaz web segura (`static/index.html` con selector, filtro independiente, `textContent` y estado vacío), validación funcional `T08` en navegador, completado de `Matriz_Pruebas.csv`, revisión de código/seguridad, documentación de riesgo (`RISK-01`), respuestas a preguntas de comprensión y consolidación de `Plantilla_Avance_M3.docx`.
* **Validación conjunta:** Revisión cruzada de criterios `CA1–CA6`, auditoría de ausencia de secretos/tokens en Git y logs sanitizados antes de integrar `feature/priority` en `main` y etiquetar `m3`.

---

## 2. Historia de Usuario Implementada (`HU-03 · Prioridad`)
> **Como** administrador de una mesa de ayuda, **quiero** clasificar las incidencias por prioridad (`low`, `normal` o `high`) **para** localizar rápidamente las que requieren atención urgente.

### Criterios de Aceptación (`CA1–CA6`)
| Criterio | Comportamiento Verificable | Estado |
| :---: | :--- | :---: |
| **`CA1`** | Crear y actualizar prioridad (`low`, `normal`, `high`), con valor por defecto `normal`. | Verificado (`T01`, `T07`) |
| **`CA2`** | Un ticket creado en BD v1 conserva su `id` y `title`, y recibe `priority = "normal"` tras migrar a v2 (sin duplicar la migración en reinicios posteriores). | Verificado (`T04` + migración real) |
| **`CA3`** | `GET /tickets?priority=high` devuelve únicamente incidencias con prioridad `high` mediante SQL parametrizado. | Verificado (`T03`) |
| **`CA4`** | Prioridad no válida (`urgente`) en `POST`, `PUT` o `GET ?priority=` devuelve `HTTP 422` sin alterar la BD. | Verificado (`T02`) |
| **`CA5`** | El rol `reader` consulta y filtra (`200`), pero recibe `HTTP 403` al intentar escribir, sin modificar datos. Sin token responde `HTTP 401`. | Verificado (`T05`, `T09`) |
| **`CA6`** | La interfaz web permite seleccionar prioridad al crear, visualizarla con `textContent`, filtrar de forma independiente (`Todos` omite el parámetro), mostrar `"No hay incidencias"` si está vacía y mostrar errores HTTP (`res.ok`). | Verificado (`T08`) |

---

## 3. Arquitectura y Estructura del Repositorio
* `main.py`: Rutas HTTP FastAPI, modelos Pydantic (`TicketIn` con `extra="forbid"`, `TicketOut`), autorización Bearer (`401`/`403`) y logging sin credenciales.
* `service.py`: Reglas de negocio (cierre idempotente `200`/`409`) y consultas SQLite parametrizadas (`?`).
* `db.py`: Gestión transaccional de conexión SQLite (`with conn`) y migraciones versionadas en `schema_version` (`v1` y `v2` bajo `BEGIN IMMEDIATE`).
* `static/index.html`: Frontend HTML/JS con `fetch`, `URLSearchParams`, `textContent` (sin `innerHTML`) y manejo explícito de errores HTTP.
* `tests/test_api.py`: Suite de 15 pruebas automatizadas con `pytest` y BD temporal aislada (`tmp_path`).
* `.github/workflows/ci.yml` y `.gitlab-ci.yml`: Pipelines de integración continua.
* `Dockerfile` y `.dockerignore`: Empaquetado reproducible opcional con usuario no-root (`appuser`).
* `docs/`: Evidencias de entrega (`Matriz_Pruebas.csv`, `Plantilla_Defecto_o_Riesgo.md`, `Preguntas_Comprension_M3.md`, `Plantilla_Avance_M3.docx` y carpeta `evidencias/`).

---

## 4. Instalación, Configuración y Ejecución Reproducible

Requisitos: Python `3.12+` (verificado en **Python `3.13.7`** en Windows y **Python `3.12`** en CI Ubuntu).

### 4.1 Crear entorno virtual e instalar dependencias
```powershell
# Windows PowerShell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
```
```bash
# Linux / macOS
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

### 4.2 Configurar tokens locales (solo laboratorio; nunca publicar secretos reales)
```powershell
# Windows PowerShell
$env:ADMIN_TOKEN="demo-admin-local"
$env:READER_TOKEN="demo-reader-local"
python -m uvicorn main:app --reload
```
```bash
# Linux / macOS
export ADMIN_TOKEN=demo-admin-local
export READER_TOKEN=demo-reader-local
python -m uvicorn main:app --reload
```
Abrir `http://127.0.0.1:8000` (interfaz web) y `http://127.0.0.1:8000/docs` (Swagger UI). En Swagger, usar **Authorize** ingresando únicamente el valor del token (sin el prefijo `Bearer`).

### 4.3 Ejecutar pruebas automatizadas
```bash
python -m pytest -v
```
Las pruebas utilizan bases SQLite temporales por ejecución (`tmp_path`) y no alteran `incidencias.db`. Resultado verificado: **15 passed**.

### 4.4 Ejecución con Docker (opcional)
```bash
docker build -t gestor-incidencias .
docker volume create tickets-data
docker run --rm -p 127.0.0.1:8000:8000 -e ADMIN_TOKEN -e READER_TOKEN -v tickets-data:/data gestor-incidencias
```

---

## 5. Revisión de Seguridad y Calidad Aplicada
* **Control de acceso (`401`/`403`):** Comparación en tiempo constante con `hmac.compare_digest`; denegación sin efectos secundarios verificada en `T05` y `T09`.
* **Validación en servidor:** `TicketIn` restringe `title` (3–120 caracteres tras `strip`), `priority` (`Literal["low", "normal", "high"]`) y rechaza campos extra (`extra="forbid"`). La BD refuerza las restricciones mediante `CHECK`.
* **Prevención de inyección SQL y XSS:** Consultas parametrizadas (`?`) en `service.py`; renderizado seguro con `textContent` en `static/index.html` (cero uso de `innerHTML`).
* **Protección de secretos:** `.gitignore` excluye `.venv/`, `*.db`, `.env`, `__pycache__/` y `.pytest_cache/`. Ningún log ni captura incluye tokens reales.
* **Riesgo documentado:** Ver [`docs/Plantilla_Defecto_o_Riesgo.md`](docs/Plantilla_Defecto_o_Riesgo.md) (`RISK-01`).

---

## 6. Documentación y Evidencias del Entregable M3
* [`docs/Plantilla_Avance_M3.docx`](docs/Plantilla_Avance_M3.docx) — Informe consolidado del Grupo 3 (incluye evidencias visuales embebidas).
* [`docs/Revision_Codigo_y_Seguridad.md`](docs/Revision_Codigo_y_Seguridad.md) — Checklist de revisión de código (9 controles), arquitectura y auditoría de seguridad.
* [`docs/Matriz_Pruebas.csv`](docs/Matriz_Pruebas.csv) — Matriz completa `T01–T09` con resultados obtenidos, estado y commits.
* [`docs/Plantilla_Defecto_o_Riesgo.md`](docs/Plantilla_Defecto_o_Riesgo.md) — Reporte de riesgo razonado (`RISK-01`).
* [`docs/Preguntas_Comprension_M3.md`](docs/Preguntas_Comprension_M3.md) — Respuestas a las preguntas de los Laboratorios 1 y 2.
* [`docs/evidencias/`](docs/evidencias/) — Logs sanitizados (`pytest_output.txt`, `migracion_v1_v2_log.txt`, `api_y_seguridad_log.txt`, `docker_y_linux_log.txt`) y 6 capturas sin tokens (`swagger_api_hu03.png` y 5 vistas de interfaz para `T08`).
