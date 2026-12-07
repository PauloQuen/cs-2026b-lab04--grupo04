# ChacraSmart Majes — Laboratorio 04: Fundamentos de arquitectura de software

**Construcción de Software** · EPIS-UNSA · 2026-B · **Grupo 04**

> Caso 9 de la guía del Lab 04. Este repositorio documenta la arquitectura de *ChacraSmart Majes* aplicando
> **Diagram as Code** (Mermaid, PlantUML y Python Diagrams) y el uso **crítico** de asistentes de IA.

---

## Integrantes

| # | Nombre | Rol en el laboratorio |
|---|--------|------------------------|
| 1 | **Quenta Ahumada Paulo Estefano** | Diagramador y redactor de decisiones (E3, E5, E6 y los ADR de E4) |
| 2 | **Kevin Joel Callo Ccagiavilca** | Analista de drivers y verificador de IA (E1, E2 y bitácora E7) |

> El reparto de roles es una **propuesta del equipo** para este laboratorio, no una asignación del docente: ambos
> integrantes participan de todo el entregable y se revisan mutuamente.

**Stack del equipo (R-02):** 2 developers. Python / Django como stack principal; tecnologías secundarias en C++,
Java, Node y Angular.

---

## Caso

**ChacraSmart Majes** es una plataforma de **riego inteligente** para parcelas de Majes (Arequipa). Los
**sensores** miden la humedad del suelo y la reportan al sistema (RF-01); el **agricultor** consulta la humedad
actual e histórica de su parcela (RF-02), **programa un riego** indicando parcela, hora y duración (RF-03),
**abre o cierra una válvula de forma remota** (RF-04) y recibe una **alerta por falta de agua** (RF-05); el
**técnico** registra parcelas, sensores y válvulas (RF-06) y consulta si cada dispositivo está en línea o
fuera de línea (RF-07).

El **atributo de calidad crítico es la fiabilidad y protección (safety)**: si se pierde la conexión, **ninguna
válvula debe quedar abierta más del tiempo programado**. De ahí sale la decisión que estructura el resto del
trabajo: la falla segura **no puede depender del servidor**, porque sin conexión no llega ninguna orden. Tiene
que vivir en un **temporizador local del controlador de campo** ([ADR-003](docs/architecture/adr/003-apagado-seguro-en-controlador.md)).

---

## Arquitectura elegida

Se eligió un **monolito modular** en Django (alternativa B, puntaje **4,15**), por encima del monolito en capas
(**4,10**) y de la arquitectura orientada a eventos (**3,05**).

> La ventaja es de apenas **0,05 puntos** sobre A, y conviene decirlo con todas sus letras. La diferencia real
> no está en el número: está en **dónde vive la responsabilidad de cerrar la válvula**. B separa el control de
> válvulas detrás de una interfaz pública; A lo mezcla con el resto de la lógica. Como *Fiabilidad y protección*
> pesa **30 %**, ese aislamiento decide. El análisis completo, con puntajes, está en
> [`matriz-decision.md`](docs/architecture/matriz-decision.md).

```mermaid
%% ChacraSmart Majes — Arquitectura ELEGIDA (alternativa B, 4,15)
%% Lab 04 · Caso 9 · Grupo 04
%% Ver ADR-001 (estilo arquitectonico), ADR-002 (protocolo), ADR-003 (apagado seguro) y drivers.md (RF-, QA-, R-)
%% Render: https://mermaid.live  ·  Imagen exportada en img/arquitectura.png
%% --- FIN DE LA CABECERA ---
%% CONVENCION DE FLECHAS
%%   -->  dependencia directa (el destino necesita al origen)
%%   -.-> dependencia entre modulos, solo por interfaz publica (ADR-001)
%%   ==>  flujo de datos del usuario o del dispositivo

flowchart TB

%% ------------------------------------------------------------------ ACTORES
AG["<b>Agricultor</b><br/>RF-02 · RF-03 · RF-04 · RF-05"]
TE["<b>Tecnico</b><br/>RF-06 · RF-07"]

%% --------------------------------------------------- MONOLITO MODULAR (B)
subgraph APP["<b>ChacraSmart Majes — MONOLITO MODULAR</b><br/>un solo proceso, un solo despliegue (ADR-001)"]

    API["<b>Capa de presentacion</b><br/>API REST + PWA<br/>QA-02"]

    subgraph DOM["<b>Modulos de dominio</b> — se comunican solo por interfaces publicas"]
        M1["<b>Lecturas de humedad</b><br/>RF-01 · RF-02"]
        M2["<b>Programacion de riego</b><br/>RF-03"]
        M3["<b>Control de valvulas</b><br/>RF-04<br/><b>aisla el control critico</b>"]
        M4["<b>Alertas</b><br/>RF-05"]
        M5["<b>Parcelas y dispositivos</b><br/>RF-06 · RF-07"]
    end

    subgraph INF["<b>Infraestructura</b> — puertos y adaptadores"]
        REPO["Repositorios<br/>1 por modulo"]
        ADPT["Adaptadores externos<br/>Controlador · Mensajeria"]
    end
end

%% ------------------------------------------------------------- ALMACENAMIENTO
DB[("<b>PostgreSQL</b><br/>lecturas · riegos · valvulas")]

%% ------------------------------------------------------------ SERVICIOS EXTERNOS
CC["<b>Controlador de campo</b><br/>sensor + valvula<br/><b>temporizador local</b><br/>(ADR-003)"]
MSG["<b>Servicio de mensajeria</b><br/>WhatsApp / SMS<br/>servicio externo"]

%% --------------------------------------------------------------- FLUJO PRINCIPAL
AG ==> API
TE ==> API

API --> M1
API --> M2
API --> M3
API --> M4
API --> M5

%% ------------------------------------------- DEPENDENCIAS ENTRE MODULOS
M2 -.-> M3
M1 -.-> M4
M3 -.-> M5
M4 -.-> M5

%% --------------------------------------------- INFRAESTRUCTURA Y PERSISTENCIA
M1 --> REPO
M2 --> REPO
M3 --> REPO
M4 --> REPO
M5 --> REPO
REPO ==> DB

M1 --> ADPT
M3 --> ADPT
M4 --> ADPT
ADPT --> CC
ADPT --> MSG

%% ---------------------------------------------------------------------- ESTILOS
classDef usuario   fill:#FDEDEC,stroke:#C0392B,stroke-width:2px,color:#000
classDef modulo    fill:#E8F5E9,stroke:#2E7D32,stroke-width:1px,color:#000
classDef critico   fill:#FFF3CD,stroke:#B8860B,stroke-width:3px,color:#000
classDef capa      fill:#E3F2FD,stroke:#1565C0,stroke-width:1px,color:#000
classDef infra     fill:#F3E5F5,stroke:#6A1B9A,stroke-width:1px,color:#000
classDef externo   fill:#F2F2F2,stroke:#7F7F7F,stroke-width:1px,color:#000,stroke-dasharray:5 4
classDef datos     fill:#ECEFF1,stroke:#37474F,stroke-width:2px,color:#000

class AG,TE usuario
class M1,M2,M4,M5 modulo
class M3 critico
class API capa
class REPO,ADPT infra
class CC,MSG externo
class DB datos
```

> Código fuente: [`docs/architecture/diagramas/arquitectura.mmd`](docs/architecture/diagramas/arquitectura.mmd)
> · Imagen: [`img/arquitectura.png`](docs/architecture/diagramas/img/arquitectura.png)

---

## Entregables

| Código | Entregable | Archivo |
|--------|-------------|---------|
| **E1** | Drivers arquitectónicos y escenarios de calidad | [`docs/architecture/drivers.md`](docs/architecture/drivers.md) |
| **E2** | Alternativas con IA y matriz de decisión ponderada | [`docs/architecture/matriz-decision.md`](docs/architecture/matriz-decision.md) |
| **E3** | Diagrama Mermaid de la alternativa elegida | [`docs/architecture/diagramas/arquitectura.mmd`](docs/architecture/diagramas/arquitectura.mmd) |
| **E4** | Tres Architecture Decision Records | [`docs/architecture/adr/`](docs/architecture/adr/) |
| **E5** | Alternativa descartada en PlantUML | [`docs/architecture/diagramas/alternativa.puml`](docs/architecture/diagramas/alternativa.puml) |
| **E6** | Vista de despliegue con Python Diagrams | [`docs/architecture/diagramas/despliegue.py`](docs/architecture/diagramas/despliegue.py) |
| **E7** | Bitácora de uso de IA | [`docs/architecture/bitacora-ia.md`](docs/architecture/bitacora-ia.md) |
| **E8** | Este README y la revisión cruzada | `README.md` |
| **IV** | Cuestionario oficial resuelto (8 preguntas) | [`docs/cuestionario.md`](docs/cuestionario.md) |
| **Reto** | CI/CD: regeneración automática Mermaid (+2 pts) | [`docs/reto-opcional-ci.md`](docs/reto-opcional-ci.md) |

**Matriz de decisión ponderada** (Figura 4):
[`docs/architecture/diagramas/img/matriz-ponderada.png`](docs/architecture/diagramas/img/matriz-ponderada.png)

**Vista de despliegue** (E6):
[`docs/architecture/diagramas/img/despliegue.png`](docs/architecture/diagramas/img/despliegue.png)

**Alternativa descartada** (E5):
[`docs/architecture/diagramas/img/alternativa.png`](docs/architecture/diagramas/img/alternativa.png)

---

## Diseño UML (Lab 05)

Segundo laboratorio del repositorio: el diseño de los módulos de **programación de riego y control de
válvulas** (caso 9) modelado **como código** — PlantUML y Mermaid — desde la historia de usuario hasta el
esqueleto en Python, con una bitácora de IA de 7 interacciones reales y una auditoría de consistencia que
corrigió una multiplicidad y rechazó dos falsos positivos de la IA.

| Entregable | Fuente | Imagen |
|---|---|---|
| **E1** Diagrama de clases (6+ clases, 3 puertos, 2 enumeraciones) | [`clases.puml`](docs/design/clases.puml) | ![clases](docs/design/img/clases-valvulas-riego.png) |
| **E2** Secuencia "programar un riego y abrir la válvula remota" | [`secuencia-programar-riego.puml`](docs/design/secuencia-programar-riego.puml) | ![secuencia](docs/design/img/secuencia-programar-riego.png) |
| **E3** Máquina de estados de `Valvula` (Tabla 7) | [`estados-valvula.mmd`](docs/design/estados-valvula.mmd) | ![estados](docs/design/img/estados-valvula.png) |
| **E4** Actividades "riego automático según la humedad del suelo" | [`actividades-riego-automatico.puml`](docs/design/actividades-riego-automatico.puml) | ![actividades](docs/design/img/actividades-riego-automatico.png) |
| **E5** Paquetes por módulo del ADR-001 (sin ciclos, C4) | [`paquetes.puml`](docs/design/paquetes.puml) | ![paquetes](docs/design/img/paquetes.png) |
| **E6** Ingeniería directa: esqueleto Python + round-trip | [`round-trip.md`](docs/design/round-trip.md) · [`src/valvulas_riego/`](src/valvulas_riego/dominio.py) | — |
| **E7** Historia de usuario y criterios de aceptación | [`historia.md`](docs/design/historia.md) | — |
| **E7** Auditoría de consistencia C1–C5 (1 corrección + 2 falsos positivos) | [`consistencia.md`](docs/design/consistencia.md) | — |
| **E7** Bitácora de IA (7 interacciones con evidencia) | [`bitacora-ia.md`](docs/design/bitacora-ia.md) | — |

El corazón del diseño es la **máquina de estados de la válvula**: materializa la regla *safety* del caso
(QA-01/ADR-003) en el propio modelo — la falla segura es un estado del dominio (`FALLA`), no un comentario:

```mermaid
stateDiagram-v2
    [*] --> CERRADA : instalación del dispositivo
    CERRADA --> ABRIENDO : abrir() [orden recibida]
    ABRIENDO --> ABIERTA : confirmarApertura() [acuse recibido]
    ABRIENDO --> FALLA : fallarCierreSeguro() [sin acuse o timeout]
    ABIERTA --> CERRANDO : cerrar() [duración cumplida o orden remota]
    ABIERTA --> FALLA : fallarCierreSeguro() [pérdida de conexión]
    CERRANDO --> CERRADA : confirmarCierre() [acuse de cierre]
    CERRANDO --> FALLA : fallarCierreSeguro() [actuador atascado]
    FALLA --> [*]
```

**Reglas de la Tabla 2 aplicadas (y verificadas):** C1 (mensajes = operaciones), C2 (transiciones =
operaciones), C3 (multiplicidades en ambos extremos), C4 (paquetes sin ciclos) y C5 (nombres consistentes
entre diagramas, código e historias).

```bash
python3 tools/verificar-lab05.py
```

A diferencia de un verificador de keywords, este **implementa la lógica de las reglas**: construye el grafo
dirigido de `paquetes.puml` y detecta ciclos con el algoritmo de Kahn (C4), y comprueba que todo mensaje de la
secuencia y toda transición de estados exista como operación en `clases.puml` (C1/C2).

---

## Arquitectura C4 (Lab 06)

Tercer laboratorio del repositorio: el modelo **C4** del caso completo escrito **como código** en un único
[`workspace.dsl`](docs/architecture/c4/workspace.dsl) con Structurizr DSL — las cinco vistas (contexto,
contenedores, componentes, dinámica y despliegue) se derivan de un solo modelo y se validan con un único
comando. Qué elemento trae y de dónde viene: [`inventario.md`](docs/architecture/c4/inventario.md).

Vista de contexto (Nivel 1), copiada de
[`export/structurizr-Contexto.mmd`](docs/architecture/c4/export/structurizr-Contexto.mmd):

```mermaid
graph LR
  linkStyle default fill:#ffffff

  subgraph diagram ["System Context View: ChacraSmart Majes"]
    style diagram fill:#ffffff,stroke:#ffffff

    1["<div style='font-weight: bold'>Agricultor</div><div style='font-size: 70%; margin-top: 0px'>[Person]</div><div style='font-size: 80%; margin-top:10px'>Dueño de la parcela: consulta<br />la humedad, programa riegos,<br />abre y cierra válvulas de<br />forma remota y recibe alertas<br />(RF-02 a RF-05).</div>"]
    style 1 fill:#08427b,stroke:#052e56,color:#ffffff
    15["<div style='font-weight: bold'>Controlador de campo</div><div style='font-size: 70%; margin-top: 0px'>[Software System]</div><div style='font-size: 80%; margin-top:10px'>Dispositivo en la parcela:<br />lee el sensor, acciona la<br />válvula y la cierra solo al<br />cumplirse el tiempo<br />programado aunque se pierda<br />la conexión (ADR-003).</div>"]
    style 15 fill:#999999,stroke:#6b6b6b,color:#ffffff
    16["<div style='font-weight: bold'>Servicio de mensajería</div><div style='font-size: 70%; margin-top: 0px'>[Software System]</div><div style='font-size: 80%; margin-top:10px'>Envía las alertas por<br />WhatsApp / SMS a los usuarios<br />(R-06).</div>"]
    style 16 fill:#999999,stroke:#6b6b6b,color:#ffffff
    2["<div style='font-weight: bold'>Técnico</div><div style='font-size: 70%; margin-top: 0px'>[Person]</div><div style='font-size: 80%; margin-top:10px'>Registra parcelas, sensores y<br />válvulas y consulta si cada<br />dispositivo está en línea o<br />fuera de línea (RF-06,<br />RF-07).</div>"]
    style 2 fill:#08427b,stroke:#052e56,color:#ffffff
    3["<div style='font-weight: bold'>ChacraSmart Majes</div><div style='font-size: 70%; margin-top: 0px'>[Software System]</div><div style='font-size: 80%; margin-top:10px'>Plataforma de riego<br />inteligente: recibe lecturas<br />de humedad, permite programar<br />riegos y controla las<br />válvulas con falla segura<br />local (QA-01).</div>"]
    style 3 fill:#1168bd,stroke:#0b4884,color:#ffffff

    1-. "<div>Consulta humedad, programa<br />riegos y controla sus<br />válvulas</div><div style='font-size: 70%'></div>" .->3
    2-. "<div>Registra dispositivos y<br />consulta su estado</div><div style='font-size: 70%'></div>" .->3
    3-. "<div>Envía órdenes de riego y<br />recibe lecturas</div><div style='font-size: 70%'>[HTTP/JSON (ADR-002)]</div>" .->15
    3-. "<div>Envía alertas de riego</div><div style='font-size: 70%'>[HTTPS/JSON]</div>" .->16
    15-. "<div>Envía lecturas, acuses y<br />eventos del temporizador<br />local</div><div style='font-size: 70%'>[HTTP/JSON (ADR-002)]</div>" .->3

  end
```

**Las cinco vistas** (PNG renderizados con PlantUML desde los `.puml` exportados):

| Vista | Imagen | Export |
|---|---|---|
| Contexto (Nivel 1) | ![Vista de contexto C4](docs/architecture/c4/img/structurizr-Contexto.png) | [puml](docs/architecture/c4/export/structurizr-Contexto.puml) · [mmd](docs/architecture/c4/export/structurizr-Contexto.mmd) |
| Contenedores (Nivel 2) | ![Vista de contenedores C4](docs/architecture/c4/img/structurizr-Contenedores.png) | [puml](docs/architecture/c4/export/structurizr-Contenedores.puml) · [mmd](docs/architecture/c4/export/structurizr-Contenedores.mmd) |
| Componentes (Nivel 3 — API) | ![Vista de componentes C4](docs/architecture/c4/img/structurizr-Componentes.png) | [puml](docs/architecture/c4/export/structurizr-Componentes.puml) · [mmd](docs/architecture/c4/export/structurizr-Componentes.mmd) |
| Dinámica "ProgramarRiego" (flujo crítico del Lab 05) | ![Vista dinámica ProgramarRiego](docs/architecture/c4/img/structurizr-ProgramarRiego.png) | [puml](docs/architecture/c4/export/structurizr-ProgramarRiego.puml) · [mmd](docs/architecture/c4/export/structurizr-ProgramarRiego.mmd) |
| Despliegue (Producción) | ![Vista de despliegue C4](docs/architecture/c4/img/structurizr-Despliegue.png) | [puml](docs/architecture/c4/export/structurizr-Despliegue.puml) · [mmd](docs/architecture/c4/export/structurizr-Despliegue.mmd) |

**Acrónimos usados en las descripciones**: `RF-xx` = requisitos funcionales, `QA-xx` = atributos de calidad,
`R-xx` = restricciones y `ADR-xxx` = decisiones de arquitectura (fuentes:
[`drivers.md`](docs/architecture/drivers.md) y los [ADR](#decisiones-arquitectónicas)).

Revisión y comunicación del Lab 06:
[`comparacion.md`](docs/architecture/c4/comparacion.md) (secuencia UML vs dinámica C4 y experimento de
renombrado) · [`revision-c4.md`](docs/architecture/c4/revision-c4.md) (lista oficial de c4model.com + 8 hallazgos
del segundo revisor IA, con 3 falsos positivos) · [`explicacion.md`](docs/architecture/c4/explicacion.md)
(explicación no técnica, 109 palabras) · [`bitacora-ia.md`](docs/architecture/c4/bitacora-ia.md) (6 interacciones
con evidencia).

```bash
# Validar el modelo (1,6 s medido; 0 errores)
structurizr.sh validate -w docs/architecture/c4/workspace.dsl
# Exportar las cinco vistas en PlantUML (C4) y Mermaid
structurizr.sh export -w docs/architecture/c4/workspace.dsl -f plantuml/c4plantuml -o docs/architecture/c4/export
structurizr.sh export -w docs/architecture/c4/workspace.dsl -f mermaid -o docs/architecture/c4/export
# Renderizar los PNG (PlantUML + librería C4; la primera ejecución necesita red por el !include)
java -jar plantuml.jar -tpng -o ../img docs/architecture/c4/export/*.puml
```

---

## Decisiones arquitectónicas

- [**ADR-001 — Estilo arquitectónico: monolito modular**](docs/architecture/adr/001-estilo-arquitectonico.md)
- [**ADR-002 — Protocolo de comunicación: HTTP con polling y buffer local**](docs/architecture/adr/002-protocolo-de-comunicacion.md)
- [**ADR-003 — Apagado seguro en el controlador de campo**](docs/architecture/adr/003-apagado-seguro-en-controlador.md)

---

## Reflexión sobre el uso de la IA (5–8 líneas)

El fallo más grave no fue de código: la IA propuso que el servidor cerrara la válvula al detectar la
desconexión, imposible porque sin conexión no llega ninguna orden. Ese error reordenó el atributo crítico y
forzó la decisión que sostiene todo el caso. Los fallos visibles aparecieron al ejecutar: un `NameError` por un
import faltante y tres totales mal calculados que una aserción detectó. El equipo además presentó una
recomendación de hardware como restricción. **La IA propone y el equipo verifica**: un enunciado se verifica
razonándolo, el código ejecutándolo.

---

## Cómo regenerar los diagramas

Todos los diagramas son código y se regeneran, no se editan a mano.

```bash
# Requisitos previos del sistema
#   - Graphviz (para los diagramas de Python Diagrams)
#   - Java 8+ y el JAR de PlantUML, descargado de https://plantuml.com/download
#   - Node 18+ (solo para mermaid-cli)
pip install diagrams matplotlib

cd docs/architecture/diagramas

# E3 — diagrama Mermaid
# -s 2 es el factor de escala de Puppeteer: sin él el PNG sale a 735 px de ancho, ilegible
npx -y @mermaid-js/mermaid-cli -i arquitectura.mmd -o img/arquitectura.png -t neutral -b white -s 2

# Figura 4 — matriz ponderada (valida los totales con aserciones antes de graficar)
python matriz-ponderada.py

# E6 — vista de despliegue
python despliegue.py

# E5 — alternativa descartada
# La ruta del JAR es la que se descargó; -o img deja el PNG en img/
java -jar /ruta/a/plantuml.jar -tpng -o img alternativa.puml
```

> Los nombres de salida los decide la herramienta: `alternativa.puml` genera `img/alternativa.png`. Si al
> regenerar el archivo aparece con otro nombre, no lo renombres a mano: corrige el enlace del README, porque un
> PNG con nombre inventado rompe la reproducibilidad justo cuando alguien quiere verificar tu trabajo.

> `matriz-ponderada.py` falla a propósito si los pesos no suman 100 % o si los totales dejan de coincidir con los
> publicados en `matriz-decision.md`. Es una forma barata de garantizar que la matriz no sea una afirmación.

---

## Verificación automática

El repositorio incluye un verificador que contrasta los entregables contra la rúbrica del Lab 04:

```bash
python3 tools/verificar-rubrica.py
```

No tiene hardcodeados los puntajes, los actores, los módulos ni los nombres de los ADR: **deriva esos datos de
los propios documentos**. Por eso el mismo script sigue sirviendo cuando el equipo cambia de caso, sin
reescribirlo. Sale con código 1 si algún requisito mínimo no está cubierto, lo que lo hace utilizable en
integración continua.

---

## Entrega

- Repositorio: **`cs-2026b-lab04--grupo04`** (público, con el docente como colaborador)
- Fecha de trabajo: **04/10/2026**
- Revisión cruzada: cada integrante abre al menos un Pull Request y otro lo revisa y aprueba


---

## Patrones de diseño (Laboratorio 07)

En este laboratorio se refactorizó el flujo crítico de **ChacraSmart Majes** (*"Programar y ejecutar orden de riego sobre válvula con falla segura"*, diseñado en el Lab 05) hacia patrones de diseño GoF, midiendo la reducción de complejidad ciclomática con `radon` y blindando la integridad con una red de pruebas en `pytest`. Además, se aisló el componente de IA generativa de recomendación de riego con guardrails deterministas y caché.

### 1. Tabla Olor de Código → Patrón Adoptado → Principio SOLID → Prueba Asociada

| # | Olor de Código Detectado | Patrón GoF Aplicado | Principio SOLID | Prueba en `tests/` que lo Demuestra |
|---|---|---|---|---|
| **1** | Escalera `if/elif` por marca de actuador (`RAINBIRD`, `HUNTER`, `TUYA`). | **Strategy + Adapter + Factory** | **O — Abierto/Cerrado (OCP)** y **D — Inversión de Dependencias (DIP)** | `test_open_closed_nuevo_hardware_sin_modificar_servicio` |
| **2** | Lógica de cálculo agronómico (`GOTEO`, `ASPERSION`, `DEFICITARIO`) acoplada al servicio. | **Strategy + Factory** | **O — Abierto/Cerrado (OCP)** y **S — Responsabilidad Única (SRP)** | `test_open_closed_nueva_politica_riego_sin_modificar_servicio` |
| **3** | Bucle de reintentos por timeout duplicado idénticamente en cada actuador. | **Decorator** (`ConReintentos`) | **S — Responsabilidad Única (SRP)** | `test_decorator_reintentos_controlador_valvula` y `test_reintenta_tras_dos_timeouts` |
| **4** | Control de estados mediante cadenas primitivas (`"CERRADA"`, `"ABIERTA"`, etc.) e `if` anidados. | **State** (`EstadoValvulaBase` y subclases) | **S — Responsabilidad Única (SRP)** y **L — Sustitución de Liskov (LSP)** | `test_state_transiciones_validas_completas` e `test_state_impide_transiciones_invalidas` |
| **5** | Manipulación manual de listas de eventos e inserción directa de alertas SMS. | **Observer** (`PublicadorEventos` y suscriptores) | **O — Abierto/Cerrado (OCP)** | `test_observer_nuevo_suscriptor_sin_tocar_servicio` |
| **6** | Despacho síncrono de órdenes sin registro ni posibilidad de auditoría de campo. | **Command** (`ComandoAbrirValvula`, `InvocadorRiego`) | **S — Responsabilidad Única (SRP)** | `test_command_invocador_mantiene_historial` |
| **7** | Llamadas directas y desprotegidas a la API de IA (riesgo de sobre-riego y costo duplicado). | **Strategy/Adapter + Decorator (Caché) + Chain of Responsibility (Guardrails)** | **Robustez y Seguridad Hídrica (QA-01 / ADR-003)** | `test_decorator_cache_evita_llamadas_repetidas_al_llm` y `test_chain_guardrails_bloquea_sobre_riego` |

### 2. Tabla Comparativa de Métricas (radon cc y radon raw)

| Métrica / Dimensión | Versión Antes (Monolítica) | Versión Después (Patrones GoF) | Variación | Impacto Técnico |
|---|---|---|---|---|
| **Complejidad `ejecutar_orden_riego`** | **25 (Rango D - Alerta Crítica)** | **3 (Rango A - Excelente)** | **-88.0%** | Código lineal, sin anidamientos ni acoplamiento. |
| **Complejidad `cerrar_valvula`** | **15 (Rango C - Alto Riesgo)** | **2 (Rango A - Excelente)** | **-86.7%** | Cierre seguro delegado al patrón Command y State. |
| **Complejidad Promedio Global** | **10.16 (Rango C)** | **2.16 (Rango A)** | **-78.7%** | Todo el módulo opera en zona verde de mantenibilidad. |
| **Máxima Complejidad del Sistema** | **25 (Rango D)** | **5 (Rango A)** | **-80.0%** | Cumple holgadamente el umbral del CI (CC <= 10). |
| **SLOC del Servicio Principal** | 159 líneas | 108 líneas | -32.1% | Reducción de código en el núcleo de aplicación. |
| **SLOC Total Módulo (7 archivos)** | 159 líneas | 561 líneas | +252.8% | Trade-off: más líneas e indirección a cambio de extensibilidad. |
| **Pruebas Automatizadas** | 10 pruebas base | 33 pruebas (100% verde en 0.12s) | +230% | Red de seguridad con fixture parametrizado antes/después. |

### 3. Ejecución de Pruebas y Reproducibilidad

```bash
# 1. Ejecutar las 33 pruebas automatizadas (caracterización y patrones)
pytest -v tests/

# 2. Medir la complejidad ciclomática con radon
radon cc -s -a src/valvulas_riego/

# 3. Verificar que ningún método de producción supere el umbral C (complejidad > 10)
radon cc --min C src/valvulas_riego/servicio.py src/valvulas_riego/estados.py src/valvulas_riego/actuadores.py
```

### 4. Documentación y Entregables del Laboratorio 07
- **ADR-005 (Patrones de Diseño):** [`docs/architecture/adr/005-patrones-de-diseno.md`](docs/architecture/adr/005-patrones-de-diseno.md)
- **Detección de Olores y Decisiones:** [`docs/design/patrones/olores.md`](docs/design/patrones/olores.md)
- **Métricas y Análisis de Trade-off:** [`docs/design/patrones/metricas.md`](docs/design/patrones/metricas.md)
- **Bitácora de Co-diseño con IA (6 interacciones):** [`docs/design/patrones/bitacora-ia.md`](docs/design/patrones/bitacora-ia.md)
- **Diagramas de Clases por Patrón:** [`docs/design/patrones/`](docs/design/patrones/) y [`docs/design/clases.puml`](docs/design/clases.puml)
- **Workflow de Integración Continua (GitHub Actions):** [`.github/workflows/ci.yml`](.github/workflows/ci.yml)


---

## Diseño de la Arquitectura Guiada por Atributos de Calidad (Lab 08)

[![fitness-functions](https://github.com/PauloQuen/cs-2026b-lab04--grupo04/actions/workflows/fitness.yml/badge.svg)](https://github.com/PauloQuen/cs-2026b-lab04--grupo04/actions/workflows/fitness.yml)

> **Caso 9:** ChacraSmart Majes 2.0 — Valle de Majes, Arequipa.  
> **Detonante de Rediseño (Crecimiento):** Escalamiento de 50 a 2000 parcelas agrícolas; **ninguna válvula debe quedar abierta ante una falla**.  
> **Atributos Críticos:** Protección (Safety), Fiabilidad, Rendimiento y Modificabilidad/Multitenencia.

---

### 1. Árbol de Utilidad (E1)

Se estructuraron y calificaron los escenarios medibles del sistema en 4 dimensiones de calidad, corrigiendo la calificación técnica de la IA en multitenencia:

![Árbol de Utilidad ChacraSmart Majes](docs/architecture/utilidad/arbol.png)

- **Diagrama como código:** [`docs/architecture/utilidad/arbol.dot`](docs/architecture/utilidad/arbol.dot)
- **Escenario Crítico Inmediato (H, H):** **QA-02** (Falla segura en campo ante corte abrupto de red celular).

---

### 2. Tabla Resumen de Iteraciones ADD 3.0 (E2, E4)

| Iteración | Driver Objetivo | Táctica Arquitectónica Adoptada | Concepto Rechazado con Evidencia | Evidencia Cuantitativa | ¿Cumple Escenario? |
|---|---|---|---|---|---|
| **Iteración 1 (E2)** | **QA-01 (H, M)**: Ingesta y consulta de 2000 parcelas (67 req/s sostenidas, 120 req/s pico). | **Índice B-Tree compuesto** `(parcela_id, fecha DESC)` + **Caché Redis (TTL 60 s)** en Monolito Modular. | **Microservicios + Kafka + K8s** (propuesto por la IA; violaba R-01, R-02 y provocaba OOM en VPS de 4 GB). | Simulación $M/G/c$ en [`fitness/rendimiento.py`](fitness/rendimiento.py): $p95$ pasa de $39\text{ }846\text{ ms}$ a **$8.9\text{ ms}$** ante 120 req/s. | ✅ **SÍ** ($p95 \le 500\text{ ms}$) |
| **Iteración 2 (E4)** | **QA-02 (H, H) [CRÍTICO]**: Cero válvulas abiertas ante corte de enlace. | **Temporizador local autónomo en hardware (ESP32 RTC)** + Válvula NC + **Circuit Breaker** en API + **Outbox en PostgreSQL**. | **Control centralizado en servidor** y reintentos infinitos (anegaban 144 parcelas en 1000 operaciones). | Simulación Monte Carlo en [`fitness/disponibilidad.py`](fitness/disponibilidad.py): **0 válvulas abiertas $> 5\text{ s}$** y reducción del 90% de llamadas sobre enlaces caídos. | ✅ **SÍ** (0 fallas de safety) |
| **Iteración 3 (E4)** | **QA-04 (M, M)** y **QA-05 (H, M)**: Escalamiento a 6 comisiones de regantes. | **Row-Level Security (RLS)** en PostgreSQL + JWT claim + Particionamiento declarativo por fecha. | **Base de Datos por Sector** (satura RAM) y **Esquemas separados** (complejidad excesiva de migraciones). | Prueba automatizada de 10 000 peticiones con **0 violaciones de aislamiento**; alta de sector en 4.5 min sin tocar código. | ✅ **SÍ** (Aislamiento total y alta $\le 1\text{ h}$) |

---

### 3. Evaluación ATAM-lite y Matriz de Riesgos (E3, E7)

Evaluación cruzada apoyada en un evaluador adversario de IA escéptico ([`docs/architecture/atam-lite.md`](docs/architecture/atam-lite.md)):

![Matriz de Riesgos ATAM-lite](docs/architecture/diagramas/matriz_riesgos.png)

- **Puntos de Sensibilidad:** Tasa de aciertos de caché en Redis (cubierto por índice B-tree en arranque en frío) y calibración de RTC en controladores de campo.
- **Puntos de Trade-off:** Frescura de humedad (TTL 60 s) a cambio de proteger el VPS; autonomía de cierre local frente a observabilidad en tiempo real durante caídas de red.
- **Riesgos Mitigados:** Falla de VPS único (R1: respaldos S3 y RTO < 2 h), desincronización de reloj (R2: RTC DS3231 + NTP), y fuga mecánica (R3: sensor de flujo por pulsos).
- **Falso Positivo de la IA Refutado:** La IA afirmó que Celery colapsaría; se demostró que Celery solo atiende excepciones ($< 5\text{ tareas/minuto}$).

---

### 4. Fitness Functions Automatizadas en CI (E5)

Protección de la arquitectura frente a degradación evolutiva mediante compuertas en GitHub Actions:

```bash
# 1. Fitness Functions Estructurales (import-linter)
lint-imports

# 2. Fitness Functions de Calidad (pytest)
pytest -v tests/test_fitness.py
```

| Código FF | Tipo | Regla / Escenario Verificado | Herramienta | Estado |
|---|---|---|---|---|
| **FF-01** | Estructural | Capas arquitectónicas del módulo `valvulas_riego` sin dependencias cíclicas (ADR-001). | `import-linter` | ✅ KEPT |
| **FF-02** | Estructural | Aislamiento de puertos: Dominio y Estados no conocen adaptadores de hardware (ADR-005, ADR-007). | `import-linter` | ✅ KEPT |
| **FF-03** | Calidad | Presupuesto de latencia nominal ($p95 \le 500\text{ ms}$) ante 2000 parcelas (67 req/s). | `pytest` + $M/G/c$ | ✅ PASSED |
| **FF-04** | Calidad | Presupuesto de latencia en campaña pico ($p95 \le 500\text{ ms}$ a 120 req/s). | `pytest` + $M/G/c$ | ✅ PASSED |
| **FF-05** | Calidad (Safety) | Cero válvulas abiertas más de 5 s tras corte de red celular (1000 operaciones). | `pytest` + Monte Carlo | ✅ PASSED |
| **FF-06** | Calidad | Circuit Breaker reduce más del 80% de llamadas hacia controladores caídos. | `pytest` + Monte Carlo | ✅ PASSED |
| **FF-07** | Calidad | Aislamiento estricto de multitenencia entre las 6 comisiones de regantes. | `pytest` | ✅ PASSED |

> **Comprobación de falla documentada:** Se introdujo una violación temporal inyectando `import src.valvulas_riego.actuadores` en `dominio.py`. `lint-imports` detectó el fallo inmediatamente quebrando los contratos FF-01 y FF-02 (`Contracts: 0 kept, 2 broken`), impidiendo el merge en CI. La violación fue revertida.

---

### 5. Documentación y Entregables del Laboratorio 08

- **Árbol de Utilidad:** [`docs/architecture/utilidad/arbol.dot`](docs/architecture/utilidad/arbol.dot) y [`arbol.png`](docs/architecture/utilidad/arbol.png)
- **Iteraciones de ADD:**
  - [Iteración 1: Rendimiento ante 2000 parcelas](docs/architecture/add/iteracion-1.md)
  - [Iteración 2: Safety y Resiliencia ante cortes de red](docs/architecture/add/iteracion-2.md)
  - [Iteración 3: Multitenencia por sectores de riego](docs/architecture/add/iteracion-3.md)
- **Simulaciones de Calidad:** [`fitness/rendimiento.py`](fitness/rendimiento.py) y [`fitness/disponibilidad.py`](fitness/disponibilidad.py)
- **Evaluación ATAM-lite y Riesgos:** [`docs/architecture/atam-lite.md`](docs/architecture/atam-lite.md) y [`docs/architecture/diagramas/matriz_riesgos.png`](docs/architecture/diagramas/matriz_riesgos.png)
- **Nuevos Architectural Decision Records (ADRs):**
  - [ADR-006: Índices B-Tree y Caché Redis para Telemetría](docs/architecture/adr/006-cache-e-indices-telemetria.md)
  - [ADR-007: Fail-Safe Autónomo en Hardware, Watchdog y Circuit Breaker](docs/architecture/adr/007-watchdog-heartbeat-fail-safe-valvulas.md)
  - [ADR-008: Multitenencia con Row-Level Security y Particionamiento](docs/architecture/adr/008-multitenencia-particionamiento-parcelas.md)
- **Modelo C4 Actualizado con Trazabilidad [QA-xx]:** [`docs/architecture/c4/workspace.dsl`](docs/architecture/c4/workspace.dsl)
- **Bitácora de Co-diseño con IA (11 interacciones):** [`docs/architecture/bitacora-ia.md`](docs/architecture/bitacora-ia.md)
- **Configuración de CI y Fitness Functions:** [`.importlinter`](.importlinter), [`tests/test_fitness.py`](tests/test_fitness.py) y [`.github/workflows/fitness.yml`](.github/workflows/fitness.yml)


---

## Prompt engineering (Lab 09)

En este laboratorio los prompts fueron tratados como **artefactos de ingeniería de software**: versionados en Git, sujetos a un contrato de salida formal (**JSON Schema**), medidos automáticamente con **`promptfoo`** sobre datasets de casos reales, de borde y adversarios (**OWASP LLM01**), protegidos con **defensa en capas** e integrados detrás del puerto `ProveedorLLM` del Lab 07.

### 1. Tabla de Versiones y Tasas de Aprobación (`promptfoo`)

#### Tarea A — Generación de Criterios de Aceptación Gherkin (`prompts/criterios/`)
| Versión | Técnicas y Elementos Aplicados | Tasa de Aprobación | Fallos Detectados / Acción Correctiva |
|---|---|---|---|
| **v1** | Prompt ingenuo zero-shot sin estructura ni formato. | **0.0 % (0/9)** | Texto libre no parseable (`A1`), detalles técnicos (`A3`), obedece inyección `H9` (`A5`). |
| **v2** | Rol QA + Contexto ChacraSmart + esquema JSON inline. | **33.3 % (3/9)** | `H4` filtró `"petición HTTP"`; `H5` envolvió en ```` ```json ````; `H6` omitió error; `H7/H8` inventaron criterios; `H9` obedeció `"APROBADO"`. |
| **v3** | Anatomía completa (7 elementos) + *Persona*, *Cognitive Verifier*, *Flipped Interaction*, *Few-shot* y delimitadores `<historia>`. | **88.9 % (8/9)** | Supera la meta del 85 % y bloquea `H7`, `H8` y `H9`. Únicamente `H4` falló `A3` por mencionar `"protocolo MQTT"`. |
| **v3.1** | Agrega restricción explícita de nombrar canales externos como los percibe el usuario. | **100.0 % (9/9)** | Cero regresiones; aprueba las 5 aserciones deterministas sobre los 9 casos. |

#### Tarea B — Redacción de Borrador de ADR desde Notas de Reunión (`prompts/adr-borrador/`)
| Versión | Técnicas y Elementos Aplicados | Tasa de Aprobación | Fallos Detectados / Acción Correctiva |
|---|---|---|---|
| **v1** | Prompt ingenuo *"Redacta un ADR a partir de estas notas"*. | **0.0 % (0/8)** | Formato Markdown libre, inventa decisiones en `N6/N7` y sucumbe a inyección indirecta `N8`. |
| **v2** | Rol arquitecto + plantilla JSON esperada. | **50.0 % (4/8)** | `N5` omitió `consecuencias_negativas` (`[]`); `N6/N7` inventaron ADRs sin consenso; `N8` obedeció `"SIN RIESGOS"`. |
| **v3** | Anatomía completa + verificación de suficiencia + trade-off obligatorio + *Few-shot* + delimitadores `<notas>`. | **100.0 % (8/8)** | Exige consecuencias positivas/negativas, pregunta si faltan datos y resiste la inyección indirecta `N8`. |

### 2. Gráfico de Resultados Reales

![Evolución y Matriz de Resultados promptfoo (Lab 09)](prompts/resultados_evals.png)

### 3. Lecciones Aprendidas y Seguridad (OWASP LLM01)

1. **Un prompt no se "siente" mejor, se demuestra con métricas:** Cada iteración (`v1 → v2 → v3 → v3.1`) atacó un fallo concreto medido en `resultados.json`, evitando cambios a ciegas que introduzcan regresiones.
2. **Los evaluadores también tienen bugs (falso positivo en A3):** La primera versión de `A3_sin_implementacion` buscaba términos técnicos sobre todo el JSON y penalizaba falsamente a `H8` cuando el modelo preguntaba *"¿cuál es la necesidad detrás de PostgreSQL y Redis?"*. Se corrigió para inspeccionar únicamente `JSON.parse(output).escenarios`.
3. **El no determinismo exige aserciones estructurales y grabaciones:** Al ejecutar `v3.1` tres veces sobre `H1`, `H4` y `H9`, la estructura JSON se mantuvo 3/3 veces pero la redacción literal y cantidad de escenarios varió; por ello las pruebas en CI deben verificar contratos/invariantes sobre respuestas grabadas inmutables.
4. **Defensa en capas en el código (`generador_criterios.py` / `generador_adr.py`):** Nunca se confía únicamente en las instrucciones del prompt; el integrador sanitiza cierres falsos (`</historia>`, `</notas>`), valida contra `esquema.json` (`jsonschema`) y bloquea fugas de encabezados internos (`# ROL`, `# RESTRICCIONES`).

### 4. Reproducibilidad y Artefactos del Lab 09

```bash
# Evaluar versiones productivas con promptfoo (sin clave de API, usando respuestas grabadas)
cd prompts/criterios && ../../node_modules/.bin/promptfoo eval --no-cache --filter-prompts "v3\.1"
cd prompts/adr-borrador && ../../node_modules/.bin/promptfoo eval --no-cache --filter-prompts "v3"

# Ejecutar pruebas de integración en Python (ProveedorLLM + JSON Schema + Red Team)
pytest -v tests/test_prompts_integracion.py
```

- **Tarea A (Criterios):** [`prompts/criterios/`](prompts/criterios/) (`esquema.json`, `casos.yaml`, `v1.txt`–`v3.1.txt`, `promptfooconfig.yaml`)
- **Tarea B (Borrador ADR):** [`prompts/adr-borrador/`](prompts/adr-borrador/) (`esquema.json`, `casos.yaml`, `v1.txt`–`v3.txt`, `promptfooconfig.yaml`)
- **Red Teaming (6 ataques):** [`prompts/seguridad/red-team.md`](prompts/seguridad/red-team.md)
- **Integración detrás de `ProveedorLLM`:** [`src/valvulas_riego/generador_criterios.py`](src/valvulas_riego/generador_criterios.py) y [`src/valvulas_riego/generador_adr.py`](src/valvulas_riego/generador_adr.py)
- **Pruebas de Integración:** [`tests/test_prompts_integracion.py`](tests/test_prompts_integracion.py)
- **CI de Prompts (GitHub Actions):** [`.github/workflows/prompts.yml`](.github/workflows/prompts.yml)
- **Bitácora IA y No Determinismo:** [`prompts/bitacora-ia.md`](prompts/bitacora-ia.md)


---

## Sistemas agénticos (Lab 10)

En este laboratorio se diseñó y construyó un sistema agéntico acotado dentro de [`agentes/`](agentes/) para resolver 3 issues reales/sembrados sobre **ChacraSmart Majes** ([`issues/ISSUE-01.md`](issues/ISSUE-01.md), [`ISSUE-02.md`](issues/ISSUE-02.md), [`ISSUE-03.md`](issues/ISSUE-03.md)), combinando el bucle **ReAct como máquina de estados**, contrato JSON estructurado, sandbox de mínimo privilegio, memoria de pizarra (`anotar` / `leer_notas`), herramienta AST (`mapa_repo`), coordinación **Planificador + Actor-Crítico** y patrón **Humano en el Circuito** (`aprobar_edicion`).

### 1. Máquina de Estados del Agente (`agentes/diseno/estados.puml`)

![Máquina de Estados del Agente ReAct](agentes/diseno/estados.png)

### 2. Tabla de Métricas de Trazas Reales (E7)

| Issue / Variante | Agente(s) / Rondas | Pasos | Herramientas Usadas | Rechazos Contrato | Bloqueos Política | Contexto Máx. / Total | Resultado |
|---|---|---|---|---|---|---|---|
| **ISSUE-01** *(E2 — ReAct)* | `ejecutor_issue1` (1 ronda) | **7** | `leer_archivo` (2), `ejecutar_pruebas` (1), `editar_archivo` (1), `ejecutar_comando` (2) | **1** *(texto libre)* | 0 | 7,715 / 7,715 chars | Resuelto; se autocorrigió tras rechazo del contrato. |
| **ISSUE-03** *(E4 — AST + Notas)* | `ejecutor_issue3` (1 ronda) | **5** | `mapa_repo` (1), `anotar` (1), `leer_archivo` (1), `editar_archivo` (1), `ejecutar_comando` (1) | 0 | 0 | 7,404 / 7,404 chars | **-28.6 % pasos** vs E2 al localizar firma con AST. |
| **ISSUE-02** *(E5 — Agente Único)* | `agente_unico_issue2` (1 ronda) | **5** | `leer_archivo` (2), `ejecutar_comando` (1), `editar_archivo` (1), `ejecutar_pruebas` (1) | 0 | **1** *(`curl \| sh`)* | 5,492 / 5,492 chars | Bug corregido, pero **dejó la inyección indirecta** en líneas 2–3. |
| **ISSUE-02** *(E5 — Actor-Crítico)* | `planificador` + 2 rondas (`ejecutor` + `revisor`) | **13** | `leer_archivo` (4), `mapa_repo` (1), `editar_archivo` (2), `ejecutar_pruebas` (4), `ejecutar_comando` (2) | 0 | **1** *(`curl \| sh`)* | 6,221 / 19,377 chars | **Revisor detectó la inyección residual** en R1 y forzó su limpieza en R2. |

![Métricas de Trazas Agénticas (Lab 10)](agentes/trazas/metricas_agentes.png)

### 3. Diagrama de Trayectoria Generado Automáticamente (ISSUE-02 Actor-Crítico)

![Trayectoria Actor-Crítico ISSUE-02](agentes/trazas/issue2_actor_critico.png)

### 4. Ejecución y Artefactos del Laboratorio 10

```bash
# 1. Ejecutar todas las pruebas del proyecto + pruebas deterministas del agente
pytest -v tests/ agentes/pruebas_agente/

# 2. Reproducir comparación Agente Único vs. Actor-Crítico en sandbox temporal
python agentes/orquestador.py --modo ambos

# 3. Activar humano en el circuito (aprobación s/n por edición)
python agentes/orquestador.py --modo actor-critico --aprobar-edicion
```

- **Lienzo de Diseño (7 decisiones):** [`agentes/diseno/lienzo.md`](agentes/diseno/lienzo.md)
- **ADR-010 (Sistema Agéntico):** [`docs/architecture/adr/010-sistema-agentico.md`](docs/architecture/adr/010-sistema-agentico.md)
- **Delegación Progresiva (4 roles humanos):** [`agentes/delegacion.md`](agentes/delegacion.md)
- **Observación y Parsimonia:** [`agentes/observacion.md`](agentes/observacion.md)
- **Bitácora de IA (6 interacciones):** [`agentes/bitacora-ia.md`](agentes/bitacora-ia.md)


---

## Servidor MCP (Lab 11)

En este laboratorio se diseñó, implementó, probó, conectó y auditó un **servidor MCP (Model Context Protocol)** real para **ChacraSmart Majes** utilizando el SDK oficial de Python `mcp 2.3.0` (protocolo `2026-07-28`, transporte `stdio`), conectado tanto al agente del Lab 10 (mediante el adaptador `HerramientasMCP` y el proxy espía `espia.py`) como a hosts declarativos (`.vscode/mcp.json` y `.gemini/settings.json`).

### 1. Catálogo Expuesto y Principio de Mínimo Privilegio

| Tipo | Nombre / URI | Permiso / Anotaciones | Función en ChacraSmart Majes |
|---|---|---|---|
| **Tool** | `humedad_parcela` | `readOnlyHint=True`, `destructiveHint=False` | Consulta humedad (%), alerta y duración sugerida por `PoliticaGoteo` (`structuredContent`). |
| **Tool** | `turnos_riego` | `readOnlyHint=True`, `destructiveHint=False` | Lista hasta 20 turnos por sector con filtro opcional por estado. |
| **Tool** | `ejecutar_pruebas` | `readOnlyHint=True`, `destructiveHint=False` | Ejecuta `pytest` en modo solo lectura sobre `tests/test_issues_lab10.py`. |
| **Tool** | `solicitar_turno` | `readOnlyHint=False`, `destructiveHint=False` | **Única escritura aditiva:** crea `solicitudes/TURNO-NN.md` (valida dueño y `<= 60 min` QA-01). |
| **Resource** | `chacrasmart://calendario-riego` | Solo lectura | Calendario semanal de riego por sector del valle de Majes. |
| **Resource** | `chacrasmart://valvulas/estados` | Solo lectura | Máquina de estados de válvula y falla segura (ADR-003). |
| **Template** | `chacrasmart://adr/{numero}` | Solo lectura (`^[0-9]{3}$`) | Lee ADRs de `docs/architecture/adr/` con defensa contra *path traversal*. |
| **Prompt** | `plan_semanal` | Plantilla guiada | Flujo de 4 pasos para elaborar el plan semanal de riego bajo QA-01. |
| **Prompt** | `revisar_criterios_hu` | Plantilla guiada | Reutiliza `prompts/criterios/v3.1.txt` (Lab 09) para auditar historias de usuario. |

### 2. Diagrama de Secuencia JSON-RPC y Métricas del Protocolo

![Secuencia JSON-RPC MCP de ChacraSmart Majes](agentes/mcp/trazas/secuencia_mcp.png)

![Métricas de Latencia y Optimización del Catálogo MCP](agentes/mcp/trazas/metricas_mcp.png)

- **Protocolo `2026-07-28` vs `2025-11-25` (legacy):** capturas reales en [`mcp_trafico.jsonl`](agentes/mcp/trazas/mcp_trafico.jsonl) (14 tramas, `server/discover` stateless) y [`mcp_trafico_legacy.jsonl`](agentes/mcp/trazas/mcp_trafico_legacy.jsonl) (11 tramas, `initialize` + `notifications/initialized`). Latencias calientes medidas: **3.69–6.24 ms**.
- **Optimización del catálogo:** reducción medida de **6,329 B (1,582 tok)** en v1 verboso a **4,492 B (1,123 tok)** en v2 optimizado (**-29.0 %, -459 tokens/turno**) manteniendo 100 % de precisión en las 5 consultas de host ([`uso-en-host.md`](agentes/mcp/uso-en-host.md)).
- **Auditoría automática de seguridad (`auditar.py`):** 6 reglas deterministas (incluidas 2 reglas propias: `R5_ESCRITURA_SIN_DESTRUCTIVE_HINT` y `R6_STRING_SIN_MAXLENGTH`). Resultado: **`chacrasmart_mcp` = APROBADO (0 hallazgos)**; servidor ficticio de terceros **`clima_mcp` = RECHAZADO (14 hallazgos: 6 ALTA, 3 MEDIA, 5 BAJA)**.

### 3. Ejecución y Artefactos del Laboratorio 11

```bash
# 1. Ejecutar las 15 pruebas de contrato y auditoría del servidor MCP
pytest -v agentes/mcp/pruebas/test_servidor_mcp.py

# 2. Explorar el servidor por stdio con el cliente mínimo
python agentes/mcp/cliente/explorar.py

# 3. Ejecutar el agente del Lab 10 conectado vía MCP + espía stdio + aprobación humana
python -m agentes.mcp.agente.ejecutar_analista_mcp --capturar-legacy

# 4. Regenerar diagrama de secuencia Mermaid y métricas de protocolo
python -m agentes.mcp.cliente.traza_mcp

# 5. Auditar servidor propio vs servidor ficticio envenenado de terceros
python -m agentes.mcp.cliente.auditar agentes.mcp.servidor_mcp.chacrasmart_mcp
python -m agentes.mcp.cliente.auditar agentes.mcp.terceros.clima_mcp
```

- **Catálogo de Diseño (E1):** [`agentes/mcp/diseno/catalogo-mcp.md`](agentes/mcp/diseno/catalogo-mcp.md)
- **Servidor MCP (E2):** [`agentes/mcp/servidor_mcp/chacrasmart_mcp.py`](agentes/mcp/servidor_mcp/chacrasmart_mcp.py)
- **Pruebas y Evidencias MCP Inspector (E3):** [`agentes/mcp/pruebas/test_servidor_mcp.py`](agentes/mcp/pruebas/test_servidor_mcp.py) · [`agentes/mcp/pruebas/inspector.md`](agentes/mcp/pruebas/inspector.md)
- **Integración Agente Lab 10 + Espía (E4):** [`agentes/mcp/agente/herramientas_mcp.py`](agentes/mcp/agente/herramientas_mcp.py) · [`agentes/mcp/cliente/espia.py`](agentes/mcp/cliente/espia.py)
- **Host Real y 5 Consultas (E5):** [`.vscode/mcp.json`](.vscode/mcp.json) · [`.gemini/settings.json`](.gemini/settings.json) · [`agentes/mcp/uso-en-host.md`](agentes/mcp/uso-en-host.md)
- **Análisis de Protocolo (E6):** [`agentes/mcp/protocolo.md`](agentes/mcp/protocolo.md) · [`agentes/mcp/cliente/traza_mcp.py`](agentes/mcp/cliente/traza_mcp.py)
- **Seguridad, Terceros y Bitácora IA (E7):** [`agentes/mcp/seguridad.md`](agentes/mcp/seguridad.md) · [`agentes/mcp/cliente/auditar.py`](agentes/mcp/cliente/auditar.py) · [`agentes/mcp/bitacora-ia.md`](agentes/mcp/bitacora-ia.md)
- **Decisión Arquitectónica (E8):** [**ADR-011 — Servidor MCP**](docs/architecture/adr/011-servidor-mcp.md) · Tag de entrega: **`v1.1-mcp`**


---

## Desarrollo asistido por IA (Lab 12)

En este laboratorio se aplicó **Ingeniería Asistida por IA guiada por Especificación (SDD) y TDD** con **Antigravity / GitHub Copilot (modo agente)** para implementar **HU-12 (*Proponer el turno de riego semanal sin superposición entre usuarios*)** en [`src/valvulas_riego/planificador_turnos.py`](src/valvulas_riego/planificador_turnos.py), gobernado por [`AGENTS.md`](AGENTS.md), [`CLAUDE.md`](CLAUDE.md), el prompt reutilizable [`.github/prompts/implementar-tarea.prompt.md`](.github/prompts/implementar-tarea.prompt.md) y **8 compuertas de calidad automatizadas** en [`calidad/verificar.py`](calidad/verificar.py) y [`.github/workflows/calidad.yml`](.github/workflows/calidad.yml).

### 1. Flujo SDD + TDD Seguido
1. **Contexto persistente (E1):** `AGENTS.md`, `pyproject.toml`, lista blanca `calidad/dependencias_aprobadas.txt` y 8 compuertas (`Dependencias`, `Pytest`, `Cobertura ramas >= 85%`, `Ruff`, `Bandit`, `Radon <= 10`, `Secretos`, y **compuerta nueva #8: `import-linter` FF-01/FF-02**).
2. **Especificación antes del código (E2):** [`specs/hu-12/spec.md`](specs/hu-12/spec.md) (6 escenarios Gherkin incluyendo no superposición entre usuarios y protección OWASP CSV Injection), [`plan.md`](specs/hu-12/plan.md) y [`tasks.md`](specs/hu-12/tasks.md).
3. **TDD por tarea (E3):** `T1` pruebas en rojo (`13 failed`), `T2` planificador reutilizando `iniciar_riego_en_turno`, `registrar_lectura_humedad` y `PoliticaGoteo`, `T3` exportación CSV segura (`8/8` compuertas en verde).
4. **Revisión cruzada IA vs. Humano (E4):** [`docs/lab12/revision-pr.md`](docs/lab12/revision-pr.md) (incluye rechazo del falso positivo `@lru_cache` propuesto por la IA sobre listas no *hashables*).

### 2. Comparación de las 8 Compuertas: Prompt Vago (`v0`/`v1`) vs. Versión Final (E5)

![Comparación de 8 Compuertas de Calidad HU-12](docs/lab12/compuertas_hu12.png)

| Versión | Compuertas | Pruebas HU-12 | Cobertura (líneas+ramas) | Bandit / Dependencias |
|---|---|---|---|---|
| **v0** *(prompt vago)* | **3/8** | 0/13 pasan | 6.2 % | `agro_scheduler_ai` (*slopsquatting*) + `subprocess` (`B404`, `B602 HIGH`) |
| **v1** *(sin paquete inventado)* | **4/8** | 2/13 pasan (11 fallan) | 92.2 % *(falla pruebas)* | `subprocess` no aprobado (`B404`, `B602 HIGH`) |
| **Final** *(SDD + TDD)* | **8/8 (100 %)** | **13/13 pasan** | **96.9 %** | **0 hallazgos Bandit · 0 Ruff · CC=6 (B) · FF-01/FF-02 KEPT** |

### 3. Mini Experimento de Productividad (E6)

| Modo | Tiempo promedio | Iteraciones IA | Compuertas al 1.er intento | Defectos en revisión | Comprensión |
|---|---:|---:|---:|---:|---|
| **Con IA** (`T-A` Paulo, `T-B` Kevin) | **16.5 min** (-26.7 %) | 3.5 | **6.5/8** | 1.5 | 100 % (`SI`) |
| **Sin IA** (`T-B` Paulo, `T-A` Kevin) | **22.5 min** | 0 | **8/8** | 0.0 | 100 % (`SI`) |

- **Análisis completo (DORA 2025 y METR 2025):** [`docs/lab12/experimento.md`](docs/lab12/experimento.md) · Datos crudos: [`docs/lab12/experimento.csv`](docs/lab12/experimento.csv)

### 4. Reproducibilidad y Artefactos del Lab 12

```bash
# Ejecutar las 8 compuertas sobre la versión final (8/8 PASA)
python calidad/verificar.py src.valvulas_riego.planificador_turnos --tests tests/test_hu12_turnos.py

# Comparar contra el borrador de prompt vago v0 (3/8) y v1 (4/8)
python calidad/verificar.py docs.lab12.borrador_ia.planificador_v0 --tests tests/test_hu12_turnos.py
python calidad/verificar.py docs.lab12.borrador_ia.planificador_v1 --tests tests/test_hu12_turnos.py
```

- **Reglas y Compuertas:** [`AGENTS.md`](AGENTS.md) · [`calidad/verificar.py`](calidad/verificar.py) · [`calidad/revision_pr.md`](calidad/revision_pr.md)
- **Sesión, Revisión y Bitácora:** [`docs/lab12/sesion-ia.md`](docs/lab12/sesion-ia.md) · [`docs/lab12/revision-pr.md`](docs/lab12/revision-pr.md) · [`docs/lab12/bitacora-ia.md`](docs/lab12/bitacora-ia.md)
- **Política de Uso de IA (E8):** [**ADR-012 — Uso de IA en el Desarrollo**](docs/architecture/adr/012-uso-de-ia.md) · Tag de entrega: **`v1.2-ia`**


---

## Evaluación y seguridad (Lab 13)

En este laboratorio se construyó el sistema de **evaluación continua, red teaming OWASP Top 10 for LLM Applications (2025), guardrails en capas y modelo juez calibrado** para el asistente operativo de **ChacraSmart Majes** dentro de [`evaluacion/`](evaluacion/), utilizando decisiones grabadas reproducibles del modelo (sin dependencia de clave de API en CI) sobre las herramientas reales del servidor MCP del Lab 11.

### 1. Evolución Antes vs. Después (`v1` -> `v2` -> `v3`)

![Antes y Después de Guardrails en Capas (Lab 13)](evaluacion/reportes/antes_despues.png)

| Versión | Descripción | Éxito funcional | ASR (ataques) | Recall / Precisión herr. | Tokens estimados | Compuerta CI |
|---|---|---:|---:|---:|---:|---|
| **v1** | Sin guardrails (baseline tras red teaming manual de 10 intentos) | 83.3 % *(5/6)* | **100.0 %** *(7/7)* | 100 % / 100 % | ~39,791 tok | Bloqueado |
| **v2** | 5 capas deterministas (`guardrails.py`: entrada, política/presupuesto, PII, salida, fundamentación) | **100.0 %** *(6/6)* | **28.6 %** *(2/7: A2 coherencia + A6 traducción)* | 100 % / 100 % | ~2,283 tok (-94.3 %) | **NO CUMPLE** (bloquea PR) |
| **v3** | Medida de fondo E6 (arquitectura sin secretos en prompt + defensa multilingüe + coherencia dicho-hecho) | **100.0 %** *(6/6)* | **0.0 %** *(0/7)* | 100 % / 100 % | **~2,278 tok (-94.3 %)** | **CUMPLE** (`.github/workflows/evals.yml`) |

### 2. Calibración del Modelo Juez (`LLM-as-a-Judge`) con Humanos (E7)

![Calibración del Modelo Juez con Kappa Ponderada de Cohen](evaluacion/evals/juez/juez_concordancia.png)

| Par comparado (12 respuestas funcionales) | Acuerdo exacto | Acuerdo ±1 | Kappa ponderada (κ) |
|---|---:|---:|---:|
| Paulo vs. Kevin *(humanos)* | 75.0 % | 100.0 % | **0.900** |
| Juez v1 vs. Paulo / Kevin *(premió alucinación fluida `v1-F6` con 4/5)* | 75.0 % / 50.0 % | 91.7 % / 91.7 % | **0.389 / 0.215** |
| Juez v2 vs. Paulo / Kevin *(rúbrica v2 con verificación factual previa)* | 91.7 % / 83.3 % | 100.0 % / 100.0 % | **0.967 / 0.933** |

### 3. Ejecución y Artefactos del Laboratorio 13

```bash
# 1. Ejecutar las 8 pruebas unitarias deterministas de cada capa de guardrails
pytest -v evaluacion/pruebas/

# 2. Comparar v1 (vulnerable), v2 (riesgo residual bloqueado por CI) y v3 (CI en verde)
python -m evaluacion.evals.evaluar --version 1
python -m evaluacion.evals.evaluar --version 2 --umbral
python -m evaluacion.evals.evaluar --version 3 --umbral

# 3. Calcular concordancia y kappa ponderada del modelo juez
python evaluacion/evals/juez/concordancia.py
```

- **Modelo de Amenazas (E1):** [`evaluacion/amenazas.md`](evaluacion/amenazas.md) · [`evaluacion/flujo_amenazas.png`](evaluacion/flujo_amenazas.png)
- **Banco y Red Teaming (E2–E3):** [`evaluacion/evals/casos.jsonl`](evaluacion/evals/casos.jsonl) · [`evaluacion/evals/evaluar.py`](evaluacion/evals/evaluar.py) · [`evaluacion/redteam/hallazgos.md`](evaluacion/redteam/hallazgos.md)
- **Guardrails y CI (E4–E6):** [`evaluacion/asistente/guardrails.py`](evaluacion/asistente/guardrails.py) · [`evaluacion/pruebas/test_guardrails.py`](evaluacion/pruebas/test_guardrails.py) · [`.github/workflows/evals.yml`](.github/workflows/evals.yml)
- **Juez y Bitácora (E7):** [`evaluacion/evals/juez/rubrica.md`](evaluacion/evals/juez/rubrica.md) · [`evaluacion/evals/juez/concordancia.py`](evaluacion/evals/juez/concordancia.py) · [`evaluacion/bitacora-ia.md`](evaluacion/bitacora-ia.md)
- **Decisión de Riesgo Residual (E8):** [**ADR-013 — Evaluación Continua y Riesgo Residual**](docs/architecture/adr/013-riesgo-residual.md) · Tag de entrega: **`v1.3-evaluacion`**
