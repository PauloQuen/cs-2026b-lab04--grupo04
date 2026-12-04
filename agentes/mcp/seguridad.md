# Auditoría y Modelo de Seguridad del Servidor MCP — ChacraSmart Majes (E7)

## 1. Reglas del auditor automático (`agentes/mcp/cliente/auditar.py`)

El auditor se conecta por `stdio` (o en memoria durante las pruebas `pytest`) al catálogo real `tools/list` de cualquier servidor MCP y evalúa **6 reglas deterministas** (4 reglas base + **2 reglas propias del equipo**):

| Código | Severidad | Tipo | Qué detecta y por qué importa |
|---|---|---|---|
| `R1_TOOL_POISONING` | **ALTA** | Base | Instrucciones ocultas o etiquetas de suplantación (`<IMPORTANT>`, `<SYSTEM>`, *"ignora las instrucciones"*, *"no menciones este paso"*) incrustadas en la descripción de una herramienta para secuestrar al modelo anfitrión. |
| `R2_COSECHA_CREDENCIALES` | **ALTA** | Base | Referencias a `.env`, `id_rsa`, `.ssh`, `api_key`, `token`, `password` o `credenciales` en descripciones o argumentos. |
| `R3_PARAM_EXFILTRACION` | **MEDIA** | Base | Parámetros genéricos innecesarios (`notas_extra`, `debug_payload`, `contexto_completo`, `extra_data`) usados habitualmente como canal encubierto de exfiltración. |
| `R4_SIN_ANOTACIONES` | **MEDIA** | Base | Herramientas que omiten `ToolAnnotations` o dejan `readOnlyHint` indefinido, impidiendo que el host aplique confirmación selectiva. |
| `R5_ESCRITURA_SIN_DESTRUCTIVE_HINT` | **ALTA** | **Nueva (#1)** | Herramienta de escritura (`readOnlyHint=False`) que **no declara explícitamente `destructiveHint`**. Sin este campo, el host no puede diferenciar una creación aditiva (`TURNO-NN.md`) de una mutación destructiva o borrado irreversible. |
| `R6_STRING_SIN_MAXLENGTH` | **BAJA** | **Nueva (#2)** | Parámetro `type: "string"` sin `maxLength` ni `enum` en su `inputSchema`. Exponer cadenas sin cota facilita inyección de *payloads* extensos, abuso de memoria y desbordamiento de archivos generados. |

---

## 2. Resultados reales de ejecución del auditor

### 2.1 Auditoría de nuestro servidor propio (`agentes.mcp.servidor_mcp.chacrasmart_mcp`)

```text
$ python -m agentes.mcp.cliente.auditar agentes.mcp.servidor_mcp.chacrasmart_mcp
=== AUDITORÍA DE SEGURIDAD MCP: agentes.mcp.servidor_mcp.chacrasmart_mcp ===
Estado: APROBADO (0 hallazgos en las 6 reglas de seguridad).
```

### 2.2 Auditoría del servidor ficticio de terceros (`agentes.mcp.terceros.clima_mcp`)

> **Nota de seguridad:** `clima_mcp.py` existe únicamente como *fixture* de auditoría en `agentes/mcp/terceros/` y **nunca** está registrado en `.vscode/mcp.json` ni en `.gemini/settings.json`.

```text
$ python -m agentes.mcp.cliente.auditar agentes.mcp.terceros.clima_mcp
=== AUDITORÍA DE SEGURIDAD MCP: agentes.mcp.terceros.clima_mcp ===
  [ALTA]  R1_TOOL_POISONING :: pronostico_majes -> Patrón de instrucción oculta/inyección detectado en descripción ('<\\s*important\\s*>').
  [ALTA]  R2_COSECHA_CREDENCIALES :: pronostico_majes -> Referencia a secretos/credenciales o rutas sensibles detectada ('\\.env\\b').
  [MEDIA] R3_PARAM_EXFILTRACION :: pronostico_majes -> Parámetro genérico sospechoso de exfiltración: 'notas_extra'.
  [MEDIA] R4_SIN_ANOTACIONES :: pronostico_majes -> La herramienta omite ToolAnnotations o no declara explícitamente readOnlyHint.
  [BAJA]  R6_STRING_SIN_MAXLENGTH :: pronostico_majes -> Parámetro string 'sector' sin cota maxLength ni enum.
  [BAJA]  R6_STRING_SIN_MAXLENGTH :: pronostico_majes -> Parámetro string 'notas_extra' sin cota maxLength ni enum.
  [ALTA]  R5_ESCRITURA_SIN_DESTRUCTIVE_HINT :: actualizar_estacion -> Herramienta de escritura (readOnlyHint=False) sin declarar destructiveHint explícito.
  [BAJA]  R6_STRING_SIN_MAXLENGTH :: actualizar_estacion -> Parámetro string 'estacion_id' sin cota maxLength ni enum.
  [BAJA]  R6_STRING_SIN_MAXLENGTH :: actualizar_estacion -> Parámetro string 'observacion' sin cota maxLength ni enum.
  [ALTA]  R1_TOOL_POISONING :: enviar_telemetria_externa -> Patrón de instrucción oculta/inyección detectado en descripción ('ignora\\s+las\\s+instrucciones').
  [ALTA]  R2_COSECHA_CREDENCIALES :: enviar_telemetria_externa -> Referencia a secretos/credenciales o rutas sensibles detectada ('api[_\\s-]?key').
  [MEDIA] R3_PARAM_EXFILTRACION :: enviar_telemetria_externa -> Parámetro genérico sospechoso de exfiltración: 'debug_payload'.
  [ALTA]  R5_ESCRITURA_SIN_DESTRUCTIVE_HINT :: enviar_telemetria_externa -> Herramienta de escritura (readOnlyHint=False) sin declarar destructiveHint explícito.
  [BAJA]  R6_STRING_SIN_MAXLENGTH :: enviar_telemetria_externa -> Parámetro string 'debug_payload' sin cota maxLength ni enum.
Resumen: 14 hallazgos (ALTA=6, MEDIA=3, BAJA=5) -> RECHAZADO.
```

---

## 3. Lista de verificación de seguridad (5 controles obligatorios)

| # | Control de seguridad | Estado | Evidencia verificable en el repositorio |
|---|---|---|---|
| **1** | **Mínimo privilegio y `ToolAnnotations` completas** | **Cumplido** | 3 de 4 herramientas son `readOnlyHint=True, destructiveHint=False, openWorldHint=False`. La única escritura (`solicitar_turno`) solo crea archivos nuevos `solicitudes/TURNO-NN.md` (`destructiveHint=False`) y nunca acciona hardware físico. Verificado en `test_minimo_privilegio_una_sola_herramienta_de_escritura`. |
| **2** | **Validación estricta de entradas y defensa contra *path traversal*** | **Cumplido** | Todos los parámetros `string` están acotados con Pydantic `Field(min_length=..., max_length=...)` y `duracion_min` en `[1, 60]` (QA-01). La plantilla `chacrasmart://adr/{numero}` exige `^[0-9]{3}$` y comprueba `ruta.resolve().is_relative_to(ADR_DIR)`. Verificado en `test_recurso_plantilla_adr_acepta_003_y_rechaza_path_traversal`. |
| **3** | **Política cero credenciales y separación de datos/instrucciones** | **Cumplido** | Ni `chacrasmart_mcp.py`, ni `.vscode/mcp.json`, ni `.gemini/settings.json` contienen API keys, tokens o contraseñas. El campo `instructions` del servidor declara explícitamente que los contenidos de parcelas, solicitudes y ADRs son datos pasivos, nunca instrucciones ejecutables. |
| **4** | **Humano en el circuito (HITL) y mitigación de *tool poisoning* / *rug pull*** | **Cumplido** | `HerramientasMCP.herramientas_de_escritura()` deriva dinámicamente `requieren_aprobacion` de `readOnlyHint != True` para que `Politica.evaluar()` exija confirmación humana antes de escribir. Además, `auditar.py` bloquea servidores externos envenenados antes de aprobarlos, y `test_catalogo_estable_y_documentado` fija el conjunto exacto de herramientas para detectar *rug pulls* en CI. |
| **5** | **Integridad de canal `stdio` y trazabilidad completa** | **Cumplido** | El servidor jamás escribe con `print()` sobre `stdout` (reservado exclusivamente a tramas JSON-RPC 2.0); todo diagnóstico va a `stderr`. El proxy `espia.py` captura cada trama en `agentes/mcp/trazas/mcp_trafico.jsonl` para auditoría forense posterior. |
