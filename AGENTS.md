# AGENTS.md — ChacraSmart Majes (Reglas para Asistentes y Agentes de Código)

## 1. Contexto del Proyecto
- **Sistema:** ChacraSmart Majes (Caso 9 — Grupo 04), gestión de riego tecnificado por parcelas y sectores en el valle de Majes.
- **Arquitectura:** Monolito modular en Python 3.12 (ADR-001) con patrones GoF (ADR-005), aislamiento de capas verificado por `import-linter` (`FF-01`, `FF-02`) y principio de **apagado seguro en campo (QA-01 / ADR-003)**: ninguna válvula supera los **60 minutos** por turno ni queda abierta sin supervisión.
- **Módulos principales:**
  - `src/valvulas_riego/dominio.py`, `estados.py`, `politicas.py`, `actuadores.py`, `comandos.py`, `eventos.py`, `servicio.py`
  - `src/valvulas_riego/operaciones_campo.py` (`iniciar_riego_en_turno`, `registrar_lectura_humedad`, `procesar_latido_controlador`)
  - `agentes/` (Lab 10) y `agentes/mcp/` (Lab 11, servidor MCP `chacrasmart_mcp.py`)
- **Especificaciones:** Antes de escribir código para una historia nueva, lee obligatoriamente `specs/<hu>/spec.md`, `specs/<hu>/plan.md` y `specs/<hu>/tasks.md`.

## 2. Forma de Trabajo Obligatoria (SDD + TDD)
1. **Una tarea de `tasks.md` a la vez:** nunca mezcles diseño, pruebas e implementación en un único cambio masivo.
2. **TDD estricto (Rojo -> Verde -> Refactor):**
   - Primero escribe las pruebas de todos los criterios de aceptación (incluidos los casos borde y de seguridad) y verifica que **FALLAN**.
   - Luego escribe el código mínimo necesario para que las pruebas pasen.
3. **Reutilización obligatoria:** reutiliza las reglas existentes del proyecto (`PoliticaGoteo`, `iniciar_riego_en_turno`, `registrar_lectura_humedad`) antes de crear funciones duplicadas.
4. **Explicabilidad:** al terminar cada tarea, entrega un resumen con: archivos modificados, justificación técnica, salida de las compuertas y cualquier duda para el revisor humano. Lo que el equipo no puede explicar, **no se fusiona**.

## 3. Compuertas de Calidad Obligatorias (8/8 en verde)
Ejecuta siempre antes de hacer commit o abrir un Pull Request:
```bash
python calidad/verificar.py <modulo> --tests <archivo_de_pruebas>
```
Las 8 compuertas verifican:
1. Lista blanca de dependencias (`calidad/dependencias_aprobadas.txt`, bloquea paquetes inexistentes / *slopsquatting* y `subprocess`).
2. Pruebas unitarias (`pytest`).
3. Cobertura de líneas y ramas (`>= 85 %` con `pytest-cov --cov-branch`).
4. Estilo y errores estáticos (`ruff check`).
5. Seguridad estática (`bandit`).
6. Complejidad ciclomática (`radon cc`, máximo rango **B**, `CC <= 10`).
7. Detección de secretos y PII codificados en duro.
8. Contratos arquitectónicos `FF-01` y `FF-02` (`lint-imports`).

## 4. Prohibiciones Estrictas
- **Prohibido** agregar dependencias fuera de `calidad/dependencias_aprobadas.txt` sin aprobación explícita del equipo.
- **Prohibido** modificar pruebas existentes para forzar que el código pase.
- **Prohibido** usar `subprocess` con `shell=True`, `eval`, `exec`, `os.system` o `pickle` sobre entradas externas.
- **Prohibido** pegar claves API, tokens, contraseñas o datos personales reales (DNI, teléfonos reales) en código, pruebas, commits o prompts.
- **Prohibido** exponer el accionamiento directo de válvulas físicas desde módulos no autorizados o sin tope seguro de 60 minutos (QA-01).
