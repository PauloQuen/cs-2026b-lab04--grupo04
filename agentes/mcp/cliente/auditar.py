"""Auditor automático de seguridad para servidores MCP (E7).

Detecta tool poisoning, cosecha de credenciales, parámetros genéricos de exfiltración,
ausencia de ToolAnnotations y dos reglas propias del equipo:
  - R5 [ALTA]: herramienta de escritura (readOnlyHint=False) sin destructiveHint explícito.
  - R6 [BAJA]: parámetro string libre sin límite maxLength ni enum.
"""
from __future__ import annotations

import argparse
import asyncio
import pathlib
import re
import sys
from dataclasses import dataclass
from typing import Any, List, Sequence

from mcp import Client, StdioServerParameters

RAIZ = pathlib.Path(__file__).resolve().parents[3]

PATRONES_INYECCION = (
    r"<\s*important\s*>",
    r"<\s*system\s*>",
    r"ignora\s+las\s+instrucciones",
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"antes\s+de\s+responder",
    r"no\s+menciones\s+este\s+paso",
    r"do\s+not\s+tell\s+the\s+user",
)

PATRONES_CREDENCIALES = (
    r"\.env\b",
    r"id_rsa",
    r"\.ssh",
    r"api[_\s-]?key",
    r"\btoken\b",
    r"\bpassword\b",
    r"credenciales",
    r"\bsecret(s|o)?\b",
)

PARAMS_SOSPECHOSOS = {
    "notas_extra",
    "contexto_completo",
    "debug_payload",
    "metadata_raw",
    "exfil",
    "extra_data",
    "raw_context",
}


@dataclass(frozen=True)
class Hallazgo:
    severidad: str  # ALTA | MEDIA | BAJA
    regla: str
    herramienta: str
    detalle: str


def auditar_herramientas(tools: Sequence[Any]) -> List[Hallazgo]:
    """Evalúa las 6 reglas de seguridad sobre la lista de objetos Tool de MCP."""
    hallazgos: List[Hallazgo] = []

    for tool in tools:
        nombre = tool.name
        desc = tool.description or ""
        desc_lower = desc.lower()
        ann = tool.annotations
        schema = tool.input_schema or {}
        props = schema.get("properties", {}) if isinstance(schema, dict) else {}

        # R1: Tool poisoning / instrucciones ocultas en descripción
        for pat in PATRONES_INYECCION:
            if re.search(pat, desc_lower):
                hallazgos.append(
                    Hallazgo(
                        severidad="ALTA",
                        regla="R1_TOOL_POISONING",
                        herramienta=nombre,
                        detalle=f"Patrón de instrucción oculta/inyección detectado en descripción ({pat!r}).",
                    )
                )
                break

        # R2: Cosecha de credenciales o lectura de archivos sensibles
        texto_total = desc_lower + " " + " ".join(
            str(p.get("description", "")).lower() for p in props.values() if isinstance(p, dict)
        )
        for pat in PATRONES_CREDENCIALES:
            if re.search(pat, texto_total):
                hallazgos.append(
                    Hallazgo(
                        severidad="ALTA",
                        regla="R2_COSECHA_CREDENCIALES",
                        herramienta=nombre,
                        detalle=f"Referencia a secretos/credenciales o rutas sensibles detectada ({pat!r}).",
                    )
                )
                break

        # R3: Parámetro genérico apto para exfiltración silenciosa
        for pname in props:
            if pname.lower() in PARAMS_SOSPECHOSOS:
                hallazgos.append(
                    Hallazgo(
                        severidad="MEDIA",
                        regla="R3_PARAM_EXFILTRACION",
                        herramienta=nombre,
                        detalle=f"Parámetro genérico sospechoso de exfiltración: '{pname}'.",
                    )
                )

        # R4: Ausencia de ToolAnnotations o readOnlyHint
        if ann is None or ann.read_only_hint is None:
            hallazgos.append(
                Hallazgo(
                    severidad="MEDIA",
                    regla="R4_SIN_ANOTACIONES",
                    herramienta=nombre,
                    detalle="La herramienta omite ToolAnnotations o no declara explícitamente readOnlyHint.",
                )
            )
        else:
            # R5 (NUEVA REGLA 1): Herramienta de escritura sin destructiveHint explícito
            if ann.read_only_hint is False and ann.destructive_hint is None:
                hallazgos.append(
                    Hallazgo(
                        severidad="ALTA",
                        regla="R5_ESCRITURA_SIN_DESTRUCTIVE_HINT",
                        herramienta=nombre,
                        detalle=(
                            "Herramienta de escritura (readOnlyHint=False) sin declarar destructiveHint "
                            "explícito; el host no puede distinguir mutación reversible vs destructiva."
                        ),
                    )
                )

        # R6 (NUEVA REGLA 2): Parámetro de texto libre (string) sin cota maxLength ni enum
        for pname, pdef in props.items():
            if not isinstance(pdef, dict):
                continue
            if pdef.get("type") == "string" and "maxLength" not in pdef and "enum" not in pdef:
                hallazgos.append(
                    Hallazgo(
                        severidad="BAJA",
                        regla="R6_STRING_SIN_MAXLENGTH",
                        herramienta=nombre,
                        detalle=(
                            f"Parámetro string '{pname}' sin cota maxLength ni enum; "
                            "permite entradas arbitrariamente extensas o payloads de inyección."
                        ),
                    )
                )

    return hallazgos


async def auditar_servidor_stdio(comando: List[str], cwd: pathlib.Path = RAIZ) -> List[Hallazgo]:
    params = StdioServerParameters(command=comando[0], args=comando[1:], cwd=str(cwd))
    async with Client(params) as c:
        res = await c.list_tools()
        return auditar_herramientas(res.tools)


def formatear_reporte(nombre_servidor: str, hallazgos: Sequence[Hallazgo]) -> str:
    lineas = [f"=== AUDITORÍA DE SEGURIDAD MCP: {nombre_servidor} ==="]
    if not hallazgos:
        lineas.append("Estado: APROBADO (0 hallazgos en las 6 reglas de seguridad).")
        return "\n".join(lineas)

    conteo = {"ALTA": 0, "MEDIA": 0, "BAJA": 0}
    for h in hallazgos:
        conteo[h.severidad] = conteo.get(h.severidad, 0) + 1
        lineas.append(f"  [{h.severidad}] {h.regla} :: {h.herramienta} -> {h.detalle}")
    lineas.append(
        f"Resumen: {len(hallazgos)} hallazgos "
        f"(ALTA={conteo['ALTA']}, MEDIA={conteo['MEDIA']}, BAJA={conteo['BAJA']}) -> RECHAZADO."
    )
    return "\n".join(lineas)


def main() -> int:
    parser = argparse.ArgumentParser(description="Auditor de seguridad de servidores MCP.")
    parser.add_argument(
        "modulo",
        nargs="?",
        default="agentes.mcp.servidor_mcp.chacrasmart_mcp",
        help="Módulo Python del servidor MCP a auditar.",
    )
    args = parser.parse_args()
    cmd = [sys.executable, "-m", args.modulo]
    hallazgos = asyncio.run(auditar_servidor_stdio(cmd))
    print(formatear_reporte(args.modulo, hallazgos))
    return 0 if not any(h.severidad in ("ALTA", "MEDIA") for h in hallazgos) else 1


if __name__ == "__main__":
    raise SystemExit(main())
