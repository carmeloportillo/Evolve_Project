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


def canal_de(item):
    return canal_hito(item.get("milestone") or hito_actual())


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


def elegir_revisor(pr):
    """Revisor automático: la persona del equipo con menos revisiones pendientes.

    Nunca el autor. Si hay empate, rota según el número del PR.
    """
    autor = pr["user"]["login"]
    candidatos = sorted(login for login in CONFIG["personas"] if login != autor)
    if not candidatos:
        return None
    carga = {login: 0 for login in candidatos}
    for otro in gh_todo("pulls", state="open"):
        if otro["number"] == pr["number"] or otro["draft"] or es_bot(otro["user"]["login"]):
            continue
        for r in otro["requested_reviewers"]:
            if r["login"] in carga:
                carga[r["login"]] += 1
    minimo = min(carga.values())
    empatados = [login for login in candidatos if carga[login] == minimo]
    return empatados[pr["number"] % len(empatados)]


def pedir_revision(pr, login):
    """Pide la revisión en GitHub: GitHub avisa a la persona en su app y por correo."""
    if DRY_RUN:
        print(f"(dry-run) GitHub: revisor de #{pr['number']} = {login}")
        return
    gh(f"pulls/{pr['number']}/requested_reviewers", "POST", {"reviewers": [login]})


def avisar_revisor(pr, login):
    if persona(login).get("slack"):
        slack(persona(login)["slack"], bloques(
            f"🔍 *Te toca revisar* {enlace_titulo(pr)}",
            f"👤 De {nombre(pr['user']['login'])} · {ficheros(pr.get('changed_files'))}",
        ))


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
        if accion == "review_requested" and "requested_reviewer" in ev and not pr["draft"]:
            # Petición hecha a mano por alguien del equipo.
            avisar_revisor(pr, ev["requested_reviewer"]["login"])
        if accion in ("opened", "ready_for_review") and not pr["draft"]:
            pr = gh(f"pulls/{pr['number']}")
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


def revisiones_atrasadas(ahora):
    """Un mensaje privado por persona con las revisiones que llevan más de N días."""
    limite = ahora - timedelta(days=CONFIG.get("recordar_revision_dias", 2))
    pend = {}
    for p in gh_todo("pulls", state="open"):
        if p["draft"] or es_bot(p["user"]["login"]):
            continue
        creado = datetime.fromisoformat(p["created_at"].replace("Z", "+00:00"))
        if creado > limite:
            continue
        for r in p["requested_reviewers"]:
            pend.setdefault(r["login"], []).append((p, (ahora - creado).days))
    for login, prs in pend.items():
        sid = persona(login).get("slack")
        if not sid:
            continue
        lineas = "\n".join(f"• {enlace_titulo(p)} · {d} días" for p, d in prs)
        slack(sid, bloques(f"⏰ *Tienes {len(prs)} PR esperando tu revisión*", lineas))


def programado():
    ahora = datetime.now(MADRID)
    forzar = os.environ.get("EVO_FORZAR", "")
    if forzar == "parte" or (not forzar and 1 <= ahora.weekday() <= 4):
        parte_diario(ahora)
    if forzar == "semanal" or (not forzar and ahora.weekday() == 0):
        resumen_semanal(ahora)
    if forzar in ("", "recordatorio"):
        recordatorio(ahora)
    if forzar in ("", "revisiones"):
        revisiones_atrasadas(ahora)


if __name__ == "__main__":
    orden = sys.argv[1] if len(sys.argv) > 1 else ""
    if orden == "evento":
        evento()
    elif orden == "programado":
        programado()
    else:
        sys.exit(__doc__)
