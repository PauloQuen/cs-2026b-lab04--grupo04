"""Proxy transparente stdio (espía JSON-RPC) para capturar tráfico MCP real en JSONL (E4/E6)."""
from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys
import threading
import time
from typing import IO


def _registrar(lock: threading.Lock, archivo: IO[str], t0: float, direccion: str, linea: bytes) -> None:
    texto = linea.decode("utf-8", errors="replace").strip()
    if not texto:
        return
    try:
        payload = json.loads(texto)
    except json.JSONDecodeError:
        payload = {"raw": texto}
    registro = {
        "t_ms": round((time.perf_counter() - t0) * 1000, 3),
        "dir": direccion,
        "bytes": len(linea),
        "msg": payload,
    }
    with lock:
        archivo.write(json.dumps(registro, ensure_ascii=False) + "\n")
        archivo.flush()


def main() -> int:
    parser = argparse.ArgumentParser(description="Proxy espía stdio para servidores MCP.")
    parser.add_argument(
        "--salida",
        default="agentes/mcp/trazas/mcp_trafico.jsonl",
        help="Ruta del archivo JSONL donde se registra cada mensaje JSON-RPC.",
    )
    parser.add_argument(
        "comando",
        nargs=argparse.REMAINDER,
        help="Comando del servidor MCP (precedido opcionalmente por '--').",
    )
    args = parser.parse_args()
    cmd = list(args.comando)
    if cmd and cmd[0] == "--":
        cmd = cmd[1:]
    if not cmd:
        cmd = [sys.executable, "-m", "agentes.mcp.servidor_mcp.chacrasmart_mcp"]

    salida_path = pathlib.Path(args.salida)
    salida_path.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    lock = threading.Lock()

    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=sys.stderr,
        bufsize=0,
    )
    assert proc.stdin is not None and proc.stdout is not None

    with salida_path.open("w", encoding="utf-8") as log_file:

        def reenviar(origen: IO[bytes], destino: IO[bytes], direccion: str, cerrar_destino: bool = False) -> None:
            try:
                while True:
                    linea = origen.readline()
                    if not linea:
                        break
                    _registrar(lock, log_file, t0, direccion, linea)
                    destino.write(linea)
                    destino.flush()
            except (BrokenPipeError, OSError):
                pass
            finally:
                if cerrar_destino:
                    try:
                        destino.close()
                    except OSError:
                        pass

        hilo_c2s = threading.Thread(
            target=reenviar,
            args=(sys.stdin.buffer, proc.stdin, "C->S", True),
            daemon=True,
        )
        hilo_s2c = threading.Thread(
            target=reenviar,
            args=(proc.stdout, sys.stdout.buffer, "S->C", False),
            daemon=True,
        )
        hilo_c2s.start()
        hilo_s2c.start()
        hilo_s2c.join()
        proc.wait()
        hilo_c2s.join(timeout=1.0)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
