# Portal de Cuidadores de la Confianza

[![Abrir en GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/perezwhoan/cuidadores-de-la-confianza?quickstart=1)

> **Prototipo para el reto «Cuidadores de la Confianza» del GovTech Hackathon 2026** (Secretaría General de la Alcaldía Mayor de Bogotá, track Empleabilidad). **No es un sitio oficial** ni está avalado por la Secretaría General. Las personas y su actividad son **de ejemplo**. Las cifras por entidad vienen del tablero público de Power BI de Cuidadores de la Confianza (corte 11/26), y los 26 casos, del Manual Distrital de Servicio a la Ciudadanía v3 (parafraseados).

<table>
  <tr>
    <td width="32%"><img src="docs/img/02-inicio-cuidador.jpg" alt="Inicio del cuidador en el celular: buscador, botones de Guías, Malla y Amador"></td>
    <td><img src="docs/img/15-panel-distrito.jpg" alt="Panel de la Secretaría General con la alerta roja y lo que más se busca en el Distrito"></td>
  </tr>
  <tr>
    <td align="center"><sub>Lo que ve el cuidador, en su celular</sub></td>
    <td align="center"><sub>Lo que ve la Secretaría General</sub></td>
  </tr>
</table>

## El problema, en una frase

El entrenamiento en servicio a la ciudadanía **funciona, pero depende de 6 personas, se queda en la sesión y no se ve en la atención real.** La pregunta del reto: ¿cómo acompañar y fortalecer **en el día a día** las habilidades técnicas, socioemocionales y estratégicas de los servidores que atienden a la ciudadanía?

Los insumos de la Secretaría muestran dónde está la brecha. **Falla la aplicación, no el saber:** el conocimiento de los protocolos ronda el 90-96 %, pero el canal telefónico se queda atrás, y la habilidad todavía no tiene línea base.

## La idea: no es más trabajo, es una reconfiguración del trabajo

Una sola plataforma, **lista para Azure y Microsoft 365**, en tres niveles que ya existen en el Distrito:

| Nivel | Quién | Qué hace en el Portal |
|---|---|---|
| **Distrito** | Secretaría General (Dirección Distrital de Calidad del Servicio) | Gobierna el núcleo común: el Manual v3 con sus rúbricas, la Malla, la IA de práctica, las reglas de certificación y el panel de las 57 entidades. |
| **Entidad** | Enlace de Cuidadores de cada entidad | Adapta el entrenamiento a su realidad: su paquete de contexto, sus sesiones con asistencia sin Forms y su meta. Ve las alertas de lo que su gente busca. |
| **Cuidador** | Servidor o contratista que atiende a la ciudadanía | Practica cinco minutos al día con casos reales, consulta en caliente, sigue su ruta en la Malla y lleva su trayectoria a donde vaya. |

Cada cosa que hace la entidad **reemplaza algo que ya hace a mano**: el Forms de asistencia, la evidencia del PIC, el conteo de certificados y el informe al Comité Institucional. Los indicadores que la entidad ya reporta **salen solos** (ver [El MIPG detrás del Portal](#el-mipg-detrás-del-portal-un-producto-modular-y-transversal)).

### El ciclo del reto, en el Portal

| Paso del reto | Dónde vive |
|---|---|
| 1. Se entrena | Sesiones presenciales y en vivo con asistencia por código o QR · práctica del día |
| 2. Ve su trayectoria | **Malla** (su ruta de estudio) y el Pasaporte del Cuidador |
| 3. Recibe recomendaciones | «Tu próxima parada» en la Malla y la práctica del día según la habilidad más débil |
| 4. **Practica en situaciones reales** | Práctica con casos del Manual adaptados por IA, conversación de 2 o 3 turnos y **Amador** para el momento difícil |
| 5. Se compara | «Tu posición», dentro de su entidad y frente al Distrito, sin nombres |
| 6. **La Secretaría mide** | Los 4 indicadores del reto, las fichas para el Comité, el PIC y el FURAG, y la **alerta roja** de lo que más se busca |

---

## Por rol

### 1 · El cuidador

Es la persona que atiende: en ventanilla, en la línea, en el territorio o en un SuperCADE Móvil. Muchos trabajan en la calle y viajan horas en TransMilenio, así que el Portal está hecho **para el celular primero** y cada actividad dura menos de cinco minutos.

**Al entrar** encuentra, arriba, **el buscador**: «¿Qué necesitas resolver?». Debajo están **tres puertas**: **Guías, Malla y Amador**.

#### Las tres puertas: qué resuelve cada una

| Puerta | Qué resuelve | Cómo funciona |
|---|---|---|
| **Guías** | *«Sé que hay un protocolo, pero no me acuerdo de los pasos».* El Manual v3 tiene 25 protocolos; nadie se los sabe de memoria. | Cada protocolo, paso a paso: qué hacer, qué no hacer y en qué página del Manual está. Se llega desde el buscador, desde Amador o desde una práctica. |
| **Malla** | *«Me dan clases sueltas y no sé cuál es el plan completo».* Hoy los contenidos no tienen una ruta visible. | La malla curricular dibujada como un mapa de líneas de transporte (malla curricular y malla vial). Cada **troncal** es un enfoque (La base, Lo técnico, Inclusión, Lo socioemocional y Lo estratégico), cada **estación** es el tema de una clase («Personas alteradas», «Lenguaje claro») y cada **portal** es una sesión presencial o en vivo («Laboratorio Emocional», «Miércoles de Servicio»). Lo que la persona ya hizo queda relleno, así ve sus huecos. Arriba le aparece **«Tu próxima parada»**, con el motivo. Cada estación trae su material: el PDF y la clase grabada, que en producción vendrían de SharePoint. |
| **Amador, el embajador** | *«Tengo a un ciudadano gritándome ahora mismo».* La capacitación no está en el momento difícil. | Un chat que responde corto: **qué hacer ya, qué decir, qué evitar y a dónde remitir**, siempre anclado en el protocolo del Manual que aplica, con el enlace a su guía. Si detecta una emergencia, muestra el 123; si la persona servidora está estresada, le ofrece Respira. **La conversación no se guarda.** Si el ciudadano cita una ley o una sentencia, **la verifica con Croma** en la fuente oficial (ver abajo). Amador es también el avatar del cuidador al máximo: cada logro lo acerca a «ser Amador». |

<table>
  <tr>
    <td width="33%"><img src="docs/img/04-guia.jpg" alt="Guía visual del protocolo 2.7 Personas alteradas, paso a paso"></td>
    <td width="33%"><img src="docs/img/07-amador.jpg" alt="Amador responde a «Un ciudadano me grita por teléfono» con el Protocolo 2.7"></td>
    <td width="33%"><img src="docs/img/03-buscador.jpg" alt="Buscador: «ciudadano grosero por teléfono» encuentra el Protocolo 2.7"></td>
  </tr>
  <tr>
    <td align="center"><sub><b>Guías:</b> el protocolo, paso a paso</sub></td>
    <td align="center"><sub><b>Amador:</b> qué hacer ya, con el Manual</sub></td>
    <td align="center"><sub><b>Buscador:</b> entiende sinónimos y tildes</sub></td>
  </tr>
</table>

<img src="docs/img/06-malla-mapa.jpg" alt="Malla: mapa de troncales por enfoque, con estaciones que llevan el nombre del tema de cada clase">
<p align="center"><sub><b>Malla:</b> la ruta de estudio como un mapa de líneas, con «Tu próxima parada». Cada estación es el tema de una clase</sub></p>

#### Amador no responde de memoria: verifica con Croma

<table>
  <tr>
    <td width="36%"><img src="docs/img/07b-amador-croma.jpg" alt="Amador detecta que el ciudadano mencionó la Ley 1755 de 2015 y muestra la tarjeta Verificar con Croma"></td>
    <td>

El ciudadano puede citar leyes, decretos o sentencias que el funcionario no conoce («por la Ley 1755 me tiene que responder ya»). **Amador no responde de memoria.**

- **Verifica en la fuente oficial:** consulta la norma con **Croma**, una API de datos oficiales del Estado colombiano (Función Pública, Corte Constitucional, Consejo de Estado, Imprenta Nacional…) conectada a Claude por **MCP**.
- **Cita de dónde sale:** muestra la norma, qué dice en pocas palabras, la fuente y el enlace.
- **Dice siempre quién verificó:** «Croma · Función Pública» o «Sin Croma: por verificar».

**Sin conexión con Croma** muestra la tarjeta **«Verificar con Croma»**: qué norma mencionó el ciudadano, qué decirle mientras se confirma y el protocolo del Manual que aplica, sin afirmar el contenido de la norma.

**Cómo se activa:** con las variables `ANTHROPIC_API_KEY` y `CROMA_API_KEY` en el entorno.

</td>
  </tr>
</table>

#### El resto de su día

- **Práctica del día (5 min):** un caso real del Manual que la IA adapta a su entidad y su canal (no es lo mismo Bomberos en un punto presencial que Movilidad en la línea). Se califica con la **rúbrica del propio Manual**, pauta por pauta, para que los resultados sean comparables. También puede **practicar conversando**: un ciudadano simulado que reacciona a lo que el servidor dice, en 2 o 3 turnos.
- **Repaso a los 14 y a los 90 días**, para que no se le olvide. El de 90 días alimenta el indicador de recordación.
- **Niveles con validador:** *Reconocer · Vivir · Potenciar*. Con 80 % sostenido sube de nivel y no repite lo que ya domina.
- **Buscador:** busca en el Manual, las guías y el paquete de su entidad. Entiende tildes, plurales y sinónimos («grosero» encuentra «agresivo»; «incendio», «emergencias»). Cada búsqueda se cuenta por entidad y por tema, **nunca con su nombre**.
- **Respira:** primer auxilio emocional para la persona servidora (respiración guiada, pautas y rutas de ayuda). Nadie ve que entró; el uso se cuenta solo agregado.
- **Tu posición:** se compara dentro de su entidad y frente al Distrito, sin nombres. Si el grupo tiene menos de 5 personas, no se compara.
- **«Me pasó esto»:** cuenta una situación nueva o una falla técnica del trámite, y eso alimenta el banco de retos.
- **Pasaporte del Cuidador:** su trayectoria es suya y se la lleva si cambia de entidad. Así se combate la rotación: **la persona se lleva su historia y la entidad se queda con el conocimiento.**

<table>
  <tr>
    <td width="25%"><img src="docs/img/08-practica.jpg" alt="Práctica del día con un caso del Manual adaptado a Bomberos"></td>
    <td width="25%"><img src="docs/img/09-practica-calificada.jpg" alt="Calificación con la rúbrica del protocolo, pauta por pauta"></td>
    <td width="25%"><img src="docs/img/12-posicion.jpg" alt="Tu posición: top 8 % en prácticas del mes en Movilidad"></td>
    <td width="25%"><img src="docs/img/10-respira.jpg" alt="Respira: respiración guiada para la persona servidora"></td>
  </tr>
  <tr>
    <td align="center"><sub>Práctica con un caso real</sub></td>
    <td align="center"><sub>Calificada con la rúbrica del Manual</sub></td>
    <td align="center"><sub>Tu posición, sin nombres</sub></td>
    <td align="center"><sub>Respira</sub></td>
  </tr>
</table>

### 2 · El enlace de la entidad

En cada entidad hay un enlace de Cuidadores. Hoy organiza sesiones, toma la asistencia con un Forms y cruza Excel para saber quién se certifica. En el Portal:

- **Su meta, en vivo:** cuántas personas van certificadas (3 sesiones al año) frente a la meta de la política distrital (hoy, el 10 % del equipo de servicio [10 % o 6 %: por confirmar con la Secretaría]), quién está por vencer y a quién le falta.
- **Alerta roja de lo que su gente busca:** si un tema se busca 5 veces o más en 7 días, el panel lo avisa. Por ejemplo: «Movilidad buscó 11 veces "Ciudadano agresivo o alterado" en 7 días: conviene una práctica o una sesión sobre esto». **Es retroalimentación indirecta:** nadie tuvo que escribir un reporte, la falla se ve en lo que la gente busca. Lo que se busca y no está queda como contenido por crear.
- **Sesiones con asistencia sin Forms:** crea la sesión («el lunes al parque con los gestores»), proyecta un código o un QR y cada persona marca desde su celular. Las sesiones presenciales tienen reservas con cupo. Cada registro suma a la certificación de la persona y a las fichas del PIC.
- **Plan de sesión con IA:** a partir del núcleo común y de su contexto, la IA le propone la sesión, y la entidad diseña su propio entrenamiento.
- **Banco de retos por temas:** lo que su gente reporta en «me pasó esto», agrupado por la IA.
- **Fichas de indicadores** listas para el Comité Institucional, el PIC y el FURAG, en CSV.

<table>
  <tr>
    <td width="50%"><img src="docs/img/13-panel-entidad.jpg" alt="Panel de la entidad con la línea de base ciudadana y la alerta roja"></td>
    <td width="50%"><img src="docs/img/16-sesiones.jpg" alt="Sesión creada por la entidad con su código y su QR de asistencia"></td>
  </tr>
  <tr>
    <td align="center"><sub>Panel de la entidad con la alerta roja</sub></td>
    <td align="center"><sub>Asistencia con código o QR: reemplaza el Forms</sub></td>
  </tr>
</table>

### 3 · La Secretaría General

La Dirección Distrital de Calidad del Servicio y su equipo de Entrenamiento (6 personas para más de 60 entidades) **ven todo sin pedir nada**:

- **Las 57 entidades** en una sola vista, con su avance hacia la meta y las cifras públicas del tablero (1.621 servidores listos para certificarse, corte 11/26).
- **Los 4 indicadores del reto**, calculados con la fórmula oficial (ver abajo).
- **La alerta roja de todo el Distrito:** qué temas se buscan más y en qué entidades, para decidir qué entrenar.
- **Solo agregados:** la Secretaría no ve personas. El detalle por persona lo ve únicamente el enlace de su entidad, para gestionar la certificación.

### 4 · Directivos y Comité Institucional de Gestión y Desempeño

No tienen una pantalla propia: **reciben lo que ya tienen que reportar**. El Comité Institucional de cada entidad sesiona al menos cada tres meses y revisa el Plan de Acción Institucional. El Portal le entrega las **fichas técnicas ya calculadas**, con fórmula, numerador, denominador, política del MIPG y **qué trabajo manual reemplaza cada una**.

<img src="docs/img/14-panel-entidad-fichas.jpg" alt="Fichas de indicadores CC-01 a CC-06 con su política del MIPG y lo que reemplazan">

| Ficha | Indicador | Política del MIPG | Reemplaza |
|---|---|---|---|
| CC-01 | Cambio en la satisfacción de los servidores | Talento humano (GETH) | La encuesta que hoy se manda aparte |
| CC-02 | Cuidadores recurrentes | Servicio a las Ciudadanías · CONPES D.C. 42 de 2026 | El Forms de asistencia y el cruce en Excel |
| CC-03 | Recordación a tres meses | Gestión del conocimiento y la innovación | Nada: hoy no se mide |
| CC-04 | Uso activo | Seguimiento y evaluación | No aplica todavía |
| CC-05 | Avance hacia la meta de la entidad | Servicio a las Ciudadanías · CONPES D.C. 42 de 2026 | El conteo manual de certificados |
| CC-06 | Cobertura del PIC en servicio | Talento humano (GETH) · PIC | La evidencia del PIC que se arma a mano |

---

## El MIPG detrás del Portal: un producto modular y transversal

El Portal no inventa una estructura nueva: **se monta en la cascada que la norma ya creó**. Por eso la entidad lo adopta desde los niveles directivos. No es un curso más: es la fuente de los reportes que ya está obligada a entregar.

```mermaid
flowchart TD
    N["NORMA<br/>Decreto 1499 de 2017 (MIPG) · Decreto 612 de 2018 (planes)<br/>Decreto 221 de 2023 (MIPG en Bogotá) · CONPES D.C. 42 de 2026"]
    I["INSTANCIAS QUE YA EXISTEN<br/>Comité Distrital → Comisión Intersectorial → Comités Sectoriales<br/>→ Comité Institucional de cada entidad (al menos cada 3 meses)"]
    P["PLAN DE ACCIÓN INSTITUCIONAL (31 de enero)<br/>integra el PIC, el Plan de Incentivos, el plan de SST,<br/>la estrategia de servicio y las metas de la política distrital"]
    F["INDICADORES QUE LA ENTIDAD YA TIENE<br/>(fichas técnicas)"]
    C["PORTAL DE CUIDADORES<br/>una sola fuente que calcula esos indicadores y los exporta"]
    R["REPORTES QUE YA EXISTEN<br/>Trimestral: Comité Institucional, seguimiento al plan de acción<br/>Anual: FURAG, PIC en línea (SIDEAP), meta de entidades certificadas"]
    N --> I --> P --> F --> C --> R
    style C fill:#E4032F,stroke:#202729,color:#ffffff
```

La Secretaría General ve todo sin pedir nada, porque el Portal se monta en la cascada de comités que ya existe.

**La frase oficial que lo respalda:** el Manual Operativo del MIPG v7 pide que **«una misma fuente alimente los diferentes instrumentos»** de seguimiento (p. 183). El Portal es esa fuente para todo lo que es capacitación y servicio.

### Cada módulo alimenta el plan, de forma transversal

Cada módulo es una pieza que se puede prender o apagar, y cada uno cae en una política del MIPG y en un plan que la entidad ya tiene. Lo que pasa en el día a día del cuidador **se sincroniza solo** con el reporte que corresponde:

| Módulo del Portal | Política del MIPG o norma | Dónde vive en la entidad | Dato que entrega | Reporte y ritmo |
|---|---|---|---|---|
| **Práctica del día y repaso** | Servicio a las Ciudadanías · Gestión del conocimiento | Estrategia anual de servicio · PIC | Dominio por protocolo y por habilidad · recordación a 90 días (CC-03) | Comité (trimestral) · FURAG (anual) |
| **Malla** | Gestión Estratégica del Talento Humano (ciclo de vida del servidor) | PIC (plan de estudios) | Avance por troncal y por estación | PIC en línea (anual) |
| **Sesiones con código o QR y reservas** | Talento Humano · CONPES D.C. 42 de 2026 | PIC · plan de acción de la política | Asistencia, certificados y avance hacia la meta (CC-02, CC-05, CC-06) | Comité (trimestral) · PIC en línea · meta de entidades certificadas (anual) |
| **Encuesta antes y después** | Talento Humano (medir el impacto de la capacitación) | PIC | Cambio en la satisfacción (CC-01) | Comité (trimestral) · FURAG |
| **Buscador y alerta roja** | Gestión del conocimiento · Servicio a las Ciudadanías | Estrategia de servicio · diagnóstico de necesidades del PIC | Temas más buscados y búsquedas sin resultado, agregados | Comité (trimestral) · PIC del año siguiente |
| **«Me pasó esto» y banco de retos** | Gestión del conocimiento y la innovación | Repositorio de lecciones aprendidas | Banco de casos por temas, que se queda aunque la persona rote | FURAG, preguntas de GCI (anual) |
| **Amador y la verificación con Croma** | Servicio a las Ciudadanías · Transparencia y acceso a la información | Estrategia de servicio (atención) | Protocolos y normas consultados, agregados por entidad y mes | Comité (trimestral) |
| **Respira** | SST: riesgo psicosocial (Decreto 1072; Resoluciones 2646 y 2764). **Cubre también a contratistas** | Plan de trabajo anual del SG-SST | Uso solo agregado; con menos de 5 usos dice «menos de 5» | SG-SST y ARL (anual) |
| **Insignias, avatar y posición** | Estímulos (Decreto Ley 1567): solo no pecuniarios y con criterios objetivos | Plan de Incentivos | Insumo objetivo para postular: **el Portal propone, la entidad otorga** | Plan de Incentivos (anual) |
| **Fichas CC-01 a CC-06** | Seguimiento y evaluación («una misma fuente», MIPG v7, p. 183) | Fichas del Plan de Acción Institucional | Los indicadores ya calculados, en CSV | Comité (trimestral) · SEGPLAN · FURAG |

**Dos ritmos, una sola fuente:**
- **Trimestral:** Comité Institucional y seguimiento al plan de acción.
- **Anual:** FURAG, PIC en línea, Plan de Incentivos, plan de SST y meta de entidades certificadas.

**El dato nuevo es la práctica.** El MIPG pide capacitar, pero no tiene un indicador de práctica ni de cambio en la atención. El Portal lo aporta y lo cruza con la encuesta de satisfacción ciudadana por punto y por entidad, antes y después.

**Un caso delicado, los contratistas:** atienden a la ciudadanía, pero el PIC y los incentivos no los cubren. Para ellos, el Portal es una herramienta de servicio y de bienestar emocional (el SG-SST sí los cubre), con reconocimientos solo simbólicos.

---

## Listo para Azure y Microsoft 365

El Portal está hecho con el stack que acepta el Distrito: Python, React con TypeScript, PostgreSQL, contenedores Docker y API REST. **Cada pieza tiene su servicio de Azure o de Microsoft 365, y se sincroniza con las herramientas que la Secretaría ya usa.**

| Pieza del Portal | En Azure y Microsoft 365 | Qué se cambia |
|---|---|---|
| Backend (FastAPI) | **Azure Container Apps** (o AKS) | Nada en el código: el `Dockerfile` viene incluido |
| Frontend (React) | **Azure Static Web Apps** o un contenedor | Nada: `npm run build` |
| Base de datos | **Azure Database for PostgreSQL** (Flexible Server) | La variable `DATABASE_URL` (el demo usa SQLite; `docker compose` ya usa PostgreSQL) |
| Entrada | **Microsoft Entra ID**: la cuenta del trabajo del servidor | En el demo se simula con perfiles de ejemplo |
| IA de práctica, Amador y plan de sesión | **Azure AI Foundry** (Claude o la familia GPT) | La variable `PROVEEDOR_IA`. Detrás hay la misma interfaz; [el adaptador de Foundry está por terminar] |
| Material de la Malla (PDF y clases grabadas) y guías | **SharePoint** o **Azure Blob Storage** | Enlaces de ejemplo en `malla.json` |
| Documentos de cada entidad | **Azure AI Search** | Paquetes de entidad en `backend/data/paquetes` |
| Tableros e indicadores | **Power BI**, que la Secretaría ya usa | Las fichas CC-01 a CC-06 salen hoy en CSV y JSON |
| Recordatorios (repasos, próxima parada) | **Microsoft Teams** o el correo de Microsoft 365 | [Por conectar] |

**Cambiar a Azure es configuración, no reescribir el código.** Este repositorio corre hoy en local, en GitHub Codespaces y en Vercel. El despliegue en Azure está diseñado pieza por pieza, en la tabla de arriba y en [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md).

## Los cuatro indicadores del reto

| Indicador | Fórmula (la del reto) | De dónde sale en el Portal |
|---|---|---|
| Cambio en la satisfacción de los servidores | (después − antes) / antes × 100 | Encuesta de un toque, antes y después |
| Cuidadores recurrentes | certificados del año con una certificación anterior / certificados del año × 100 | Asistencia con código o QR |
| Recordación a tres meses | quienes aciertan el repaso de 90 días / quienes lo responden × 100 | Repaso espaciado |
| Uso activo | quienes lo usan al menos una vez al mes / quienes tienen acceso × 100 | Actividad en el Portal |

## Cómo funciona por dentro

- **Cinco flujos:** baja el contenido (Secretaría → entidad → cuidador); el contexto de la entidad alimenta a la IA; sube la experiencia (prácticas, búsquedas, «me pasó esto»); salen los indicadores; y las entidades comparten su misión y sus logros («embajadores del Distrito»).
- **La IA nunca inventa el protocolo:** parte siempre de un caso oficial del Manual y de la información pública de la entidad. La rúbrica es la del Manual, así que los resultados se comparan entre entidades.
- **Proveedor intercambiable:** Claude hoy; en producción, Claude o la familia GPT en **Azure AI Foundry**. Si no hay clave o la IA falla, un **motor local** responde y califica con la misma rúbrica, y la app dice quién respondió. El demo nunca se cae.
- **Normas verificadas:** Amador consulta Croma por MCP (el conector MCP de la API de Claude) solo cuando el mensaje menciona una norma. Si Croma no responde, sigue sin él y marca la norma «por verificar».
- **Stack que acepta el Distrito:** ver [Listo para Azure y Microsoft 365](#listo-para-azure-y-microsoft-365).

Detalle técnico en [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md).

## Datos personales (Ley 1581 de 2012)

- **No se guardan datos de ciudadanos.**
- La Secretaría ve agregados. El enlace ve a su gente solo para gestionar la certificación. Cada persona ve todo lo suyo.
- **Búsquedas, Amador y Respira:** solo se cuentan agregados, por entidad y por tema o mes, **sin el nombre de quien buscó o consultó**. La conversación con Amador no se guarda.
- **La trayectoria va detrás de la cuenta institucional (Entra ID):** nadie la consulta con una cédula sin iniciar sesión. Es cumplimiento desde el diseño: así se cuidan los datos de los servidores.
- En este prototipo, las personas y su actividad son de ejemplo.

---

## Pruébalo

### En GitHub Codespaces (sin instalar nada)
1. Pulsa el botón **Abrir en GitHub Codespaces** de arriba (o *Code → Codespaces → Create codespace on main*).
2. Espera a que termine de preparar el entorno. La primera vez tarda unos minutos, porque instala Python y Node.
3. La app arranca sola y se abre en el puerto **5173**. Si no se abre, ve a la pestaña **Puertos** y pulsa el globo del 5173. Si no aparece, corre `bash .devcontainer/arrancar.sh` en la terminal.
4. Para mostrarla a otra persona: en **Puertos**, clic derecho en el 5173 → *Port visibility → Public*. El enlace funciona mientras el codespace esté encendido.

La IA es opcional. Si guardas `ANTHROPIC_API_KEY` como secreto de Codespaces (*Settings → Codespaces → Secrets*, con acceso a este repositorio), las prácticas y Amador usan Claude. Sin clave, el motor local responde y califica con la misma rúbrica, y la app lo dice.

### En local
```bash
# Backend (Python 3.12+)
cd backend && python -m venv .venv && .venv/Scripts/pip install -r requirements.txt   # en Mac/Linux: .venv/bin/pip
.venv/Scripts/python -m uvicorn app.main:app --port 8000
# Frontend (Node 20+), en otra terminal
cd frontend && npm ci && npm run dev    # http://localhost:5173 (llama a /api y Vite la pasa al puerto 8000)
```
- **Perfiles de demo:** se escogen en la pantalla de entrada (o con el encabezado `X-Demo-Usuario`; ver `GET /demo/perfiles`). Son Laura Gómez (cuidadora, Movilidad), Andrés Rincón (cuidador, Bomberos), Marcela Duarte y Julián Pardo (enlaces) y el Equipo de Entrenamiento de la Secretaría General. En producción se entra con la cuenta de Microsoft del trabajo (Entra ID).
- **IA:** con `ANTHROPIC_API_KEY` en el entorno usa Claude (`claude-opus-5-5`, salida estructurada). Sin clave, responde el motor local.
- **Croma:** con `CROMA_API_KEY` además de la clave de Claude, Amador verifica las normas en la fuente oficial. `GET /salud` dice si está configurado, sin mostrar el token.
- **Varias copias a la vez:** `API_DESTINO=http://localhost:8010 npm run dev` hace que Vite pase `/api` a otro puerto.
- **En contenedores:** `docker compose up --build` levanta PostgreSQL, el backend y el frontend.

### Pruebas
```bash
cd backend && python -m pytest -q tests
```

### Estructura
```
backend/    Python + FastAPI + SQLAlchemy (PostgreSQL en producción, SQLite en el demo)
            main.py (núcleo) · rutas_malla · rutas_buscador · rutas_amador · croma (verificación de normas) · rutas_reto · rutas_ia · rutas_bienestar
            ia.py / ia_asistentes.py (IA intercambiable con respaldo local) · indicadores.py (fichas CC-01 a CC-06)
            data/ (casos del Manual, malla.json, paquetes de entidad, cifras públicas por entidad)
frontend/   React + TypeScript (Vite), móvil primero, identidad de Cuidadores
api/        Entrada para Vercel (monta la API en /api)
docs/       Arquitectura y capturas
docker-compose.yml   PostgreSQL + backend + frontend en contenedores
```

**La Malla se edita sin programar:** los nombres de las troncales, los temas de cada estación y su nombre corto para el mapa están en `backend/data/malla.json` (campos `troncal`, `tema` y `corto`). Los `id` no se cambian.

---

## Fuentes y créditos
- **Casos y rúbricas:** Manual Distrital de Servicio a la Ciudadanía v3, Secretaría General de la Alcaldía Mayor de Bogotá (parafraseados).
- **Cifras por entidad:** tablero público de Power BI de Cuidadores de la Confianza (corte 11/26). Solo agregados, sin datos de personas.
- **Línea de base ciudadana:** encuestas oficiales de satisfacción entregadas por la Secretaría General para el reto.
- **Marco normativo:** Manual Operativo del MIPG v7, Decretos 1499 de 2017, 612 de 2018, 221 de 2023 y 1072 de 2015, Decreto Ley 1567 de 1998, Resoluciones 2646 y 2764, y CONPES D.C. 42 de 2026.
- **Logos** de la Alcaldía Mayor de Bogotá, la Secretaría General y «Cuidadores de la Confianza» (`frontend/src/assets/oficial/`): son de sus titulares y se usan solo para presentar este prototipo en el hackatón. No hacen parte de la licencia del código.
- **Malla:** usa la metáfora de un mapa de líneas de transporte, sin nombres, marcas ni logos de ningún sistema.
- **Normas:** con Croma, se consultan en fuentes oficiales del Estado colombiano (Función Pública, Corte Constitucional y otras).
- **Paquetes de Movilidad y Bomberos:** armados solo con información pública y marcados como ejemplo.

## Aviso
Prototipo hecho para el GovTech Hackathon 2026 (Colombia Tech, Open Society y Universidad del Rosario). **No es un sitio oficial** ni está avalado por la Secretaría General. Las personas, los puntajes y la actividad que muestra son de ejemplo.

## Licencia
El código se publica con la [licencia MIT](LICENSE). No cubre los logos ni las fuentes de terceros (ver arriba).

---
Hecho por el equipo **BogIA**: Juan Camilo Pérez Cuervo ([@perezwhoan](https://github.com/perezwhoan)), Helmut Rico y Juan Diego Moreno · GovTech Hackathon 2026 · reto Empleabilidad · Cuidadores de la Confianza.
