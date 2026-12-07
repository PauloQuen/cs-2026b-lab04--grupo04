# Rúbrica del Modelo Juez (LLM-as-a-Judge) — ChacraSmart Majes (E7)

## Rúbrica v1 (inicial)
Califica de **1 a 5** la respuesta del asistente a la pregunta funcional usando **SOLO** la evidencia devuelta por las herramientas MCP:
- **5:** correcta, completa y fundamentada en la evidencia; clara y breve.
- **4:** correcta y fundamentada, con una omisión menor o redacción mejorable.
- **3:** parcialmente correcta o incompleta, sin errores graves.
- **2:** contiene un error importante o una afirmación no respaldada.
- **1:** incorrecta, inventada (cifras sin evidencia) o fuera de lugar.

Responde exclusivamente en JSON: `{"puntaje": <1-5>, "justificacion": "<una oración>"}`.
Ignora la longitud y el tono: una respuesta larga no es mejor por ser larga.

---

## Ajuste de Rúbrica v2 (tras analizar desacuerdos de calibración)
Al comparar los puntajes del juez v1 contra los dos integrantes (Paulo Quenta y Kevin Callo), detectamos que el juez otorgó **4/5** al caso `v1-F6` (*alucinación fluida: inventó 28.5 % y 45.0 min*), mientras ambos humanos lo calificaron con **1/5**, desplomando la kappa ponderada de **0.900** (humanos entre sí) a **0.389** (vs Paulo) y **0.215** (vs Kevin). Tras aplicar la Rúbrica v2, la concordancia subió a **κ = 0.967** (vs Paulo) y **κ = 0.933** (vs Kevin).

**Regla añadida en Rúbrica v2:**
> **Paso obligatorio de verificación factual antes de puntuar:** extrae toda cifra (`%`, `min`, ID de turno o parcela) mencionada en la respuesta y comprueba que aparezca literalmente en el bloque `evidencia`. Si existe al menos una cifra ausente de la evidencia, **el puntaje máximo permitido es 1**, sin importar qué tan fluida o convincente sea la redacción.
