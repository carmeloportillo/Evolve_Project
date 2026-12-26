"""Genera los datos del panel «Estado del TFM Evolve» a partir de GitHub.

Uso: python3 -I actualizar_panel.py <carpeta_salida>
Necesita `gh` con acceso a carmeloportillo/evolve_project.
Escribe items.json, hitos.json y actividad.json en la carpeta de salida.
"""
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

REPO = "repos/carmeloportillo/evolve_project"
TZ = ZoneInfo("Europe/Madrid")
YO = "carmeloportillo"
NOMBRES = {
    "carmeloportillo": "Carmelo",
    "EduardDGP": "Edu",
    "Antoino1997": "Antonio",
    "pamela-pineda": "Pam",
    "DanielCJ-27-03": "Dani",
    "dependabot[bot]": "Dependabot",
}
AHORA = datetime.now(timezone.utc)


def gh(path):
    out = subprocess.run(["gh", "api", path], check=True, capture_output=True, text=True).stdout
    return json.loads(out)


def gh_all(path):
    sep = "&" if "?" in path else "?"
    res, page = [], 1
    while True:
        chunk = gh(f"{path}{sep}per_page=100&page={page}")
        res += chunk
        if len(chunk) < 100:
            return res
        page += 1


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def nombre(login):
    return NOMBRES.get(login, login)


def dias(desde):
    return (AHORA - desde).days if desde else None


def local(d):
    return d.astimezone(TZ).strftime("%Y-%m-%d %H:%M") if d else None


issues = gh_all(f"{REPO}/issues?state=all")
open_prs = {p["number"]: p for p in issues if p.get("pull_request") and p["state"] == "open"}

# Qué PR trabaja en qué issue: «Closes/Fixes/Resolves/Refs #n», «(#n)» en el título o «issue-n» en la rama
PATRON = re.compile(r"(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?|refs?)\s*:?\s*#(\d+)", re.I)
enlaces = {}
for p in issues:
    if not p.get("pull_request"):
        continue
    nums = set(PATRON.findall(p.get("body") or "")) | set(re.findall(r"\(#(\d+)\)", p["title"]))
    for n in {int(x) for x in nums}:
        if n != p["number"]:
            enlaces.setdefault(n, []).append(p)

pr_info = {}
for n in open_prs:
    det = gh(f"{REPO}/pulls/{n}")
    reviews = gh_all(f"{REPO}/pulls/{n}/reviews")
    commits = gh_all(f"{REPO}/pulls/{n}/commits")
    ultimo = max((ts(c["commit"]["committer"]["date"]) for c in commits), default=None)
    ultima_por_user = {}
    for r in reviews:
        if r["state"] in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED"):
            ultima_por_user[r["user"]["login"]] = r
    pr_info[n] = dict(det=det, ultima=ultima_por_user, ultimo_commit=ultimo)

for n, i in pr_info.items():
    m = re.search(r"issue-(\d+)", i["det"]["head"]["ref"])
    if m and all(p["number"] != n for p in enlaces.get(int(m.group(1)), [])):
        enlaces.setdefault(int(m.group(1)), []).append(open_prs[n])


def estado_pr(n):
    i = pr_info[n]
    det, ult, ultimo = i["det"], i["ultima"], i["ultimo_commit"]
    autor = det["user"]["login"]
    pedidos = [nombre(r["login"]) for r in det.get("requested_reviewers", [])]
    cambios = [u for u, r in ult.items() if r["state"] == "CHANGES_REQUESTED"]
    aprob = [u for u, r in ult.items() if r["state"] == "APPROVED"]
    aprob_vigente = [u for u in aprob if ultimo is None or ts(ult[u]["submitted_at"]) >= ultimo]
    rama = det.get("mergeable_state")
    abierto = dias(ts(det["created_at"]))
    espera = []  # quién tiene que mover ficha
    if det["draft"]:
        return "warn", "En borrador", "Pasarlo a listo para revisión", [nombre(autor)], "Borrador"
    if cambios:
        u = cambios[0]
        atendidos = ultimo and ts(ult[u]["submitted_at"]) < ultimo
        if atendidos:
            return ("warn", f"{nombre(u)} pidió cambios; el autor ya subió commits después",
                    f"{nombre(u)} vuelve a revisar y aprueba", [nombre(u)], "Cambios pedidos")
        return "warn", f"{nombre(u)} pidió cambios", "El autor aplica los cambios", [nombre(autor)], "Cambios pedidos"
    if rama == "dirty":
        return "bad", "Tiene conflictos con main", "Resolver conflictos", [nombre(autor)], "Conflictos"
    if aprob and not aprob_vigente:
        quien = pedidos or [nombre(aprob[0])]
        extra = " y la rama va por detrás de main" if rama == "behind" else ""
        return ("warn", f"Aprobado por {', '.join(nombre(a) for a in aprob)}, pero hubo commits después{extra}",
                ("Actualizar la rama y volver a aprobar" if rama == "behind" else "Volver a aprobar"),
                quien, "Reaprobar")
    if aprob_vigente:
        if rama == "behind":
            return ("warn", f"Aprobado por {', '.join(nombre(a) for a in aprob_vigente)}; la rama va por detrás de main",
                    "Actualizar la rama y mergear (pedirá reaprobar)", [nombre(autor)], "Desactualizado")
        if rama in ("clean", "unstable", "has_hooks"):
            return "ok", f"Aprobado por {', '.join(nombre(a) for a in aprob_vigente)}", "Mergear", [nombre(autor)], "Listo"
        return "warn", f"Aprobado; GitHub lo marca como «{rama}»", "Revisar qué lo bloquea", [nombre(autor)], "Bloqueado"
    quien = pedidos or ["Sin revisor"]
    sem = "bad" if abierto >= 3 else "warn"
    return sem, f"Sin revisión desde hace {abierto} días", "Revisarlo", quien, "Sin revisión"


# Quién revisa: lo escrito en la tarea («Revisa: @usuario») o, si no, quien tiene pedida o hecha la revisión de sus PR
REVISA = re.compile(r"^\W*revis(?:a|or|ora|ores)\b\W*:\W*(.+)$", re.I | re.M)
revisores_pr = {}


def revisores(it):
    m = REVISA.search(it.get("body") or "")
    if m:
        logins = re.findall(r"@([\w-]+)", m.group(1))
        return [nombre(x) for x in logins] or [m.group(1).strip()]
    res = []
    for p in [it] if it.get("pull_request") else enlaces.get(it["number"], []):
        n, autor = p["number"], p["user"]["login"]
        if n not in revisores_pr:
            if n in pr_info:
                logins = [r["login"] for r in pr_info[n]["det"].get("requested_reviewers", [])] + list(pr_info[n]["ultima"])
            else:
                logins = [r["user"]["login"] for r in gh_all(f"{REPO}/pulls/{n}/reviews")
                          if r.get("user") and r["state"] in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED")]
            revisores_pr[n] = [x for x in logins if x != autor and not x.endswith("[bot]")]
        res += [nombre(x) for x in revisores_pr[n]]
    return list(dict.fromkeys(res))


items = []
for it in issues:
    hito = (it.get("milestone") or {}).get("title")
    es_pr = bool(it.get("pull_request"))
    abierta = it["state"] == "open"
    # Lo cerrado sin hito solo sale en el grafo; lo descartado (PR sin fusionar, issue no planificada), en ningún sitio
    solo_grafo = not hito and not abierta
    if solo_grafo and (not it["pull_request"].get("merged_at") if es_pr else it.get("state_reason") == "not_planned"):
        continue
    n = it["number"]
    body = it.get("body") or ""
    hecho = len(re.findall(r"- \[[xX]\]", body))
    total = hecho + len(re.findall(r"- \[ \]", body))
    resp = [nombre(a["login"]) for a in it.get("assignees", [])]
    autor = nombre(it["user"]["login"])
    prs_abiertos = [p for p in enlaces.get(n, []) if p["state"] == "open"]
    prs_cerrados = [p for p in enlaces.get(n, []) if p["state"] == "closed"]
    fila = dict(
        id=f"#{n}", numero=n, tipo="PR" if es_pr else "Issue", hito=hito or "Sin hito",
        titulo=re.sub(r"^TFM\d · ", "", it["title"]), autor=autor,
        responsable=", ".join(resp) if resp else autor if es_pr else "Sin asignar",
        estado="Abierta" if abierta else "Cerrada", url=it["html_url"],
        creado=local(ts(it["created_at"])), actualizado=local(ts(it["updated_at"])),
        cerrado=local(ts(it.get("closed_at"))), dias_sin_actividad=dias(ts(it["updated_at"])),
        casillas_hechas=hecho, casillas_total=total,
        prs=" ".join(f"#{p['number']}" for p in prs_abiertos), solo_grafo=solo_grafo,
        revisa=", ".join(revisores(it)) if hito else "",
    )
    if not abierta:
        fila.update(semaforo="done", situacion="Cerrada", siguiente_paso="", espera="", etiqueta="Hecho")
    elif es_pr:
        sem, sit, sig, espera, etq = estado_pr(n)
        fila.update(semaforo=sem, situacion=sit, siguiente_paso=sig, espera=", ".join(espera), etiqueta=etq,
                    responsable=autor)
    else:
        if prs_abiertos:
            p = prs_abiertos[0]["number"]
            sem, sit, sig, espera, etq = estado_pr(p)
            fila.update(semaforo="warn" if sem != "bad" else "bad", situacion=f"En el PR #{p}. {sit}",
                        siguiente_paso=sig, espera=", ".join(espera), etiqueta="En PR")
        elif hecho:
            fila.update(semaforo="warn", situacion=f"{hecho} de {total} puntos hechos", siguiente_paso="Seguir",
                        espera=fila["responsable"], etiqueta="En marcha")
        else:
            d = fila["dias_sin_actividad"]
            extra = f" (fusionados: {' '.join('#'+str(p['number']) for p in prs_cerrados)})" if prs_cerrados else ""
            fila.update(semaforo="bad", situacion=f"Sin PR ni avance; sin actividad hace {d} días{extra}",
                        siguiente_paso="Empezar o repartir", espera=fila["responsable"], etiqueta="Sin empezar")
    fila["mio"] = abierta and (YO in [a["login"] for a in it.get("assignees", [])] or "Carmelo" in fila["espera"])
    items.append(fila)
items.sort(key=lambda r: r["numero"])

hitos = []
for m in gh_all(f"{REPO}/milestones?state=all"):
    due = ts(m.get("due_on"))
    hitos.append(dict(
        hito=m["title"], descripcion=m.get("description") or "", estado="Abierto" if m["state"] == "open" else "Cerrado",
        vence=due.date().isoformat() if due else None, abiertas=m["open_issues"], cerradas=m["closed_issues"],
        total=m["open_issues"] + m["closed_issues"], url=m["html_url"], generado=AHORA.isoformat(timespec="seconds"),
    ))

# Actividad por semana (lunes) de las últimas 8 semanas
inicio = (AHORA.astimezone(TZ) - timedelta(weeks=7)).date()
inicio -= timedelta(days=inicio.weekday())
semanas = {inicio + timedelta(weeks=i): dict(commits=0, prs_fusionados=0, issues_cerradas=0) for i in range(8)}


def semana(d):
    d = d.astimezone(TZ).date()
    return d - timedelta(days=d.weekday())


for c in gh_all(f"{REPO}/commits?sha=main&since={inicio.isoformat()}T00:00:00Z"):
    s = semana(ts(c["commit"]["committer"]["date"]))
    if s in semanas:
        semanas[s]["commits"] += 1
for it in issues:
    cerr = ts(it.get("closed_at"))
    if not cerr or semana(cerr) not in semanas:
        continue
    if it.get("pull_request"):
        if it["pull_request"].get("merged_at"):
            semanas[semana(cerr)]["prs_fusionados"] += 1
    elif it.get("state_reason") != "not_planned":
        semanas[semana(cerr)]["issues_cerradas"] += 1
actividad = [dict(semana=s.isoformat(), **v) for s, v in sorted(semanas.items())]

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
for nombre_f, filas in (("items.json", items), ("hitos.json", hitos), ("actividad.json", actividad)):
    (out / nombre_f).write_text(json.dumps({"rows": filas}, ensure_ascii=False), encoding="utf-8")
print(f"{sum(not i['solo_grafo'] for i in items)} items (+{sum(i['solo_grafo'] for i in items)} solo en el grafo), {len(hitos)} hitos, {len(actividad)} semanas -> {out}")
