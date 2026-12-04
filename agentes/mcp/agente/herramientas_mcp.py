"""Adaptador (Patrón Adapter) que conecta el Agente del Lab 10 a un servidor MCP por stdio (E4)."""
from __future__ import annotations

import asyncio
import concurrent.futures
import json
import pathlib
import sys
import threading
from typing import Any, Callable, Dict, List, Optional, Set

from mcp import Client, StdioServerParameters
from mcp.types import TextContent


class HerramientasMCP:
    """Adapter síncrono sobre mcp.Client para que agentes.agente.nucleo.Agente use herramientas MCP."""

    def __init__(
        self,
        comando: Optional[List[str]] = None,
        cwd: Optional[str | pathlib.Path] = None,
        traza_trafico: Optional[str | pathlib.Path] = None,
        mode: str = "auto",
    ) -> None:
        self.cwd = str(cwd or pathlib.Path.cwd())
        self.mode = mode
        cmd_servidor = comando or [sys.executable, "-m", "agentes.mcp.servidor_mcp.chacrasmart_mcp"]
        if traza_trafico:
            self._command = sys.executable
            self._args = [
                "-m",
                "agentes.mcp.cliente.espia",
                "--salida",
                str(traza_trafico),
                "--",
                *cmd_servidor,
            ]
        else:
            self._command = cmd_servidor[0]
            self._args = cmd_servidor[1:]

        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._loop.run_forever, daemon=True)
        self._thread.start()

        self._client: Optional[Client] = None
        self._herramientas: Dict[str, Any] = {}
        self._escritura: Set[str] = set()
        self._cerrado = False

        self._run(self._conectar())

    def _run(self, coro: Any) -> Any:
        fut: concurrent.futures.Future[Any] = asyncio.run_coroutine_threadsafe(coro, self._loop)
        return fut.result(timeout=30)

    async def _conectar(self) -> None:
        params = StdioServerParameters(command=self._command, args=self._args, cwd=self.cwd)
        self._client = Client(params, mode=self.mode)  # type: ignore[arg-type]
        await self._client.__aenter__()
        tools_res = await self._client.list_tools()
        for t in tools_res.tools:
            self._herramientas[t.name] = t
            ro = bool(t.annotations and t.annotations.read_only_hint is True)
            if not ro:
                self._escritura.add(t.name)

    def catalogo(self) -> List[str]:
        """Devuelve los nombres de las herramientas descubiertas + helper de lectura de recursos."""
        return [*sorted(self._herramientas.keys()), "leer_recurso"]

    def herramientas_de_escritura(self) -> Set[str]:
        """Identifica automáticamente herramientas con readOnlyHint != True para aprobación humana."""
        return set(self._escritura)

    def leer_recurso(self, uri: str) -> str:
        """Lee un recurso MCP (estático o plantilla) mediante resources/read."""
        async def _op() -> str:
            assert self._client is not None
            res = await self._client.read_resource(uri)
            partes = [getattr(c, "text", str(c)) for c in res.contents]
            return "\n".join(partes)

        return str(self._run(_op()))

    def __getattr__(self, nombre: str) -> Callable[..., str]:
        if nombre not in self._herramientas:
            raise AttributeError(f"Herramienta MCP no registrada en el catálogo: {nombre}")

        def _invocar(**kwargs: Any) -> str:
            async def _op() -> str:
                assert self._client is not None
                res = await self._client.call_tool(nombre, kwargs)
                textos = [c.text for c in res.content if isinstance(c, TextContent)]
                cuerpo = "\n".join(textos)
                if res.is_error:
                    return f"ERROR: {cuerpo}"
                if res.structured_content is not None:
                    return json.dumps(res.structured_content, ensure_ascii=False)
                return cuerpo

            return str(self._run(_op()))

        return _invocar

    def cerrar(self) -> None:
        if self._cerrado:
            return
        self._cerrado = True
        if self._client is not None:
            try:
                self._run(self._client.__aexit__(None, None, None))
            except Exception:
                pass
        self._loop.call_soon_threadsafe(self._loop.stop)
        self._thread.join(timeout=3)
        self._loop.close()

    def __enter__(self) -> "HerramientasMCP":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.cerrar()
