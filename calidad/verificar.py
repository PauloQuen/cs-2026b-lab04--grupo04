"""Compuertas de calidad automatizadas para código asistido por IA (Lab 12 — E1/E5).

Ejecuta 8 compuertas deterministas sobre un módulo Python:
  1. Dependencias aprobadas (lista blanca AST contra slopsquatting y subprocess).
  2. Pruebas unitarias (pytest, inyectando MODULO para probar borradores vs versión final).
  3. Cobertura de líneas y ramas (>= 85% con pytest-cov --cov-branch).
  4. Estilo y errores estáticos (ruff check).
  5. Seguridad estática (bandit).
  6. Complejidad ciclomática (radon cc, máximo rango B / CC <= 10).
  7. Escaneo de secretos y PII en código fuente.
  8. Contratos arquitectónicos FF-01 y FF-02 (import-linter) — compuerta nueva E5.
"""
from __future__ import annotations

import argparse
import ast
import importlib.util
import json
import os
import pathlib
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from typing import List, Optional, Set, Tuple

RAIZ = pathlib.Path(__file__).resolve().parents[1]
LISTA_DEPS = RAIZ / "calidad" / "dependencias_aprobadas.txt"

PATRONES_SECRETOS = (
    (r"(?i)(api[_-]?key|secret|token|password)\s*=\s*['\"][A-Za-z0-9_\-]{8,}['\"]", "Posible credencial hardcodeada"),
    (r"sk-[A-Za-z0-9]{16,}", "Posible clave API estilo sk-..."),
    (r"ghp_[A-Za-z0-9]{20,}", "Posible GitHub Personal Access Token"),
)


@dataclass
class ResultadoCompuerta:
    nombre: str
    pasa: bool
    detalle: str


def resolver_archivo_modulo(modulo: str) -> pathlib.Path:
    rel = pathlib.Path(*modulo.split(".")).with_suffix(".py")
    candidato = RAIZ / rel
    if candidato.exists():
        return candidato
    spec = importlib.util.find_spec(modulo)
    if spec and spec.origin:
        return pathlib.Path(spec.origin)
    raise FileNotFoundError(f"No se encontró el archivo para el módulo '{modulo}' ({candidato})")


def cargar_dependencias_aprobadas() -> Set[str]:
    aprobadas: Set[str] = set()
    for ln in LISTA_DEPS.read_text(encoding="utf-8").splitlines():
        limpia = ln.split("#", 1)[0].strip()
        if limpia:
            aprobadas.add(limpia)
    return aprobadas


def compuerta_dependencias(archivo: pathlib.Path) -> ResultadoCompuerta:
    aprobadas = cargar_dependencias_aprobadas()
    arbol = ast.parse(archivo.read_text(encoding="utf-8"), filename=str(archivo))
    importados: Set[str] = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            for alias in nodo.names:
                importados.add(alias.name.split(".")[0])
        elif isinstance(nodo, ast.ImportFrom) and nodo.module:
            importados.add(nodo.module.split(".")[0])
    no_aprobados = sorted(importados - aprobadas)
    if no_aprobados:
        return ResultadoCompuerta(
            "Dependencias aprobadas",
            False,
            f"no aprobadas: {', '.join(no_aprobados)}",
        )
    return ResultadoCompuerta(
        "Dependencias aprobadas",
        True,
        f"{len(importados)} importación(es) aprobada(s)",
    )


def compuerta_pruebas_y_cobertura(
    modulo: str,
    ruta_tests: str,
    min_cov: float = 85.0,
) -> Tuple[ResultadoCompuerta, ResultadoCompuerta]:
    env = dict(os.environ)
    env["MODULO"] = modulo
    env["PYTHONPATH"] = str(RAIZ)
    cov_json = RAIZ / ".coverage_lab12.json"
    if cov_json.exists():
        cov_json.unlink()

    cmd = [
        sys.executable,
        "-m",
        "pytest",
        "-q",
        ruta_tests,
        f"--cov={modulo}",
        "--cov-branch",
        f"--cov-report=json:{cov_json}",
    ]
    proc = subprocess.run(cmd, cwd=str(RAIZ), env=env, capture_output=True, text=True, check=False)
    salida = (proc.stdout + "\n" + proc.stderr).strip()

    m_pass = re.search(r"(\d+)\s+passed", salida)
    m_fail = re.search(r"(\d+)\s+failed", salida)
    m_err = re.search(r"(\d+)\s+error", salida)
    n_pass = int(m_pass.group(1)) if m_pass else 0
    n_fail = (int(m_fail.group(1)) if m_fail else 0) + (int(m_err.group(1)) if m_err else 0)
    pruebas_ok = proc.returncode == 0 and n_pass > 0 and n_fail == 0
    res_pruebas = ResultadoCompuerta(
        "Pruebas (TDD)",
        pruebas_ok,
        f"{n_pass} pasan, {n_fail} fallan",
    )

    cov_pct = 0.0
    if cov_json.exists():
        try:
            datos = json.loads(cov_json.read_text(encoding="utf-8"))
            cov_pct = float(datos.get("totals", {}).get("percent_covered", 0.0))
        finally:
            cov_json.unlink(missing_ok=True)
    res_cov = ResultadoCompuerta(
        "Cobertura (líneas+ramas)",
        cov_pct >= min_cov and pruebas_ok,
        f"{cov_pct:.1f} % (mínimo {min_cov:.0f} %)",
    )
    return res_pruebas, res_cov


def compuerta_ruff(archivo: pathlib.Path) -> ResultadoCompuerta:
    proc = subprocess.run(
        [sys.executable, "-m", "ruff", "check", "--output-format=json", str(archivo)],
        cwd=str(RAIZ),
        capture_output=True,
        text=True,
        check=False,
    )
    try:
        hallazgos = json.loads(proc.stdout) if proc.stdout.strip() else []
    except json.JSONDecodeError:
        hallazgos = []
    if proc.returncode == 0 and not hallazgos:
        return ResultadoCompuerta("Ruff (estilo y errores)", True, "0 hallazgo(s)")
    codigos = sorted({h.get("code", "?") for h in hallazgos if isinstance(h, dict)})
    detalle = f"{len(hallazgos)} hallazgo(s)" + (f" ({', '.join(codigos)})" if codigos else "")
    return ResultadoCompuerta("Ruff (estilo y errores)", False, detalle)


def compuerta_bandit(archivo: pathlib.Path) -> ResultadoCompuerta:
    proc = subprocess.run(
        [sys.executable, "-m", "bandit", "-q", "-f", "json", str(archivo)],
        cwd=str(RAIZ),
        capture_output=True,
        text=True,
        check=False,
    )
    try:
        datos = json.loads(proc.stdout) if proc.stdout.strip() else {}
        issues = datos.get("results", [])
    except json.JSONDecodeError:
        issues = []
    if not issues:
        return ResultadoCompuerta("Bandit (seguridad)", True, "sin hallazgos")
    resumen = ", ".join(f"{i.get('test_id')} ({i.get('issue_severity')})" for i in issues)
    return ResultadoCompuerta("Bandit (seguridad)", False, resumen)


def compuerta_radon(archivo: pathlib.Path, max_cc: int = 10) -> ResultadoCompuerta:
    proc = subprocess.run(
        [sys.executable, "-m", "radon", "cc", "-j", str(archivo)],
        cwd=str(RAIZ),
        capture_output=True,
        text=True,
        check=False,
    )
    try:
        datos = json.loads(proc.stdout) if proc.stdout.strip() else {}
        bloques = next(iter(datos.values()), []) if datos else []
    except json.JSONDecodeError:
        bloques = []
    if not bloques:
        return ResultadoCompuerta("Radon (complejidad)", True, "máximo A (CC=1)")
    peor = max(bloques, key=lambda b: b.get("complexity", 0))
    cc = int(peor.get("complexity", 1))
    rango = str(peor.get("rank", "A"))
    return ResultadoCompuerta(
        "Radon (complejidad)",
        cc <= max_cc,
        f"máximo {rango} (CC={cc}, límite <= {max_cc})",
    )


def compuerta_secretos(archivo: pathlib.Path) -> ResultadoCompuerta:
    texto = archivo.read_text(encoding="utf-8")
    encontrados: List[str] = []
    for pat, desc in PATRONES_SECRETOS:
        if re.search(pat, texto):
            encontrados.append(desc)
    return ResultadoCompuerta(
        "Secretos en el código",
        len(encontrados) == 0,
        f"{len(encontrados)} posible(s) secreto(s)",
    )


def compuerta_arquitectura() -> ResultadoCompuerta:
    """Compuerta 8 (nueva E5): verifica contratos arquitectónicos FF-01 y FF-02 con import-linter."""
    proc = subprocess.run(
        ["lint-imports"],
        cwd=str(RAIZ),
        capture_output=True,
        text=True,
        check=False,
    )
    m = re.search(r"Contracts:\s*(\d+)\s+kept,\s*(\d+)\s+broken", proc.stdout + proc.stderr)
    if proc.returncode == 0 and m:
        return ResultadoCompuerta(
            "Arquitectura (import-linter)",
            True,
            f"FF-01 y FF-02 KEPT ({m.group(1)} kept, {m.group(2)} broken)",
        )
    return ResultadoCompuerta(
        "Arquitectura (import-linter)",
        False,
        "violación de contrato arquitectónico detectada",
    )


def ejecutar_compuertas(modulo: str, ruta_tests: str) -> List[ResultadoCompuerta]:
    archivo = resolver_archivo_modulo(modulo)
    r_deps = compuerta_dependencias(archivo)
    r_tests, r_cov = compuerta_pruebas_y_cobertura(modulo, ruta_tests)
    r_ruff = compuerta_ruff(archivo)
    r_bandit = compuerta_bandit(archivo)
    r_radon = compuerta_radon(archivo)
    r_sec = compuerta_secretos(archivo)
    r_arq = compuerta_arquitectura()
    return [r_deps, r_tests, r_cov, r_ruff, r_bandit, r_radon, r_sec, r_arq]


def main() -> int:
    parser = argparse.ArgumentParser(description="Ejecuta las 8 compuertas de calidad de ChacraSmart.")
    parser.add_argument("modulo", help="Módulo Python en notación de puntos (ej. src.valvulas_riego.planificador_turnos)")
    parser.add_argument("--tests", default="tests/test_hu12_turnos.py", help="Archivo de pruebas pytest.")
    parser.add_argument("--json-out", default="", help="Ruta opcional para guardar el resultado JSON.")
    args = parser.parse_args()

    resultados = ejecutar_compuertas(args.modulo, args.tests)
    aprobadas = sum(1 for r in resultados if r.pasa)
    total = len(resultados)

    print(f"Compuertas de calidad · {args.modulo}")
    for r in resultados:
        estado = "PASA " if r.pasa else "FALLA"
        print(f"  [{estado}] {r.nombre:<30} {r.detalle}")
    print(f"Resultado: {aprobadas}/{total} compuertas aprobadas")

    if args.json_out:
        out = pathlib.Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            json.dumps(
                {
                    "modulo": args.modulo,
                    "aprobadas": aprobadas,
                    "total": total,
                    "compuertas": [asdict(r) for r in resultados],
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
    return 0 if aprobadas == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
