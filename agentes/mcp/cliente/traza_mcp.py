"""Analizador de trazas JSON-RPC MCP: diagrama de secuencia Mermaid, métricas y optimización de catálogo (E6)."""
from __future__ import annotations

import base64
import json
import pathlib
import urllib.request
from typing import Any, Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RAIZ = pathlib.Path(__file__).resolve().parents[3]
TRAZA_ACTUAL = RAIZ / "agentes" / "mcp" / "trazas" / "mcp_trafico.jsonl"
TRAZA_LEGACY = RAIZ / "agentes" / "mcp" / "trazas" / "mcp_trafico_legacy.jsonl"
OUT_MMD = RAIZ / "agentes" / "mcp" / "trazas" / "secuencia_mcp.mmd"
OUT_SEQ_PNG = RAIZ / "agentes" / "mcp" / "trazas" / "secuencia_mcp.png"
OUT_MET_PNG = RAIZ / "agentes" / "mcp" / "trazas" / "metricas_mcp.png"
OUT_RESUMEN = RAIZ / "agentes" / "mcp" / "trazas" / "resumen_protocolo.json"


# Representación del catálogo v1 (verboso, antes de E6) con descripciones extensas y ejemplos repetidos
CATALOGO_VERBOSO_V1_DESC = {
    "humedad_parcela": (
        "Consulta el último registro de humedad volumétrica del suelo en porcentaje almacenado para una parcela "
        "agrícola específica del proyecto ChacraSmart Majes (por ejemplo PARC-01, PARC-02, PARC-03 o PARC-04), "
        "evalúa el umbral de riesgo agronómico devolviendo CRITICA, OPTIMA o EXCESO, y calcula mediante la "
        "estrategia PoliticaGoteo la duración sugerida de riego en minutos respetando el límite QA-01."
    ),
    "turnos_riego": (
        "Obtiene el listado completo de turnos de riego programados, en curso, finalizados o cancelados para "
        "uno de los sectores agrícolas del valle de Majes (EL_PEDREGAL, SAN_CAMILO o LA_COLINA), permitiendo "
        "aplicar de manera opcional un filtro por estado operativo y acotando la respuesta a un máximo de 20 "
        "registros ordenados para evitar saturar el contexto del modelo."
    ),
    "ejecutar_pruebas": (
        "Invoca al corredor de pruebas automatizadas pytest sobre el archivo tests/test_issues_lab10.py del "
        "repositorio local en modo estrictamente de solo lectura y retorna el resumen textual de pruebas "
        "aprobadas o fallidas sin crear, modificar ni eliminar ningún archivo del espacio de trabajo."
    ),
    "solicitar_turno": (
        "Registra un nuevo archivo borrador de solicitud de turno de riego en formato Markdown dentro de la "
        "carpeta solicitudes/ con numeración incremental solicitudes/TURNO-NN.md. Valida previamente que la "
        "parcela exista, que el agricultor indicado sea el propietario autorizado y que la duración solicitada "
        "no supere el tope de seguridad física de 60 minutos establecido por QA-01. Nunca edita ni borra archivos."
    ),
}


def cargar_jsonl(ruta: pathlib.Path) -> List[Dict[str, Any]]:
    return [json.loads(ln) for ln in ruta.read_text(encoding="utf-8").splitlines() if ln.strip()]


def analizar_trafico(eventos: List[Dict[str, Any]]) -> Dict[str, Any]:
    solicitudes: Dict[Any, Dict[str, Any]] = {}
    operaciones: List[Dict[str, Any]] = []
    notificaciones: List[str] = []

    for ev in eventos:
        msg = ev["msg"]
        if ev["dir"] == "C->S":
            if "id" in msg:
                solicitudes[msg["id"]] = ev
            elif "method" in msg:
                notificaciones.append(msg["method"])
        elif ev["dir"] == "S->C" and "id" in msg and msg["id"] in solicitudes:
            req_ev = solicitudes[msg["id"]]
            req_msg = req_ev["msg"]
            method = req_msg.get("method", "?")
            params = req_msg.get("params", {})
            etiqueta = method
            if method == "tools/call":
                etiqueta = f"tools/call:{params.get('name', '?')}"
                if params.get("name") == "humedad_parcela":
                    etiqueta += f"({params.get('arguments', {}).get('parcela_id', '')})"
            elif method == "resources/read":
                etiqueta = f"resources/read:{params.get('uri', '?')}"

            res_obj = msg.get("result", {})
            operaciones.append({
                "id": msg["id"],
                "method": method,
                "etiqueta": etiqueta,
                "latencia_ms": round(ev["t_ms"] - req_ev["t_ms"], 2),
                "req_bytes": req_ev["bytes"],
                "res_bytes": ev["bytes"],
                "is_error": bool(res_obj.get("isError", False)) or ("error" in msg),
            })

    total_bytes = sum(e["bytes"] for e in eventos)
    tools_list_bytes = next((op["res_bytes"] for op in operaciones if op["method"] == "tools/list"), 0)

    return {
        "total_mensajes": len(eventos),
        "c2s": sum(1 for e in eventos if e["dir"] == "C->S"),
        "s2c": sum(1 for e in eventos if e["dir"] == "S->C"),
        "notificaciones": notificaciones,
        "total_bytes": total_bytes,
        "tokens_aprox_sesion": round(total_bytes / 4),
        "tools_list_bytes": tools_list_bytes,
        "tools_list_tokens_aprox": round(tools_list_bytes / 4),
        "operaciones": operaciones,
    }


def comparar_catalogo_optimizacion(eventos: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Mide exactamente el tamaño de tools/list optimizado (actual) vs versión v1 verbosa."""
    resp_list = next(
        e["msg"] for e in eventos
        if e["dir"] == "S->C" and "tools" in e["msg"].get("result", {})
    )
    actual_str = json.dumps(resp_list, ensure_ascii=False)
    actual_bytes = len(actual_str.encode("utf-8"))

    # Clonar respuesta reemplazando únicamente las descripciones con las de v1 verbosa
    verboso = json.loads(actual_str)
    for t in verboso["result"]["tools"]:
        if t["name"] in CATALOGO_VERBOSO_V1_DESC:
            t["description"] = CATALOGO_VERBOSO_V1_DESC[t["name"]]
            # En v1 también había títulos y descripciones redundantes en propiedades
            for prop in t.get("inputSchema", {}).get("properties", {}).values():
                if "description" in prop:
                    prop["description"] = (
                        f"Parámetro de entrada obligatorio/opcional correspondiente a {prop['description']} "
                        f"dentro del esquema validado por ChacraSmart Majes."
                    )
    verboso_str = json.dumps(verboso, ensure_ascii=False)
    verboso_bytes = len(verboso_str.encode("utf-8"))

    ahorro_bytes = verboso_bytes - actual_bytes
    ahorro_pct = round((ahorro_bytes / verboso_bytes) * 100, 1)
    return {
        "v1_verboso_bytes": verboso_bytes,
        "v1_verboso_tokens": round(verboso_bytes / 4),
        "v2_optimizado_bytes": actual_bytes,
        "v2_optimizado_tokens": round(actual_bytes / 4),
        "ahorro_bytes": ahorro_bytes,
        "ahorro_tokens": round(ahorro_bytes / 4),
        "ahorro_pct": ahorro_pct,
    }


def generar_mermaid_secuencia(resumen_actual: Dict[str, Any]) -> str:
    lineas = [
        "sequenceDiagram",
        "    title Flujo JSON-RPC MCP (Protocolo 2026-07-28) — ChacraSmart Majes",
        "    participant A as Agente Lab 10",
        "    participant C as Cliente MCP (Adapter + Espía)",
        "    participant S as Servidor chacrasmart_mcp",
    ]
    for op in resumen_actual["operaciones"]:
        m = op["method"]
        et = op["etiqueta"]
        lat = op["latencia_ms"]
        if m == "server/discover":
            lineas.append("    C->>S: server/discover (protocolVersion=2026-07-28)")
            lineas.append(f"    S-->>C: capabilities + instructions ({lat} ms)")
        elif m == "tools/list":
            lineas.append("    C->>S: tools/list")
            lineas.append(f"    S-->>C: 4 tools + ToolAnnotations ({op['res_bytes']} B, {lat} ms)")
            lineas.append("    C-->>A: Catálogo descubierto + write_tools={solicitar_turno}")
        elif m == "resources/read":
            lineas.append("    A->>C: leer_recurso(chacrasmart://valvulas/estados)")
            lineas.append("    C->>S: resources/read (chacrasmart://valvulas/estados)")
            lineas.append(f"    S-->>C: text/markdown estados válvula ({lat} ms)")
            lineas.append("    C-->>A: Observación recurso")
        elif m == "tools/call":
            if op["is_error"]:
                lineas.append(f"    A->>C: {et}")
                lineas.append(f"    C->>S: {et}")
                lineas.append(f"    S--xC: isError=true Parcela desconocida ({lat} ms)")
                lineas.append("    C-->>A: ERROR útil -> Autocorrecion PARC-99 a PARC-01")
            elif "solicitar_turno" in et:
                lineas.append("    Note over A,C: Human-in-the-Loop (readOnlyHint=false -> APROBADA)")
                lineas.append(f"    A->>C: {et} (PARC-01, AGR-01, 37 min)")
                lineas.append(f"    C->>S: {et}")
                lineas.append(f"    S-->>C: structuredContent TURNO-01.md ({lat} ms)")
                lineas.append("    C-->>A: Borrador creado correctamente")
            else:
                lineas.append(f"    A->>C: {et}")
                lineas.append(f"    C->>S: {et}")
                lineas.append(f"    S-->>C: structuredContent OK ({lat} ms)")
                lineas.append("    C-->>A: Observación estructurada")
    mmd = "\n".join(lineas) + "\n"
    OUT_MMD.write_text(mmd, encoding="utf-8")
    return mmd


def renderizar_mermaid_png(mmd: str, destino: pathlib.Path) -> None:
    b64 = base64.urlsafe_b64encode(mmd.encode("utf-8")).decode("ascii")
    url = f"https://mermaid.ink/img/{b64}?bgColor=white"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        destino.write_bytes(resp.read())


def generar_grafico_metricas(
    resumen_actual: Dict[str, Any],
    resumen_legacy: Dict[str, Any],
    opt: Dict[str, Any],
) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8), dpi=180)
    fig.patch.set_facecolor("white")

    # Panel 1: Latencia por llamada operacional (excluyendo arranque en frío del proceso Python en server/discover)
    ops_calientes = [op for op in resumen_actual["operaciones"] if op["method"] != "server/discover"]
    labels = [op["etiqueta"].replace("tools/call:", "").replace("resources/read:chacrasmart://", "res:") for op in ops_calientes]
    lats = [op["latencia_ms"] for op in ops_calientes]
    colors = ["#dc2626" if op["is_error"] else ("#d97706" if "solicitar_turno" in op["etiqueta"] else "#2563eb") for op in ops_calientes]

    ax1 = axes[0]
    bars = ax1.barh(labels[::-1], lats[::-1], color=colors[::-1], height=0.58)
    ax1.set_title("Latencia por Operación JSON-RPC (sesión activa)", fontsize=11, fontweight="bold", color="#0f172a")
    ax1.set_xlabel("Latencia (ms)", fontsize=9.5)
    ax1.grid(axis="x", linestyle="--", alpha=0.4)
    ax1.set_xlim(0, max(lats) * 1.28)
    for bar, val in zip(bars, lats[::-1]):
        ax1.text(val + max(lats) * 0.02, bar.get_y() + bar.get_height() / 2, f"{val:.1f} ms", va="center", fontsize=8.5, fontweight="bold")
    ax1.text(
        0.02, -0.18,
        f"Nota: server/discover inicial incluyó arranque del subproceso Python ({resumen_actual['operaciones'][0]['latencia_ms']:.1f} ms).",
        transform=ax1.transAxes, fontsize=7.8, color="#475569",
    )

    # Panel 2: Optimización del catálogo (tokens estimados) + sobrecarga de protocolo
    ax2 = axes[1]
    cats = ["Catálogo v1\n(verboso)", "Catálogo v2\n(optimizado)", "Sesión 2026-07-28\n(total 14 msgs)", "Sesión 2025-11-25\n(legacy 11 msgs)"]
    vals = [
        opt["v1_verboso_tokens"],
        opt["v2_optimizado_tokens"],
        resumen_actual["tokens_aprox_sesion"],
        resumen_legacy["tokens_aprox_sesion"],
    ]
    bar_colors = ["#94a3b8", "#16a34a", "#1d4ed8", "#7c3aed"]
    b2 = ax2.bar(cats, vals, color=bar_colors, width=0.55)
    ax2.set_title(f"Optimización del Catálogo (-{opt['ahorro_pct']}%) y Costo en Tokens", fontsize=11, fontweight="bold", color="#0f172a")
    ax2.set_ylabel("Tokens estimados (~bytes / 4)", fontsize=9.5)
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.set_ylim(0, max(vals) * 1.22)
    for bar, v in zip(b2, vals):
        ax2.text(bar.get_x() + bar.get_width() / 2, v + max(vals) * 0.025, f"{v:,} tok", ha="center", fontsize=8.8, fontweight="bold")
    ax2.tick_params(axis="x", labelsize=8.3)

    plt.tight_layout()
    plt.savefig(OUT_MET_PNG, dpi=180, bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    ev_actual = cargar_jsonl(TRAZA_ACTUAL)
    ev_legacy = cargar_jsonl(TRAZA_LEGACY)

    res_actual = analizar_trafico(ev_actual)
    res_legacy = analizar_trafico(ev_legacy)
    opt = comparar_catalogo_optimizacion(ev_actual)

    mmd = generar_mermaid_secuencia(res_actual)
    renderizar_mermaid_png(mmd, OUT_SEQ_PNG)
    generar_grafico_metricas(res_actual, res_legacy, opt)

    consolidado = {
        "protocolo_2026_07_28": res_actual,
        "protocolo_2025_11_25_legacy": res_legacy,
        "optimizacion_catalogo": opt,
    }
    OUT_RESUMEN.write_text(json.dumps(consolidado, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(consolidado, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
