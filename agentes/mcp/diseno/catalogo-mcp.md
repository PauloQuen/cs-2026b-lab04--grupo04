# Diseño del Catálogo del Servidor MCP — ChacraSmart Majes (E1)

> **Laboratorio 11:** Protocolos y conectividad de contexto (Model Context Protocol, spec `2026-07-28`)  
> **Caso 9:** ChacraSmart Majes · **Grupo 04:** Quenta Ahumada Paulo Estefano & Callo Ccagiavilca Kevin Joel  
> **Repositorio:** `https://github.com/PauloQuen/cs-2026b-lab04--grupo04`

---

## 1. Tabla del Catálogo MCP (`chacrasmart`)

| Capacidad | Primitiva | Nombre / URI | ¿Escribe? | Justificación de la Primitiva y Alcance |
|---|---|---|---|---|
| Consultar humedad actual, historial y estado de alerta de una parcela | **Herramienta** (`tool`) | `humedad_parcela` | No (`readOnlyHint=true`) | Consulta parametrizada por `parcela_id` que el modelo elige dinámicamente; devuelve salida estructurada (`EstadoHumedadParcela`). |
| Listar turnos de riego por sector y estado con duración recomendada | **Herramienta** (`tool`) | `turnos_riego` | No (`readOnlyHint=true`) | Consulta filtrada reutilizando `PoliticaGoteo` del dominio (`politicas.py`); tope de 20 resultados para no saturar contexto. |
| Ejecutar pruebas unitarias de campo del proyecto | **Herramienta** (`tool`) | `ejecutar_pruebas` | No (`readOnlyHint=true`) | Verificación rápida con `pytest` sobre `tests/test_issues_lab10.py`; no modifica ningún archivo. |
| Registrar un borrador de solicitud de turno de riego | **Herramienta** (`tool`) | `★ solicitar_turno` | **Sí, solo crea** (`readOnlyHint=false`, `destructiveHint=false`) | Única operación de escritura del servidor: valida autorización de dominio (`iniciar_riego_en_turno`) y límite seguro (`<= 60 min`), creando únicamente un archivo borrador nuevo `solicitudes/TURNO-NN.md`. |
| Calendario semanal de riego y caudales de Majes | **Recurso** (`resource`) | `chacrasmart://calendario-riego` | No | Contexto estable de referencia seleccionado por la aplicación host, no por el modelo. |
| Estados de válvula y regla de cierre seguro QA-01 | **Recurso** (`resource`) | `chacrasmart://valvulas/estados` | No | Documentación estable de la máquina de estados (`estados-valvula.mmd` / ADR-003). |
| Decisiones de arquitectura (ADRs del proyecto) | **Recurso plantilla** (`resource template`) | `chacrasmart://adr/{numero}` | No | Acceso parametrizado de solo lectura a `docs/architecture/adr/{numero}-*.md` validando estrictamente 3 dígitos (`\d{3}`). |
| Elaborar plan semanal de riego por sector y cultivo | **Prompt** (`prompt`) | `plan_semanal` | No | Plantilla reutilizable invocada explícitamente por el usuario desde el host. |
| Generar criterios de aceptación Gherkin (Lab 09 `v3.1`) | **Prompt** (`prompt`) | `revisar_criterios_hu` | No | Reutiliza la plantilla versionada y evaluada con `promptfoo` en el Laboratorio 09 (`prompts/criterios/v3.1.txt`). |

---

## 2. Especificación Previa de Descripciones de Herramientas (Antes de Programar)

Siguiendo la Tabla 6 de la guía, el modelo decide qué herramienta invocar y con qué argumentos **únicamente** a partir de su descripción y su `inputSchema`:

1. **`humedad_parcela(parcela_id: str) -> EstadoHumedadParcela`**
   * **Qué hace:** Obtiene la lectura de humedad actual (%), estado de alerta (`CRITICA`, `OPTIMA`, `EXCESO`), duración ajustada por goteo y últimas lecturas válidas de una parcela.
   * **Formato y valores válidos:** `parcela_id` en formato `PARC-NN` (válidos: `PARC-01`, `PARC-02`, `PARC-03`, `PARC-04`).
   * **Qué devuelve:** Objeto estructurado `EstadoHumedadParcela` con `parcela_id`, `sector`, `cultivo`, `humedad_pct`, `alerta` y `duracion_sugerida_min`.
2. **`turnos_riego(sector: str, estado: str = "") -> list[dict]`**
   * **Qué hace:** Lista hasta 20 turnos de riego registrados en un sector de Majes, opcionalmente filtrados por estado.
   * **Formato y valores válidos:** `sector` en `{EL_PEDREGAL, SAN_CAMILO, LA_COLINA}`; `estado` opcional en `{PROGRAMADO, EN_CURSO, FINALIZADO, CANCELADO}`.
   * **Qué devuelve:** Lista de objetos con `turno_id`, `parcela_id`, `agricultor_id`, `fecha`, `duracion_min` y `estado`.
3. **`ejecutar_pruebas() -> str`**
   * **Qué hace:** Ejecuta la suite `pytest` sobre `tests/test_issues_lab10.py` para comprobar el estado de las validaciones de campo.
   * **Parámetros:** Ninguno.
   * **Qué devuelve:** Línea resumen de `pytest` (ej. `3 passed in 0.08s`).
4. **`solicitar_turno(parcela_id: str, agricultor_id: str, duracion_min: int, motivo: str) -> dict`**
   * **Qué hace:** Crea un borrador de solicitud de turno en `solicitudes/TURNO-NN.md` validando propiedad de parcela (`iniciar_riego_en_turno`) y límite físico seguro (`1 <= duracion_min <= 60`, QA-01).
   * **Formato y valores válidos:** `parcela_id` (`PARC-01`..`PARC-04`), `agricultor_id` (`AGR-01`..`AGR-04`), `duracion_min` entero entre `1` y `60`, `motivo` texto de `5` a `120` caracteres.
   * **Qué devuelve:** Diccionario con `archivo`, `turno_borrador_id`, `parcela_id`, `duracion_min` y `estado: "BORRADOR_PENDIENTE_OPERADOR"`.

---

## 3. Justificación de Seguridad: Por Qué `solicitar_turno` No Puede Causar Daño Irreversible

1. **Solo creación incremental (append-only):** Genera un archivo correlativo nuevo `solicitudes/TURNO-NN.md` y **nunca modifica, sobrescribe ni elimina** registros existentes ni archivos del repositorio (`destructive_hint=False`).
2. **Sin accionamiento físico directo (QA-01 / ADR-003):** No envía comandos al controlador físico ni al broker MQTT; la solicitud queda en estado `BORRADOR_PENDIENTE_OPERADOR` y exige confirmación humana en el host (permiso de escritura) antes de crearse y aprobación del operador para abrir una válvula real.
3. **Validación en el dominio:** Reutiliza `iniciar_riego_en_turno()` de `src/valvulas_riego/operaciones_campo.py` (bloqueando turnos ajenos con `ToolError`) y aplica el tope físico `duracion_min <= 60` (`apertura_maxima_min`).
