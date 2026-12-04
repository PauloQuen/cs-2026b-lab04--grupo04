# Análisis de Protocolo JSON-RPC 2.0 y Optimización del Catálogo MCP (E6)

**Fuentes capturadas mediante proxy espía stdio (`agentes/mcp/cliente/espia.py`):**
- Sesión principal (`2026-07-28`): `agentes/mcp/trazas/mcp_trafico.jsonl` (14 mensajes, 9,659 bytes)
- Sesión comparativa (`2025-11-25` *legacy*): `agentes/mcp/trazas/mcp_trafico_legacy.jsonl` (11 mensajes, 6,613 bytes)
- Analizador reproducible: `python -m agentes.mcp.cliente.traza_mcp`

---

## 1. Diagrama de secuencia de la sesión real

![Secuencia JSON-RPC MCP de ChacraSmart Majes](trazas/secuencia_mcp.png)

---

## 2. Anatomía de mensajes JSON-RPC 2.0 reales capturados

### 2.1 Ciclo de vida: `2026-07-28` (`server/discover`) vs `2025-11-25` (`initialize` + `notifications/initialized`)

**Protocolo actual `2026-07-28` (stateless — 1 solo ida y vuelta sin notificación extra):**
```json
// C->S (246 bytes)
{"jsonrpc":"2.0","id":1,"method":"server/discover","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientInfo":{"name":"mcp","version":"0.1.0"},"io.modelcontextprotocol/clientCapabilities":{}}}}

// S->C (570 bytes, 2194.11 ms incluyendo arranque en frío de Python)
{"jsonrpc":"2.0","id":1,"result":{"cacheScope":"private","capabilities":{"prompts":{"listChanged":true},"resources":{"listChanged":true,"subscribe":true},"tools":{"listChanged":true}},"instructions":"Servidor MCP de ChacraSmart Majes (riego inteligente con falla segura QA-01)...","resultType":"complete","supportedVersions":["2026-07-28"],"ttlMs":0,"_meta":{"io.modelcontextprotocol/serverInfo":{"name":"chacrasmart","version":""}}}}
```

**Protocolo `2025-11-25` *legacy* (`Client(..., mode="legacy")` — handshake con estado en 3 tramas):**
```json
// 1) C->S initialize (153 bytes)
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"mcp","version":"0.1.0"}}}
// 2) S->C initialize result (479 bytes)
{"jsonrpc":"2.0","id":1,"result":{"capabilities":{"prompts":{"listChanged":false},"resources":{"listChanged":false,"subscribe":false},"tools":{"listChanged":false}},"protocolVersion":"2025-11-25","serverInfo":{"name":"chacrasmart","version":""}}}
// 3) C->S notificación obligatoria (55 bytes, sin campo "id")
{"jsonrpc":"2.0","method":"notifications/initialized"}
```

| Dimensión del protocolo | `2026-07-28` (Actual) | `2025-11-25` (Legacy) |
|---|---|---|
| Descubrimiento inicial | `server/discover` (stateless, 2 tramas) | `initialize` + `notifications/initialized` (stateful, 3 tramas) |
| Metadatos por petición | Incluye `_meta` con `protocolVersion` y `clientInfo` en cada llamada (~194 B extra/req) | Sin `_meta` repetido por petición (`tools/list` req = 47 B vs 241 B) |
| Caché y completitud | Declara `cacheScope: "private"`, `resultType: "complete"`, `ttlMs: 0` | No declara `cacheScope` ni `ttlMs` |
| Ventaja operativa | Listo para transporte HTTP sin estado y reconexión transparente | Menor sobrecarga por trama en sesiones stdio persistentes |

### 2.2 Error de negocio recuperable (`isError: true`) frente a éxito con `structuredContent`

```json
// Error recuperable (id=4): PARC-99 no existe -> isError: true (20.64 ms)
{"jsonrpc":"2.0","id":4,"result":{"content":[{"text":"Error executing tool humedad_parcela: Parcela desconocida 'PARC-99'. Use formato PARC-NN. Válidas: PARC-01, PARC-02, PARC-03, PARC-04","type":"text"}],"isError":true,"resultType":"complete"}}

// Autocorrección exitosa (id=5): PARC-01 -> structuredContent tipado (3.75 ms)
{"jsonrpc":"2.0","id":5,"result":{"content":[{"text":"{\n  \"parcela_id\": \"PARC-01\", ...}"}],"isError":false,"structuredContent":{"parcela_id":"PARC-01","sector":"EL_PEDREGAL","cultivo":"Palto Hass","humedad_pct":10.8,"alerta":"CRITICA","duracion_sugerida_min":37}}}
```

Nótese que el error de negocio **no** devuelve un fallo JSON-RPC de protocolo (`"error": {"code": -32602}`), sino un `"result"` con `"isError": true`. Así el cliente mantiene viva la sesión y el agente ReAct del Lab 10 recibe la lista de IDs válidos como observación y se autocorrije inmediatamente en el paso siguiente.

---

## 3. Métricas reales de latencia, volumen y optimización del catálogo

![Métricas de latencia y optimización del catálogo MCP](trazas/metricas_mcp.png)

### 3.1 Latencia y bytes por operación (`mcp_trafico.jsonl` — 14 tramas, 9,659 bytes)

| ID | Método / Operación | Req (B) | Resp (B) | Latencia (ms) | Resultado |
|---:|---|---:|---:|---:|---|
| 1 | `server/discover` | 246 | 570 | 2,194.11 | Arranque en frío del subproceso Python + descubrimiento |
| 2 | `tools/list` | 241 | 4,185 | 6.24 | 4 herramientas + `inputSchema` + `outputSchema` + `ToolAnnotations` |
| 3 | `resources/read` (`chacrasmart://valvulas/estados`) | 284 | 688 | 3.69 | Lectura Markdown de estados de válvula |
| 4 | `tools/call` `humedad_parcela(PARC-99)` | 303 | 331 | 20.64 | `isError: true` (error útil para autocorrección) |
| 5 | `tools/call` `humedad_parcela(PARC-01)` | 303 | 541 | 3.75 | `structuredContent` (`10.8%`, `CRITICA`, `37 min`) |
| 6 | `tools/call` `turnos_riego(EL_PEDREGAL, PROGRAMADO)` | 322 | 599 | 3.96 | 1 turno programado (`T-101`) |
| 7 | `tools/call` `solicitar_turno(PARC-01, AGR-01, 37)` | 427 | 619 | 5.26 | Aprobación humana previa -> creó `solicitudes/TURNO-01.md` |

- **Observación de rendimiento:** una vez levantado el subproceso Python (`2.19 s`), todas las invocaciones reales sobre `stdio` operan en **3.7–6.2 ms** (20.6 ms cuando el servidor formatea y registra un `ToolError` en stderr).
- **Peso del catálogo:** `tools/list` representa **4,185 bytes (~1,046 tokens)**, es decir, **43.3 % de todo el tráfico de la sesión**, confirmando por qué la disciplina en las descripciones del catálogo impacta directamente la ventana de contexto del modelo.

### 3.2 Optimización medida del catálogo (v1 verboso vs v2 optimizado)

Para reducir el costo en tokens sin sacrificar precisión de selección, se podaron descripciones redundantes de las 4 herramientas y de los `Field(description=...)` de sus esquemas JSON, manteniendo solo el alcance exacto, los valores permitidos y el contrato de seguridad:

| Versión del catálogo | Bytes (`tools/list`) | Tokens estimados (~B/4) | Reducción | Precisión de selección (E4 + E5) |
|---|---:|---:|---:|---|
| **v1 (inicial verboso)** | 6,329 B | 1,582 tokens | — | 5/5 consultas (100%) |
| **v2 (optimizado actual)** | 4,492 B | 1,123 tokens | **-1,837 B (-459 tokens / -29.0 %)** | **5/5 consultas (100%) + 12/12 pruebas** |

**Conclusión:** comprimir el catálogo en un **29.0 %** ahorra ~459 tokens en cada turno donde el host inyecta las definiciones de herramientas, manteniendo intactas las garantías de validación (`minLength`, `maxLength`, `minimum`, `maximum`, `ToolAnnotations` y `outputSchema`).
