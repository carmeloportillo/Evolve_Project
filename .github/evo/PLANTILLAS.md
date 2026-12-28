# 🦉 Plantillas de Evo

Todos los mensajes que envía Evo, con datos de ejemplo. Para proponer un cambio, abre un issue o un PR
que toque [`evo.py`](evo.py) (avisos) o [`supabase/functions/evo-slack`](../../supabase/functions/evo-slack/index.ts)
(comandos).

En Slack, el texto entre asteriscos sale en negrita y los `#números` son enlaces al PR o al issue. Evo
escribe en tres sitios: por privado a cada persona, en el canal del hito (`#tfm1`, `#tfm2`) para el equipo
y en `#general-evolve`, que es público y no lleva nombres ni pendientes.

## Mensajes privados

**1. Te toca revisar un PR** (al abrir el PR; Evo elige revisor)

```text
🔍 *Te toca revisar* #74 Carga de la tabla gold de leads

👤 De Antonio · 3 ficheros

⏱️ Tienes 36 h. Si no, pasa a otra persona.

💬 Deja en el PR un comentario con lo que has revisado: no basta con aprobar.
```

**2. Te llega una revisión reasignada** (a las 36 h sin revisar; el mensaje 1 con una línea más)

```text
🔍 *Te toca revisar* #74 Carga de la tabla gold de leads

👤 De Antonio · 3 ficheros

🔁 Te llega porque nadie lo revisó a tiempo

⏱️ Tienes 36 h. Si no, pasa a otra persona.

💬 Deja en el PR un comentario con lo que has revisado: no basta con aprobar.
```

**3. Recordatorio a las 24 h**

```text
⏰ *Sigue pendiente tu revisión de* #74 Carga de la tabla gold de leads

⏱️ En 12 h pasará a otra persona.

💬 Deja en el PR un comentario con lo que has revisado: no basta con aprobar.
```

**4. Tu revisión pasa a otra persona** (a quien no revisó)

```text
🔁 *Tu revisión de* #74 Carga de la tabla gold de leads *pasa a Pam*

⌛ Llevaba más de 36 h sin revisar.
```

**5. Commits nuevos en un PR que revisas** (si habías pedido cambios, también vuelve a pedirte la revisión)

```text
🔄 *#74 Carga de la tabla gold de leads tiene 2 commits nuevos*

👤 De Antonio · échale otro vistazo

⏱️ Tienes 36 h desde ahora.
```

**6. Has aprobado sin comentar**

```text
🙏 *Has aprobado #74 Carga de la tabla gold de leads sin comentar*

💬 Añade en el PR qué has revisado y qué te parece: así el equipo sabe qué se ha comprobado.
```

Y el comentario que deja en el PR de GitHub:

```text
🦉 @pamela-pineda, gracias por aprobar. ¿Puedes dejar aquí un comentario con lo que has revisado y lo que te parece? Así queda constancia de qué se ha comprobado.
```

**7. Te piden cambios** (al autor del PR)

```text
✏️ *Pam pide cambios* en #74 Carga de la tabla gold de leads
```

**8. Nuevo issue para ti**

```text
📌 *Nuevo issue para ti* · #75 Controles de calidad de la capa gold

🗓️ TFM2 · vence 10/01
```

**9. Saludo de bienvenida** (comando `presentar`, solo una vez)

```text
👋 *¡Hola, Pam! Soy Evo* 🦉

Te escribiré por aquí cuando te toque revisar un PR o tengas algo pendiente del TFM.

💬 Pruébame: escribe `yo` aquí mismo, o `/evo estado` en cualquier canal.
```

## Canal del hito (`#tfm1`, `#tfm2`)

**10. PR abierto con revisor**

```text
🔍 @Pam revisa #74 Carga de la tabla gold de leads · de Antonio
```

**11. Revisión reasignada**

```text
🔁 #74 Carga de la tabla gold de leads pasa a @Dani · sin revisar en 36 h
```

**12. Piden cambios**

```text
✏️ @Antonio Pam pide cambios en #74 Carga de la tabla gold de leads
```

**13. PR fusionado**

```text
✅ #74 Carga de la tabla gold de leads fusionado · de Antonio
```

**14. Issue asignado**

```text
📌 @Pam nuevo issue #75 Controles de calidad de la capa gold · TFM2
```

**15. Parte del repo** (martes a viernes, 9:00; no se envía si no hubo novedades)

```text
📰 *Parte del repo* · mar 22/12

🧑‍💻 7 commits · Antonio 4 · Edu 2 · Carmelo 1

✅ Fusionado #73 ci: Evo usa pull_request y queda documentado

🆕 Abierto #74 Carga de la tabla gold de leads

🏁 Cerrado #61 · #62

👀 @Dani revisa #74
👀 @Pam revisa #70
```

**16. Resumen de la semana** (lunes, 9:00)

```text
📅 *Semana 52* · 21–27/12

🏁 4 issues cerrados · #61 · #62 · #63 · #64

🧑‍💻 23 commits · 5 PR fusionados

🎯 Esta semana:
• @Antonio #65 · #66
• @Edu #67
• @Pam #68 · #75

⏳ TFM2 en 14 días
```

**17. Recordatorio de entrega** (7, 3 y 1 días antes)

```text
⏳ *TFM2 en 3 días* · 10/01

📈 ▓▓▓▓▓▓▓░░░ 70 %

🙋 @Antonio #65 · #66

🙋 @Pam #75

🔀 Sin fusionar: #74 · #76
```

**18. Día de la entrega**

```text
🚨 *Hoy se entrega TFM2*. Abiertos: 2. #65 (@Antonio) #75 (@Pam)
```

## `#general-evolve` (público)

**19. Resumen de la semana, versión pública** (lunes, 9:00)

```text
📅 *Semana 52* · 21–27/12

🏁 4 tareas cerradas

📈 TFM2 ▓▓▓▓▓▓▓░░░ 70 %

⏳ Entrega en 14 días
```

**20. PR destacado** (solo si el PR lleva la etiqueta `destacado`)

```text
✅ *Carga de la tabla gold de leads* listo
```

**21. Hito entregado** (al cerrar el hito en GitHub)

```text
🏁 *TFM2 entregado* · 10/01
```

**22. Presentación de Evo** (comando `presentar`, solo una vez)

```text
🦉 *¡Hola, equipo! Soy Evo*

Voy a ayudaros a no perder el hilo del proyecto:

🔍 Os aviso por privado cuando os toque revisar un PR
📰 Parte del repo cada mañana en el canal del hito
⏳ Recordatorios antes de cada entrega
📅 Resumen de la semana los lunes

💬 Preguntadme cuando queráis: `/evo estado`, `@Evo yo` o `@Evo ayuda`. También por privado.
```

## Comandos

Por privado a Evo, mencionándolo en un canal (`@Evo estado`) o con `/evo estado` (la respuesta solo la ve
quien la pide).

**estado**

```text
📊 *Estado* · TFM2 · quedan 21 días

📈 ▓▓▓░░░░░░░ 30 %

👤 Antonio · 3 abiertos
👤 Carmelo · 2 abiertos
👤 Dani · al día 🎉
👤 Edu · 1 abierto
👤 Pam · 2 abiertos

👀 *Por revisar*
#74 → Dani

🕐 Último en main: hace 3 h
```

**yo**

```text
🙋 *Lo tuyo*, Pam

📌 2 issues · #68 · #75

👀 Te toca revisar · #70

🔀 Tus PR abiertos · #76
```

**revisar**

```text
🔍 *PR pendientes de revisión*

👀 Dani · #74
👀 Pam · #70
```

**entrega**

```text
⏳ *TFM2 en 21 días* · 10/01

📈 ▓▓▓░░░░░░░ 30 %

🙋 Antonio #65 · #66 · #77
🙋 Pam #68 · #75

🔀 Sin fusionar: #74 · #76
```

**hoy**: el mismo formato que el parte del repo (mensaje 15), con las últimas 24 h.

**ayuda**

```text
❓ *Esto es lo que sé hacer*

📊 `estado` · avance del hito y abiertos por persona
🙋 `yo` · tus issues y lo que te toca revisar
👀 `revisar` · PR pendientes y de quién
⏳ `entrega` · días que quedan y qué falta
📰 `hoy` · el parte del día al momento

_Usa `/evo estado` (solo lo ves tú), menciónanme en un canal (`@Evo estado`) o escríbeme por privado._
```
