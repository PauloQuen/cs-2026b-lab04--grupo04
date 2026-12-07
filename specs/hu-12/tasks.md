# Tareas · HU-12 — Proponer Turno de Riego Semanal

- [x] **T1 — Pruebas de aceptación en rojo (TDD):** Crear `tests/test_hu12_turnos.py` con 10 pruebas que cubran los 6 escenarios de `spec.md` (prioridad por humedad, detección y reprogramación sin superposición entre usuarios, validación de dueño, tope QA-01 <= 60 min, saneamiento CSV injection y rango de fechas inválido) usando `MODULO` configurable. Verificar que fallan antes de implementar código.
- [x] **T2 — Planificador de turnos sin superposición:** Implementar `SolicitudRiego`, `TurnoPropuesto` y `proponer_turnos_semanales()` en `src/valvulas_riego/planificador_turnos.py` reutilizando `registrar_lectura_humedad`, `iniciar_riego_en_turno` y `PoliticaGoteo`. Verificar con `pytest`.
- [x] **T3 — Exportación CSV segura y compuertas 8/8:** Implementar `_celda_segura()` y `exportar_plan_semanal_csv()`, actualizar `.github/workflows/calidad.yml` y pasar las 8/8 compuertas de `calidad/verificar.py`.
- [x] **T4 — Registro de sesión asistida y revisión cruzada:** Documentar prompts, respuestas y decisiones en `docs/lab12/sesion-ia.md` y realizar la revisión comparada IA vs humano en `docs/lab12/revision-pr.md`.
