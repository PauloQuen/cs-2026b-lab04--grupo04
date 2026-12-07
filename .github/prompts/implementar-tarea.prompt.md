---
description: Implementa UNA tarea de specs/<hu>/tasks.md con TDD estricto y las 8 compuertas de calidad de ChacraSmart
---

Lee `AGENTS.md` y los archivos `specs/${input:hu}/spec.md`, `specs/${input:hu}/plan.md` y `specs/${input:hu}/tasks.md`.

Implementa **SOLO** la tarea `${input:tarea}`:
1. Si la tarea es de pruebas (T1), escríbelas en `tests/` y verifica que **FALLAN** antes de escribir código de producción.
2. Si la tarea es de código, escribe la implementación mínima reutilizando el dominio existente (`src/valvulas_riego/operaciones_campo.py` y `politicas.py`) para que las pruebas pasen.
3. Ejecuta `python -m pytest -q` y `python calidad/verificar.py <modulo> --tests <archivo_tests>`.
4. No agregues dependencias fuera de `calidad/dependencias_aprobadas.txt` ni modifiques pruebas existentes para hacerlas pasar.
5. Finaliza indicando: archivos cambiados, justificación técnica, salida literal de las 8 compuertas y dudas para el revisor humano.
