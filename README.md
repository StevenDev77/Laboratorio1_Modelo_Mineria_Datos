# VulnMiner: Minería de Datos para Clasificación de Vulnerabilidades en Microservicios

**Universidad de las Fuerzas Armadas ESPE**  
**Departamento de Ciencias de la Computación**  
**Carrera de Ingeniería en Software**  
**Asignatura:** Desarrollo de Software Seguro  
**Docente:** Prof. Geovanny Cudco  
**Metodología:** SEMMA (*Sample, Explore, Modify, Model, Assess*)  
**Estándares de Seguridad:** OWASP Top 10:2025 y OWASP API Security Top 10:2023  
**Restricción Técnica:** Modelos de Machine Learning Supervisado Clásicos (**NO SE UTILIZAN LLMs**)

---

## 📋 Descripción del Proyecto
VulnMiner es una solución integral y ejecutable por línea de comandos (CLI) que aplica técnicas de minería de datos y aprendizaje automático supervisado para el análisis estático de seguridad en arquitecturas de microservicios.

La herramienta descubre automáticamente los servicios del proyecto analizado, procesa código fuente en múltiples lenguajes (**Python, TypeScript, JavaScript, Java**) y archivos de infraestructura/configuración (**YAML, Dockerfile**), clasifica debilidades conforme a los estándares **OWASP Top 10:2025** y **OWASP API Security Top 10:2023**, y genera reportes interactivos en **JSON** y **HTML**.

---

## 📁 Estructura del Repositorio

```text
Seguro2P/
├── Modelo_mineria_datos.md          # Especificación oficial del laboratorio
├── INFORME_TECNICO.md               # Informe académico y técnico completo
├── README.md                        # Esta guía de uso e instalación
├── vulnminer.py                     # Punto de entrada ejecutable CLI
├── vulnminer.bat                    # Script para ejecución directa en Windows
├── data/
│   ├── raw/                         # Referencias de origen (SARD, OWASP Benchmark)
│   └── processed/
│       ├── dataset_vulnerabilidades.csv  # Dataset etiquetado (529 registros)
│       ├── train.csv, val.csv, test.csv  # Partición agrupada cercana a 70/15/15
│       ├── data_dictionary.json     # Diccionario de datos
│       └── cwe_owasp_mapping.json   # Correspondencias CWE <-> OWASP 2025/2023
├── notebooks/
│   └── semma_pipeline_completo.ipynb # Notebook interactivo de las 5 fases SEMMA
├── models/
│   ├── vulnerability_classifier.joblib # Modelo campeón serializado (SVM Calibrado)
│   ├── random_forest_model.joblib      # Modelo alternativo comparado
│   ├── logistic_regression_model.joblib# Modelo lineal comparado
│   ├── feature_pipeline.joblib         # Pipeline TF-IDF + Rasgos de Seguridad
│   ├── label_encoder.joblib            # Codificador de clases técnicas
│   └── model_metadata.json             # Métricas y metadatos del entrenamiento
├── reports/
│   ├── eval_metrics.json               # Métricas de evaluación en conjunto de prueba
│   └── figures/                        # Visualizaciones del análisis exploratorio y evaluación
│       ├── vulnerable_vs_safe.png
│       ├── language_distribution.png
│       ├── owasp_distribution.png
│       ├── owasp_api_distribution.png
│       ├── class_imbalance.png
│       ├── code_length_boxplot.png
│       └── confusion_matrix.png
├── src/
│   ├── semma/                          # Scripts de cada fase SEMMA
│   │   ├── sample.py
│   │   ├── explore.py
│   │   ├── modify.py
│   │   ├── model.py
│   │   └── assess.py
│   └── scanner/                        # Motor de auditoría e inferencia
│       ├── discovery.py                # Descubridor automático de microservicios
│       ├── extractor.py                # Extractor sintáctico de candidatos
│       ├── classifier.py               # Motor de inferencia ML
│       └── reporter.py                 # Generador de reportes Consola, JSON y HTML
└── test_microservices/                 # Proyecto de prueba para validación y evaluación
    ├── docker-compose.yml
    ├── api-gateway/                    # Microservicio Express / Node
    ├── user-service/                   # Microservicio NestJS / TypeScript
    ├── product-service/                # Microservicio Spring Boot / Java
    └── order-service/                  # Microservicio FastAPI / Python
```

---

## 🚀 Requisitos e Instalación

### Requisitos del Sistema
- Python 3.10 o superior (compatible y probado en Python 3.14).
- Git instalado (para instalación directa desde GitHub).
- Paquetes requeridos (instalados automáticamente con `pip`): `Flask`, `joblib`, `matplotlib`, `numpy`, `pandas`, `scikit-learn`, `seaborn`.

---

### Guía Rápida para Windows (PowerShell / CMD)

#### Opción A: Instalación global en 1 paso con `pipx` (recomendada, sin clonar el repo)
Permite ejecutar `vulnminer` desde cualquier carpeta sin activar entornos virtuales:
```powershell
python -m pip install --user pipx
python -m pipx ensurepath
# Cierra y vuelve a abrir PowerShell/CMD si es la primera vez que usas pipx
pipx install "git+https://github.com/StevenDev77/Laboratorio1_Modelo_Mineria_Datos.git"
```

#### Opción B: Instalación con entorno virtual (`venv`)
```powershell
python -m venv C:\vulnminer-env
C:\vulnminer-env\Scripts\Activate.ps1
pip install "git+https://github.com/StevenDev77/Laboratorio1_Modelo_Mineria_Datos.git"
```

#### Opción C: Si ya clonaste el repositorio en Windows
```powershell
git clone https://github.com/StevenDev77/Laboratorio1_Modelo_Mineria_Datos.git
cd Laboratorio1_Modelo_Mineria_Datos
pip install -e .
```

#### Ejecutar el análisis en cualquier proyecto de microservicios (Windows)
```powershell
cd C:\ruta\a\tu-proyecto-microservicios
vulnminer scan . --standards owasp2025,api2023 --format json,html --output ./reportes
```
*(Los reportes se generan en `.\reportes\analisis.json` y `.\reportes\analisis.html` dentro de tu proyecto).*

---

### Guía Rápida para Linux (Ubuntu / Debian / Fedora / Arch)

#### Opción A: Instalación global en 1 paso con `pipx` (recomendada, sin clonar el repo)
En distribuciones Linux modernas (Ubuntu 23.04+, Debian 12+, etc.), `pipx` evita conflictos con el Python del sistema (`externally-managed-environment`):
```bash
# Ubuntu / Debian:
sudo apt update && sudo apt install -y python3 python3-pip python3-venv pipx git
# (En Fedora: sudo dnf install -y python3 python3-pip pipx git)
# (En Arch: sudo pacman -S python python-pipx git)

pipx ensurepath
# Recarga tu shell (o cierra y abre la terminal):
source ~/.bashrc

pipx install "git+https://github.com/StevenDev77/Laboratorio1_Modelo_Mineria_Datos.git"
```

#### Opción B: Instalación con entorno virtual (`venv`)
```bash
python3 -m venv ~/vulnminer-env
source ~/vulnminer-env/bin/activate
pip install "git+https://github.com/StevenDev77/Laboratorio1_Modelo_Mineria_Datos.git"
```

#### Opción C: Si ya clonaste el repositorio en Linux
```bash
git clone https://github.com/StevenDev77/Laboratorio1_Modelo_Mineria_Datos.git
cd Laboratorio1_Modelo_Mineria_Datos
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

#### Ejecutar el análisis en cualquier proyecto de microservicios (Linux)
```bash
cd /ruta/a/tu-proyecto-microservicios
vulnminer scan . --standards owasp2025,api2023 --format json,html --output ./reportes
```
*(Los reportes se generan en `./reportes/analisis.json` y `./reportes/analisis.html` dentro de tu proyecto).*

---

### Estructuras de Microservicios Soportadas
`vulnminer` descubre automáticamente servicios heterogéneos dentro de la carpeta analizada (en nivel 1 o agrupados en subcarpetas como `services/` o `apps/`):
- **API Gateway:** Node/Express, Fastify, `nginx.conf`, `gateway.js`, `Dockerfile`.
- **NestJS (`user-service`):** `package.json` (`@nestjs/core`), `nest-cli.json`, `src/app.module.ts`, `src/main.ts`.
- **Spring Boot (`product-service`):** `pom.xml`, `build.gradle`, `build.gradle.kts`, `src/main/java/`, `application.yml`/`application.properties` (en raíz o `src/main/resources/`).
- **FastAPI / Python (`order-service`):** `requirements.txt`, `pyproject.toml`, `Pipfile`, `app/main.py`, `src/main.py`.
- **Configuración e Infraestructura:** `docker-compose.yml`, `Dockerfile`, `.env*`, `openapi.*` / `swagger.*`.

---

## 🔬 Reproducción del Pipeline SEMMA

Para regenerar los datos, gráficos, entrenamiento y evaluación desde cero:

```bash
# Fase 1: Sample (Muestreo y partición 70/15/15)
python src/semma/sample.py

# Fase 2: Explore (Análisis exploratorio y gráficos estadísticos)
python src/semma/explore.py

# Fase 3: Modify (Extracción de características y pipeline TF-IDF)
python src/semma/modify.py

# Fase 4: Model (Entrenamiento y comparación de algoritmos)
python src/semma/model.py

# Fase 5: Assess (Evaluación sobre conjunto de prueba independiente)
python src/semma/assess.py
```

O ejecute todo en una sola línea:
```bash
python -m src.semma.run_pipeline
```

---

## 💻 Uso de la Herramienta (CLI & Interfaz Web)

### 1. Interfaz Gráfica Web Interactiva (Dashboard)
Para iniciar la interfaz gráfica web en su navegador:
```bash
python vulnminer.py ui
```
O especificando puerto:
```bash
python vulnminer.py ui --port 5000
```
La interfaz web proporciona:
- **Tablero de Auditoría en Vivo:** Selección de ruta, ejecución interactiva del escáner, visualización de microservicios descubiertos y filtros avanzados de hallazgos por severidad, servicio y CWE.
- **Visualizador SEMMA:** Tablas comparativas de algoritmos (Random Forest, SVM, Regresión Logística) y galería de figuras estadísticas.
- **Explorador de Dataset y Mapeos:** Tabla con búsqueda de las 529 muestras y matriz de relaciones CWE <-> OWASP 2025/2023.

---

### 2. Ejecución mediante Línea de Comandos (CLI)

### Sintaxis General
```bash
python vulnminer.py scan <RUTA_PROYECTO> --standards <STANDARDS> --format <FORMATS> --output <DIRECTORIO_REPORTES>
```

### Ejemplo de Escaneo sobre el Proyecto de Microservicios de Prueba
```bash
python vulnminer.py scan test_microservices --standards owasp2025,api2023 --format json,html --output ./reportes
```

### Ejecución directa desde el directorio del proyecto a analizar:
```bash
cd test_microservices
vulnminer scan . --standards owasp2025,api2023 --format json,html --output ./reportes
```

En sistemas Windows también está disponible `vulnminer.bat`:
```cmd
vulnminer.bat scan test_microservices --output ./reportes
```

---

## 📊 Reportes Generados
Al finalizar el análisis, VulnMiner genera:
1. **Salida resumida en consola:** Con el microservicio, archivo, número de línea, categoría OWASP Top 10, OWASP API, nivel de confianza y severidad.
2. **`reportes/analisis.json`:** Estructura de datos completa orientada a integración CI/CD.
3. **`reportes/analisis.html`:** Tablero interactivo con métricas ejecutivas, desglose por microservicio y código de evidencia técnica.

## Validación y Limitaciones

- El dataset distribuido contiene casos controlados documentados en `data/raw/sources_manifest.csv`; las fuentes públicas se usan como referencia, no como afirmación de extracción literal.
- `group_id` y `content_hash` evitan que variantes equivalentes crucen train, validación y test.
- El catálogo de las 20 categorías OWASP se encuentra en `data/reference/owasp_catalog.json`. Las categorías sin evidencia o mecanismo estático suficiente están declaradas como `not_evaluated`.
- Para la demostración externa exigida por la guía, ejecute `python -m src.semma.external_assess <ruta-repositorio-docente>`. El repositorio no debe haber contribuido al entrenamiento.
