# RISK-01
- **Tipo:** riesgo razonado
- **Título:** Autenticación basada en tokens estáticos compartidos sin identidad individual, expiración ni revocación
- **Versión (commit), ambiente y fecha:** Rama `feature/priority`, commit `5a48c67` (Python 3.13.7 / FastAPI 0.128.2 / SQLite local / Windows 11), 22/12/2026.
- **Precondición y datos ficticios:** Aplicación ejecutada con las variables de entorno didácticas `ADMIN_TOKEN` y `READER_TOKEN` definidas en `main.py` (`role()` y `admin()`). Todas las pruebas automatizadas (`15 passed`) pasan sin defectos funcionales.
- **Pasos reproducibles:**
  1. Revisar `main.py` líneas 34–45 (`role` compara el Bearer token recibido contra `ADMIN_TOKEN` o `READER_TOKEN` por medio de `hmac.compare_digest`).
  2. Ejecutar dos peticiones `POST /tickets` desde distintos operadores usando el mismo `ADMIN_TOKEN`.
  3. Observar el log del servidor: `INFO:tickets:ticket_created id=2 priority=high` (no queda registrado qué persona física realizó la acción ni existe caducidad automática del token).
- **Resultado esperado:** En un entorno productivo o multiusuario real (proyección hacia el Módulo 4), cada operador debería autenticarse con credenciales individuales o tokens JWT firmados con expiración corta, mecanismo de revocación y trazabilidad de usuario en logs/auditoría.
- **Resultado obtenido (o impacto potencial si es riesgo):** Aunque el control de acceso actual cumple correctamente los requisitos del laboratorio (`401` sin credencial, `403` para `reader`, comparación segura con `hmac.compare_digest` y exclusión de secretos en `.gitignore`), un token estático compartido implica alto riesgo en producción: si el token se filtra, no puede revocarse por usuario ni auditar quién creó, modificó o cerró cada incidencia.
- **Severidad y prioridad justificadas:** **Severidad:** Alta (compromiso de trazabilidad y revocación en producción). **Prioridad:** Media para M3 (el alcance didáctico fija explícitamente tokens por variable de entorno) / **Alta para M4** (evolución del producto final).
- **Causa identificada o hipótesis:** Decisión arquitectónica deliberada del código base didáctico de M3 para enfocar el laboratorio en separación de roles (`admin`/`reader`), validación en servidor y pruebas de autorización sin introducir aún gestión completa de usuarios ni identidad.
- **Corrección/mitigación y commit:**
  * *Mitigación inmediata en M3 (commits `e8ab0b6`, `a267deb`, `5a48c67`):* Exclusión estricta de `.env` y `*.db` en `.gitignore`, prohibición de registrar tokens en logs (`main.py` solo registra `id` y `priority`), campo `type="password"` con `autocomplete="off"` en `static/index.html` y pruebas automatizadas de `401`/`403` (`T05`, `T09`).
  * *Plan de corrección para M4:* Incorporar tabla de usuarios con contraseñas hasheadas (`bcrypt`/`argon2`), emisión de tokens JWT con expiración y campo `created_by`/`updated_by` en auditoría.
- **Prueba de regresión / evidencia:** Suite `tests/test_api.py` (`test_permissions`, `test_t05_reader_cannot_write_and_list_unchanged`, `test_t09_access_without_token_returns_401` — 15/15 pasando en `docs/evidencias/pytest_output.txt`) y log sanitizado en `docs/evidencias/api_y_seguridad_log.txt`.
- **Estado:** riesgo aceptado (mitigado para entorno local de laboratorio M3; planificado para resolución en M4).
