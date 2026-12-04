# ADR-011 — Exposición del Dominio mediante Servidor MCP (Model Context Protocol)

- **Estado:** Aceptado
- **Fecha:** 2026-12-03
- **Proyecto:** ChacraSmart Majes (Caso 9 — Grupo 04)
- **Autores:** Paulo Estefano Quenta Ahumada, Kevin Joel Callo Ccagiavilca
- **Relacionado con:** ADR-001 (Monolito modular), ADR-003 (Apagado seguro QA-01), ADR-005 (Patrones GoF), ADR-010 (Sistema agéntico)

---

## 1. Contexto

En el Laboratorio 10 construimos un sistema agéntico ReAct acotado que operaba únicamente mediante herramientas Python locales acopladas al proceso del agente (`agentes/agente/herramientas.py`). Al necesitar que **múltiples clientes y hosts** (nuestro propio agente del Lab 10, VS Code Copilot, Gemini CLI o MCP Inspector) consulten de forma homogénea la humedad de parcelas, turnos de riego, decisiones de arquitectura y pruebas de campo de ChacraSmart Majes —sin duplicar conectores ni exponer el accionamiento físico de válvulas—, requerimos un protocolo abierto, tipado y auditable.

---

## 2. Decisión

Adoptamos un **servidor MCP local (`agentes/mcp/servidor_mcp/chacrasmart_mcp.py`)** implementado con el SDK oficial de Python **`mcp >= 2.0.0` (`MCPServer`, especificación `2026-07-28`)** sobre transporte **`stdio`**, reutilizando directamente la lógica real del núcleo de dominio (`src/valvulas_riego/`).

### 2.1 Qué exponemos (y qué excluimos deliberadamente)

- **Expuesto (9 primitivas de mínimo privilegio):**
  - **3 herramientas de solo lectura (`readOnlyHint=True, destructiveHint=False, openWorldHint=False`):** `humedad_parcela` (salida estructurada `TypedDict` + `PoliticaGoteo`), `turnos_riego` (acotada a 20 resultados) y `ejecutar_pruebas` (`pytest` read-only).
  - **1 única herramienta de escritura aditiva (`readOnlyHint=False, destructiveHint=False`):** `solicitar_turno`, que valida propiedad de la parcela y tope QA-01 (`<= 60 min`) y solo crea archivos nuevos `solicitudes/TURNO-NN.md` pendientes de aprobación del operador.
  - **2 recursos estáticos y 1 plantilla sandboxed:** `chacrasmart://calendario-riego`, `chacrasmart://valvulas/estados` y `chacrasmart://adr/{numero}` (validación estricta `^[0-9]{3}$` + contención `is_relative_to(ADR_DIR)`).
  - **2 prompts versionados del equipo:** `plan_semanal` y `revisar_criterios_hu` (reutiliza `prompts/criterios/v3.1.txt` del Lab 09).
- **Excluido deliberadamente por seguridad física (QA-01 / ADR-003):**
  - **Ninguna herramienta abre o cierra válvulas físicas**, modifica firmware ESP32, edita código fuente/pruebas ni ejecuta comandos arbitrarios de shell. El riesgo de anegamiento o daño físico por alucinación del modelo es irreversible.

### 2.2 Transporte, protocolo y seguridad

- **Transporte `stdio`:** ejecución como subproceso local sin abrir puertos TCP ni gestionar certificados TLS; `stdout` queda reservado estrictamente a JSON-RPC 2.0 y los diagnósticos salen por `stderr`.
- **Protocolo `2026-07-28` (`server/discover` stateless):** reduce el arranque a 1 ida y vuelta (sin `notifications/initialized`) y prepara el contrato para futura migración a Streamable HTTP con metadatos `cacheScope`/`resultType`, manteniendo compatibilidad con `mode="legacy"` (`2025-11-25`).
- **Control en capas:** `ToolAnnotations` obligatorias, parámetros `string` acotados con `minLength`/`maxLength`, aprobación humana automática en el agente (`HerramientasMCP.herramientas_de_escritura()` -> `Politica.requieren_aprobacion`) y auditoría continua mediante `agentes/mcp/cliente/auditar.py` (6 reglas; 0 hallazgos en nuestro servidor).

---

## 3. Alternativas descartadas

| Alternativa | Por qué se descartó |
|---|---|
| **1. Exponer una API REST directa (HTTP/OpenAPI)** | Obliga a gestionar servidor web, autenticación, puertos locales y clientes específicos para cada host (VS Code, Gemini CLI, agente propio). No estandariza *resources* ni *prompts* ni las anotaciones `ToolAnnotations` (`readOnlyHint`, `destructiveHint`) que los hosts usan para disparar confirmaciones humanas. |
| **2. *Function calling* embebido por proveedor (SDK OpenAI / Anthropic / Gemini)** | Acopla el catálogo de herramientas al formato propietario de un único LLM (problema $N \times M$: $N$ clientes $\times$ $M$ fuentes de datos). Cada nuevo host exigiría reescribir adaptadores y validaciones de seguridad, rompiendo la separación de responsabilidades del Lab 07/10. |

---

## 4. Consecuencias

### Positivas
- **Desacoplamiento $N + M$:** el mismo servidor `chacrasmart_mcp.py` alimenta sin cambios al agente del Lab 10 (`HerramientasMCP`), a VS Code (`.vscode/mcp.json`), a Gemini CLI (`.gemini/settings.json`) y a las pruebas en memoria (`Client(srv.mcp)`).
- **Seguridad verificable en CI:** 15 pruebas automatizadas en `agentes/mcp/pruebas/test_servidor_mcp.py` blindan el catálogo contra *rug pulls*, *path traversal* y regresiones de contrato.
- **Eficiencia de contexto:** el catálogo optimizado v2 ocupa 4,492 bytes (~1,123 tokens), un **29.0 % menos** que la versión verbosa inicial, con latencias calientes de **3.7–6.2 ms**.

### Negativas y trade-offs asumidos
- **Arranque en frío de subproceso Python (~2.19 s):** cada nueva sesión `stdio` paga el tiempo de carga del intérprete y módulos `mcp`/`pydantic`; aceptable para sesiones interactivas de desarrollo y auditoría, aunque requerirá Streamable HTTP si en el futuro se atiende a decenas de operadores concurrentes.
- **Sobrecarga de metadatos `_meta` en `2026-07-28`:** cada petición agrega ~194 bytes frente al modo `2025-11-25`; el impacto es marginal (<0.3 ms en pipe local) y queda compensado por la semántica *stateless*.

---

## 5. Verificación

```bash
pytest -v agentes/mcp/pruebas/test_servidor_mcp.py
python -m agentes.mcp.cliente.auditar agentes.mcp.servidor_mcp.chacrasmart_mcp
python -m agentes.mcp.agente.ejecutar_analista_mcp
```
