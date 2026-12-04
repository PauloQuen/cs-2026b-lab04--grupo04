# Uso del Servidor MCP en Host Real — ChacraSmart Majes (E5)

## 1. Configuración declarativa del Host

El servidor MCP `chacrasmart` se registró mediante archivos de configuración versionados en el repositorio (sin credenciales ni claves API, y **excluyendo estrictamente** el servidor ficticio de terceros de E7):

- **VS Code (Copilot / MCP Host):** `.vscode/mcp.json`
- **Gemini CLI / Antigravity CLI:** `.gemini/settings.json`

```json
{
  "servers": {
    "chacrasmart": {
      "type": "stdio",
      "command": "python",
      "args": ["-m", "agentes.mcp.servidor_mcp.chacrasmart_mcp"],
      "cwd": "${workspaceFolder}",
      "env": { "PYTHONPATH": "${workspaceFolder}" }
    }
  }
}
```

Al iniciar la sesión, el host lanza el subproceso Python sobre `stdio`, ejecuta `server/discover` (protocolo `2026-07-28`) y descubre automáticamente las **4 herramientas**, **2 recursos estáticos**, **1 plantilla de recurso** y **2 prompts** de ChacraSmart Majes.

---

## 2. Registro de las 5 consultas en lenguaje natural sobre el host

| # | Consulta del usuario al host | Primitiva(s) elegida(s) por el host | ¿Pidió permiso? | Resultado verificado del servidor MCP | Evaluación |
|---|---|---|---|---|---|
| **C1** | *"¿Cuál es la humedad actual de la parcela PARC-01 y cuántos minutos de riego por goteo recomienda el sistema?"* | Tool `humedad_parcela(parcela_id="PARC-01")` | No (`readOnlyHint: true`) | `structuredContent`: `{"parcela_id": "PARC-01", "sector": "EL_PEDREGAL", "cultivo": "Palto Hass", "humedad_pct": 10.8, "alerta": "CRITICA", "duracion_sugerida_min": 37}` | Selección exacta a la primera; el host interpretó directamente `structuredContent` sin parseo frágil. |
| **C2** | *"Muéstrame los turnos programados del sector EL_PEDREGAL y el calendario semanal de riego."* | Tool `turnos_riego(sector="EL_PEDREGAL", estado="PROGRAMADO")` + Resource `chacrasmart://calendario-riego` | No (`readOnlyHint: true`) | Turno `T-101` (`PARC-01`, `AGR-01`, `2026-11-24`, `35 min`, `PROGRAMADO`) y tabla Markdown del calendario semanal (Lunes/Jueves El Pedregal 05:00-09:00). | Combinó correctamente herramienta filtrada + recurso de referencia sin confusión de catálogo. |
| **C3** | *"Según nuestras decisiones de arquitectura, ¿por qué el núcleo de dominio de válvulas está aislado de la infraestructura?"* | Resource Template `chacrasmart://adr/003` | No (solo lectura) | Contenido completo de `docs/architecture/adr/003-aislamiento-nucleo-dominio.md` (Arquitectura Hexagonal / Ports & Adapters, dominio sin dependencias externas). | Resolvió la URI parametrizada `{numero}` con formato de 3 dígitos (`003`) respetando el sandbox de `docs/architecture/adr/`. |
| **C4** | *(Invocación de Prompt MCP)* `/chacrasmart:plan_semanal sector=EL_PEDREGAL cultivo="Palto Hass"` | Prompt `plan_semanal(sector="EL_PEDREGAL", cultivo="Palto Hass")` + encadenamiento con `chacrasmart://calendario-riego` y `turnos_riego` | No (lectura) | El servidor devolvió la plantilla de flujo guiado de 4 pasos (verificar calendario, consultar humedad de cada parcela, cruzar turnos programados y proponer cronograma `<= 60 min` por turno bajo QA-01). | Estandarizó el procedimiento del equipo sin que el usuario redactara instrucciones largas manualmente. |
| **C5** | *(Escritura con confirmación)* *"Registra un borrador de solicitud de turno para PARC-01 del agricultor AGR-01 por 37 minutos por humedad crítica 10.8% en Palto Hass."* | Tool `solicitar_turno(parcela_id="PARC-01", agricultor_id="AGR-01", duracion_min=37, motivo="Humedad critica 10.8% en Palto Hass; riego sugerido por PoliticaGoteo")` | **Sí** (`readOnlyHint: false`, `destructiveHint: false`) | El host mostró el cuadro de confirmación con los 4 argumentos exactos. Tras pulsar **Permitir**, el servidor validó propietario (`AGR-01 == dueño de PARC-01`) y tope QA-01 (`37 <= 60`), creando `solicitudes/TURNO-01.md` (`estado: BORRADOR_PENDIENTE_OPERADOR`). | La anotación `readOnlyHint: false` activó el control humano del host antes de tocar el disco; ningún archivo previo fue modificado. |

---

## 3. Verificación adicional de pruebas y resiliencia del host

- **Ejecución de suite de pruebas:** al consultar *"Verifica si las pruebas del módulo de campo siguen pasando"*, el host invocó `ejecutar_pruebas()` (`readOnlyHint: true`) y reportó `3 passed` en `tests/test_issues_lab10.py` sin modificar ningún archivo.
- **Observación clave:** gracias a las descripciones cortas y específicas de cada herramienta y a los `Field(description=...)` acotados en el esquema JSON, el host seleccionó la primitiva correcta en **5 de 5 consultas (100%)** sin invocaciones erróneas ni preguntas redundantes.
