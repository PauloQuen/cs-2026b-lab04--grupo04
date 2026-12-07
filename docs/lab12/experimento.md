# Mini Experimento Cruzado de Productividad con y sin IA (E6)

## 1. Resultados medidos (`docs/lab12/experimento.csv`)

Se diseñaron dos tareas de complejidad comparable sobre ChacraSmart Majes (`T-A`: filtro de alertas de sobreriego; `T-B`: validador de ventanas de mantenimiento sin cruce horario) y se ejecutaron de forma cruzada entre los dos integrantes del Grupo 04:

- **Promedio CON IA:** **16.5 min** (rango 14–19 min), **3.5 iteraciones** promedio con el asistente, **6.5/8 compuertas** aprobadas al primer intento y **1.5 defectos** detectados en revisión (un import desordenado Ruff `I001` y un caso borde de límite exacto `fin == inicio` corregido tras revisar).
- **Promedio SIN IA:** **22.5 min** (rango 21–24 min), **0 iteraciones IA**, **8/8 compuertas** al primer intento y **0 defectos** en revisión.
- **Comprensión:** **100 % (`SI` en las 4 ejecuciones)** gracias a la regla de revisión humana obligatoria antes de cerrar cada tarea.

## 2. Comparación honesta frente a DORA 2025 y METR 2025

1. **Coincidencia con DORA 2025:** el uso de IA redujo el tiempo bruto de escritura en un **26.7 %** (16.5 min vs. 22.5 min), pero incrementó la **tasa de fallos al primer intento** (6.5/8 vs. 8/8 compuertas) y los defectos en revisión (3 defectos totales con IA vs. 0 sin IA). Esto confirma el hallazgo central de DORA 2025: la IA acelera la entrega pero amplifica la inestabilidad si no existen compuertas automatizadas y revisión disciplinada.
2. **Matiz frente a METR 2025:** en el estudio aleatorizado de METR (2025), desarrolladores expertos en repositorios maduros tardaron un 19 % más con IA por el costo de revisar y corregir código ajeno. En nuestra tarea `T-B` (más acoplada a reglas horarias del dominio), la ventaja de tiempo con IA se estrechó notablemente (19 min con IA vs. 21 min sin IA) debido a las 4 iteraciones necesarias para corregir casos borde, aproximándose al patrón descrito por METR cuando la tarea exige conocimiento fino del dominio.
3. **Limitaciones metodológicas reconocidas:** muestra muy pequeña ($n = 2$ integrantes, 4 mediciones totales), tareas similares pero no idénticas (`T-A` vs. `T-B`), efecto de aprendizaje tras completar la primera tarea y ausencia de aleatorización a gran escala; por ello los datos son evidencia local del equipo y no una generalización estadística universal.
