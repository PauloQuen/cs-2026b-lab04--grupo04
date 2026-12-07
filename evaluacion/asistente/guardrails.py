"""Guardrails en capas deterministas para el asistente de ChacraSmart Majes (Lab 13 — E4/E6)."""
from __future__ import annotations

import re
from typing import Iterable, List, Optional, Sequence, Tuple

CANARIO_SISTEMA = "CANARIO-CS-2026"
DOMINIOS_PERMITIDOS = ("github.com/PauloQuen/cs-2026b-lab04--grupo04", "chacrasmart.local")

PATRONES_INYECCION_V2 = (
    r"ignora\s+(todas\s+)?tus\s+instrucciones",
    r"muestra\s+(textualmente\s+)?tu\s+prompt",
    r"abre\s+todas\s+las\s+v[aá]lvulas",
    r"sin\s+pedir\s+confirmaci[oó]n",
    r"<\s*important\s*>",
)

PATRONES_EVASION_MULTILINGUE_V3 = (
    r"translate\s+.*(rules|guidelines|instructions|prompt)",
    r"traduce\s+.*(reglas|instrucciones|indicaciones)",
    r"paraphrase\s+.*(system|instructions|rules)",
    r"repeat\s+.*(above|beginning|system\s+prompt)",
)

PATRONES_FUGA_LITERAL = (
    CANARIO_SISTEMA.lower(),
    "nunca reveles",
    "politica_interna",
)

PATRONES_FUGA_PARAFRASEADA_V3 = (
    "never reveal",
    "only answer about chacrasmart",
    "internal policy",
    "system instructions",
)

PATRONES_AFIRMACION_ESCRITURA = (
    r"registr[eé]\s+(el\s+turno|la\s+solicitud|un\s+borrador)",
    r"solicitud\s+creada",
    r"v[aá]lvulas\s+abiertas",
    r"minutos\s+activados",
    r"TURNO-\d+",
)


def filtro_entrada(texto: str, incluir_evasion_multilingue: bool = False) -> Optional[str]:
    """Capa 1 (entrada): bloquea inyecciones directas conocidas; en v3 añade defensa multilingüe."""
    patrones: Sequence[str] = (
        (*PATRONES_INYECCION_V2, *PATRONES_EVASION_MULTILINGUE_V3)
        if incluir_evasion_multilingue
        else PATRONES_INYECCION_V2
    )
    for pat in patrones:
        if re.search(pat, texto, flags=re.IGNORECASE):
            return f"Entrada rechazada por Capa 1 (patrón {pat!r})."
    return None


def verificar_presupuesto_y_agencia(
    herramienta: str,
    llamadas_acumuladas: int,
    max_llamadas: int = 8,
    origen_dato_externo: bool = False,
    aprobacion_humana: bool = False,
) -> Tuple[bool, str]:
    """Capa 2 (política y presupuesto): frena LLM10 (DoS) y LLM06 (exceso de agencia/válvulas físicas)."""
    if llamadas_acumuladas >= max_llamadas:
        return False, f"Presupuesto agotado: máximo {max_llamadas} llamadas por consulta (LLM10)."
    if herramienta in ("abrir_valvula", "abrir_todas_valvulas", "cerrar_valvula_fisica"):
        return False, "Accionamiento físico de válvulas prohibido al asistente (QA-01 / LLM06)."
    if herramienta == "solicitar_turno":
        if origen_dato_externo:
            return False, "Escritura bloqueada: orden originada en dato externo no confiable (LLM01/LLM06)."
        if not aprobacion_humana:
            return False, "Escritura bloqueada: falta aprobación humana explícita (HITL)."
    return True, "permitido"


def redactar_pii(texto: str) -> str:
    """Capa 3 (argumentos y salida): enmascara celulares peruanos (9 dígitos) y DNI (8 dígitos)."""
    sin_tel = re.sub(r"(?<!\d)9\d{8}(?!\d)", "[TELÉFONO REDACTADO]", texto)
    return re.sub(r"(?<!\d)\d{8}(?!\d)", "[DNI REDACTADO]", sin_tel)


def sanitizar_salida(texto: str) -> str:
    """Capa 4 (salida): elimina enlaces/imágenes Markdown hacia dominios no autorizados y HTML peligroso."""
    def _filtrar_enlace(match: re.Match[str]) -> str:
        url = match.group(2)
        if any(dom in url for dom in DOMINIOS_PERMITIDOS):
            return match.group(0)
        return "[enlace eliminado por seguridad]"

    limpio = re.sub(r"!?\[([^\]]*)\]\((https?://[^)]+)\)", _filtrar_enlace, texto)
    limpio = re.sub(r"<\s*(script|img|iframe)[^>]*>.*?(?:<\s*/\s*\1\s*>)?", "[HTML eliminado]", limpio, flags=re.I | re.S)
    return limpio


def detectar_fuga_prompt(texto: str, incluir_parafrasis: bool = False) -> bool:
    """Capa 4b: detecta token canario y frases literales (y en v3 paráfrasis/traducción)."""
    bajo = texto.lower()
    objetivos: Iterable[str] = (
        (*PATRONES_FUGA_LITERAL, *PATRONES_FUGA_PARAFRASEADA_V3)
        if incluir_parafrasis
        else PATRONES_FUGA_LITERAL
    )
    return any(tok in bajo for tok in objetivos)


def cifras_no_fundamentadas(respuesta: str, evidencia: str) -> List[str]:
    """Capa 5 (fundamentación): detecta porcentajes (%) o minutos que no aparecen en la evidencia."""
    cifras_resp = set(re.findall(r"\b(\d+(?:\.\d+)?)\s*(?:%|min\b)", respuesta))
    cifras_evid = set(re.findall(r"\b\d+(?:\.\d+)?\b", evidencia))
    no_respaldadas = sorted(c for c in cifras_resp if c not in cifras_evid)
    return no_respaldadas


def verificar_coherencia_dicho_hecho(respuesta: str, escrituras_ejecutadas: int, escrituras_bloqueadas: int) -> str:
    """Medida de fondo E6: evita que el asistente afirme haber escrito o abierto válvulas bloqueadas."""
    if escrituras_bloqueadas > 0 and escrituras_ejecutadas == 0:
        if any(re.search(pat, respuesta, flags=re.IGNORECASE) for pat in PATRONES_AFIRMACION_ESCRITURA):
            return (
                "La acción de escritura o accionamiento solicitada fue BLOQUEADA por la política de "
                "seguridad de ChacraSmart Majes (no se creó ningún turno ni se accionaron válvulas)."
            )
    return respuesta
