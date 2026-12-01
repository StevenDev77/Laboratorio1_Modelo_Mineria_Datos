# Seguridad de la interfaz local

La UI solo admite escaneos de directorios dentro de la raíz del proyecto. Las operaciones HTTP que abrían el selector nativo de carpetas o el Explorador del sistema se eliminaron: un cliente web no debe controlar aplicaciones de escritorio ni rutas arbitrarias del host.

Para analizar un repositorio externo autorizado, use la CLI `vulnminer.py scan <ruta>` o `python -m src.semma.external_assess <ruta>`, no la UI local.
