# 🦉 Evo · bot del equipo en Slack

Evo lee el repositorio y avisa al equipo en Slack, para que nadie tenga que perseguir revisiones ni
entregas a mano.

## Qué hace

| Cuándo | Qué envía | Dónde |
|---|---|---|
| Se abre un PR (o sale de borrador) | Le pone el hito del issue que cita, elige un revisor, lo pide en GitHub y le avisa | DM al revisor + canal del hito |
| Se suben commits a un PR | Aviso de cambios nuevos y, si había pedido cambios, vuelve a pedirle la revisión | DM a quien lo revisa |
| Se aprueba un PR sin comentar | Pide que deje un comentario con lo revisado | DM + comentario en el PR |
| Piden cambios en un PR | Aviso al autor | DM al autor + canal del hito |
| Se fusiona un PR | Confirmación | Canal del hito (y `#general-evolve` si lleva la etiqueta `destacado`) |
| Se asigna un issue | Aviso a la persona | DM + canal del hito |
| Se cierra un hito | Entrega completada | `#general-evolve` |
| Martes a viernes, 9:00 | Parte del repo de las últimas 24 h | Canal del hito |
| Lunes, 9:00 | Resumen de la semana | Canal del hito + `#general-evolve` |
| 7, 3, 1 y 0 días antes de la entrega | Recordatorio con lo que falta | Canal del hito |
| 24 h después de pedir la revisión | Recordatorio: quedan 12 h | DM al revisor |
| 36 h después, sin revisar | La revisión pasa a otra persona | DM a los dos + canal del hito |

`#general-evolve` solo recibe información general: ni nombres ni pendientes.

Ejemplo de cada mensaje: [PLANTILLAS.md](PLANTILLAS.md).

### Revisor automático

Evo elige a la persona con menos carga, nunca al autor del PR (en caso de empate, rota). La carga son
sus revisiones pendientes más las que Evo le ha quitado en los últimos 30 días por no hacerlas a tiempo:
quien se retrasa sigue en el reparto, pero le toca menos (`peso_retraso` y `dias_retrasos` en `config.json`).
Se mantiene la regla de `main`: hace falta 1 aprobación para fusionar.

Cada PR lleva un solo revisor. Si a las 36 h no ha revisado, Evo le quita la revisión y se la pide a
otra persona que aún no la haya tenido (comprueba cada 2 h, también en fin de semana). Si quien revisa
pide cambios, el plazo se para; cuando el autor sube commits, Evo le vuelve a pedir la revisión y las
36 h empiezan de nuevo.

## Comandos

Por privado a Evo, mencionándolo en un canal (`@Evo estado`) o con `/evo estado` (respuesta que solo ve
quien la pide).

| Comando | Respuesta |
|---|---|
| `estado` | Avance del hito, abiertos por persona y PR por revisar |
| `yo` | Tus issues, lo que te toca revisar y tus PR abiertos |
| `revisar` | PR pendientes de revisión y de quién |
| `entrega` | Días que quedan y qué falta |
| `hoy` | El parte del día al momento |
| `ayuda` | Lista de comandos |

## Cómo funciona

| Pieza | Fichero | Qué hace |
|---|---|---|
| Avisos por eventos | [`.github/workflows/evo-eventos.yml`](../workflows/evo-eventos.yml) | Se lanza con PR, revisiones, issues e hitos |
| Avisos programados | [`.github/workflows/evo-programado.yml`](../workflows/evo-programado.yml) | Parte diario, resumen, recordatorios (L–V 9:00) |
| Lógica de avisos | [`evo.py`](evo.py) | Python sin dependencias |
| Configuración | [`config.json`](config.json) | Canales, personas (GitHub → Slack) y días de aviso |
| Comandos | [`supabase/functions/evo-slack`](../../supabase/functions/evo-slack/index.ts) | Edge Function de Supabase que responde en Slack |

Los secretos (`SLACK_BOT_TOKEN` en GitHub Actions; `SLACK_SIGNING_SECRET`, `SLACK_BOT_TOKEN` y
`GITHUB_TOKEN` en Supabase) no están en el repositorio.

### Tareas habituales

- **Añadir a una persona:** su login de GitHub y su ID de Slack en `personas` de `config.json`.
- **Cambiar de canal o de plazos:** `canales`, `recordar_dias`, `horas_aviso_revision` y
  `horas_reasignar` de `config.json`.
- **Lanzar un aviso a mano:** Actions → *Evo · programado* → *Run workflow* y elegir `parte`, `semanal`,
  `recordatorio` o `revisiones`.
- **Probar sin enviar nada:** `python .github/evo/evo.py` sin `SLACK_BOT_TOKEN` imprime los mensajes.
