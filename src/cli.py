"""
CLI Principal de VulnMiner
Herramienta de análisis estático y minería de datos para clasificación de vulnerabilidades
en arquitecturas de microservicios.
"""

import argparse
import os
import subprocess
import sys
import traceback
from typing import Any, Dict, List, Optional

# Asegurar importación de módulos internos
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.scanner.classifier import VulnerabilityClassifierEngine
from src.scanner.discovery import discover_project_structure
from src.scanner.extractor import extract_code_candidates
from src.scanner.reporter import (
    generate_html_report,
    generate_json_report,
    render_console_summary,
)

TOOL_NAME = "vulnminer"
TOOL_VERSION = "1.0.0"

SEVERITY_RANKS: Dict[str, int] = {
    "Baja": 1,
    "Media": 2,
    "Alta": 3,
    "Crítica": 4,
}

SEVERITY_ALIASES: Dict[str, str] = {
    "baja": "Baja",
    "media": "Media",
    "alta": "Alta",
    "critica": "Crítica",
    "crítica": "Crítica",
}


def normalize_severity(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("--fail-on requiere una severidad válida: Critica, Alta, Media o Baja.")
    normalized = SEVERITY_ALIASES.get(value.strip().lower())
    if normalized is None:
        raise ValueError(
            f"Valor inválido para --fail-on: '{value}'. Use Critica, Alta, Media o Baja."
        )
    return normalized


def is_finding_blocking(severity: str, fail_on: Optional[str], no_fail: bool = False) -> bool:
    if no_fail or fail_on is None:
        return False
    canonical_sev = SEVERITY_ALIASES.get(str(severity).strip().lower(), str(severity).strip())
    return SEVERITY_RANKS.get(canonical_sev, 0) >= SEVERITY_RANKS.get(fail_on, 99)


def _parse_pr_number(pr_number: Any) -> Optional[int]:
    if pr_number is None:
        return None
    if isinstance(pr_number, bool):
        raise ValueError("El valor de --pr-number debe ser un número entero válido.")
    if isinstance(pr_number, int):
        return pr_number
    text = str(pr_number).strip()
    if not text:
        return None
    try:
        return int(text)
    except ValueError as exc:
        raise ValueError(f"El valor de --pr-number debe ser un entero válido: '{pr_number}'.") from exc


def _resolve_git_commit(target_path: str, explicit_commit: Optional[str]) -> Optional[str]:
    if explicit_commit is not None and str(explicit_commit).strip():
        return str(explicit_commit).strip()
    if not os.path.isdir(target_path):
        return None
    try:
        proc = subprocess.run(
            ["git", "-C", target_path, "rev-parse", "HEAD"],
            shell=False,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout.strip()
    except OSError:
        pass
    return None


def _clean_optional_str(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    stripped = str(value).strip()
    return stripped if stripped else None


def run_scan(
    target_path: str,
    standards: str = "owasp2025,api2023",
    formats: str = "json,html",
    output_dir: str = "./reportes",
    *,
    fail_on: str = "Alta",
    no_fail: bool = False,
    commit: Optional[str] = None,
    branch_source: Optional[str] = None,
    branch_target: Optional[str] = None,
    pr_number: Optional[Any] = None,
    include_snippets: bool = False,
    verbose: bool = False,
) -> int:
    raw_target = target_path
    abs_target = os.path.abspath(target_path)
    abs_output = os.path.abspath(output_dir)

    project_name = os.path.basename(abs_target.rstrip("\\/")) or "proyecto"
    resolved_commit = _resolve_git_commit(abs_target, commit)
    clean_branch_source = _clean_optional_str(branch_source)
    clean_branch_target = _clean_optional_str(branch_target)

    effective_fail_on: Optional[str] = "Alta"
    parsed_pr_number: Optional[int] = None
    formats_list = [fmt.strip().lower() for fmt in str(formats).split(",") if fmt.strip()]

    try:
        valid_formats = {"json", "html"}
        if not formats_list or (set(formats_list) - valid_formats):
            raise ValueError("--format acepta json, html o ambos separados por coma.")

        normalized_threshold = normalize_severity(fail_on)
        effective_fail_on = None if no_fail else normalized_threshold
        parsed_pr_number = _parse_pr_number(pr_number)

        enabled_standards = {
            standard.strip().lower() for standard in str(standards).split(",") if standard.strip()
        }
        valid_standards = {"owasp2025", "api2023"}
        invalid_standards = enabled_standards - valid_standards
        if not enabled_standards or invalid_standards:
            raise ValueError("--standards acepta owasp2025, api2023 o ambos separados por coma.")

        if not os.path.exists(abs_target):
            raise FileNotFoundError(f"La ruta especificada no existe: {raw_target}")
        if not os.path.isdir(abs_target):
            raise NotADirectoryError(f"La ruta especificada no es un directorio: {raw_target}")

        # 1. Descubrimiento del proyecto
        structure = discover_project_structure(abs_target)
        project_name = structure["project_name"]
        files = structure["analyzable_files"]

        # 2. Extracción de candidatos
        all_candidates = []
        for f_info in files:
            cands = extract_code_candidates(f_info)
            all_candidates.extend(cands)

        # 3. Clasificación con modelo de minería de datos
        classifier = VulnerabilityClassifierEngine()
        findings = classifier.predict_candidates(all_candidates, standards=enabled_standards)

        blocking_count = 0
        for finding in findings:
            blocking = is_finding_blocking(
                finding.get("severity", "Media"),
                effective_fail_on,
                no_fail=no_fail,
            )
            finding["blocking"] = blocking
            if blocking:
                blocking_count += 1

        if blocking_count > 0 and not no_fail:
            overall_result = "FAIL"
            exit_code = 1
        else:
            overall_result = "PASS"
            exit_code = 0

        scan_result: Dict[str, Any] = {
            "tool": TOOL_NAME,
            "version": TOOL_VERSION,
            "commit": resolved_commit,
            "branch_source": clean_branch_source,
            "branch_target": clean_branch_target,
            "pr_number": parsed_pr_number,
            "overall_result": overall_result,
            "exit_code": exit_code,
            "fail_on": effective_fail_on,
            "project_name": project_name,
            "root_path": structure["root_path"],
            "microservices_count": structure["total_services"],
            "microservices": list(structure["microservices"].keys()),
            "files_analyzed_count": len(files),
            "findings_count": len(findings),
            "blocking_findings_count": blocking_count,
            "findings": findings,
            "enabled_standards": sorted(enabled_standards),
            "include_snippets": include_snippets,
            "reports_generated": [],
            "error": None,
        }

        if "json" in formats_list:
            json_path = os.path.join(abs_output, "analisis.json")
            scan_result["reports_generated"].append(
                os.path.relpath(json_path, os.getcwd()).replace("\\", "/")
            )
            generate_json_report(scan_result, json_path)

        if "html" in formats_list:
            html_path = os.path.join(abs_output, "analisis.html")
            scan_result["reports_generated"].append(
                os.path.relpath(html_path, os.getcwd()).replace("\\", "/")
            )
            generate_html_report(scan_result, html_path)

        # 5. Salida en consola (resumen en stdout)
        render_console_summary(scan_result)
        print(f"RESULTADO: {overall_result} (código {exit_code})")
        return exit_code

    except Exception as exc:
        print(f"[ERROR] El análisis no pudo completarse: {exc}", file=sys.stderr)
        if verbose:
            traceback.print_exc(file=sys.stderr)

        error_result: Dict[str, Any] = {
            "tool": TOOL_NAME,
            "version": TOOL_VERSION,
            "commit": resolved_commit,
            "branch_source": clean_branch_source,
            "branch_target": clean_branch_target,
            "pr_number": parsed_pr_number,
            "overall_result": "ERROR",
            "exit_code": 2,
            "fail_on": effective_fail_on,
            "project_name": project_name,
            "root_path": abs_target,
            "microservices_count": 0,
            "microservices": [],
            "files_analyzed_count": 0,
            "findings_count": 0,
            "blocking_findings_count": 0,
            "findings": [],
            "enabled_standards": [],
            "include_snippets": include_snippets,
            "reports_generated": [],
            "error": str(exc),
        }

        try:
            json_path = os.path.join(abs_output, "analisis.json")
            error_result["reports_generated"].append(
                os.path.relpath(json_path, os.getcwd()).replace("\\", "/")
            )
            generate_json_report(error_result, json_path)
            if "html" in formats_list:
                html_path = os.path.join(abs_output, "analisis.html")
                error_result["reports_generated"].append(
                    os.path.relpath(html_path, os.getcwd()).replace("\\", "/")
                )
                generate_html_report(error_result, html_path)
        except Exception as report_exc:
            print(
                f"[ERROR] No se pudo escribir el reporte de evidencia JSON: {report_exc}",
                file=sys.stderr,
            )

        print("RESULTADO: ERROR (código 2)")
        return 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vulnminer",
        description="VulnMiner CLI: Auditoría inteligente de vulnerabilidades en microservicios mediante Minería de Datos.",
    )
    subparsers = parser.add_subparsers(dest="command", help="Comandos disponibles")

    # Comando scan
    scan_parser = subparsers.add_parser("scan", help="Analiza un directorio de microservicios")
    scan_parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Ruta del proyecto a analizar (por defecto .)",
    )
    scan_parser.add_argument(
        "--standards",
        default="owasp2025,api2023",
        help="Estándares a evaluar (ej: owasp2025,api2023)",
    )
    scan_parser.add_argument(
        "--format",
        default="json,html",
        help="Formatos de reporte: json,html",
    )
    scan_parser.add_argument(
        "--output",
        default="./reportes",
        help="Directorio de salida de reportes",
    )
    scan_parser.add_argument(
        "--fail-on",
        default="Alta",
        metavar="{Critica,Alta,Media,Baja}",
        help="Severidad mínima bloqueante: Critica, Alta, Media o Baja (por defecto Alta)",
    )
    scan_parser.add_argument(
        "--no-fail",
        action="store_true",
        help="Modo informativo: reporta hallazgos pero devuelve siempre código 0 salvo errores",
    )
    scan_parser.add_argument(
        "--commit",
        default=None,
        help="SHA del commit analizado (si se omite, intenta git rev-parse HEAD)",
    )
    scan_parser.add_argument(
        "--branch-source",
        default=None,
        help="Rama origen del Pull Request (ej: feature/login)",
    )
    scan_parser.add_argument(
        "--branch-target",
        default=None,
        help="Rama destino del Pull Request (ej: dev)",
    )
    scan_parser.add_argument(
        "--pr-number",
        default=None,
        help="Número del Pull Request",
    )
    scan_parser.add_argument(
        "--include-snippets",
        action="store_true",
        help="Incluir fragmentos de código fuente (evidence) en los reportes JSON y HTML",
    )
    scan_parser.add_argument(
        "--verbose",
        action="store_true",
        help="Mostrar traza completa en stderr ante errores no controlados",
    )

    # Comando ui (interfaz web interactiva)
    ui_parser = subparsers.add_parser("ui", help="Inicia la interfaz gráfica web en el navegador")
    ui_parser.add_argument("--host", default="127.0.0.1", help="Host para la aplicación web")
    ui_parser.add_argument(
        "--port", type=int, default=5000, help="Puerto de escucha (por defecto 5000)"
    )
    ui_parser.add_argument(
        "--no-browser",
        action="store_true",
        help="No abrir automáticamente el navegador",
    )

    return parser


def main(argv: Optional[List[str]] = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "scan":
        try:
            code = run_scan(
                args.path,
                args.standards,
                args.format,
                args.output,
                fail_on=args.fail_on,
                no_fail=args.no_fail,
                commit=args.commit,
                branch_source=args.branch_source,
                branch_target=args.branch_target,
                pr_number=args.pr_number,
                include_snippets=args.include_snippets,
                verbose=args.verbose,
            )
        except Exception as exc:
            print(f"[ERROR] Fallo inesperado: {exc}", file=sys.stderr)
            if getattr(args, "verbose", False):
                traceback.print_exc(file=sys.stderr)
            print("RESULTADO: ERROR (código 2)")
            code = 2
        sys.exit(code)
    elif args.command == "ui":
        import webbrowser
        from src.web.app import start_server

        url = f"http://{args.host}:{args.port}/"
        if not args.no_browser:
            try:
                webbrowser.open(url)
            except Exception:
                pass
        start_server(host=args.host, port=args.port)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
