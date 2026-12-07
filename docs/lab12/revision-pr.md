# Revisión Comparada de Pull Request: IA vs. Revisión Humana (E4)

**Historia:** HU-12 (`src/valvulas_riego/planificador_turnos.py` + `tests/test_hu12_turnos.py`)
**Autor de implementación:** Quenta Ahumada Paulo Estefano (con asistencia IA modo agente)
**Revisor humano:** Callo Ccagiavilca Kevin Joel (usando `calidad/revision_pr.md`)
**Revisor automático:** Revisión asistida de código IA sobre el diff completo del PR

---

## 1. Comparación de hallazgos: Revisión IA vs. Revisión Humana

| # | Hallazgo observado en el diff | ¿Detectado por IA? | ¿Detectado por Humano? | Clasificación y acción tomada |
|---|---|---|---|---|
| **H1** | Orden de importaciones `csv`/`io` mezclado con `from ... import` (`Ruff I001`). | **Sí** | Sí | **Coincidencia verdadera:** se reordenaron los imports según PEP 8 / Ruff antes del merge. |
| **H2** | Umbrales asumidos en T1 (`< 20 %`) no coincidían con `PoliticaGoteo` real (`< 12.0 %` y `> 25.0 %`). | No (la IA asumió `< 20 %`) | **Sí** | **Solo humano + TDD:** se mantuvo intacta `PoliticaGoteo` (cero duplicación) y se calibraron las entradas de prueba a `10.5 %` y `20.0 %`. |
| **H3** | Verificar que `exportar_plan_semanal_csv` también sanee `sector`, `parcela_id` y `agricultor_id`, no solo `agricultor_nombre`. | **Sí** | **Sí** | **Coincidencia verdadera:** se aplicó `_celda_segura()` a todos los campos textuales exportados. |
| **H4** | Sugerencia de añadir `@functools.lru_cache` sobre `proponer_turnos_semanales(solicitudes, turnos_existentes, ...)`. | **Sí (Falso positivo)** | **Rechazado por humano** | **Falso positivo de la IA:** `solicitudes` y `turnos_existentes` son secuencias/listas no *hashables*; `@lru_cache` habría lanzado `TypeError: unhashable type: 'list'` en producción. |
| **H5** | Comprobar que `planificador_turnos.py` no importe `actuadores` ni viole `FF-01`/`FF-02` del Lab 08. | No | **Sí** | **Solo humano + compuerta #8:** validado automáticamente con `lint-imports` (`Contracts: 2 kept, 0 broken`). |

---

## 2. Lista de verificación `calidad/revision_pr.md` completada antes del merge

- [x] El cambio implementa **solo** la tarea pedida en `tasks.md` y cumple los 6 escenarios Gherkin de `spec.md`.
- [x] Las pruebas se escribieron antes (`1ec445b`, 13 failed en rojo) y ninguna prueba existente fue modificada.
- [x] Reutiliza `iniciar_riego_en_turno`, `registrar_lectura_humedad` y `PoliticaGoteo` sin duplicar lógica.
- [x] Ninguna dependencia nueva fuera de `calidad/dependencias_aprobadas.txt` (8 imports aprobados).
- [x] Sin `shell=True`, `eval`, `exec`, `pickle`, SQL dinámico ni secretos/PII reales.
- [x] Cumple QA-01 / ADR-003 (tope `<= 60 min` y cero superposiciones entre usuarios).
- [x] Ambos integrantes explicaron cada función (`_buscar_hueco_libre`, `proponer_turnos_semanales`, `_celda_segura`).
- [x] **8/8 compuertas en verde** en CI (`.github/workflows/calidad.yml`).
- [x] Commits trazables con línea explícita `Asistencia-IA: Antigravity (modo agente, revisado por Grupo 04)`.
