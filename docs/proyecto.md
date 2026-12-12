# Proyecto · Copiloto del embudo de preventa

> **Borrador para discutir en equipo** al empezar la Actividad 2. Recoge la propuesta que surge de la
> Actividad 1 (datos y conclusiones en [`entregas/01_python.md`](entregas/01_python.md)). Cuando el equipo
> la acepte, los cambios respecto a la Idea 1 original se registrarán en `docs/decisiones.md`.

## 1. Problema

Una empresa de gestión de deudas recibe cada semana miles de leads de fuentes muy distintas: una base de
leads adquirida a una empresa vinculada (en bruto o reactivada), campañas pagadas y gestionadas por la propia
empresa (Meta, Google, WhatsApp) y afiliados con los que mantiene una relación comercial. Un equipo de agentes
de preventa los llama a través de una cola automática.

Hoy esa cola:

- **prioriza por reglas fijas según el tipo de fuente** y, dentro de cada nivel, llama primero al último
  lead que entró. Dos leads de la misma fuente valen lo mismo, aunque sus probabilidades de firmar sean
  muy distintas;
- **está saturada**: miles de turnos vencidos y una parte importante de los leads nunca se llega a llamar
  (el 21,8 % de la base adquirida sin reactivar, frente al 2,6 % de las fuentes pagadas);
- **no se apoya en la conversión real de cada fuente**: los afiliados firman el 2,2 % y las fuentes pagadas
  y gestionadas el 8,3 %, pero ambos pueden entrar con la misma prioridad.

La empresa se plantea **aumentar la entrada de afiliados** con el mismo equipo. Sin un criterio de
priorización basado en datos, más volumen significa más leads sin llamar y más coste sin retorno.

## 2. Usuario

- **Responsable comercial de preventa** (usuario principal): decide cómo se ordena la cola, qué fuentes
  conviene ampliar o reducir y con qué condiciones.
- **Agentes de preventa** (usuarios secundarios): reciben los leads en el orden propuesto y una explicación
  breve de por qué cada lead es prioritario.

## 3. Propuesta: copiloto del embudo de preventa

Un panel que acompaña al lead desde que entra hasta que firma, organizado en módulos.

| Módulo | Pregunta que responde | Datos | Alcance |
|---|---|---|---|
| **1. Scoring y cola de llamadas** | ¿A quién llamo primero y con qué rapidez? | `leads`, `llamadas`, `funnel_cliente` | **MVP** |
| **2. Rentabilidad por fuente y afiliado** | ¿Qué fuentes compensan? ¿Conviene subir afiliados, cuáles y a qué precio? | `leads`, `funnel_cliente`, `movimientos` (gasto en CPA y publicidad) | **MVP** |
| **3. Precualificación** | ¿Encaja este cliente en algún producto antes de dedicarle más llamadas? ("no perfila" es el 47,6 % de las pérdidas) | `oportunidades`, `deudas` | Ampliación |
| **4. Producto y propuesta recomendados** | ¿Programa, LSO o reclamación? ¿Qué descuento cabe esperar de sus acreedores? | `deudas`, `contratos`, `liquidaciones` | Visión futura |
| **5. Riesgo tras la firma** | ¿Quién dejará de pagar o se dará de baja? | `contratos`, `movimientos` | Visión futura |

### MVP (módulos 1 y 2)

1. **Score de lead al entrar**: probabilidad de firma (`firmo`) a partir de la información disponible en ese
   momento: fuente concreta, grupo de fuente, hora y día de entrada, si el teléfono repite. Se actualiza con
   lo que ocurre antes de la firma (rapidez de la primera llamada, contacto conseguido).
2. **Cola priorizada**: orden de llamada según el score, respetando los topes actuales de intentos y de
   llamadas por teléfono.
3. **Panel de fuentes**: conversión, leads sin llamar, coste por firma y valor esperado por lead para cada
   fuente y afiliado, con un simulador del efecto de aumentar el volumen de afiliados.

### Cómo se medirá el éxito

Se simula la cola con **capacidad fija** (las mismas llamadas diarias) y se comparan dos criterios de orden:
las **reglas actuales** (nivel de fuente + último en entrar) y el **score del modelo**. La métrica principal es
el **número de firmas capturadas con las mismas llamadas**. Como métricas secundarias, el porcentaje de leads
de alto valor llamados en menos de 30 minutos y el coste por firma.

## 4. Encaje con las actividades del máster

| Actividad | Aportación al producto |
|---|---|
| 2 · SQL | Capa gold: una fila por lead/cliente con solo la información anterior a la firma; tabla de conversión y coste por fuente |
| 3 · Estadística | ¿Se asocia la rapidez de la primera llamada con la firma? ¿Difiere la conversión entre fuentes y afiliados? |
| 4 · Machine Learning | Baseline (reglas actuales) frente a al menos dos modelos de scoring, evaluados con la simulación de cola |
| 5 · Visualización | Panel del copiloto: cola priorizada y panel de fuentes |
| 6 · LLMs | Explicación en lenguaje natural del score de cada lead para el agente |
| 7 · MLOps | Versión desplegable del scoring, con pruebas y CI |
| 8 · Big Data y Cloud | Decisión razonada sobre si el volumen justifica otra arquitectura |

## 5. Datos y limitaciones conocidas

- Datos reales anonimizados de unas **11 semanas**: suficientes para el scoring, no para estacionalidad ni
  para el riesgo tras la firma a largo plazo.
- **Cohorte**: para medir la firma sin datos incompletos, usar los leads que entraron al menos 30 días
  (solo firma) o 45 días (firma y pago) antes del final de la ventana.
- Las métricas de llamadas deben calcularse **solo con lo ocurrido antes de la firma**, para evitar fugas
  de información.
- La deuda solo existe para los clientes que llegan a oportunidad (4.664): sirve para la precualificación
  (módulo 3), no para el score al entrar.
- Faltan dos datos para reproducir fielmente la cola actual: la **prioridad con la que entró cada lead** y
  los **turnos de los agentes** (capacidad real). Habrá que solicitarlos y anonimizarlos.
- Las asociaciones no implican causalidad: para afirmar que llamar antes aumenta la firma haría falta una
  prueba controlada en la empresa.

## 6. Preguntas abiertas para el equipo

1. ¿Aceptamos el copiloto como idea definitiva y los módulos 1 y 2 como MVP?
2. ¿Usamos como objetivo `firmo` o "firmado y pagado"? (ver limitaciones de cobros en `01_python.md`).
3. ¿Quién lidera cada módulo en las siguientes actividades?
