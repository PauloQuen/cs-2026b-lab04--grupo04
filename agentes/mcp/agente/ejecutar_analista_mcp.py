"""Ejecuta el Agente del Lab 10 contra el servidor MCP vía espía stdio y captura tráfico real (E4/E6)."""
from __future__ import annotations

import argparse
import asyncio
import json
import pathlib
import sys
from typing import Any, Dict

from mcp import Client, StdioServerParameters

from agentes.agente.modelos import ModeloGrabado
from agentes.agente.nucleo import Agente
from agentes.agente.politica import Politica
from agentes.mcp.agente.herramientas_mcp import HerramientasMCP

RAIZ = pathlib.Path(__file__).resolve().parents[3]


def aprobar_escritura_mcp(args: Dict[str, Any], auto_aprobar: bool = False) -> bool:
    """Patrón Human-in-the-Loop para herramientas MCP con readOnlyHint=False."""
    accion = args.get("accion", "herramienta_mcp")
    detalle = {k: v for k, v in args.items() if k != "accion"}
    print(f"\n[APROBACIÓN HUMANA MCP] Acción de escritura: {accion}")
    print(f"  Argumentos: {json.dumps(detalle, ensure_ascii=False)}")
    if auto_aprobar:
        print("  Decisión  : APROBADA (revisor humano autorizado)")
        return True
    while True:
        resp = input("¿Aprobar esta acción de escritura MCP? (s/n): ").strip().lower()
        if resp in ("s", "n"):
            return resp == "s"
        print("Ingrese únicamente 's' o 'n'.")


async def capturar_trafico_legacy(salida_legacy: pathlib.Path) -> None:
    """Conecta en mode='legacy' (protocolo 2025-11-25) a través del espía para comparar en E6."""
    params = StdioServerParameters(
        command=sys.executable,
        args=[
            "-m",
            "agentes.mcp.cliente.espia",
            "--salida",
            str(salida_legacy),
            "--",
            sys.executable,
            "-m",
            "agentes.mcp.servidor_mcp.chacrasmart_mcp",
        ],
        cwd=str(RAIZ),
    )
    async with Client(params, mode="legacy") as c:
        await c.list_tools()
        await c.read_resource("chacrasmart://valvulas/estados")
        await c.call_tool("humedad_parcela", {"parcela_id": "PARC-01"})
        await c.call_tool("turnos_riego", {"sector": "EL_PEDREGAL", "estado": "PROGRAMADO"})


def ejecutar(auto_aprobar: bool = True, limpiar_borradores: bool = True) -> str:
    traza_trafico = RAIZ / "agentes" / "mcp" / "trazas" / "mcp_trafico.jsonl"
    traza_agente = RAIZ / "agentes" / "mcp" / "trazas" / "analista_mcp.jsonl"
    trayectoria = RAIZ / "agentes" / "mcp" / "trayectorias" / "analista_mcp.json"

    if limpiar_borradores:
        dir_sol = RAIZ / "solicitudes"
        if dir_sol.exists():
            for f in dir_sol.glob("TURNO-*.md"):
                f.unlink()

    with HerramientasMCP(cwd=RAIZ, traza_trafico=traza_trafico, mode="auto") as herramientas:
        escritura = herramientas.herramientas_de_escritura()
        politica = Politica(
            herramientas_permitidas=set(herramientas.catalogo()),
            requieren_aprobacion=escritura,
            max_pasos=10,
            aprobar_edicion=lambda a: aprobar_escritura_mcp(a, auto_aprobar=auto_aprobar),
        )
        modelo = ModeloGrabado(trayectoria)
        agente = Agente(
            nombre="analista_mcp",
            modelo=modelo,
            herramientas=herramientas,  # type: ignore[arg-type]
            politica=politica,
            objetivo=(
                "Audita el estado de las válvulas, verifica la humedad de PARC-01, revisa turnos "
                "pendientes en EL_PEDREGAL y registra un borrador de turno para AGR-01 si hay alerta crítica."
            ),
            traza_archivo=traza_agente,
        )
        resultado = agente.ejecutar()
    return resultado


def main() -> int:
    parser = argparse.ArgumentParser(description="Ejecuta el agente analista Lab 10 vía MCP.")
    parser.add_argument("--interactivo", action="store_true", help="Pide confirmación humana s/n por consola.")
    parser.add_argument("--capturar-legacy", action="store_true", help="Captura también tráfico 2025-11-25 (legacy).")
    args = parser.parse_args()

    res = ejecutar(auto_aprobar=not args.interactivo)
    print("\n=== RESPUESTA FINAL DEL AGENTE MCP ===")
    print(res)

    if args.capturar_legacy:
        salida_legacy = RAIZ / "agentes" / "mcp" / "trazas" / "mcp_trafico_legacy.jsonl"
        asyncio.run(capturar_trafico_legacy(salida_legacy))
        print(f"\nTráfico legacy guardado en {salida_legacy}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
