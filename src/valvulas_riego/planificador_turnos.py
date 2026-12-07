"""Planificador semanal de turnos de riego sin superposición entre usuarios (HU-12, Lab 12)."""
from __future__ import annotations

import csv
import io
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from typing import Dict, List, Sequence, Tuple

from src.valvulas_riego.operaciones_campo import iniciar_riego_en_turno, registrar_lectura_humedad
from src.valvulas_riego.politicas import PoliticaGoteo

VENTANA_INICIO_MIN = 5 * 60   # 05:00
VENTANA_FIN_MIN = 19 * 60     # 19:00
TOPE_QA01_MIN = 60
PREFIJOS_FORMULA_CSV = ("=", "+", "-", "@")


@dataclass(frozen=True)
class SolicitudRiego:
    parcela_id: str
    sector: str
    propietario_id: str
    solicitante_id: str
    agricultor_nombre: str
    fecha: date
    hora_preferida: str
    humedad_pct: float
    duracion_base_min: int = 30


@dataclass(frozen=True)
class TurnoPropuesto:
    sector: str
    fecha: date
    inicio: str
    fin: str
    parcela_id: str
    agricultor_id: str
    agricultor_nombre: str
    duracion_min: int
    reprogramado: bool


def _a_minutos(hora_hhmm: str) -> int:
    horas, minutos = hora_hhmm.split(":")
    return int(horas) * 60 + int(minutos)


def _a_hora(total_min: int) -> str:
    return f"{total_min // 60:02d}:{total_min % 60:02d}"


def _buscar_hueco_libre(
    ocupados: List[Tuple[int, int]],
    preferido: int,
    duracion: int,
) -> Tuple[int, bool]:
    inicio = max(preferido, VENTANA_INICIO_MIN)
    reprogramado = inicio != preferido
    for oc_ini, oc_fin in sorted(ocupados):
        if inicio + duracion <= oc_ini:
            break
        if inicio < oc_fin:
            inicio = oc_fin
            reprogramado = True
    if inicio + duracion > VENTANA_FIN_MIN:
        raise ValueError(
            f"El turno de {duracion} min excede la ventana operativa diaria (05:00-19:00)."
        )
    return inicio, reprogramado


def proponer_turnos_semanales(
    solicitudes: Sequence[SolicitudRiego],
    turnos_existentes: Sequence[TurnoPropuesto],
    fecha_inicio: date,
    fecha_fin: date,
) -> List[TurnoPropuesto]:
    """Propone turnos semanales por sector priorizando menor humedad y evitando superposiciones."""
    if fecha_inicio > fecha_fin:
        raise ValueError("La fecha de inicio debe ser anterior o igual a la fecha de fin.")

    agenda: Dict[Tuple[str, date], List[Tuple[int, int]]] = defaultdict(list)
    for t in turnos_existentes:
        agenda[(t.sector, t.fecha)].append((_a_minutos(t.inicio), _a_minutos(t.fin)))

    en_rango = [s for s in solicitudes if fecha_inicio <= s.fecha <= fecha_fin]
    ordenadas = sorted(en_rango, key=lambda s: (s.sector, s.fecha, s.humedad_pct, s.parcela_id))

    politica = PoliticaGoteo()
    propuestos: List[TurnoPropuesto] = []

    for sol in ordenadas:
        iniciar_riego_en_turno(sol.propietario_id, sol.solicitante_id, sol.propietario_id, 1.0)
        lectura = registrar_lectura_humedad(sol.parcela_id, sol.humedad_pct)
        duracion = min(politica.calcular_duracion(sol.duracion_base_min, lectura["humedad_pct"]), TOPE_QA01_MIN)

        clave = (sol.sector, sol.fecha)
        inicio_min, reprogramado = _buscar_hueco_libre(agenda[clave], _a_minutos(sol.hora_preferida), duracion)
        fin_min = inicio_min + duracion
        agenda[clave].append((inicio_min, fin_min))

        propuestos.append(
            TurnoPropuesto(
                sector=sol.sector,
                fecha=sol.fecha,
                inicio=_a_hora(inicio_min),
                fin=_a_hora(fin_min),
                parcela_id=sol.parcela_id,
                agricultor_id=sol.solicitante_id,
                agricultor_nombre=sol.agricultor_nombre,
                duracion_min=duracion,
                reprogramado=reprogramado,
            )
        )
    return propuestos


def _celda_segura(texto: str) -> str:
    """Protege contra inyección de fórmulas en Excel/Calc (OWASP CSV Injection)."""
    return "'" + texto if texto.startswith(PREFIJOS_FORMULA_CSV) else texto


def exportar_plan_semanal_csv(turnos: Sequence[TurnoPropuesto]) -> str:
    """Exporta los turnos propuestos a CSV UTF-8 con BOM y delimitador ';' seguro."""
    salida = io.StringIO()
    escritor = csv.writer(salida, delimiter=";", lineterminator="\n")
    escritor.writerow([
        "sector", "fecha", "inicio", "fin", "parcela_id",
        "agricultor_id", "agricultor_nombre", "duracion_min", "reprogramado",
    ])
    for t in turnos:
        escritor.writerow([
            _celda_segura(t.sector),
            t.fecha.isoformat(),
            t.inicio,
            t.fin,
            _celda_segura(t.parcela_id),
            _celda_segura(t.agricultor_id),
            _celda_segura(t.agricultor_nombre),
            str(t.duracion_min),
            "SI" if t.reprogramado else "NO",
        ])
    return "\ufeff" + salida.getvalue()
