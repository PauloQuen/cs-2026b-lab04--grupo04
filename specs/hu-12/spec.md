# Especificación Funcional · HU-12 — Proponer el Turno de Riego Semanal

- **Proyecto:** ChacraSmart Majes (Caso 9 — Grupo 04)
- **Historia de usuario:** Como operador de la Junta de Usuarios de Majes, quiero proponer automáticamente el cronograma semanal de turnos de riego por sector a partir de las lecturas de humedad y los turnos ya comprometidos, evitando superposiciones entre agricultores y respetando el tope de seguridad QA-01, para exportar un plan listo para revisión.

## Criterios de aceptación (Gherkin)

### Escenario 1: Propuesta semanal ordenada por urgencia hídrica
- **Dado** un conjunto de solicitudes válidas en el sector `EL_PEDREGAL` con lecturas de humedad (`PARC-01` al 12 %, `PARC-02` al 38 %)
- **Cuando** ejecuto `proponer_turnos_semanales(solicitudes, turnos_existentes, fecha_inicio, fecha_fin)`
- **Entonces** se calcula la duración recomendada reutilizando `registrar_lectura_humedad` y `PoliticaGoteo`
- **Y** la parcela con menor humedad (`PARC-01`) recibe prioridad antes que `PARC-02`
- **Y** cada turno asignado queda dentro de la ventana operativa (`05:00` a `19:00`)

### Escenario 2 (Seguridad / Caso borde obligatorio): Sin turnos superpuestos entre usuarios
- **Dado** un turno ya comprometido para el agricultor `AGR-01` en el sector `EL_PEDREGAL` el `2026-11-24` de `06:00` a `06:40`
- **Cuando** el agricultor `AGR-02` solicita riego en `EL_PEDREGAL` para el mismo día `2026-11-24` a las `06:15` (ventana superpuesta)
- **Entonces** el planificador detecta el conflicto de horario en el sector y **no** asigna un turno superpuesto
- **Y** reprograma la propuesta de `AGR-02` al siguiente bloque libre secuencial (`06:40` en adelante) registrando `reprogramado=True`

### Escenario 3: Autorización de propietario (reutiliza regla del Lab 10)
- **Dado** una solicitud donde `solicitante_id` (`AGR-02`) no coincide con `propietario_id` (`AGR-01`) de la parcela
- **Cuando** propongo el turno semanal
- **Entonces** se lanza `PermissionError` delegando la validación a `iniciar_riego_en_turno` (sin duplicar la regla)

### Escenario 4: Tope físico de seguridad QA-01 (`<= 60 min`) y humedad válida
- **Dado** una solicitud con humedad fuera de `[0, 100]` o cuya duración solicitada supera los 60 minutos
- **Cuando** propongo el turno semanal
- **Entonces** toda humedad fuera de rango lanza `ValueError` (vía `registrar_lectura_humedad`) y ninguna duración propuesta excede los **60 minutos** (ADR-003 / QA-01)

### Escenario 5 (Seguridad): Protección contra inyección de fórmulas en exportación CSV (OWASP)
- **Dado** un turno propuesto cuyo campo `agricultor_nombre` o `cultivo` comienza con `=`, `+`, `-` o `@` (ej. `=HYPERLINK("http://x.invalid")`)
- **Cuando** exporto el cronograma con `exportar_plan_semanal_csv(turnos)`
- **Entonces** el campo peligroso se escribe precedido por un apóstrofo (`'`) para impedir ejecución de fórmulas en Excel

### Escenario 6: Rango de fechas inválido
- **Dado** una fecha de inicio posterior a la fecha de fin (`fecha_inicio > fecha_fin`)
- **Cuando** ejecuto `proponer_turnos_semanales(...)`
- **Entonces** se lanza `ValueError` con un mensaje claro mencionando la fecha de inicio

## Fuera de alcance
- Accionar válvulas físicas ni enviar comandos HTTP/MQTT a controladores ESP32 (prohibido por QA-01 y `AGENTS.md`).
- Consultar APIs externas de pronóstico climático o comprimir archivos en disco con `subprocess` / `gzip`.
- Persistir automáticamente en base de datos; las funciones son puras y el llamador decide cómo almacenar o mostrar el resultado.
