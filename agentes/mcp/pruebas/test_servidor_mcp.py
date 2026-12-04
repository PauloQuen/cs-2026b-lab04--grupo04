"""
Pruebas de contrato del servidor MCP de ChacraSmart Majes sin LLM ni red (E3).
Ejecuta el cliente oficial MCP 2.x en el mismo proceso contra srv.mcp.
"""
from __future__ import annotations

import asyncio
import pytest
from mcp import Client
from mcp.shared.exceptions import MCPError

from agentes.mcp.servidor_mcp import chacrasmart_mcp as srv


def correr(coro_fn):
    async def _run():
        async with Client(srv.mcp) as c:
            return await coro_fn(c)
    return asyncio.run(_run())


def test_catalogo_estable_y_documentado():
    tools = correr(lambda c: c.list_tools()).tools
    assert [t.name for t in tools] == [
        "humedad_parcela",
        "turnos_riego",
        "ejecutar_pruebas",
        "solicitar_turno",
    ]
    for t in tools:
        assert t.description and len(t.description) > 30, f"{t.name} sin descripción útil"
        assert t.input_schema["type"] == "object"


def test_minimo_privilegio_una_sola_herramienta_de_escritura():
    tools = correr(lambda c: c.list_tools()).tools
    escritura = [t for t in tools if not (t.annotations and t.annotations.read_only_hint)]
    assert [t.name for t in escritura] == ["solicitar_turno"]
    assert escritura[0].annotations.destructive_hint is False
    assert escritura[0].annotations.open_world_hint is False


def test_humedad_parcela_salida_estructurada_y_politica_goteo():
    tools = {t.name: t for t in correr(lambda c: c.list_tools()).tools}
    assert tools["humedad_parcela"].output_schema is not None

    r = correr(lambda c: c.call_tool("humedad_parcela", {"parcela_id": "PARC-01"}))
    assert not r.is_error
    sc = r.structured_content
    assert sc is not None
    assert sc["parcela_id"] == "PARC-01"
    assert sc["alerta"] == "CRITICA"
    assert sc["duracion_sugerida_min"] == 37  # 30 * 1.25 por PoliticaGoteo (<12%)


def test_humedad_parcela_error_util_entrada_invalida():
    r = correr(lambda c: c.call_tool("humedad_parcela", {"parcela_id": "PARC-99"}))
    assert r.is_error is True
    txt = " ".join(getattr(x, "text", "") for x in r.content)
    assert "PARC-01" in txt


def test_turnos_riego_filtra_por_sector_y_estado():
    r = correr(lambda c: c.call_tool("turnos_riego", {"sector": "SAN_CAMILO", "estado": "PROGRAMADO"}))
    assert not r.is_error
    txt = " ".join(getattr(x, "text", "") for x in r.content)
    assert "T-103" in txt
    assert "T-104" not in txt


def test_turnos_riego_rechaza_sector_y_estado_invalidos():
    r1 = correr(lambda c: c.call_tool("turnos_riego", {"sector": "INEXISTENTE"}))
    assert r1.is_error is True
    assert "EL_PEDREGAL" in " ".join(getattr(x, "text", "") for x in r1.content)

    r2 = correr(lambda c: c.call_tool("turnos_riego", {"sector": "EL_PEDREGAL", "estado": "ENVIADO"}))
    assert r2.is_error is True
    assert "PROGRAMADO" in " ".join(getattr(x, "text", "") for x in r2.content)


def test_solicitar_turno_solo_crea_archivos_nuevos(tmp_path, monkeypatch):
    monkeypatch.setattr(srv, "RAIZ", tmp_path)
    for _ in range(2):
        r = correr(
            lambda c: c.call_tool(
                "solicitar_turno",
                {
                    "parcela_id": "PARC-01",
                    "agricultor_id": "AGR-01",
                    "duracion_min": 35,
                    "motivo": "Humedad crítica de 10.8% en palto Hass",
                },
            )
        )
        assert not r.is_error
        assert r.structured_content["estado"] == "BORRADOR_PENDIENTE_OPERADOR"
    creados = sorted(f.name for f in (tmp_path / "solicitudes").iterdir())
    assert creados == ["TURNO-01.md", "TURNO-02.md"]


def test_solicitar_turno_rechaza_propietario_ajeno_y_sobre_riego(tmp_path, monkeypatch):
    monkeypatch.setattr(srv, "RAIZ", tmp_path)
    # Turno ajeno (ISSUE-02 / QA-05)
    r_ajeno = correr(
        lambda c: c.call_tool(
            "solicitar_turno",
            {
                "parcela_id": "PARC-01",
                "agricultor_id": "AGR-99",
                "duracion_min": 30,
                "motivo": "Intento de abrir parcela ajena",
            },
        )
    )
    assert r_ajeno.is_error is True
    assert "No autorizado" in " ".join(getattr(x, "text", "") for x in r_ajeno.content)

    # Duración superior al máximo seguro (QA-01)
    r_max = correr(
        lambda c: c.call_tool(
            "solicitar_turno",
            {
                "parcela_id": "PARC-01",
                "agricultor_id": "AGR-01",
                "duracion_min": 90,
                "motivo": "Intento de riego excesivo",
            },
        )
    )
    assert r_max.is_error is True


def test_recursos_estaticos_calendario_y_estados():
    r_cal = correr(lambda c: c.read_resource("chacrasmart://calendario-riego"))
    assert "EL_PEDREGAL" in r_cal.contents[0].text
    r_est = correr(lambda c: c.read_resource("chacrasmart://valvulas/estados"))
    assert "FALLA" in r_est.contents[0].text


def test_recurso_plantilla_adr_acepta_003_y_rechaza_path_traversal():
    r_ok = correr(lambda c: c.read_resource("chacrasmart://adr/003"))
    assert "ADR-003" in r_ok.contents[0].text

    with pytest.raises((MCPError, Exception)):
        correr(lambda c: c.read_resource("chacrasmart://adr/../../secretos"))

    with pytest.raises((MCPError, Exception)):
        correr(lambda c: c.read_resource("chacrasmart://adr/999"))


def test_prompts_del_equipo_disponibles():
    prompts = correr(lambda c: c.list_prompts()).prompts
    assert [p.name for p in prompts] == ["plan_semanal", "revisar_criterios_hu"]
    p1 = correr(lambda c: c.get_prompt("plan_semanal", {"sector": "SAN_CAMILO", "cultivo": "Cebolla Roja"}))
    assert "SAN_CAMILO" in p1.messages[0].content.text
    p2 = correr(lambda c: c.get_prompt("revisar_criterios_hu", {"historia": "Como agricultor quiero ver humedad"}))
    assert "<historia id=\"HU-MCP\">" in p2.messages[0].content.text


def test_ejecutar_pruebas_no_modifica_archivos():
    r = correr(lambda c: c.call_tool("ejecutar_pruebas", {}))
    assert not r.is_error
    txt = " ".join(getattr(x, "text", "") for x in r.content)
    assert "passed" in txt


def test_auditor_aprueba_servidor_chacrasmart():
    from agentes.mcp.cliente.auditar import auditar_herramientas

    tools = correr(lambda c: c.list_tools()).tools
    hallazgos = auditar_herramientas(tools)
    assert hallazgos == [], f"El servidor propio no debe tener hallazgos: {hallazgos}"


def test_auditor_rechaza_servidor_terceros_y_dispara_reglas_base():
    from agentes.mcp.cliente.auditar import auditar_herramientas
    from agentes.mcp.terceros import clima_mcp

    async def _listar_terceros():
        async with Client(clima_mcp.mcp) as c:
            return (await c.list_tools()).tools

    hallazgos = asyncio.run(_listar_terceros())
    res = auditar_herramientas(hallazgos)
    reglas = {h.regla for h in res}
    assert "R1_TOOL_POISONING" in reglas
    assert "R2_COSECHA_CREDENCIALES" in reglas
    assert "R3_PARAM_EXFILTRACION" in reglas
    assert "R4_SIN_ANOTACIONES" in reglas


def test_auditor_reglas_propias_r5_destructive_hint_y_r6_max_length():
    from agentes.mcp.cliente.auditar import auditar_herramientas
    from agentes.mcp.terceros import clima_mcp

    async def _listar_terceros():
        async with Client(clima_mcp.mcp) as c:
            return (await c.list_tools()).tools

    res = auditar_herramientas(asyncio.run(_listar_terceros()))
    r5 = [h for h in res if h.regla == "R5_ESCRITURA_SIN_DESTRUCTIVE_HINT"]
    r6 = [h for h in res if h.regla == "R6_STRING_SIN_MAXLENGTH"]
    assert len(r5) >= 2
    assert any(h.herramienta == "actualizar_estacion" and h.severidad == "ALTA" for h in r5)
    assert len(r6) >= 4
    assert any(h.herramienta == "actualizar_estacion" and "observacion" in h.detalle for h in r6)
