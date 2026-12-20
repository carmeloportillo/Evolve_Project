# 🦉 Evo · bot del equipo en Slack

Evo lee el repositorio y avisa al equipo en Slack, para que nadie tenga que perseguir revisiones ni
entregas a mano.

## Qué hace

| Cuándo | Qué envía | Dónde |
|---|---|---|
| Se abre un PR (o sale de borrador) | Elige un revisor, lo pide en GitHub y le avisa | DM al revisor + canal del hito |
| Piden cambios en un PR | Aviso al autor | DM al autor + canal del hito |
| Se fusiona un PR | Confirmación | Canal del hito (y `#general-evolve` si lleva la etiqueta `destacado`) |
| Se asigna un issue | Aviso a la persona | DM + canal del hito |
| Se cierra un hito | Entrega completada | `#general-evolve` |
| Martes a viernes, 9:00 | Parte del repo de las últimas 24 h | Canal del hito |
| Lunes, 9:00 | Resumen de la semana | Canal del hito + `#general-evolve` |
| 7, 3, 1 y 0 días antes de la entrega | Recordatorio con lo que falta | Canal del hito |
| Cada día | PR sin revisar desde hace más de 2 días | DM agrupado al revisor |

`#general-evolve` solo recibe información general: ni nombres ni pendientes.

### Revisor automático

Evo elige a la persona con menos revisiones pendientes, nunca al autor del PR (en caso de empate, rota).
Se mantiene la regla de `main`: hace falta 1 aprobación para fusionar.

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
- **Cambiar de canal o de días de aviso:** `canales`, `recordar_dias` y `recordar_revision_dias` de
  `config.json`.
- **Lanzar un aviso a mano:** Actions → *Evo · programado* → *Run workflow* y elegir `parte`, `semanal`,
  `recordatorio` o `revisiones`.
- **Probar sin enviar nada:** `python .github/evo/evo.py` sin `SLACK_BOT_TOKEN` imprime los mensajes.
