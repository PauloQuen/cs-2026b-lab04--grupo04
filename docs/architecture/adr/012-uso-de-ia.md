# ADR-012 — Política de Uso Responsable de IA en el Desarrollo de Software

- **Estado:** Aceptado
- **Fecha:** 2026-12-07
- **Proyecto:** ChacraSmart Majes (Caso 9 — Grupo 04)
- **Autores:** Paulo Estefano Quenta Ahumada, Kevin Joel Callo Ccagiavilca
- **Relacionado con:** ADR-001 (Monolito modular), ADR-003 (QA-01 Apagado seguro), ADR-010 (Agentes), ADR-011 (Servidor MCP)

---

## 1. Contexto

El informe DORA 2025 confirma una adopción del 90 % de herramientas de IA en ingeniería de software, advirtiendo que la IA amplifica tanto las buenas prácticas como la inestabilidad de un equipo; a su vez, el estudio aleatorizado de METR (2025) y la literatura de seguridad (Pearce et al., 2022; Spracklen et al., 2025 sobre *slopsquatting*) demuestran que aceptar código generado sin especificación ni verificación introduce dependencias inventadas, vulnerabilidades (`shell=True`, CSV Injection), duplicación de reglas y pérdida de comprensión. En ChacraSmart Majes necesitamos una política explícita y auditable para utilizar asistentes de código con rigor de ingeniería.

---

## 2. Decisión

Adoptamos **Ingeniería Asistida por IA guiada por Especificación (SDD) y TDD**, gobernada por `AGENTS.md`, `CLAUDE.md`, prompts reutilizables (`.github/prompts/implementar-tarea.prompt.md`) y **8 compuertas automatizadas en CI** (`.github/workflows/calidad.yml`).

### 2.1 Herramientas permitidas y niveles de asistencia
- **Permitidas:** GitHub Copilot (plan educativo), Gemini CLI / Antigravity y Claude Code, siempre leyendo `AGENTS.md` y los archivos de `specs/<hu>/`.
- **Niveles autorizados:** autocompletado para código repetitivo, chat/planificación para borradores de especificación y modo agente estrictamente acotado a **una tarea pequeña de `tasks.md` por commit**.

### 2.2 Qué se delega y qué NO se delega a la IA
- **Se delega (con verificación obligatoria):** borradores iniciales de `spec.md`, casos de prueba TDD (siempre ejecutados en rojo), implementaciones mínimas por tarea, refactorizaciones de estilo (`ruff`) y primera pasada de revisión de PR.
- **NO se delega:** aprobación final de requisitos de seguridad física (QA-01 / ADR-003), modificación de pruebas existentes para forzar verde, incorporación de nuevas dependencias externas, decisiones arquitectónicas (ADRs) ni el *merge* final del Pull Request.

### 2.3 Compuertas obligatorias (8/8 en verde para fusionar)
Todo cambio en módulos de dominio debe pasar `python calidad/verificar.py <modulo> --tests <suite>`:
1. **Lista blanca de dependencias** (`calidad/dependencias_aprobadas.txt`, bloquea *slopsquatting* y `subprocess`).
2. **Pruebas unitarias TDD** (`pytest` sin modificar pruebas previas).
3. **Cobertura de líneas y ramas >= 85 %** (`pytest-cov --cov-branch`).
4. **Ruff** (0 hallazgos de estilo o errores estáticos).
5. **Bandit** (0 vulnerabilidades de seguridad estática).
6. **Radon** (complejidad ciclomática <= 10, rango A o B).
7. **Detección de secretos y PII** (0 credenciales codificadas).
8. **Arquitectura `import-linter`** (`FF-01` y `FF-02` `KEPT`).

### 2.4 Trazabilidad, datos, secretos, licencias y responsabilidad
- **Atribución en commits y PR:** todo commit asistido incluye la línea `Asistencia-IA: <herramienta> (<modo>, revisado por <autor>)` y la revisión cruzada se registra usando `calidad/revision_pr.md`.
- **Regla de comprensión:** ningún código se fusiona si el equipo no puede explicar cada línea.
- **Datos, secretos y licencias:** prohibido pegar claves API, tokens, DNI o teléfonos reales en prompts, código o pruebas (usar solo datos ficticios). No se incorpora código ajeno sin licencia compatible verificada.
- **Responsabilidad profesional:** la responsabilidad legal, ética y técnica de cualquier vulnerabilidad o fallo introducido por código asistido recae **íntegramente sobre el desarrollador autor del commit y el revisor humano que aprobó el PR**, nunca sobre el asistente de IA.

---

## 3. Consecuencias

### Positivas
- En la prueba empírica de HU-12, el enfoque SDD + TDD elevó la aprobación de compuertas de **3/8 (borrador v0) y 4/8 (v1)** a **8/8 (96.9 % cobertura, 13/13 pruebas, 0 Bandit, 0 Ruff)** bloqueando `agro_scheduler_ai` (*slopsquatting*) y `subprocess(..., shell=True)` (`B602 HIGH`).
- La revisión cruzada detectó un falso positivo de la IA (`@lru_cache` sobre listas no *hashables*) antes de fusionar.

### Negativas y trade-offs asumidos
- Mayor tiempo inicial de especificación (`spec.md`, `plan.md`, `tasks.md`) y ejecución de las 8 compuertas frente a programar de forma informal (*vibe coding*).
- En el mini experimento E6, el trabajo con IA redujo el tiempo promedio (-26.7 %), pero presentó más defectos al primer intento que el trabajo sin IA (6.5/8 vs. 8/8 compuertas), confirmando que las compuertas y la revisión humana son imprescindibles y no negociables.
