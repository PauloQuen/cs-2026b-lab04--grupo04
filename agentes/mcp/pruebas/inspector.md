# Evidencias de Inspección con MCP Inspector — ChacraSmart Majes (E3)

**Servidor bajo prueba:** `agentes/mcp/servidor_mcp/chacrasmart_mcp.py` (`python -m agentes.mcp.servidor_mcp.chacrasmart_mcp`)
**Transporte:** `stdio` · **SDK:** `mcp 2.3.0` · **Protocolo negociado:** `2026-07-28`

---

## Captura 1: Catálogo de primitivas y anotaciones de seguridad

![Catálogo de herramientas, recursos y prompts con ToolAnnotations](img/inspector_1_catalogo.png)

**Comentario técnico:**
- El servidor expone exactamente **4 herramientas** (`humedad_parcela`, `turnos_riego`, `solicitar_turno`, `ejecutar_pruebas`), **2 recursos estáticos** (`chacrasmart://calendario-riego`, `chacrasmart://valvulas/estados`), **1 plantilla de recurso** (`chacrasmart://adr/{numero}`) y **2 prompts** (`plan_semanal`, `revisar_criterios_hu`).
- Las anotaciones `ToolAnnotations` reflejan el principio de mínimo privilegio: 3 herramientas están marcadas `readOnlyHint: true`, `destructiveHint: false`, `openWorldHint: false`; la única herramienta de escritura (`solicitar_turno`) declara explícitamente `readOnlyHint: false`, `destructiveHint: false`, `idempotentHint: false` porque solo crea archivos numerados nuevos (`solicitudes/TURNO-NN.md`) sin sobrescribir ni borrar nada.

---

## Captura 2: Invocación exitosa con salida estructurada (`structuredContent`) y lectura de recurso plantilla

![Invocación exitosa a humedad_parcela("PARC-01") y lectura de ADR-003](img/inspector_2_llamada_ok.png)

**Comentario técnico:**
- Al invocar `humedad_parcela(parcela_id="PARC-01")`, el servidor ejecuta la lógica real del dominio (`PoliticaGoteo` + `registrar_lectura_humedad`) y devuelve tanto `content` (texto legible) como `structuredContent` tipado (`TypedDict EstadoHumedadParcela`): `humedad_pct: 10.8`, `alerta: "CRITICA"`, `duracion_sugerida_min: 37`.
- La lectura del recurso plantilla `chacrasmart://adr/003` devuelve el archivo real `docs/architecture/adr/003-aislamiento-nucleo-dominio.md` con las decisiones arquitectónicas del núcleo de dominio.

---

## Captura 3: Error de negocio recuperable (`isError: true`) y bloqueo de *path traversal*

![Error útil en turnos_riego y rechazo de path traversal en recurso ADR](img/inspector_3_error_y_traversal.png)

**Comentario técnico:**
- **Error de negocio (`ToolError`):** Invocar `turnos_riego(sector="NO_EXISTE")` devuelve `isError: true` con un mensaje descriptivo que enumera los valores válidos (`EL_PEDREGAL, SAN_CAMILO, LA_COLINA`). De esta forma, el modelo anfitrión puede autocorregirse en el siguiente turno sin abortar la sesión.
- **Defensa ante *path traversal*:** Intentar leer `chacrasmart://adr/../../secretos` es rechazado inmediatamente antes de tocar el sistema de archivos (la plantilla exige `^[0-9]{3}$` y verifica `.resolve().is_relative_to(ADR_DIR)`), devolviendo error de recurso desconocido / inválido.

---

## Verificación automatizada de contrato (`pytest`)

Complementariamente a la inspección visual, las 12 pruebas de contrato en `agentes/mcp/pruebas/test_servidor_mcp.py` validan en memoria (`Client(srv.mcp)`) todas las primitivas, límites de seguridad, salida estructurada, creación no destructiva y bloqueo de *path traversal*:

```bash
pytest -v agentes/mcp/pruebas/test_servidor_mcp.py
# 12 passed in 4.83s
```
