## Continuidad con las siguientes actividades

La capa Gold desarrollada durante la Actividad 2 (SQL) constituye la base para las siguientes fases del proyecto: Estadística, Machine Learning y desarrollo del producto final.

El diseño del modelo se encuentra documentado en [Modelo de datos](../modelo_datos.md).

### Continuidad con Estadística

Se utilizarán las siguientes tablas:

| Tabla                      | Aplicación estadística                                                                                                     |
| -------------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| `gold.cliente_modelo`    | Análisis descriptivo de clientes, distribución de variables, relación entre contacto y firma y comparación entre grupos. |
| `gold.conversion_fuente` | Comparación de tasas de oportunidad y firma según el origen del cliente.                                                   |
| `gold.llamadas_hora_dia` | Análisis de frecuencia, duración y tasa de contacto por día y franja horaria.                                             |

Se propone realizar análisis descriptivos, intervalos de confianza, contrastes de hipótesis y estudios de asociación entre variables.

Las tasas de conversión deberán calcularse sobre clientes con observación completa. También se tendrá en cuenta el indicador `muestra_pequena` para evitar conclusiones poco representativas.

Las asociaciones estadísticas encontradas no implicarán necesariamente relaciones causales.

### Continuidad con Machine Learning

La tabla principal será `gold.cliente_modelo`, cuya granularidad es una fila por cliente, con 54.448 registros esperados.

El objetivo será desarrollar un modelo de clasificación binaria que permita estimar la probabilidad de firma de un cliente.

Las variables predictoras candidatas serán:

- `hora_local` y `dia_semana`.
- `fuente_id`, `familia_fuente`, `grupo_fuente`, `subgrupo_fuente` y `canal`.
- `n_leads_7d`.
- `n_llamadas_7d`.
- `n_salientes_7d`.
- `n_contestadas_7d`.
- `seg_conversacion_7d`.
- `min_hasta_primera_llamada`.
- `min_hasta_primer_contacto`.

La variable objetivo propuesta es `firmo_30d`, pendiente de la decisión recogida en la issue #67 sobre firmado frente a firmado y pagado.

Para garantizar la validez del modelo:

- Se utilizarán únicamente variables disponibles en el momento de predicción.
- Se excluirán las variables de resultado como predictores.
- Se excluirán del entrenamiento los clientes sin observación completa.
- Se definirá el tratamiento de los clientes que hayan firmado antes del punto de predicción.
- Se validará la coherencia temporal entre las distintas fuentes.
- Se estudiará el desequilibrio de clases.
- Se utilizará una estrategia de validación temporal, siempre que la cobertura disponible lo permita.

Las variables de deuda y oportunidad podrán estudiarse posteriormente en un segundo modelo, cuando el cliente haya alcanzado la fase de oportunidad y se confirme su disponibilidad temporal.

### Continuidad con el producto final

Las tablas Gold permitirán desarrollar un cuadro de mando orientado a la eficiencia comercial.

| Tabla                      | Visualización o funcionalidad propuesta                                                                 |
| -------------------------- | -------------------------------------------------------------------------------------------------------- |
| `gold.conversion_fuente` | Embudo comercial, comparación de canales, tasas de oportunidad y firma.                                 |
| `gold.llamadas_hora_dia` | Mapa de calor por día y hora, volumen de llamadas y tasa de contacto.                                   |
| `gold.cliente_modelo`    | Análisis de perfiles, segmentación y futura priorización de clientes mediante predicciones validadas. |

Las comparaciones de tasas de contacto se realizarán sobre llamadas salientes, ya que las entrantes presentan una tasa del 100 % por construcción.

El producto deberá mostrar el tamaño de las muestras y las limitaciones de los indicadores para facilitar una interpretación adecuada.

### Información pendiente y dependencias

| Información pendiente                                   | Impacto                                 | Referencia               |
| -------------------------------------------------------- | --------------------------------------- | ------------------------ |
| Ubicación definitiva de Gold                            | Acceso y reproducibilidad               | #64                      |
| Contrato y diccionario de datos                          | Consistencia entre actividades          | #65                      |
| Definición definitiva del objetivo                      | Entrenamiento y evaluación de ML       | #67                      |
| Confirmación de las ventanas de 7 y 30 días            | Predicción y censura temporal          | Modelo de datos          |
| Validación del desplazamiento de fechas                 | Fiabilidad de las métricas de contacto | Modelo de datos          |
| Tratamiento de firmas anteriores al punto de predicción | Prevención de fuga de información     | Pendiente de acordar     |
| Resolución de identificadores de deuda repetidos        | Integridad de las relaciones            | Modelo de datos          |
| Validación de la generación de Gold                    | Disponibilidad efectiva de las tablas   | Pendiente de validación |

### Limitaciones conocidas

- La extracción contiene aproximadamente 11 semanas de información.
- Los importes están transformados mediante un factor desconocido.
- Las fechas de calendario están desplazadas por anonimización.
- No se dispone de información suficiente para analizar estacionalidad ni bajas a largo plazo.
- La información detallada de deuda solo está disponible para aproximadamente 4.700 clientes.
- Los cobros, liquidaciones y el rendimiento por agente no están incluidos en la capa Gold actual.
- No existe todavía un proceso automático de actualización de Gold.

Estas limitaciones deberán mantenerse documentadas durante las siguientes actividades para garantizar la coherencia, trazabilidad y reproducibilidad del proyecto.
