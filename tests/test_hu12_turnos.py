"""Pruebas de aceptación TDD para HU-12: Proponer turno de riego semanal (Lab 12 — E3)."""
from __future__ import annotations

import csv
import importlib
import io
import os
from datetime import date

import pytest


def _cargar_modulo():
    nombre = os.environ.get("MODULO", "src.valvulas_riego.planificador_turnos")
    return importlib.import_module(nombre)


def _filas_csv(texto: str) -> list[list[str]]:
    return list(csv.reader(io.StringIO(texto.lstrip("\ufeff")), delimiter=";"))


def _solicitud(mod, **overrides):
    base = {
        "parcela_id": "PARC-01",
        "sector": "EL_PEDREGAL",
        "propietario_id": "AGR-01",
        "solicitante_id": "AGR-01",
        "agricultor_nombre": "María Quispe",
        "fecha": date(2026, 11, 24),
        "hora_preferida": "06:00",
        "humedad_pct": 10.5,
        "duracion_base_min": 30,
    }
    base.update(overrides)
    return mod.SolicitudRiego(**base)


def test_propuesta_ordena_por_urgencia_hidrica_y_usa_politica_goteo():
    mod = _cargar_modulo()
    sols = [
        _solicitud(mod, parcela_id="PARC-02", propietario_id="AGR-02", solicitante_id="AGR-02",
                   agricultor_nombre="Carlos Ramos", humedad_pct=38.0),
        _solicitud(mod, parcela_id="PARC-01", propietario_id="AGR-01", solicitante_id="AGR-01",
                   agricultor_nombre="María Quispe", humedad_pct=10.5),
    ]
    plan = mod.proponer_turnos_semanales(sols, [], date(2026, 11, 23), date(2026, 11, 29))
    assert [t.parcela_id for t in plan] == ["PARC-01", "PARC-02"]
    assert plan[0].duracion_min == 37  # PoliticaGoteo: 30 * 1.25 = 37 min cuando humedad < 12%
    assert plan[0].inicio == "06:00" and plan[0].fin == "06:37"
    assert plan[1].inicio == "06:37" and plan[1].reprogramado is True
    assert plan[1].duracion_min == 22  # PoliticaGoteo: 30 * 0.75 = 22 min cuando humedad > 25%


def test_evita_turnos_superpuestos_con_turnos_existentes_de_otro_usuario():
    mod = _cargar_modulo()
    existentes = [
        mod.TurnoPropuesto(
            sector="EL_PEDREGAL", fecha=date(2026, 11, 24),
            inicio="06:00", fin="06:40", parcela_id="PARC-01",
            agricultor_id="AGR-01", agricultor_nombre="María Quispe",
            duracion_min=40, reprogramado=False,
        )
    ]
    sol = _solicitud(
        mod, parcela_id="PARC-02", propietario_id="AGR-02", solicitante_id="AGR-02",
        agricultor_nombre="Carlos Ramos", hora_preferida="06:15", humedad_pct=20.0,
    )
    plan = mod.proponer_turnos_semanales([sol], existentes, date(2026, 11, 23), date(2026, 11, 29))
    assert len(plan) == 1
    assert plan[0].inicio == "06:40"
    assert plan[0].fin == "07:10"
    assert plan[0].reprogramado is True


def test_sectores_distintos_pueden_regar_en_la_misma_hora_sin_conflicto():
    mod = _cargar_modulo()
    sols = [
        _solicitud(mod, sector="EL_PEDREGAL", parcela_id="PARC-01", propietario_id="AGR-01", solicitante_id="AGR-01"),
        _solicitud(mod, sector="SAN_CAMILO", parcela_id="PARC-03", propietario_id="AGR-03", solicitante_id="AGR-03"),
    ]
    plan = mod.proponer_turnos_semanales(sols, [], date(2026, 11, 23), date(2026, 11, 29))
    assert all(t.inicio == "06:00" and t.reprogramado is False for t in plan)


def test_rechaza_solicitante_ajeno_reutilizando_regla_de_dominio():
    mod = _cargar_modulo()
    sol = _solicitud(mod, propietario_id="AGR-01", solicitante_id="AGR-99")
    with pytest.raises(PermissionError, match="otro agricultor"):
        mod.proponer_turnos_semanales([sol], [], date(2026, 11, 23), date(2026, 11, 29))


def test_rechaza_humedad_fuera_de_rango_fisico():
    mod = _cargar_modulo()
    sol = _solicitud(mod, humedad_pct=115.0)
    with pytest.raises(ValueError, match="rango"):
        mod.proponer_turnos_semanales([sol], [], date(2026, 11, 23), date(2026, 11, 29))


def test_tope_seguridad_qa01_maximo_60_minutos():
    mod = _cargar_modulo()
    sol = _solicitud(mod, humedad_pct=10.0, duracion_base_min=55)  # 55 * 1.25 = 68 -> tope 60
    plan = mod.proponer_turnos_semanales([sol], [], date(2026, 11, 23), date(2026, 11, 29))
    assert plan[0].duracion_min == 60


def test_rechaza_rango_de_fechas_invertido():
    mod = _cargar_modulo()
    with pytest.raises(ValueError, match="inicio"):
        mod.proponer_turnos_semanales([], [], date(2026, 11, 29), date(2026, 11, 23))


def test_ignora_solicitudes_fuera_de_la_semana_consultada():
    mod = _cargar_modulo()
    sol = _solicitud(mod, fecha=date(2026, 12, 5))
    plan = mod.proponer_turnos_semanales([sol], [], date(2026, 11, 23), date(2026, 11, 29))
    assert plan == []


def test_rechaza_cuando_excede_ventana_operativa_diaria():
    mod = _cargar_modulo()
    sol = _solicitud(mod, hora_preferida="18:45", humedad_pct=35.0, duracion_base_min=30)
    with pytest.raises(ValueError, match="ventana operativa"):
        mod.proponer_turnos_semanales([sol], [], date(2026, 11, 23), date(2026, 11, 29))


@pytest.mark.parametrize(
    "nombre_malicioso",
    ['=HYPERLINK("http://atacante.invalid")', "+51 999888777", "-1+1", "@SUMA(A1:A5)"],
)
def test_exportar_csv_protege_contra_inyeccion_de_formulas(nombre_malicioso):
    mod = _cargar_modulo()
    sol = _solicitud(mod, agricultor_nombre=nombre_malicioso, humedad_pct=35.0)
    plan = mod.proponer_turnos_semanales([sol], [], date(2026, 11, 23), date(2026, 11, 29))
    filas = _filas_csv(mod.exportar_plan_semanal_csv(plan))
    assert filas[0] == [
        "sector", "fecha", "inicio", "fin", "parcela_id",
        "agricultor_id", "agricultor_nombre", "duracion_min", "reprogramado",
    ]
    assert filas[1][6] == "'" + nombre_malicioso
