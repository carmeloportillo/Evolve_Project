// hito: rama abierta en el roadmap · persona y filtro: lo que se ve en Tareas
const S = {hito: '', persona: '', filtro: '', abierto: '', grupo: '', tarea: '', nuevo: ''};
const GENTE = ['Carmelo', 'Edu', 'Antonio', 'Pam', 'Dani'], COLS = ['pr', 'curso', 'parado', 'hecho'];
const get = (id) => { const d = dash.data(id); return d.status === 'ok' && Array.isArray(d.data) ? d.data : null; };
const h = (tag, cls, ...kids) => { const e = document.createElement(tag); if (cls) e.className = cls; e.append(...kids); return e; };
const lista = (s) => (s || '').split(', ').filter(Boolean);
const abierta = (r) => r.estado === 'Abierta';
const quien = (r) => lista(abierta(r) ? r.espera : r.responsable);
const hitoDe = (r) => r.hito || 'Sin hito';
const enHito = (r) => !S.filtro || hitoDe(r) === S.filtro;
const fallo = (el, id) => { if (dash.data(id).status === 'error') el.textContent = 'No se han podido cargar los datos.'; };
const dia = (s) => Date.parse(s.slice(0, 10) + 'T00:00:00Z');
const corta = (s) => new Date(dia(s)).toLocaleDateString('es-ES', {timeZone: 'UTC', day: 'numeric', month: 'short'});
const hoy = () => dia(new Date().toLocaleDateString('en-CA', {timeZone: 'Europe/Madrid'}));

const pinta = () => ['hitos', 'turno', 'gente', 'porhito', 'grafo', ...COLS.flatMap((c) => ['c-' + c, 'n-' + c])].forEach((n) => dash.draw(n));
const boton = (clave, on, fn, ...kids) => { const b = h('button', '', ...kids); b.type = 'button'; b.dataset.k = clave; b.setAttribute('aria-pressed', String(on)); b.onclick = fn; return b; };
// Redibujar no debe quitar el foco del teclado
const pon = (el, kids) => {
  const a = document.activeElement, k = el.contains(a) ? a.dataset.k : null;
  el.replaceChildren(...kids);
  if (k != null) [...el.querySelectorAll('[data-k]')].find((x) => x.dataset.k === k)?.focus({preventScroll: true});
};

dash.draw('hora', (el) => { const r = get('hitos'); el.textContent = r?.length ? new Date(r[0].generado).toLocaleString('es-ES', {timeZone: 'Europe/Madrid', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit'}) : '—'; });

// Los hitos salen del enunciado (entregas); GitHub aporta tareas y la fecha de los que aún no la tienen en Classroom
const hitos = () => {
  const hs = get('hitos') || [], es = get('entregas') || [], it = get('items') || [];
  return [...new Set([...es, ...hs].map((x) => x.hito))].sort((a, b) => a.localeCompare(b, 'es', {numeric: true})).map((id) => {
    const e = es.find((x) => x.hito === id) || {}, g = hs.find((x) => x.hito === id) || {};
    const tareas = it.filter((r) => r.hito === id && r.tipo === 'Issue').sort((a, b) => a.numero - b.numero);
    return {...e, id, corto: e.corto || '', nombre: e.nombre || g.descripcion || id, fecha: e.fecha || g.vence || null, github: g.url, tareas, hechas: tareas.filter((r) => !abierta(r)).length};
  });
};
const faltan = (f) => Math.round((dia(f) - hoy()) / 864e5);

dash.draw('hitos', (el) => {
  if (!get('entregas') && !get('hitos')) return fallo(el, 'entregas');
  const hs = hitos(), actual = hs.find((x) => x.nota == null);
  pon(el, hs.map((x) => {
    const n = x.fecha ? faltan(x.fecha) : null;
    const der = x.nota != null ? x.nota + '/10' : n == null ? '' : n < 0 ? 'Entregado' : n === 0 ? 'Hoy' : n === 1 ? '1 día' : n + ' días';
    const pie = h('span', 'p', x.tareas.length ? x.hechas + ' de ' + x.tareas.length + ' tareas' : x.nota != null ? 'Entregado' : x.fecha ? 'Sin tareas' : 'Sin fecha');
    const barra = h('span', 'barra', h('i'));
    barra.firstChild.style.width = 100 * x.hechas / (x.tareas.length || 1) + '%';
    const b = boton(x.id, false, () => abre(x.id), h('span', 'l', h('span', '', x.id), h('span', 'v', der)), h('span', 'c', x.corto || x.nombre), pie, ...(x.tareas.length ? [barra] : []));
    b.removeAttribute('aria-pressed'); b.setAttribute('aria-haspopup', 'dialog');
    if (x === actual) b.className = 'ahora';
    return b;
  }));
});

const abre = (id) => { S.abierto = id; document.querySelectorAll('.pt #detalle').forEach((d) => { if (!d.open) { d.style.top = window.scrollY + 40 + 'px'; d.showModal(); } dash.draw('detalle'); d.scrollTop = 0; }); };
const cierra = () => document.querySelectorAll('.pt #detalle').forEach((d) => d.close());
// Pulsar fuera de la ventana la cierra
document.querySelectorAll('.pt #detalle').forEach((d) => d.addEventListener('click', (e) => { if (e.target === d) d.close(); }));

dash.draw('detalle', (el) => {
  const x = hitos().find((y) => y.id === S.abierto);
  if (!x) return el.replaceChildren();
  const dato = (t, v) => h('div', '', h('dt', '', t), h('dd', v ? '' : 'no', v || 'Sin definir'));
  const enlace = (url, texto) => { const a = h('a', '', texto); a.href = url; a.target = '_blank'; a.rel = 'noopener'; return a; };
  const seguro = (u) => /^https:\/\//.test(u || '');
  const cerrar = h('button', 'x', '×'); cerrar.type = 'button'; cerrar.setAttribute('aria-label', 'Cerrar'); cerrar.onclick = cierra;
  const larga = x.fecha && new Date(dia(x.fecha)).toLocaleDateString('es-ES', {timeZone: 'UTC', day: 'numeric', month: 'long', year: 'numeric'});
  const kids = [
    h('div', 'cab', h('div', '', h('h2', '', x.id + ' · ' + x.nombre), h('p', 'res', x.resultado || '')), cerrar),
    h('dl', '', dato('Entrega', larga), dato('Calificación', x.nota != null ? x.nota + '/10' : x.fecha ? 'Pendiente' : ''), dato('Tareas hechas', x.tareas.length ? x.hechas + ' de ' + x.tareas.length : '')),
  ];
  const com = h('section', 'com', h('h3', '', 'Comentario de Julio'));
  if (x.comentario) {
    const [uno, ...resto] = x.comentario.split('\n\n');
    com.append(h('p', '', uno));
    if (resto.length) com.append(h('details', '', h('summary', '', 'Leer completo'), h('p', '', resto.join('\n\n'))));
  } else com.append(h('p', 'no', 'Todavía no hay.'));
  const rep = h('section', '', h('h3', '', 'Reparto'));
  if (x.tareas.length) {
    const celda = (l, v) => { const t = h('td', v ? '' : 'no', v || 'Sin definir'); t.dataset.l = l; return t; };
    rep.append(h('table', '', h('thead', '', h('tr', '', ...['Tarea', 'La hace', 'La revisa', 'Estado'].map((t) => h('th', '', t)))),
      h('tbody', '', ...x.tareas.map((r) => {
        const nom = [h('span', 'n', r.id + ' '), r.titulo], a = seguro(r.url) ? enlace(r.url, '') : h('span'); a.append(...nom);
        const quienes = r.responsable === 'Sin asignar' ? '' : r.responsable;
        return h('tr', '', h('td', '', a), celda('La hace', quienes), celda('La revisa', r.revisa), celda('Estado', !abierta(r) ? 'Hecha' : r.prs ? 'PR ' + r.prs.split(' ').join(', ') : r.etiqueta));
      }))));
  } else rep.append(h('p', 'no', 'Sin tareas en GitHub.'));
  const pie = h('div', 'pie');
  if (seguro(x.classroom)) pie.append(enlace(x.classroom, 'Abrir en Classroom'));
  if (seguro(x.github)) pie.append(enlace(x.github, 'Abrir en GitHub'));
  if (x.tareas.length) { const b = h('button', '', 'Ver en el roadmap'); b.type = 'button'; b.onclick = () => { cierra(); S.hito = ''; abreParada(x.id); ir('roadmap'); }; pie.append(b); }
  if (pie.children.length) kids.push(pie);
  kids.push(com, rep);
  el.replaceChildren(...kids);
});

const deCol = (r, c) => c === 'hecho' ? !abierta(r) : abierta(r) && (c === 'pr' ? r.tipo === 'PR' : r.tipo !== 'PR' && (r.etiqueta === 'Sin empezar') === (c === 'parado'));
// Cada persona lleva a sus tareas
dash.draw('turno', (el) => {
  const it = get('items');
  if (!it) return fallo(el, 'items');
  pon(el, GENTE.map((p) => {
    const suyas = it.filter((r) => abierta(r) && quien(r).includes(p)), n = (c) => suyas.filter((r) => deCol(r, c)).length;
    const partes = [[n('pr'), 'en revisión'], [n('curso'), 'en curso'], [n('parado'), 'sin empezar']].filter(([k]) => k).map((x) => x.join(' '));
    const b = boton(p, false, () => aTareas(p, ''), h('span', 't', p), h('span', 'q', partes.join(' · ') || 'Nada pendiente'), h('span', '', suyas.length));
    b.removeAttribute('aria-pressed');
    return b;
  }));
});

const cuenta = (rs) => rs.filter((r) => abierta(r)).length;
dash.draw('gente', (el) => {
  const it = get('items');
  if (!it) return fallo(el, 'items');
  pon(el, ['', ...GENTE].map((p) => boton(p, S.persona === p, () => { S.persona = p; pinta(); },
    (p || 'Todos') + ' ' + cuenta(it.filter((r) => enHito(r) && (!p || quien(r).includes(p)))))));
});
dash.draw('porhito', (el) => {
  const it = get('items');
  if (!it) return fallo(el, 'items');
  const ids = [...new Set(it.filter((r) => !r.solo_grafo).map(hitoDe))].sort((a, b) => (a === 'Sin hito') - (b === 'Sin hito') || a.localeCompare(b, 'es', {numeric: true}));
  if (S.filtro && !ids.includes(S.filtro)) ids.push(S.filtro);
  const kids = ['', ...ids].map((id) => boton('h' + id, S.filtro === id, () => { S.filtro = id; pinta(); }, id || 'Todos los hitos'));
  if (S.filtro) { const b = h('button', 'ver', 'Ver en el roadmap'); b.type = 'button'; b.onclick = () => { S.hito = ''; abreParada(S.filtro); ir('roadmap'); }; kids.push(b); }
  pon(el, kids);
});

COLS.forEach((c) => {
  const filas = () => (get('items') || []).filter((r) => !r.solo_grafo && deCol(r, c) && enHito(r) && (!S.persona || quien(r).includes(S.persona)))
    .sort((a, b) => c === 'hecho' ? (b.cerrado || '').localeCompare(a.cerrado || '') : a.numero - b.numero);
  dash.draw('n-' + c, (el) => { el.textContent = get('items') ? filas().length : '—'; });
  dash.draw('c-' + c, (el) => {
    if (!get('items')) return fallo(el, 'items');
    const rs = filas();
    if (!rs.length) return el.replaceChildren(h('p', 'gris nada', 'Nada por aquí'));
    pon(el, rs.map((r) => {
      const q = quien(r), estado = c === 'hecho' ? corta(r.cerrado || r.actualizado) : c === 'curso' && r.prs ? 'PR ' + r.prs.split(' ').join(', ') : c === 'parado' ? '' : r.etiqueta;
      const a = h('a', 'fila', h('span', 'n', r.id), h('span', 't', r.titulo), h('span', 'e ' + (c === 'pr' ? r.semaforo : ''), estado), h('span', 'q', q.length >= 4 ? 'Equipo' : q.join(', ')));
      if (/^https:\/\//.test(r.url || '')) { a.href = r.url; a.target = '_blank'; a.rel = 'noopener'; }
      return a;
    }));
  });
});

// Roadmap: solo los hitos; al pulsar se abre su rama, luego cada grupo y luego la ficha de cada tarea
const abreParada = (id) => { S.hito = S.hito === id ? '' : id; S.grupo = S.tarea = ''; S.nuevo = 'rama'; pinta(); S.nuevo = ''; };
const alterna = (campo, v) => { S[campo] = S[campo] === v ? '' : v; S.nuevo = campo; dash.draw('grafo'); S.nuevo = ''; };
dash.draw('grafo', (el) => {
  const it = get('items');
  if (!it) return fallo(el, 'items');
  const pliega = (clave, on, fn, ...kids) => { const b = boton(clave, on, fn, ...kids); b.removeAttribute('aria-pressed'); b.setAttribute('aria-expanded', String(on)); return b; };
  const sale = (campo, e) => { if (S.nuevo === campo) e.classList.add('nuevo'); return e; };
  const enlace = (r, texto) => { const a = h('a', '', texto); if (/^https:\/\//.test(r?.url || '')) { a.href = r.url; a.target = '_blank'; a.rel = 'noopener'; } return a; };
  const dato = (t, ...v) => h('div', '', h('dt', '', t), h('dd', '', ...v));

  const nodo = (r) => {
    const on = S.tarea === r.id, q = lista(r.responsable === 'Sin asignar' ? '' : r.responsable);
    const n = h('div', 'nodo ' + (!abierta(r) ? 'hecha' : r.etiqueta === 'Sin empezar' ? '' : 'curso'),
      pliega(r.id, on, () => alterna('tarea', r.id), h('span', 't', r.titulo), h('span', 'der', q.length >= 4 ? 'Equipo' : q.join(', '))));
    if (on) {
      const prs = (r.prs || '').split(' ').filter(Boolean).flatMap((p, i) => { const x = it.find((y) => y.id === p); return [i ? ', ' : '', x ? enlace(x, p) : p]; });
      n.append(sale('tarea', h('div', 'ficha',
        h('dl', '', dato('La hace', q.join(', ') || 'Sin definir'), dato('La revisa', r.revisa || 'Sin definir'),
          abierta(r) ? dato('Estado', r.etiqueta) : dato('Hecha', corta(r.cerrado || r.actualizado)),
          ...(abierta(r) && r.siguiente_paso ? [dato('Siguiente paso', r.siguiente_paso)] : []), ...(prs.length ? [dato('PR', ...prs)] : [])),
        enlace(r, 'Abrir ' + r.id + ' en GitHub'))));
    }
    return n;
  };
  const rama = (id, x) => {
    const suyos = it.filter((r) => (r.hito || 'Sin hito') === id);
    const deIssue = new Set(suyos.filter((r) => r.tipo === 'Issue').flatMap((r) => (r.prs || '').split(' ')));
    const ts = suyos.filter((r) => !deIssue.has(r.id)).sort((a, b) => abierta(a) ? a.numero - b.numero : (b.cerrado || '').localeCompare(a.cerrado || ''));
    const espera = ts.filter((r) => abierta(r) && r.etiqueta === 'Sin empezar'), hechas = ts.filter((r) => !abierta(r));
    const grupo = (nombre, rs) => {
      if (!rs.length) return [];
      const on = S.grupo === nombre;
      return [h('div', 'nodo mas', pliega('g-' + nombre, on, () => alterna('grupo', nombre), h('span', 't', nombre + ' ' + rs.length))),
        ...(on ? [sale('grupo', h('div', '', ...rs.map(nodo)))] : [])];
    };
    const e = h('div', 'rama' + (ts.length && ts.length === hechas.length ? ' unida' : ''),
      ...ts.filter((r) => abierta(r) && r.etiqueta !== 'Sin empezar').map(nodo), ...grupo('Sin empezar', espera), ...grupo('Hechas', hechas));
    if (!ts.length) e.append(h('p', 'gris nada', 'Todavía sin tareas'));
    const pasa = (texto, fn) => { const b = h('button', 'ver', texto); b.type = 'button'; b.onclick = fn; return b; };
    e.append(h('div', 'enlaces', ...(x ? [pasa('Fecha, nota y comentario', () => abre(id))] : []), ...(suyos.some((r) => !r.solo_grafo) ? [pasa('Ver en Tareas', () => aTareas('', id))] : [])));
    return sale('rama', e);
  };

  const hs = hitos(), i0 = hs.findIndex((x) => x.nota == null), i = i0 < 0 ? hs.length : i0;
  const parada = (id, nombre, der, cls, x) => h('div', 'par ' + cls,
    pliega(id, S.hito === id, () => abreParada(id), ...(x ? [h('span', 'id', id)] : []), h('span', 'nom', nombre), h('span', 'der', der)),
    ...(S.hito === id ? [rama(id, x)] : []));
  const kids = hs.map((x, k) => {
    const n = x.fecha ? faltan(x.fecha) : null;
    const der = x.nota != null ? x.nota + '/10' : n == null ? '' : n < 0 ? 'Entregado' : n === 0 ? 'Hoy' : n === 1 ? '1 día' : n + ' días';
    return parada(x.id, x.corto || x.nombre, der, (k < i ? '' : k === i ? 'ahora' : 'fut') + (k === hs.length - 1 ? ' fin' : ''), x);
  });
  if (it.some((r) => (r.hito || 'Sin hito') === 'Sin hito')) kids.push(parada('Sin hito', 'Fuera de los hitos', '', 'suelta'));
  pon(el, kids);
});

const VISTAS = ['resumen', 'roadmap', 'tareas'];
const ver = (v) => {
  VISTAS.forEach((s) => document.querySelectorAll('.pt #' + s).forEach((e) => { e.hidden = s !== v; }));
  document.querySelectorAll('.pt [data-v]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.v === v)));
};
// Al saltar de una vista a otra se vuelve al menú, arriba
const ir = (v) => { ver(v); history.replaceState(null, '', '#' + v); pinta(); document.querySelector('.pt [data-v=' + v + ']').focus(); };
const aTareas = (persona, hito) => { S.persona = persona; S.filtro = hito; ir('tareas'); };
document.querySelectorAll('.pt [data-v]').forEach((b) => b.addEventListener('click', () => ir(b.dataset.v)));
const inicial = {grafo: 'roadmap', lista: 'tareas'}[location.hash.slice(1)] || location.hash.slice(1);
if (VISTAS.includes(inicial)) ver(inicial);

let antes = null;
addEventListener('beforeprint', () => {
  antes ??= document.querySelector('.pt [data-v][aria-pressed=true]')?.dataset.v || 'resumen';
  document.querySelectorAll('.pt details').forEach((d) => { d.open = true; });
  VISTAS.forEach((s) => document.querySelectorAll('.pt #' + s).forEach((e) => { e.hidden = false; }));
});
addEventListener('afterprint', () => { if (antes) ver(antes); antes = null; });
