# Plan Técnico · HU-12 — Proponer Turno de Riego Semanal

1. **Ubicación del módulo:** `src/valvulas_riego/planificador_turnos.py`, dentro del paquete `src.valvulas_riego` respetando los contratos de arquitectura `FF-01` y `FF-02` (`import-linter`, sin importar `actuadores` ni `externos`).
2. **Reutilización obligatoria de dominio (cero duplicación):**
   - Validar lecturas de humedad mediante `registrar_lectura_humedad` de `src/valvulas_riego/operaciones_campo.py`.
   - Validar propiedad del agricultor mediante `iniciar_riego_en_turno` de `src/valvulas_riego/operaciones_campo.py`.
   - Calcular la duración recomendada por goteo reutilizando `PoliticaGoteo` de `src/valvulas_riego/politicas.py`, acotando el resultado a `1..60` minutos (QA-01 / ADR-003).
3. **Resolución de conflictos sin superposición:**
   - Representar turnos y solicitudes con `dataclass(frozen=True)` (`SolicitudRiego`, `TurnoPropuesto`).
   - Ordenar solicitudes por `(sector, fecha, humedad_pct ASC, parcela_id)` para priorizar parcelas en estrés hídrico.
   - Mantener una agenda por `(sector, fecha)` inicializada con los turnos ya comprometidos y verificar solapamiento de intervalos `[inicio_min, fin_min)`. Si hay colisión, avanzar `inicio_min` hasta el fin del intervalo conflictivo, marcando `reprogramado=True`. Si excede el horario operativo (`19:00` = 1140 min), lanzar `ValueError`.
4. **Exportación CSV segura:**
   - Usar únicamente biblioteca estándar (`csv`, `io`, `dataclasses`, `datetime`, `typing`): **cero dependencias externas nuevas**.
   - Delimitador `;`, cabecera `sector;fecha;inicio;fin;parcela_id;agricultor_id;agricultor_nombre;duracion_min;reprogramado`.
   - Sanear todas las celdas de texto que inicien con `=`, `+`, `-`, `@` anteponiendo `'` (OWASP CSV Injection).
5. **Calidad:** cobertura de líneas y ramas >= 85 %, complejidad ciclomática máxima B (`CC <= 10`), 0 hallazgos en `ruff` y `bandit`, y `FF-01`/`FF-02` `KEPT`.
