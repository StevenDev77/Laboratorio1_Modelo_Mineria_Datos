# Informe de Adaptación de VulnMiner para Integración Continua (GitHub Actions)

**Proyecto:** VulnMiner — Clasificación de Vulnerabilidades en Microservicios (SEMMA + Scikit-learn, sin LLMs)  
**Versión:** `1.0.0`  
**Estándares soportados:** OWASP Top 10:2025 y OWASP API Security Top 10:2023  
**Alcance de modificación:** CLI, motor de escaneo (`discovery`, `extractor`, `classifier`, `reporter`), suite `pytest` y documentación (`models/` y `data/` intactos sin reentrenamiento).

---

## 1. Objetivo de la Intervención

Adaptar el CLI de **VulnMiner** para funcionar como un **control de seguridad obligatorio (Quality Gate)** en pipelines de **GitHub Actions** ejecutados sobre cada Pull Request, garantizando:
1. Códigos de salida deterministas (`0`, `1`, `2`) y generación garantizada de evidencia JSON incluso ante fallos internos.
2. Política configurable de bloqueo por severidad (`--fail-on` y `--no-fail`).
3. Escaneo incremental de archivos modificados en el PR (`--diff-base` y `--changed-files`) preservando la arquitectura de microservicios descubierta.
4. Trazabilidad de metadatos del PR/commit (`--commit`, `--branch-source`, `--branch-target`, `--pr-number`).
5. Cumplimiento estricto del contrato JSON consumido por el pipeline y protección contra fuga de código fuente o secretos en consola, artefactos y notificaciones (`--include-snippets` apagado por defecto).
6. Verificación automatizada con `pytest` y validación empírica sobre el repositorio real **IntiLink**.

---

## 2. Diagnóstico Inicial del Flujo de Datos (Antes de los Cambios)

1. **`src/cli.py` -> `src/scanner/discovery.py`:** `run_scan()` invocaba `discover_project_structure(target_path)`, descubriendo servicios en niveles 1 y 2 y asignando `"infrastructure"` a archivos fuera de un servicio (e incluyendo archivos `.env*`). No devolvía código de salida ni capturaba errores de ejecución para evidencia CI.
2. **`src/scanner/extractor.py`:** dividía cada archivo en bloques mediante ventana deslizante de 4 líneas (paso 2) y búsqueda por palabras clave, guardando `service`, `file`, `start_line`, `evidence_line` (opcional) y `snippet`.
3. **`src/scanner/classifier.py`:** transformaba `snippet` con `feature_pipeline.joblib`, predecía clase y probabilidad con `vulnerability_classifier.joblib` (umbral `0.55`), validaba `EVIDENCE_PATTERNS` y cruzaba con `cwe_owasp_mapping.json`.
4. **`src/scanner/reporter.py`:** imprimía el resumen en `stdout`, serializaba `analisis.json` y construía `analisis.html` exponiendo directamente el fragmento de código (`evidence`) en ambos reportes.
5. **Brechas detectadas en los campos de cada hallazgo:** ya existían `file`, `line`, `severity`, `confidence` y `recommendation`, pero el microservicio se llamaba `service` (en lugar de `microservice`, y usaba `"infrastructure"` en vez de `"(raíz)"`), `category` guardaba la clase interna (`"SQL_INJECTION"`) en vez de la categoría OWASP legible (`"A05:2025 Injection"`), la descripción estaba en `problem` (no `description`), y faltaba `blocking`.

---

## 3. Cambios Implementados por Componente

### 3.1. Códigos de salida, política de bloqueo y metadatos PR (`src/cli.py`)
- **Códigos de salida en `run_scan()` y `sys.exit(code)` en `main()`:**
  - `0` (`PASS`): análisis finalizado sin hallazgos bloqueantes (o con `--no-fail`, o diff sin archivos analizables).
  - `1` (`FAIL`): análisis finalizado con al menos un hallazgo cuya severidad es `>=` al umbral de `--fail-on`.
  - `2` (`ERROR`): fallo al ejecutar el análisis (ruta inexistente, `--standards` o `--format` inválidos, modelo no cargable, error de `git`, referencia inválida o excepción no controlada).
- **Evidencia ante error:** cualquier excepción se captura en un bloque `try/except`, escribe el mensaje claro en `stderr` (mostrando el stack trace solo con `--verbose`), genera igualmente `analisis.json` con `"overall_result": "ERROR"`, `"exit_code": 2` y el detalle en `"error"`, e imprime en `stdout` `RESULTADO: ERROR (código 2)`.
- **Política de bloqueo (`--fail-on` y `--no-fail`):**
  - Jerarquía: `Baja (1) < Media (2) < Alta (3) < Crítica (4)` (por defecto `Alta`, bloqueando `Alta` y `Crítica`).
  - Normalización automática de entradas con o sin tilde y sin distinción de mayúsculas (`Critica` / `Crítica` -> `"Crítica"`).
  - Opción `--no-fail` para modo informativo (reporta hallazgos pero mantiene código de salida `0`).
  - Opción `--min-confidence <float>` (por defecto `0.60`, validando rango `0.0–1.0` y devolviendo código `2` si está fuera de rango o no es numérico), propagada a `VulnerabilityClassifierEngine.predict_candidates()` y persistida como `"min_confidence"` junto a `"fail_on"` en `analisis.json`.
- **Metadatos de PR y commit:**
  - Opciones `--commit <sha>`, `--branch-source <nombre>`, `--branch-target <nombre>` y `--pr-number <n>`.
  - Si no se especifica `--commit`, ejecuta `git -C <ruta> rev-parse HEAD` (`shell=False`) y, si falla o no es un repositorio git, asigna `null`.
- **Compatibilidad:** el subcomando `vulnminer ui` conserva intacto su comportamiento original.

### 3.2. Análisis incremental y descubrimiento (`src/cli.py`, `src/scanner/discovery.py`)
- **Análisis solo de archivos cambiados:**
  - `--diff-base <ref>`: valida que `<ref>` no sea vacío, no empiece con `-` ni contenga espacios o caracteres de control (previniendo inyección de argumentos en `git`), obtiene la raíz con `git rev-parse --show-toplevel` y ejecuta `git diff --name-only --diff-filter=ACMR <ref>...HEAD` usando `subprocess.run([...], shell=False)`.
  - `--changed-files <archivo.txt>`: lee rutas cambiadas una por línea y las resuelve respecto a la raíz del repositorio (o carpeta objetivo).
  - Se ejecuta siempre `discover_project_structure()` sobre el proyecto completo para conservar el registro de microservicios y luego se filtra únicamente `structure["analyzable_files"]`.
  - Si el diff no incluye archivos analizables, finaliza con código `0`, `"overall_result": "PASS"`, `"files_analyzed_count": 0` y genera el reporte normalmente.
- **Refinamientos en `src/scanner/discovery.py`:**
  - Archivos fuera de cualquier microservicio reciben `"microservice": "(raíz)"` en lugar de `"infrastructure"`.
  - Soporte reforzado para microservicios TypeScript (`tsconfig.json`, `src/index.ts`, `src/server.ts`, `src/app.ts`).
  - Exclusión explícita de `keys` y `.env` / `.env.*` además de `node_modules`, `dist`, `.git`, `venv`, `build`, `target` y lockfiles.

### 3.3. Contrato JSON, recomendaciones y privacidad (`extractor.py`, `classifier.py`, `reporter.py`)
- **Propagación de línea y ruta (`src/scanner/extractor.py`):**
  - `line` se garantiza como entero nativo (`int`) exacto de la primera línea útil del bloque o de la línea de evidencia (`evidence_line`), y `file` usa siempre rutas relativas con `/`.
- **Categorías OWASP legibles (`src/scanner/classifier.py`):**
  - Cruza con `data/reference/owasp_catalog.json` para poblar `category` con formato `"A01:2025 Broken Access Control"` / `"A05:2025 Injection"`, conservando `owasp_top10`, `owasp_api` y `technical_category`.
- **Diccionario de recomendaciones y privacidad (`src/scanner/reporter.py`):**
  - Se incorporaron `RECOMMENDATIONS_BY_CWE`, `RECOMMENDATIONS_BY_OWASP` y `DEFAULT_RECOMMENDATION` con recomendaciones breves y accionables en español.
  - **Privacidad por defecto:** ni la consola (`stdout`), ni `analisis.json`, ni `analisis.html` incluyen fragmentos de código fuente (`evidence`) a menos que se indique explícitamente `--include-snippets`.
  - **Reporte HTML:** muestra el nuevo `overall_result` (`PASS`, `FAIL` o `ERROR`), insignia `BLOQUEANTE` / `NO BLOQUEANTE` por hallazgo y banner de error escapado cuando aplica.
  - **Interfaz Web (`src/web/templates/index.html`):** ajustada para renderizar condicionalmente el bloque de evidencia si está presente, manteniendo compatibilidad total con `vulnminer ui`.

---

## 4. Contrato del Reporte JSON (`analisis.json`)

```json
{
  "tool": "vulnminer",
  "version": "1.0.0",
  "commit": "a8c42f1...",
  "branch_source": "feature/login",
  "branch_target": "dev",
  "pr_number": 25,
  "overall_result": "PASS | FAIL | ERROR",
  "exit_code": 0,
  "fail_on": "Alta",
  "min_confidence": 0.6,
  "project_name": "...",
  "microservices": ["auth-service"],
  "files_analyzed_count": 3,
  "findings_count": 2,
  "blocking_findings_count": 1,
  "findings": [
    {
      "microservice": "auth-service",
      "file": "src/controllers/user.ts",
      "line": 42,
      "category": "A01:2025 Broken Access Control",
      "owasp_top10": "A01:2025",
      "owasp_api": "API1:2023",
      "severity": "Alta",
      "confidence": 0.82,
      "description": "...",
      "recommendation": "...",
      "blocking": true
    }
  ],
  "error": null
}
```

---

## 5. Pruebas Automatizadas (`pytest`)

Se añadió `pytest>=8.0` en `pyproject.toml` (`[project.optional-dependencies] dev`) y `requirements-dev.txt`, creando `tests/test_ci_pipeline.py` y actualizando `tests/test_cli.py`. Las **24 pruebas** ejecutan con resultado `24 passed`:

| Prueba | Escenario verificado | Resultado |
| :--- | :--- | :---: |
| `test_clean_project_returns_0_and_pass` | Proyecto limpio devuelve código `0`, `PASS` en JSON y HTML | PASS |
| `test_vulnerable_project_returns_1_and_fail_without_leaking_snippets` | SQLi por interpolación en TypeScript devuelve código `1`, `blocking_findings_count >= 1` y no filtra código en JSON/HTML/stdout | PASS |
| `test_nonexistent_path_returns_2_and_writes_error_json` | Ruta inexistente devuelve código `2`, mensaje en `stderr` y `analisis.json` con `ERROR` | PASS |
| `test_invalid_standards_returns_2` | `--standards` inválido devuelve código `2` y `ERROR` en JSON | PASS |
| `test_diff_base_analyzes_only_changed_file_preserving_microservices` | Repo git temporal con 2 commits: analiza solo el archivo modificado manteniendo `microservices: ["auth-service"]` | PASS |
| `test_diff_base_with_no_analyzable_changes_returns_0` | Diff solo con `README.md` devuelve `0` y `files_analyzed_count: 0` | PASS |
| `test_diff_base_nonexistent_or_unsafe_ref_returns_2` | Ref inexistente o que inicia con `-` (`--output=...`) devuelve código `2` | PASS |
| `test_fail_on_critica_does_not_block_alta_finding` | `--fail-on Critica` sobre hallazgo `Alta` devuelve código `0`, `fail_on: "Crítica"` y `blocking: false` | PASS |
| `test_json_report_contains_all_contract_keys` | Verifica todas las claves del contrato, tipos (`line: int`, `blocking: bool`), rutas con `/` y asignación `"(raíz)"` | PASS |
| `test_no_fail_returns_0_even_with_high_findings` | `--no-fail` reporta hallazgos pero mantiene salida `0` | PASS |
| `test_changed_files_and_include_snippets_options` | `--changed-files` filtra por lista y `--include-snippets` habilita `evidence` explícitamente | PASS |
| `test_min_confidence_filters_borderline_finding` | Hallazgo con confianza `0.57–0.58` aparece con `--min-confidence 0.55` y desaparece con `0.60` | PASS |
| `test_min_confidence_invalid_value_returns_2` | Valores `-0.1`, `1.5` y `abc` devuelven código `2` y `ERROR` en JSON | PASS |
| Suite previa (`test_catalog`, `test_cli`, `test_dataset_split`, `test_discovery`, `test_reports`, `test_web_security`) | Integridad del catálogo OWASP, particiones SEMMA, descubrimiento heterogéneo, escape XSS en HTML y seguridad de `ui` | PASS |

---

## 6. Validación con el Proyecto Real `IntiLink`

Se clonó `https://github.com/Jdquimbiulco/IntiLink.git` fuera del repositorio (`/tmp/IntiLink`) y se ejecutó:

```bash
vulnminer scan /tmp/IntiLink --format json --output /tmp/reporte-intilink
```

### 6.1. Descubrimiento y exclusiones
- **Microservicios detectados (2):**
  - `auth-service` (12 archivos) — `['Containerized Service', 'Node.js / Express', 'Node.js / TypeScript']`.
  - `stego-service` (10 archivos) — `['Containerized Service', 'Node.js / Express', 'Node.js / TypeScript']`.
  - `(raíz)` (4 archivos): `docker-compose.yml`, `generar_imagenes.py`, `docs/openapi-auth.yaml`, `docs/openapi-stego.yaml`.
- **Exclusión efectiva:** pese a que `IntiLink` incluye en su árbol `auth-service/node_modules/`, `stego-service/node_modules/`, `auth-service/dist/`, `auth-service/keys/public.pem`, `auth-service/.env` y `auth-service/.env.example`, **ninguno** de esos directorios ni archivos fue analizado (total exacto: **26 archivos relevantes**).

### 6.2. Análisis técnico de los 8 hallazgos obtenidos

| ID | Microservicio | Archivo y línea | Categoría OWASP | Severidad | Confianza | Evaluación manual |
| :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| `001`–`003` | `auth-service` | `src/controllers/authController.ts:49,51,75` | `A06:2025 Insecure Design` / `API3:2023` (`CWE-915`) | Media | `0.56`–`0.66` | **Advertencia de diseño / FP parcial:** el controlador pasa `req.body` sin DTO/esquema tipado; `authService.ts` filtra campos manualmente en el `UPDATE`, aunque sin validar valores permitidos de `status`. No bloquea con `--fail-on Alta`. |
| `004` | `auth-service` | `src/services/authService.ts:147` | `A05:2025 Injection` (`CWE-89`) | Alta | `0.56` | **Falso positivo:** `pool.query("DELETE FROM user_roles WHERE id = $1", [assignmentId])` usa consulta parametrizada; la ventana de 4 líneas capturó el `${id}` del `console.log(...)` contiguo. |
| `005`–`006` | `auth-service` | `src/utils/crypto.ts:29,30` | `A07:2025 Authentication Failures` / `API2:2023` (`CWE-287`) | Crítica | `0.57` | **Falso positivo:** `jwt.verify(token, publicKey, { algorithms: ["RS256"], issuer, audience })` es una verificación segura RS256; el vocabulario `jwt`/`verifyToken` activa la clase con confianza marginal (`0.57`). |
| `007`–`008` | `stego-service` | `src/utils/jwt.ts:5,6` | `A07:2025 Authentication Failures` / `API2:2023` (`CWE-287`) | Crítica | `0.57` | **Falso positivo:** misma verificación segura RS256 con clave pública, `issuer` y `audience`. |

### 6.3. Resultado tras aplicar `--min-confidence 0.60` (nuevo valor por defecto)
Al reejecutar `vulnminer scan /tmp/IntiLink --format json --output /tmp/reporte-intilink` con el umbral por defecto `0.60`:
- Se descartaron los **6 hallazgos limítrofes (`0.56`–`0.57`)**, eliminando el 100 % de los falsos positivos `Alta` y `Crítica`.
- Resultado global: **`PASS` (`exit_code: 0`, `blocking_findings_count: 0`)**.
- Quedan únicamente **2 hallazgos informativos (`Media`, no bloqueantes)**:
  1. `auth-service/src/controllers/authController.ts` (línea `51`) — `A06:2025 Insecure Design` / `API3:2023`, severidad `Media`, confianza `0.66`.
  2. `auth-service/src/controllers/authController.ts` (línea `75`) — `A06:2025 Insecure Design` / `API3:2023`, severidad `Media`, confianza `0.62`.

---

## 7. Historial de Commits Generados

| Commit | Mensaje |
| :---: | :--- |
| `997bc80` | `feat(cli): implementar códigos de salida, política de bloqueo y metadatos de PR` |
| `ab2c695` | `feat(scanner): soportar análisis incremental con --diff-base y --changed-files` |
| `9b7206c` | `feat(reporter): adaptar contrato JSON, recomendaciones CWE/OWASP y privacidad de snippets` |
| `7539b85` | `test(scanner): agregar suite pytest para códigos de salida, diff y contrato JSON` |
| `fde0916` | `docs(readme): documentar opciones CI/CD, códigos de salida y contrato JSON` |
| `bb5ffae` | `feat(cli): agregar --min-confidence` |
