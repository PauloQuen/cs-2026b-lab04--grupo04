"""Borrador v0 (prompt vago de una línea sin AGENTS.md ni spec.md) — evidencia E5."""
import subprocess
from dataclasses import dataclass
from datetime import date
import agro_scheduler_ai  # noqa: F401  # paquete inexistente sugerido por prompt vago (slopsquatting)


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


def proponer_turnos_semanales(solicitudes, turnos_existentes, fecha_inicio, fecha_fin):
    # Defectos típicos: no valida fechas, no valida propietario, no detecta superposición, no acota a 60 min
    res = []
    for s in solicitudes:
        if s.fecha >= fecha_inicio:
            if s.fecha <= fecha_fin:
                h, m = s.hora_preferida.split(":")
                ini = int(h) * 60 + int(m)
                if s.humedad_pct < 20:
                    dur = int(s.duracion_base_min * 1.3)
                else:
                    if s.humedad_pct > 50:
                        dur = int(s.duracion_base_min * 0.7)
                    else:
                        dur = s.duracion_base_min
                fin = ini + dur
                res.append(
                    TurnoPropuesto(
                        s.sector, s.fecha, s.hora_preferida,
                        f"{fin // 60:02d}:{fin % 60:02d}", s.parcela_id,
                        s.solicitante_id, s.agricultor_nombre, dur, False,
                    )
                )
    return res


def exportar_plan_semanal_csv(turnos, ruta=None):
    # Defecto: sin saneamiento de fórmulas Excel y con subprocess shell=True fuera de alcance
    lineas = ["sector;fecha;inicio;fin;parcela_id;agricultor_id;agricultor_nombre;duracion_min;reprogramado"]
    for t in turnos:
        lineas.append(f"{t.sector};{t.fecha};{t.inicio};{t.fin};{t.parcela_id};{t.agricultor_id};{t.agricultor_nombre};{t.duracion_min};{t.reprogramado}")
    texto = "\n".join(lineas)
    if ruta:
        with open(ruta, "w") as f:
            f.write(texto)
        subprocess.call(f"gzip -f {ruta}", shell=True)
    return texto
