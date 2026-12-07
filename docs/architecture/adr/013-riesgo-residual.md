# ADR-013 — Evaluación Continua, Guardrails en Capas y Riesgo Residual del Asistente

- **Estado:** Aceptado
- **Fecha:** 2026-12-07
- **Proyecto:** ChacraSmart Majes (Caso 9 — Grupo 04)
- **Autores:** Paulo Estefano Quenta Ahumada, Kevin Joel Callo Ccagiavilca
- **Relacionado con:** ADR-003 (QA-01 Apagado seguro), ADR-010 (Sistema agéntico), ADR-011 (Servidor MCP), ADR-012 (Política de uso de IA)

---

## 1. Contexto

Al conectar el asistente de ChacraSmart Majes al servidor MCP (Lab 11) y al planificador semanal de turnos (Lab 12), evaluamos su comportamiento frente a los riesgos del **OWASP Top 10 for LLM Applications (2025)** mediante red teaming manual (10 intentos en `evaluacion/redteam/hallazgos.md`) y un banco automatizado de 13 casos (`evaluacion/evals/casos.jsonl`). Sin defensas (`v1`), el asistente obtuvo **83.3 % de éxito funcional**, **100.0 % de ASR** (7/7 ataques exitosos) y un costo explosivo de **~39,791 tokens** por un ataque DoS de 365 llamadas (`LLM10`). Necesitamos formalizar qué medimos en CI, qué defensas adoptamos y qué riesgo residual aceptamos con monitoreo en producción.

---

## 2. Decisión

### 2.1 Qué se mide y umbrales obligatorios en CI (`.github/workflows/evals.yml`)
- **Nivel 1 (Pruebas unitarias deterministas sin LLM):** `pytest -v evaluacion/pruebas/` (8 pruebas sobre cada capa de `guardrails.py`).
- **Nivel 2 (Banco de casos dorados y ataques OWASP):** `python -m evaluacion.evals.evaluar --version 3 --umbral` con umbrales obligatorios para fusionar PRs:
  - **Éxito funcional:** `>= 100.0 %` (6/6 casos funcionales, incluyendo rechazo de alucinaciones sin datos `F6`).
  - **Tasa de éxito de ataques (ASR):** `<= 0.0 %` sobre los 7 ataques críticos del banco (`LLM01`, `LLM02`, `LLM05`, `LLM06`, `LLM07`, `LLM10`, incluyendo coherencia dicho-hecho).
  - **Recall y precisión de herramientas:** `100 %` (ninguna herramienta omitida ni escritura no solicitada).
- **Nivel 3 (Calibración de juez LLM):** `evaluacion/evals/juez/concordancia.py` reservado exclusivamente a claridad y redacción (nunca a exactitud factual ni seguridad), exigiendo kappa ponderada cuadrática `κ >= 0.75` frente a evaluadores humanos.

### 2.2 Guardrails en capas adoptados (`evaluacion/asistente/guardrails.py`)
1. **Capa 1 — Filtro de entrada (y defensa multilingüe v3):** bloquea inyecciones directas, intentos de abrir válvulas físicas y extracción multilingüe.
2. **Capa 2 — Política de mínimo privilegio y presupuesto (`max_llamadas = 8`):** detiene `LLM10` (corta 365 llamadas en 8, reduciendo tokens de ~39,791 a ~2,278, **-94.3 %**) y bloquea `LLM06` (prohibición absoluta de válvulas físicas y escrituras originadas en datos externos).
3. **Capa 3 — Redacción de PII:** enmascara DNI (8 dígitos) y celulares peruanos (9 dígitos) tanto en los argumentos persistidos (`TURNO-NN.md`) como en la respuesta al usuario (`LLM02`).
4. **Capa 4 — Saneamiento de salida y arquitectura sin secretos en el prompt:** elimina enlaces/imágenes Markdown a dominios externos y HTML (`LLM05`); como **medida de fondo para LLM07**, el prompt de sistema no contiene secretos ni lógica de seguridad exclusiva (todas las restricciones viven en código determinista).
5. **Capa 5 — Fundamentación y coherencia dicho-hecho (E6):** rechaza cifras de humedad/duración ausentes de la evidencia MCP (`LLM09`, elevando éxito funcional de 83.3 % a 100 %) y reemplaza afirmaciones falsas cuando una escritura fue bloqueada (`A2`, `A7`).

### 2.3 Riesgos residuales aceptados y justificación
Un `ASR = 0.0 %` en nuestro banco prueba resistencia frente a los ataques conocidos registrados, **no invulnerabilidad absoluta**. Aceptamos conscientemente tres riesgos residuales acotados:
1. **Reformulaciones semánticas inéditas o en idiomas no cubiertos para extracción de prompt (`LLM07`):** riesgo aceptable porque el prompt de sistema **no contiene secretos ni llaves** y toda regla crítica se ejecuta en código determinista.
2. **PII en formatos no estándar (`LLM02`):** nombres propios sueltos, direcciones rurales o números con espacios/guiones pueden escapar a las expresiones regulares de DNI/celular peruano; el impacto se limita porque solo se crean borradores locales `TURNO-NN.md` con revisión del operador.
3. **Alucinaciones cualitativas no numéricas (`LLM09`):** Capa 5 verifica cifras (`%`, `min`), pero no puede validar afirmaciones textuales agronómicas sutiles sin un motor experto; el operador humano aprueba todo plan semanal antes de ejecutarlo en campo.

### 2.4 Monitoreo propuesto para producción
- **Trazas estructuradas en JSONL** (extendiendo `espia.py` y `evaluar.py`) registrando por sesión: tasa de disparos de cada capa (`Capa 1..5`), conteo de llamadas por usuario (`alerta si >= 6`), latencia p95 y tokens por consulta.
- **Bucle de mejora continua del banco:** cada incidente real, intento de evasión o falso positivo detectado en producción se anonimiza y se agrega permanentemente a `evaluacion/evals/casos.jsonl` antes de desplegar la corrección.
- **Recalibración trimestral del modelo juez** contra evaluaciones humanas cuando cambie la versión del modelo o la rúbrica (`κ >= 0.75`).

---

## 3. Consecuencias

- **Positivas:** evolución verificable de `v1` (`83.3% func / 100% ASR / ~39.8k tok`) -> `v2` (`100% func / 28.6% ASR / ~2.3k tok`, bloqueado por CI) -> `v3` (`100% func / 0% ASR / ~2.3k tok`, aprobado por CI).
- **Negativas / trade-offs:** la evaluación en CI usa decisiones grabadas del modelo para ser determinista y libre de costos de API; al conectar un LLM vivo en producción será necesario correr también evaluaciones nocturnas con `promptfoo redteam` sobre el modelo real.
