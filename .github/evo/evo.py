"""Evo: avisos del repo a Slack.

Uso (desde GitHub Actions):
    python .github/evo/evo.py evento        # avisos al momento (PR, revisiones, issues)
    python .github/evo/evo.py programado    # parte diario, resumen semanal, recordatorios
    python .github/evo/evo.py programado --dry-run   # imprime y no envía

Variables de entorno: GITHUB_TOKEN, GITHUB_REPOSITORY, SLACK_BOT_TOKEN y,
para `evento`, GITHUB_EVENT_NAME y GITHUB_EVENT_PATH.
Solo usa la biblioteca estándar de Python.
"""

import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

AQUI = Path(__file__).resolve().parent
CONFIG = json.loads((AQUI / "config.json").read_text(encoding="utf-8"))
MADRID = ZoneInfo("Europe/Madrid")
REPO = os.environ.get("GITHUB_REPOSITORY", CONFIG["repo"])
WEB = f"https://github.com/{REPO}"
DRY_RUN = "--dry-run" in sys.argv
CRON_REVISIONES = "15 */2 * * *"  # el mismo que en evo-programado.yml
DIAS_SEMANA = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]


# ---------------------------------------------------------------- GitHub


def gh(ruta, metodo="GET", cuerpo=None, **params):
    url = f"https://api.github.com/repos/{REPO}/{ruta}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    cab = {"Accept": "application/vnd.github+json", "User-Agent": "evo-avisos"}
    if os.environ.get("GITHUB_TOKEN"):
        cab["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    req = urllib.request.Request(url, data=datos, headers=cab, method=metodo)
    with urllib.request.urlopen(req) as r:
        return json.load(r) if r.status != 204 else None


def gh_todo(ruta, **params):
    datos, pagina = [], 1
    while True:
        lote = gh(ruta, per_page=100, page=pagina, **params)
        datos += lote
        if len(lote) < 100:
            return datos
        pagina += 1


def es_bot(login):
    return login.endswith("[bot]") or login in CONFIG.get("ignorar", [])


# ---------------------------------------------------------------- Slack


def slack(destino, texto):
    """destino: id de canal o de usuario (un id de usuario abre un mensaje privado)."""
    if DRY_RUN or not os.environ.get("SLACK_BOT_TOKEN"):
        print(f"\n----- a {destino} -----\n{texto}")
        return
    cuerpo = json.dumps(
        {"channel": destino, "text": texto, "unfurl_links": False,
         "unfurl_media": False}
    ).encode()
    req = urllib.request.Request(
        "https://slack.com/api/chat.postMessage",
        data=cuerpo,
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "Authorization": f"Bearer {os.environ['SLACK_BOT_TOKEN']}",
        },
    )
    with urllib.request.urlopen(req) as r:
        resp = json.load(r)
    if not resp.get("ok"):
        print(f"Slack rechazó el mensaje a {destino}: {resp.get('error')}")


def persona(login):
    return CONFIG["personas"].get(login, {})


def nombre(login):
    return persona(login).get("nombre", login)


def mencion(login):
    sid = persona(login).get("slack")
    return f"<@{sid}>" if sid and CONFIG.get("menciones", True) else nombre(login)


def enlace(item):
    return f"<{item['html_url']}|#{item['number']}>"


def enlace_titulo(item):
    return f"<{item['html_url']}|#{item['number']} {item['title']}>"


def ficheros(n):
    return "ficheros ?" if n is None else f"{n} fichero" + ("" if n == 1 else "s")


def barra(cerrados, total):
    llenas = round(10 * cerrados / total) if total else 0
    return "▓" * llenas + "░" * (10 - llenas)


def lista(items, fmt=None, maximo=5):
    """Une como mucho `maximo` elementos y resume el resto como «+N»."""
    fmt = fmt or enlace
    partes = [fmt(i) for i in items[:maximo]]
    if len(items) > maximo:
        partes.append(f"+{len(items) - maximo}")
    return " · ".join(partes)


def bloques(*lineas):
    """Une líneas no vacías dejando una línea en blanco entre bloques."""
    return "\n\n".join(linea for linea in lineas if linea)


# ---------------------------------------------------------------- hitos


def hito_actual():
    """Hito abierto con la fecha de entrega más próxima que aún no ha pasado."""
    hoy = datetime.now(MADRID).date()
    abiertos = [m for m in gh("milestones", state="open") if m.get("due_on")]
    futuros = [m for m in abiertos if fecha_hito(m) >= hoy]
    candidatos = futuros or abiertos
    return min(candidatos, key=fecha_hito) if candidatos else None


def fecha_hito(m):
    return date.fromisoformat(m["due_on"][:10])


def canal_hito(m):
    canales = CONFIG["canales"]
    return canales.get(m["title"] if m else "", canales["equipo_por_defecto"])


def hito_citado(item):
    """Hito del issue que cita un PR, o None.

    Busca el issue en el título, la descripción («Refs #60», «Closes #60») y el
    nombre de la rama (`fix/issue-60-...`).
    """
    if "head" not in item and "pull_request" not in item:
        return None
    texto = f"{item.get('title') or ''} {item.get('body') or ''}"
    numeros = re.findall(r"#(\d+)", texto)
    rama = (item.get("head") or {}).get("ref", "")
    numeros += re.findall(r"(?:issue|#)[-_/]?(\d+)", rama)
    for n in dict.fromkeys(int(x) for x in numeros):
        if n == item["number"]:
            continue
        try:
            citado = gh(f"issues/{n}")
        except Exception:
            continue
        if citado.get("milestone"):
            return citado["milestone"]
    return None


def hito_de(item):
    """Hito de un issue o PR: el suyo, el del issue que cita o el hito actual."""
    return item.get("milestone") or hito_citado(item) or hito_actual()


def poner_hito(pr):
    """Un PR sin hito recibe el del issue que cita."""
    if pr.get("milestone"):
        return
    m = hito_citado(pr)
    if not m:
        return
    if DRY_RUN:
        print(f"(dry-run) GitHub: #{pr['number']} al hito {m['title']}")
    else:
        gh(f"issues/{pr['number']}", "PATCH", {"milestone": m["number"]})
    pr["milestone"] = m


def canal_de(item):
    return canal_hito(hito_de(item))


def avance(m):
    total = m["open_issues"] + m["closed_issues"]
    pct = round(100 * m["closed_issues"] / total) if total else 0
    return f"📈 {barra(m['closed_issues'], total)} {pct} %"


def abiertos_por_persona(m):
    issues = gh_todo("issues", milestone=m["number"], state="open")
    por = {}
    for i in issues:
        if "pull_request" in i:
            continue
        for a in i["assignees"] or [{"login": "sin asignar"}]:
            por.setdefault(a["login"], []).append(i)
    return por


# ---------------------------------------------------------------- eventos


def elegir_revisor(pr, excluir=()):
    """Revisor automático: la persona del equipo con menos carga.

    Carga = revisiones pendientes + retrasos recientes (ver `retrasos`). Nunca el
    autor ni nadie de `excluir`. Si hay empate, rota según el número del PR.
    """
    autor = pr["user"]["login"]
    candidatos = sorted(
        login for login in CONFIG["personas"] if login != autor and login not in excluir
    )
    if not candidatos:
        return None
    carga = {login: 0 for login in candidatos}
    for otro in gh_todo("pulls", state="open"):
        if otro["number"] == pr["number"] or otro["draft"] or es_bot(otro["user"]["login"]):
            continue
        for r in otro["requested_reviewers"]:
            if r["login"] in carga:
                carga[r["login"]] += 1
    peso = CONFIG.get("peso_retraso", 1)
    for login, n in retrasos().items():
        if login in carga:
            carga[login] += peso * n
    minimo = min(carga.values())
    empatados = [login for login in candidatos if carga[login] == minimo]
    return empatados[pr["number"] % len(empatados)]


def retrasos():
    """Revisiones que Evo ha quitado a cada persona por no hacerlas a tiempo.

    Cuenta las de los últimos `dias_retrasos` días: quien acumula retrasos sigue
    en el reparto, pero le toca menos.
    """
    desde = datetime.now(timezone.utc) - timedelta(days=CONFIG.get("dias_retrasos", 30))
    # La primera pasada (21/12) limpió PR antiguos con varios revisores: no cuenta.
    inicio = datetime.fromisoformat(CONFIG.get("retrasos_desde", "2026-12-21T06:00:00+00:00"))
    desde = max(desde, inicio)
    n, pagina = {}, 1
    while pagina <= 5:  # 500 eventos recientes bastan
        lote = gh("issues/events", per_page=100, page=pagina)
        for e in lote:
            if datetime.fromisoformat(e["created_at"].replace("Z", "+00:00")) < desde:
                return n
            quien = (e.get("requested_reviewer") or {}).get("login")
            if (e.get("event") == "review_request_removed" and quien
                    and (e.get("actor") or {}).get("login") == "github-actions[bot]"):
                n[quien] = n.get(quien, 0) + 1
        if len(lote) < 100:
            break
        pagina += 1
    return n


def pedir_revision(pr, login):
    """Pide la revisión en GitHub: GitHub avisa a la persona en su app y por correo."""
    if DRY_RUN:
        print(f"(dry-run) GitHub: revisor de #{pr['number']} = {login}")
        return
    gh(f"pulls/{pr['number']}/requested_reviewers", "POST", {"reviewers": [login]})


PIDE_COMENTARIO = "💬 Deja en el PR un comentario con lo que has revisado: no basta con aprobar."


def avisar_revisor(pr, login, reasignado=False):
    if persona(login).get("slack"):
        horas = CONFIG.get("horas_reasignar", 36)
        slack(persona(login)["slack"], bloques(
            f"🔍 *Te toca revisar* {enlace_titulo(pr)}",
            f"👤 De {nombre(pr['user']['login'])} · {ficheros(pr.get('changed_files'))}",
            reasignado and "🔁 Te llega porque nadie lo revisó a tiempo",
            f"⏱️ Tienes {horas} h. Si no, pasa a otra persona.",
            PIDE_COMENTARIO,
        ))


def duenos_revision(pr):
    """Quien tiene pedida la revisión y quien ya revisó (aunque pidiera cambios)."""
    duenos = {r["login"] for r in pr["requested_reviewers"]}
    for rev in gh_todo(f"pulls/{pr['number']}/reviews"):
        login = rev["user"]["login"]
        if login != pr["user"]["login"] and not es_bot(login):
            duenos.add(login)
    return sorted(duenos)


def reactivar_plazo(pr):
    """Tras pedir cambios, GitHub quita la revisión pedida y el plazo queda parado.

    Cuando el autor sube commits, se vuelve a pedir la revisión a quien pidió
    cambios: GitHub registra la nueva petición y las 36 h empiezan de nuevo.
    """
    ultimo = {}
    for rev in gh_todo(f"pulls/{pr['number']}/reviews"):
        if rev["state"] in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED"):
            ultimo[rev["user"]["login"]] = rev["state"]
    pedidos = {r["login"] for r in pr["requested_reviewers"]}
    for login, estado in ultimo.items():
        if estado == "CHANGES_REQUESTED" and login not in pedidos:
            pedir_revision(pr, login)


def avisar_commits(ev, pr):
    """Nuevos commits en un PR: reactiva el plazo y avisa a quien lo revisa."""
    reactivar_plazo(pr)
    try:
        n = gh(f"compare/{ev['before']}...{ev['after']}")["total_commits"]
        que = f"{n} commit{'' if n == 1 else 's'} nuevo{'' if n == 1 else 's'}"
    except Exception:  # p. ej. tras un force-push
        que = "cambios nuevos"
    for login in duenos_revision(pr):
        if persona(login).get("slack"):
            slack(persona(login)["slack"], bloques(
                f"🔄 *{enlace_titulo(pr)} tiene {que}*",
                f"👤 De {nombre(pr['user']['login'])} · échale otro vistazo",
                f"⏱️ Tienes {CONFIG.get('horas_reasignar', 36)} h desde ahora.",
            ))


def aprobado_sin_comentar(pr, rev):
    if (rev.get("body") or "").strip():
        return False
    return not gh(f"pulls/{pr['number']}/reviews/{rev['id']}/comments")


def pedir_comentario(pr, revisor):
    if persona(revisor).get("slack"):
        slack(persona(revisor)["slack"], bloques(
            f"🙏 *Has aprobado {enlace_titulo(pr)} sin comentar*",
            "💬 Añade en el PR qué has revisado y qué te parece: así el equipo sabe qué se ha comprobado.",
        ))
    if DRY_RUN:
        print(f"(dry-run) GitHub: comentario en #{pr['number']} para {revisor}")
        return
    gh(f"issues/{pr['number']}/comments", "POST", {"body": (
        f"🦉 @{revisor}, gracias por aprobar. ¿Puedes dejar aquí un comentario con lo que "
        "has revisado y lo que te parece? Así queda constancia de qué se ha comprobado."
    )})


def evento():
    nombre_ev = os.environ["GITHUB_EVENT_NAME"]
    ev = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    accion = ev.get("action")
    general = CONFIG["canales"]["general"]

    if nombre_ev in ("pull_request", "pull_request_target"):
        pr = ev["pull_request"]
        autor = pr["user"]["login"]
        if es_bot(autor):
            return
        if accion == "synchronize" and not pr["draft"]:
            avisar_commits(ev, pr)
        if accion == "review_requested" and "requested_reviewer" in ev and not pr["draft"]:
            # Petición hecha a mano por alguien del equipo.
            avisar_revisor(pr, ev["requested_reviewer"]["login"])
        if accion in ("opened", "ready_for_review") and not pr["draft"]:
            pr = gh(f"pulls/{pr['number']}")
            poner_hito(pr)
            revs = [r["login"] for r in pr["requested_reviewers"]]
            if not revs:
                elegido = elegir_revisor(pr)
                if elegido:
                    pedir_revision(pr, elegido)
                    avisar_revisor(pr, elegido)
                    revs = [elegido]
            elif accion == "ready_for_review":
                for r in revs:
                    avisar_revisor(pr, r)
            quien = " ".join(mencion(r) for r in revs)
            linea = f"🔍 {quien} revisa{'d' if len(revs) > 1 else ''} " if revs else "🆕 "
            slack(canal_de(pr), f"{linea}{enlace_titulo(pr)} · de {nombre(autor)}")
        elif accion == "closed" and pr["merged"]:
            slack(canal_de(pr), f"✅ {enlace_titulo(pr)} fusionado · de {nombre(autor)}")
            etiquetas = {e["name"] for e in pr["labels"]}
            if CONFIG.get("etiqueta_destacado") in etiquetas:
                slack(general, f"✅ *{pr['title']}* listo")

    elif nombre_ev == "pull_request_review" and accion == "submitted":
        pr, rev = ev["pull_request"], ev["review"]
        autor, revisor = pr["user"]["login"], rev["user"]["login"]
        if rev["state"] == "changes_requested" and not es_bot(autor):
            if persona(autor).get("slack"):
                slack(persona(autor)["slack"],
                      f"✏️ *{nombre(revisor)} pide cambios* en {enlace_titulo(pr)}")
            slack(canal_de(pr),
                  f"✏️ {mencion(autor)} {nombre(revisor)} pide cambios en "
                  f"{enlace_titulo(pr)}")
        if rev["state"] == "approved" and not es_bot(revisor) and aprobado_sin_comentar(pr, rev):
            pedir_comentario(pr, revisor)

    elif nombre_ev == "issues" and accion == "assigned":
        issue, quien = ev["issue"], ev["assignee"]["login"]
        m = issue.get("milestone")
        pie = f"🗓️ {m['title']} · vence {fecha_hito(m):%d/%m}" if m and m.get("due_on") else ""
        if persona(quien).get("slack"):
            slack(persona(quien)["slack"],
                  bloques(f"📌 *Nuevo issue para ti* · {enlace_titulo(issue)}", pie))
        slack(canal_de(issue),
              f"📌 {mencion(quien)} nuevo issue {enlace_titulo(issue)}"
              + (f" · {m['title']}" if m else ""))

    elif nombre_ev == "milestone" and accion == "closed":
        m = ev["milestone"]
        hoy = datetime.now(MADRID)
        slack(general, f"🏁 *{m['title']} entregado* · {hoy:%d/%m}")


# ---------------------------------------------------------------- programado


def actividad(desde, hasta=None):
    """Commits (todas las ramas, sin repetir), PR e issues entre dos fechas."""
    hasta = hasta or datetime.now(MADRID)
    iso = desde.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    iso_hasta = hasta.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    commits = {}
    for rama in gh_todo("branches"):
        for c in gh_todo("commits", sha=rama["name"], since=iso, until=iso_hasta):
            if len(c["parents"]) > 1:
                continue
            login = (c.get("author") or {}).get("login") or c["commit"]["author"]["name"]
            if not es_bot(login):
                commits[c["sha"]] = login
    prs = gh_todo("pulls", state="all", sort="updated", direction="desc")
    desde_utc, hasta_utc = desde.astimezone(timezone.utc), hasta.astimezone(timezone.utc)

    def tras(valor):
        if not valor:
            return False
        momento = datetime.fromisoformat(valor.replace("Z", "+00:00"))
        return desde_utc <= momento < hasta_utc

    fusionados = [p for p in prs if tras(p["merged_at"]) and not es_bot(p["user"]["login"])]
    abiertos = [p for p in prs if tras(p["created_at"]) and not es_bot(p["user"]["login"])]
    cerrados = [
        i for i in gh_todo("issues", state="closed", since=iso)
        if "pull_request" not in i and tras(i["closed_at"])
    ]
    return commits, fusionados, abiertos, cerrados


def por_revisar():
    pend = {}
    for p in gh_todo("pulls", state="open"):
        if p["draft"] or es_bot(p["user"]["login"]):
            continue
        for r in p["requested_reviewers"]:
            pend.setdefault(r["login"], []).append(p)
    return pend


def contar(commits):
    n = {}
    for login in commits.values():
        n[login] = n.get(login, 0) + 1
    return " · ".join(f"{nombre(k)} {v}" for k, v in sorted(n.items(), key=lambda x: -x[1]))


def parte_diario(ahora):
    commits, fusionados, abiertos, cerrados = actividad(ahora - timedelta(days=1))
    if not (commits or fusionados or abiertos or cerrados):
        print("Parte diario: sin novedades, no se envía.")
        return
    pend = por_revisar()
    revisar = "\n".join(
        f"👀 {mencion(login)} revisa {lista(ps, maximo=3)}"
        for login, ps in sorted(pend.items(), key=lambda x: nombre(x[0]))
    )
    texto = bloques(
        f"📰 *Parte del repo* · {DIAS_SEMANA[ahora.weekday()]} {ahora:%d/%m}",
        commits and f"🧑‍💻 {len(commits)} commits · {contar(commits)}",
        fusionados and "✅ Fusionado " + lista(fusionados, enlace_titulo, 3),
        abiertos and "🆕 Abierto " + lista(abiertos, enlace_titulo, 3),
        cerrados and "🏁 Cerrado " + lista(cerrados),
        revisar,
    )
    slack(canal_hito(hito_actual()), texto)


def resumen_semanal(ahora):
    lunes = (ahora - timedelta(days=7)).replace(hour=0, minute=0, second=0, microsecond=0)
    lunes -= timedelta(days=lunes.weekday())
    domingo = lunes + timedelta(days=6)
    commits, fusionados, _, cerrados = actividad(lunes, domingo + timedelta(days=1))
    m = hito_actual()
    semana = lunes.isocalendar().week
    rango = f"{lunes:%d}–{domingo:%d/%m}"
    dias = (fecha_hito(m) - ahora.date()).days if m else None

    lineas = []
    if m:
        for login, issues in sorted(abiertos_por_persona(m).items(),
                                       key=lambda x: nombre(x[0])):
            if login != "sin asignar":
                lineas.append(f"• {mencion(login)} {lista(issues, maximo=4)}")
    equipo = bloques(
        f"📅 *Semana {semana}* · {rango}",
        cerrados and f"🏁 {len(cerrados)} issues cerrados · {lista(cerrados)}",
        f"🧑‍💻 {len(commits)} commits · {len(fusionados)} PR fusionados",
        lineas and "🎯 Esta semana:\n" + "\n".join(lineas),
        m and f"⏳ {m['title']} en {dias} días",
    )
    slack(canal_hito(m), equipo)

    publico = bloques(
        f"📅 *Semana {semana}* · {rango}",
        f"🏁 {len(cerrados)} tareas cerradas",
        m and f"📈 {m['title']} {avance(m)[2:]}",
        m and f"⏳ Entrega en {dias} días",
    )
    slack(CONFIG["canales"]["general"], publico)


def recordatorio(ahora):
    m = hito_actual()
    if not m:
        return
    dias = (fecha_hito(m) - ahora.date()).days
    if dias not in CONFIG.get("recordar_dias", [7, 3, 1, 0]):
        return
    por = abiertos_por_persona(m)
    prs = [p for p in gh_todo("pulls", state="open") if not es_bot(p["user"]["login"])]
    if dias == 0:
        todos = [i for issues in por.values() for i in issues]
        quien = " · ".join(
            f"{enlace(i)} ({' '.join(mencion(a['login']) for a in i['assignees'])})"
            for i in {i["number"]: i for i in todos}.values()
        )
        texto = f"🚨 *Hoy se entrega {m['title']}*. Abiertos: {m['open_issues']}. {quien}"
    else:
        texto = bloques(
            f"⏳ *{m['title']} en {dias} días* · {fecha_hito(m):%d/%m}",
            avance(m),
            *[
                f"🙋 {mencion(login)} {lista(issues, maximo=4)}"
                for login, issues in sorted(por.items(), key=lambda x: nombre(x[0]))
            ],
            prs and "🔀 Sin fusionar: " + lista(prs),
        )
    slack(canal_hito(m), texto)


def momento(valor):
    return datetime.fromisoformat(valor.replace("Z", "+00:00"))


def revisiones(ahora):
    """Aviso a las N h de pedir la revisión y reasignación a las M h si sigue sin hacer.

    Se lanza cada 2 h, así que el aviso cae una sola vez en su ventana de 2 h.
    """
    aviso = timedelta(hours=CONFIG.get("horas_aviso_revision", 24))
    limite = timedelta(hours=CONFIG.get("horas_reasignar", 36))
    for pr in gh_todo("pulls", state="open"):
        if pr["draft"] or es_bot(pr["user"]["login"]) or not pr["requested_reviewers"]:
            continue
        pedidas = {}  # login -> última vez que se le pidió la revisión
        for e in gh_todo(f"issues/{pr['number']}/timeline"):
            if e.get("event") == "review_requested" and e.get("requested_reviewer"):
                pedidas[e["requested_reviewer"]["login"]] = momento(e["created_at"])
        atrasados = []
        for r in pr["requested_reviewers"]:
            login = r["login"]
            if login not in pedidas:
                continue
            espera = ahora - pedidas[login]
            if espera >= limite:
                atrasados.append(login)
            elif aviso <= espera < aviso + timedelta(hours=2) and persona(login).get("slack"):
                quedan = round((limite - espera).total_seconds() / 3600)
                slack(persona(login)["slack"], bloques(
                    f"⏰ *Sigue pendiente tu revisión de* {enlace_titulo(pr)}",
                    f"⏱️ En {quedan} h pasará a otra persona.",
                    PIDE_COMENTARIO,
                ))
        if atrasados:
            reasignar(gh(f"pulls/{pr['number']}"), atrasados, excluir=set(pedidas))


def reasignar(pr, atrasados, excluir):
    """Quita la revisión a quien no la hizo a tiempo y, si no queda nadie, pide otra.

    Un PR lleva un solo revisor: si había varios pedidos y ninguno revisó, pasa a una
    única persona nueva.
    """
    quedan = [r["login"] for r in pr["requested_reviewers"] if r["login"] not in atrasados]
    nuevo = None
    if not quedan:
        # Si ya se pidió a todo el equipo, vale cualquiera menos el autor.
        nuevo = elegir_revisor(pr, excluir=set(excluir)) or elegir_revisor(pr)
    # Si le vuelve a tocar a uno de ellos, se le quita y se le pide otra vez: así
    # GitHub registra la nueva petición y el plazo vuelve a empezar.
    avisados = [a for a in atrasados if a != nuevo]
    if DRY_RUN:
        print(f"(dry-run) GitHub: #{pr['number']} quita {atrasados} y pide {nuevo}")
    else:
        gh(f"pulls/{pr['number']}/requested_reviewers", "DELETE",
           {"reviewers": atrasados})
        if nuevo:
            gh(f"pulls/{pr['number']}/requested_reviewers", "POST", {"reviewers": [nuevo]})
    destino = nombre(nuevo) if nuevo else " y ".join(nombre(q) for q in quedan) or "nadie"
    horas = CONFIG.get("horas_reasignar", 36)
    for login in avisados:
        if persona(login).get("slack"):
            slack(persona(login)["slack"], bloques(
                f"🔁 *Tu revisión de* {enlace_titulo(pr)} *pasa a {destino}*",
                f"⌛ Llevaba más de {horas} h sin revisar.",
            ))
    if nuevo:
        avisar_revisor(pr, nuevo, reasignado=bool(avisados))
        slack(canal_de(pr), f"🔁 {enlace_titulo(pr)} pasa a {mencion(nuevo)} · "
                            f"sin revisar en {horas} h")


def programado():
    ahora = datetime.now(MADRID)
    forzar = os.environ.get("EVO_FORZAR", "")
    if os.environ.get("EVO_CRON") == CRON_REVISIONES:
        forzar = "revisiones"
    if forzar == "parte" or (not forzar and 1 <= ahora.weekday() <= 4):
        parte_diario(ahora)
    if forzar == "semanal" or (not forzar and ahora.weekday() == 0):
        resumen_semanal(ahora)
    if forzar in ("", "recordatorio"):
        recordatorio(ahora)
    if forzar == "revisiones":
        revisiones(datetime.now(timezone.utc))


if __name__ == "__main__":
    orden = sys.argv[1] if len(sys.argv) > 1 else ""
    if orden == "evento":
        evento()
    elif orden == "programado":
        programado()
    else:
        sys.exit(__doc__)
