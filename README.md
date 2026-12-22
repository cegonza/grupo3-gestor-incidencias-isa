# Gestor de incidencias | FP-UNA · UNP
Caso didáctico de referencia, M3. API FastAPI, SQLite, HTML/JS, pruebas y CI.

## Preparación (Python 3.12 recomendado)
Desde esta carpeta:
```sh
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# En PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
```
Variables de entorno de ejemplo exclusivamente locales (elegir valores distintos):
```sh
export ADMIN_TOKEN=demo-admin-local
export READER_TOKEN=demo-reader-local
# PowerShell: $env:ADMIN_TOKEN="demo-admin-local"; $env:READER_TOKEN="demo-reader-local"
python -m uvicorn main:app --reload
```
Abrir http://127.0.0.1:8000 y http://127.0.0.1:8000/docs. En Swagger, Authorize con el token (sin escribir Bearer). En la página HTML, ingresar el token. El lector lista/consulta; el administrador también crea, modifica, cierra y elimina. Si no hay variables configuradas, no hay acceso a tickets. No publicar estos tokens ni usar datos reales. Los tokens compartidos no son autenticación de producción: faltan identidad individual, expiración, revocación, TLS y auditoría completa.

## Pruebas
```sh
python -m pytest -q
```
La BD de pruebas es temporal; no altera los datos del laboratorio. Revisar los casos de 401, 403, 404, 409, 422 y CRUD.

## Docker (opcional)
```sh
docker build -t gestor-incidencias .
docker volume create tickets-data
docker run --rm -p 127.0.0.1:8000:8000 -e ADMIN_TOKEN -e READER_TOKEN -v tickets-data:/data gestor-incidencias
```
Definir las variables antes de ejecutar Docker. Revisar /health y los logs. No montar una base real ni abrir el puerto públicamente. Para detener, Ctrl+C. El volumen conserva los datos.

## Ejercicio evolutivo M3
1. Crear rama `feature/priority` y un issue con criterios de aceptación.
2. Agregar una migración v2 en db.py, después de v1: columna priority TEXT NOT NULL DEFAULT 'normal' con CHECK priority IN ('low','normal','high'); registrar versión 2 una sola vez.
3. Ampliar TicketIn/TicketOut y create/update/list para persistir prioridad. Añadir filtro opcional GET /tickets?priority=high, parametrizado.
4. Mostrar y elegir prioridad en HTML; comprobar estados de carga, error y lista vacía. Evitar innerHTML para datos de usuario.
5. Escribir pruebas de migración, prioridad inválida, filtro y permisos. Ejecutar pruebas. Hacer commit y PR/MR con evidencia.
6. Ejecutar CI en GitHub o GitLab; si no hay acceso remoto, ejecutar localmente el mismo comando y declarar la limitación. No simular resultados.

## Estructura
main.py: HTTP y control de acceso; service.py: operaciones de negocio; db.py: acceso y migraciones; static/: interfaz; tests/: pruebas. El esquema separa responsabilidades, no implementa todos los patrones SOLID. Las dependencias se fijaron para reproducibilidad; no implican que sean las últimas versiones. Las acciones CI y Docker son ejemplos que deben verificarse en el entorno del alumno.
