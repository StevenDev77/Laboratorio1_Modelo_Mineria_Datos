# FASE 1: SAMPLE (MUESTREO Y SELECCIÓN DE DATOS)

## 1. Descripción de las Fuentes Utilizadas
El dataset distribuido está compuesto por casos controlados de laboratorio. OWASP Benchmark y NIST SARD se registran como referencias públicas de patrones y CWE en `data/raw/sources_manifest.csv`; no se afirma que cada fila haya sido extraída literalmente de esos repositorios.

1. **OWASP Benchmark Project:** referencia pública para patrones Java y seguridad web.
2. **NIST Software Assurance Reference Dataset (SARD):** referencia pública para CWEs y casos de prueba.
3. **Casos Controlados de Microservicios:** muestras elaboradas para el laboratorio con FastAPI, NestJS, Express, Spring Boot, YAML y Dockerfiles.

---

## 2. Justificación del Procedimiento de Muestreo
- **Tamaño Muestral:** Se recopilaron **529 registros** válidos, superando la cuota mínima de 500 registros establecida en la especificación.
- **Muestras Seguras (Control Negativo):** Se incluyeron **144 ejemplos de código seguro** (27.2%), superando ampliamente el requisito mínimo de 100 registros. Estos incluyen consultas con `PreparedStatement`, validación de tokens JWT con algoritmos robustos (RS256), middlewares de autorización (`@PreAuthorize`, `UseGuards`), rate limiting y manejo estricto de DTOs.
- **Partición agrupada:** Para evitar fuga de información, la separación se realiza por `group_id` y hash normalizado. Los tamaños reproducibles actuales son:
  - **Entrenamiento (Train):** 368 registros (69.6%)
  - **Validación (Val):** 83 registros (15.7%)
  - **Prueba Ciega (Test):** 78 registros (14.7%)

---

## 3. Tabla de Correspondencias CWE – OWASP

| CWE | Nombre Técnico | OWASP Top 10:2025 | OWASP API 2023 | Severidad | Muestras |
|---|---|---|---|---|---|
| CWE-89 | SQL Injection | A05:2025 | N/A | Alta | 36 |
| CWE-78 | OS Command Injection | A05:2025 | N/A | Crítica | 35 |
| CWE-639 | Broken Object Level Authorization (IDOR) | A01:2025 | API1:2023 | Alta | 40 |
| CWE-862 | Missing Function Level Authorization | A01:2025 | API5:2023 | Alta | 30 |
| CWE-287 | Broken Authentication / JWT Inseguro | A07:2025 | API2:2023 | Crítica | 30 |
| CWE-327 | Use of Broken/Risky Cryptographic Algorithm | A04:2025 | N/A | Media | 35 |
| CWE-798 | Use of Hard-coded Credentials | A04:2025 | API2:2023 | Alta | 35 |
| CWE-16 | Security Misconfiguration | A02:2025 | API8:2023 | Media | 35 |
| CWE-918 | Server-Side Request Forgery (SSRF) | A01:2025 | API7:2023 | Alta | 30 |
| CWE-770 | Unrestricted Resource Consumption (Rate Limit) | A06:2025 | API4:2023 | Media | 25 |
| CWE-915 | Mass Assignment | A06:2025 | API3:2023 | Media | 24 |
| CWE-703 | Mishandling of Exceptional Conditions | A10:2025 | N/A | Baja | 30 |
| CWE-000 | Safe & Secure Implementation | NONE | NONE | Ninguna | 144 |
| **TOTAL**| | | | | **529** |

---

## 4. Archivos Entregables en esta Carpeta
- `dataset_vulnerabilidades.csv`: Conjunto de datos completo etiquetado.
- `train.csv`: Conjunto de entrenamiento (70%).
- `val.csv`: Conjunto de validación (15%).
- `test.csv`: Conjunto de prueba independiente (15%).
- `data_dictionary.json`: Diccionario formal de metadatos, campos y tipos.
- `cwe_owasp_mapping.json`: Matriz relacional CWE a OWASP Top 10:2025 y API:2023.
- `sample.py`: Código ejecutable para reproducir el proceso de muestreo.
