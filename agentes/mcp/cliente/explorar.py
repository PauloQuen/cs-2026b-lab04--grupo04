#!/usr/bin/env python3
"""
Cliente explorador MCP por transporte stdio (Paso 3, E2).
Descubre el catálogo completo (herramientas, recursos, plantillas y prompts)
y ejecuta llamadas reales válidas e inválidas para verificar el servidor.
"""
from __future__ import annotations

import asyncio
import json
import pathlib
import sys

from mcp import Client, StdioServerParameters

RAIZ = pathlib.Path(__file__).resolve().parent.parent.parent.parent
SERVIDOR = RAIZ / "agentes" / "mcp" / "servidor_mcp" / "chacrasmart_mcp.py"


async def explorar() -> None:
    params = StdioServerParameters(command=sys.executable, args=[str(SERVIDOR)])
    async with Client(params) as c:
        print(f"Servidor: {c.server_info.name if c.server_info else 'chacrasmart'} | protocolo {c.protocol_version}\n")

        print("HERRAMIENTAS (las elige el modelo):")
        tools_res = await c.list_tools()
        for t in tools_res.tools:
            props = ", ".join(t.input_schema.get("properties", {}).keys())
            modo = "solo lectura" if (t.annotations and t.annotations.read_only_hint) else "ESCRITURA"
            print(f"  - {t.name}({props})  [{modo}]")

        print("\nRECURSOS (los elige la aplicación):")
        res_list = await c.list_resources()
        for r in res_list.resources:
            print(f"  - {r.uri}  {r.title or r.name}")
        tpl_list = await c.list_resource_templates()
        for rt in tpl_list.resource_templates:
            print(f"  - {rt.uri_template}  {rt.title or rt.name} (plantilla)")

        print("\nPROMPTS (los elige el usuario):")
        pr_list = await c.list_prompts()
        for p in pr_list.prompts:
            args = ", ".join(a.name for a in (p.arguments or []))
            print(f"  - {p.name}({args})")

        print("\nPRUEBAS DE USO:")
        r1 = await c.call_tool("humedad_parcela", {"parcela_id": "PARC-01"})
        print("  humedad_parcela(PARC-01) ->", json.dumps(r1.structured_content, ensure_ascii=False))

        r2 = await c.call_tool("turnos_riego", {"sector": "NO_EXISTE"})
        txt_err = " ".join(getattr(x, "text", "") for x in r2.content)
        print(f"  turnos_riego(NO_EXISTE) -> is_error = {r2.is_error} | {txt_err}")

        r3 = await c.read_resource("chacrasmart://adr/003")
        primera_linea = (getattr(r3.contents[0], "text", "").splitlines() or [""])[0]
        print(f"  read_resource(adr/003) -> {primera_linea}")

        r4 = await c.get_prompt("plan_semanal", {"sector": "EL_PEDREGAL", "cultivo": "Palto Hass"})
        p_txt = getattr(r4.messages[0].content, "text", "")[:95].replace("\n", " ")
        print(f"  get_prompt(plan_semanal) -> {p_txt} ...")


if __name__ == "__main__":
    asyncio.run(explorar())
