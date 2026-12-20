// Evo · responde a los comandos de Slack (@Evo estado, yo, revisar, entrega, hoy, ayuda).
// Supabase Edge Function. Secretos: SLACK_SIGNING_SECRET, SLACK_BOT_TOKEN y,
// opcional, GITHUB_TOKEN (token de solo lectura; sin él, GitHub limita a 60 consultas/hora).

const REPO = "carmeloportillo/Evolve_Project";
const TZ = "Europe/Madrid";

type Persona = { nombre: string; slack: string };
type Config = {
  menciones: boolean;
  personas: Record<string, Persona>;
  ignorar: string[];
};
// deno-lint-ignore no-explicit-any
type Json = any;

// ------------------------------------------------------------------ utilidades

let config: Config | null = null;
async function cfg(): Promise<Config> {
  if (!config) {
    const r = await fetch(`https://raw.githubusercontent.com/${REPO}/main/.github/evo/config.json`);
    if (!r.ok) throw new Error(`No puedo leer config.json (${r.status})`);
    config = await r.json();
  }
  return config!;
}

async function gh(ruta: string, params: Record<string, string | number> = {}): Promise<Json> {
  const url = new URL(`https://api.github.com/repos/${REPO}/${ruta}`);
  for (const [k, v] of Object.entries(params)) url.searchParams.set(k, String(v));
  const cab: Record<string, string> = {
    Accept: "application/vnd.github+json",
    "User-Agent": "evo-avisos",
  };
  const tok = Deno.env.get("GITHUB_TOKEN");
  if (tok) cab.Authorization = `Bearer ${tok}`;
  const r = await fetch(url, { headers: cab });
  if (!r.ok) throw new Error(`GitHub ${r.status} en ${ruta}`);
  return r.json();
}

async function ghTodo(ruta: string, params: Record<string, string | number> = {}) {
  const datos: Json[] = [];
  for (let pagina = 1; ; pagina++) {
    const lote = await gh(ruta, { ...params, per_page: 100, page: pagina });
    datos.push(...lote);
    if (lote.length < 100) return datos;
  }
}

const esBot = (c: Config, login: string) => login.endsWith("[bot]") || c.ignorar.includes(login);
const nombre = (c: Config, login: string) => c.personas[login]?.nombre ?? login;
const mencion = (c: Config, login: string) =>
  c.personas[login]?.slack && c.menciones ? `<@${c.personas[login].slack}>` : nombre(c, login);
const enlace = (i: Json) => `<${i.html_url}|#${i.number}>`;
const enlaceTitulo = (i: Json) => `<${i.html_url}|#${i.number} ${i.title}>`;
const bloques = (...l: (string | number | false | null | undefined)[]) => l.filter(Boolean).join("\n\n");

function lista(items: Json[], fmt: (i: Json) => string = enlace, maximo = 4) {
  const partes = items.slice(0, maximo).map(fmt);
  if (items.length > maximo) partes.push(`+${items.length - maximo}`);
  return partes.join(" · ");
}

function barra(cerrados: number, total: number) {
  const llenas = total ? Math.round((10 * cerrados) / total) : 0;
  return "▓".repeat(llenas) + "░".repeat(10 - llenas);
}

function hoyMadrid(): string {
  return new Intl.DateTimeFormat("en-CA", { timeZone: TZ }).format(new Date()); // AAAA-MM-DD
}
const diasHasta = (dia: string) =>
  Math.round((Date.parse(dia) - Date.parse(hoyMadrid())) / 86_400_000);
const ddmm = (dia: string) => `${dia.slice(8, 10)}/${dia.slice(5, 7)}`;

function haceCuanto(iso: string) {
  const min = Math.round((Date.now() - Date.parse(iso)) / 60_000);
  if (min < 60) return `hace ${min} min`;
  if (min < 48 * 60) return `hace ${Math.round(min / 60)} h`;
  return `hace ${Math.round(min / 1440)} días`;
}

// ------------------------------------------------------------------ datos

async function hitoActual() {
  const hoy = hoyMadrid();
  const abiertos = (await gh("milestones", { state: "open" })).filter((m: Json) => m.due_on);
  const futuros = abiertos.filter((m: Json) => m.due_on.slice(0, 10) >= hoy);
  const c = (futuros.length ? futuros : abiertos).sort((a: Json, b: Json) =>
    a.due_on.localeCompare(b.due_on)
  );
  return c[0] ?? null;
}

async function abiertosPorPersona(c: Config, m: Json) {
  const issues = await ghTodo("issues", { milestone: m.number, state: "open" });
  const por: Record<string, Json[]> = {};
  for (const i of issues) {
    if (i.pull_request) continue;
    for (const a of i.assignees.length ? i.assignees : [{ login: "sin asignar" }]) {
      (por[a.login] ??= []).push(i);
    }
  }
  return Object.entries(por).sort(([a], [b]) => nombre(c, a).localeCompare(nombre(c, b)));
}

async function porRevisar(c: Config) {
  const pend: Record<string, Json[]> = {};
  for (const p of await ghTodo("pulls", { state: "open" })) {
    if (p.draft || esBot(c, p.user.login)) continue;
    for (const r of p.requested_reviewers) (pend[r.login] ??= []).push(p);
  }
  return pend;
}

// ------------------------------------------------------------------ comandos

async function estado(c: Config) {
  const m = await hitoActual();
  if (!m) return "📊 No hay ningún hito abierto ahora mismo.";
  const total = m.open_issues + m.closed_issues;
  const pct = total ? Math.round((100 * m.closed_issues) / total) : 0;
  const por = await abiertosPorPersona(c, m);
  const conPendientes = new Map(por);
  const personas = Object.keys(c.personas)
    .sort((a, b) => nombre(c, a).localeCompare(nombre(c, b)))
    .map((login) => {
      const n = conPendientes.get(login)?.length ?? 0;
      return `👤 ${nombre(c, login)} · ${n ? `${n} abierto${n === 1 ? "" : "s"}` : "al día 🎉"}`;
    });
  const prs = (await ghTodo("pulls", { state: "open" })).filter(
    (p: Json) => !p.draft && !esBot(c, p.user.login) && p.requested_reviewers.length,
  );
  const revisar = prs
    .map((p: Json) => `${enlace(p)} → ${p.requested_reviewers.map((r: Json) => nombre(c, r.login)).join(", ")}`)
    .join("\n");
  const ultimo = (await gh("commits", { sha: "main", per_page: 1 }))[0];
  return bloques(
    `📊 *Estado* · ${m.title} · quedan ${diasHasta(m.due_on.slice(0, 10))} días`,
    `📈 ${barra(m.closed_issues, total)} ${pct} %`,
    personas.join("\n"),
    revisar && `👀 *Por revisar*\n${revisar}`,
    ultimo && `🕐 Último en main: ${haceCuanto(ultimo.commit.committer.date)}`,
  );
}

async function yo(c: Config, slackId: string) {
  const login = Object.keys(c.personas).find((l) => c.personas[l].slack === slackId);
  if (!login) return "🤔 No te tengo en la lista del equipo. Pídele a Carmelo que te añada.";
  const issues = (await ghTodo("issues", { state: "open", assignee: login })).filter(
    (i: Json) => !i.pull_request,
  );
  const revisar = (await porRevisar(c))[login] ?? [];
  const mios = (await ghTodo("pulls", { state: "open" })).filter(
    (p: Json) => p.user.login === login,
  );
  return bloques(
    `🙋 *Lo tuyo*, ${nombre(c, login)}`,
    issues.length ? `📌 ${issues.length} issues · ${lista(issues, enlace, 6)}` : "📌 Sin issues abiertos 🎉",
    revisar.length && `👀 Te toca revisar · ${lista(revisar, enlace, 6)}`,
    mios.length && `🔀 Tus PR abiertos · ${lista(mios, enlace, 6)}`,
  );
}

async function revisar(c: Config) {
  const pend = await porRevisar(c);
  const filas = Object.entries(pend)
    .sort(([a], [b]) => nombre(c, a).localeCompare(nombre(c, b)))
    .map(([login, ps]) => `👀 ${nombre(c, login)} · ${lista(ps, enlace, 5)}`);
  return filas.length
    ? bloques("🔍 *PR pendientes de revisión*", filas.join("\n"))
    : "🔍 No hay PR esperando revisión 🎉";
}

async function entrega(c: Config) {
  const m = await hitoActual();
  if (!m) return "⏳ No hay ningún hito abierto ahora mismo.";
  const dia = m.due_on.slice(0, 10);
  const total = m.open_issues + m.closed_issues;
  const pct = total ? Math.round((100 * m.closed_issues) / total) : 0;
  const por = await abiertosPorPersona(c, m);
  const prs = (await ghTodo("pulls", { state: "open" })).filter(
    (p: Json) => !p.draft && !esBot(c, p.user.login),
  );
  return bloques(
    `⏳ *${m.title} en ${diasHasta(dia)} días* · ${ddmm(dia)}`,
    `📈 ${barra(m.closed_issues, total)} ${pct} %`,
    por.map(([login, is]) => `🙋 ${nombre(c, login)} ${lista(is)}`).join("\n"),
    prs.length && `🔀 Sin fusionar: ${lista(prs)}`,
  );
}

async function hoy(c: Config) {
  const desde = new Date(Date.now() - 86_400_000).toISOString();
  const commits = new Map<string, string>();
  for (const rama of await ghTodo("branches")) {
    for (const k of await ghTodo("commits", { sha: rama.name, since: desde })) {
      if (k.parents.length > 1) continue;
      const login = k.author?.login ?? k.commit.author.name;
      if (!esBot(c, login)) commits.set(k.sha, login);
    }
  }
  const prs = await ghTodo("pulls", { state: "all", sort: "updated", direction: "desc" });
  const tras = (v: string | null) => !!v && v >= desde;
  const fusionados = prs.filter((p: Json) => tras(p.merged_at) && !esBot(c, p.user.login));
  const abiertos = prs.filter((p: Json) => tras(p.created_at) && !esBot(c, p.user.login));
  const n: Record<string, number> = {};
  for (const l of commits.values()) n[l] = (n[l] ?? 0) + 1;
  const autores = Object.entries(n)
    .sort((a, b) => b[1] - a[1])
    .map(([l, k]) => `${nombre(c, l)} ${k}`)
    .join(" · ");
  if (!commits.size && !fusionados.length && !abiertos.length) {
    return "📰 Nada nuevo en el repo en las últimas 24 h.";
  }
  return bloques(
    "📰 *Parte del repo* · últimas 24 h",
    commits.size && `🧑‍💻 ${commits.size} commits · ${autores}`,
    fusionados.length && `✅ Fusionado ${lista(fusionados, enlaceTitulo, 3)}`,
    abiertos.length && `🆕 Abierto ${lista(abiertos, enlaceTitulo, 3)}`,
  );
}

// Presentación de Evo (solo la puede lanzar Carmelo con `/evo presentar`).
const ORGANIZADOR = "U0CSUE5P7AS";
const CANAL_GENERAL = "C0CSUE65T9C";
const PRESENTACION = bloques(
  "🦉 *¡Hola, equipo! Soy Evo*",
  "Voy a ayudaros a no perder el hilo del proyecto:",
  [
    "🔍 Os aviso por privado cuando os toque revisar un PR",
    "📰 Parte del repo cada mañana en el canal del hito",
    "⏳ Recordatorios antes de cada entrega",
    "📅 Resumen de la semana los lunes",
  ].join("\n"),
  "💬 Preguntadme cuando queráis: `/evo estado`, `@Evo yo` o `@Evo ayuda`. También por privado.",
);
const saludo = (n: string) =>
  bloques(
    `👋 *¡Hola, ${n}! Soy Evo* 🦉`,
    "Te escribiré por aquí cuando te toque revisar un PR o tengas algo pendiente del TFM.",
    "💬 Pruébame: escribe `yo` aquí mismo, o `/evo estado` en cualquier canal.",
  );

async function presentar(c: Config, usuario: string) {
  if (usuario !== ORGANIZADOR) return "🔒 Solo Carmelo puede lanzar la presentación.";
  await publicar(CANAL_GENERAL, PRESENTACION);
  for (const p of Object.values(c.personas)) await publicar(p.slack, saludo(p.nombre));
  return `✅ Presentación enviada a #general-evolve y saludo por privado a ${Object.keys(c.personas).length} personas.`;
}

const AYUDA = bloques(
  "❓ *Esto es lo que sé hacer*",
  [
    "📊 `estado` · avance del hito y abiertos por persona",
    "🙋 `yo` · tus issues y lo que te toca revisar",
    "👀 `revisar` · PR pendientes y de quién",
    "⏳ `entrega` · días que quedan y qué falta",
    "📰 `hoy` · el parte del día al momento",
  ].join("\n"),
  "_Usa `/evo estado` (solo lo ves tú), menciónanme en un canal (`@Evo estado`) o escríbeme por privado._",
);

async function responder(texto: string, usuario: string) {
  const c = await cfg();
  const orden = texto
    .replace(/<@[^>]+>/g, "")
    .trim()
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .split(/\s+/)[0];
  switch (orden) {
    case "estado":
      return estado(c);
    case "yo":
      return yo(c, usuario);
    case "revisar":
      return revisar(c);
    case "entrega":
      return entrega(c);
    case "hoy":
      return hoy(c);
    case "presentar":
      return presentar(c, usuario);
    default:
      return AYUDA;
  }
}

// ------------------------------------------------------------------ Slack

async function firmaValida(req: Request, cuerpo: string) {
  const secreto = Deno.env.get("SLACK_SIGNING_SECRET");
  const ts = req.headers.get("x-slack-request-timestamp") ?? "";
  const firma = req.headers.get("x-slack-signature") ?? "";
  if (!secreto || Math.abs(Date.now() / 1000 - Number(ts)) > 300) return false;
  const clave = await crypto.subtle.importKey(
    "raw",
    new TextEncoder().encode(secreto),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"],
  );
  const mac = await crypto.subtle.sign("HMAC", clave, new TextEncoder().encode(`v0:${ts}:${cuerpo}`));
  const esperado =
    "v0=" + [...new Uint8Array(mac)].map((b) => b.toString(16).padStart(2, "0")).join("");
  if (esperado.length !== firma.length) return false;
  let dif = 0;
  for (let i = 0; i < firma.length; i++) dif |= esperado.charCodeAt(i) ^ firma.charCodeAt(i);
  return dif === 0;
}

async function publicar(channel: string, text: string, thread_ts?: string) {
  const r = await fetch("https://slack.com/api/chat.postMessage", {
    method: "POST",
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      Authorization: `Bearer ${Deno.env.get("SLACK_BOT_TOKEN")}`,
    },
    body: JSON.stringify({ channel, text, thread_ts, unfurl_links: false, unfurl_media: false }),
  });
  const j = await r.json();
  if (!j.ok) console.error("Slack:", j.error);
}

async function atender(ev: Json) {
  const enHilo = ev.channel_type === "im" ? ev.thread_ts : (ev.thread_ts ?? ev.ts);
  let texto: string;
  try {
    texto = await responder(ev.text ?? "", ev.user);
  } catch (e) {
    console.error(e);
    texto = "⚠️ No he podido leer el repo ahora mismo. Prueba en un rato.";
  }
  await publicar(ev.channel, texto, enHilo);
}

async function atenderComando(texto: string, usuario: string, responseUrl: string) {
  let respuesta: string;
  try {
    respuesta = await responder(texto, usuario);
  } catch (e) {
    console.error(e);
    respuesta = "⚠️ No he podido leer el repo ahora mismo. Prueba en un rato.";
  }
  // Respuesta efímera: solo la ve quien escribe el comando.
  await fetch(responseUrl, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ response_type: "ephemeral", text: respuesta }),
  });
}

Deno.serve(async (req) => {
  const cuerpo = await req.text();
  if (!(await firmaValida(req, cuerpo))) return new Response("firma no válida", { status: 401 });
  // Comando /evo: Slack lo manda como formulario y espera respuesta en menos de 3 s.
  if ((req.headers.get("content-type") ?? "").includes("application/x-www-form-urlencoded")) {
    const f = new URLSearchParams(cuerpo);
    // @ts-ignore EdgeRuntime existe en Supabase
    EdgeRuntime.waitUntil(atenderComando(f.get("text") ?? "", f.get("user_id") ?? "", f.get("response_url") ?? ""));
    return new Response("");
  }
  const datos = JSON.parse(cuerpo);
  if (datos.type === "url_verification") {
    return new Response(datos.challenge, { headers: { "Content-Type": "text/plain" } });
  }
  // Slack reintenta si tardamos más de 3 s: los reintentos se ignoran.
  if (req.headers.get("x-slack-retry-num")) return new Response("ok");

  const ev = datos.event ?? {};
  const esMencion = ev.type === "app_mention";
  const esPrivado = ev.type === "message" && ev.channel_type === "im" && !ev.subtype;
  if ((esMencion || esPrivado) && !ev.bot_id) {
    // Respondemos a Slack al momento y trabajamos en segundo plano.
    // @ts-ignore EdgeRuntime existe en Supabase
    EdgeRuntime.waitUntil(atender(ev));
  }
  return new Response("ok");
});
