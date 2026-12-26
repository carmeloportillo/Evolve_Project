// Entrada con Google y carga de datos. La clave es publicable: quién ve los datos lo decide la base (RLS).
(() => {
const sb = supabase.createClient('https://wlzzxarweohckbxyixmm.supabase.co', 'sb_publishable_5eQCh-RMwU3YMK2KtQs92g_0uckfma-', {auth: {flowType: 'pkce'}});
const $ = (id) => document.getElementById(id);
const datos = {}, dibujos = {};
let listo = false; // panel.js registra primero todos los dibujos; se pintan al terminar

// Lo que panel.js necesita para leer datos y pintarse
window.dash = {
  data: (id) => datos[id] ? {status: 'ok', data: datos[id]} : {status: 'error'},
  draw(nombre, fn) {
    if (fn) { dibujos[nombre] = fn; if (!listo) return; }
    document.querySelectorAll('[data-draw="' + nombre + '"]').forEach((el) => dibujos[nombre]?.(el));
  },
};

let cuenta = '', leido = 0, cargado = false;
const entrada = (texto, boton = 'Entrar con Google') => {
  $('panel').hidden = true; $('entrada').hidden = false;
  $('aviso').textContent = texto; $('google-texto').textContent = boton; $('google').hidden = $('google').disabled = false;
};
const leer = async () => {
  const {data, error} = await sb.from('panel_datos').select('id,filas');
  if (error) throw error;
  data.forEach((d) => { datos[d.id] = d.filas; });
  leido = Date.now();
  return data.length;
};
const abrir = async (sesion) => {
  if (!sesion) { cuenta = ''; return entrada('Entra con la cuenta de Google del equipo.'); }
  if (cuenta === sesion.user.id) return;
  cuenta = sesion.user.id;
  try {
    if (!await leer()) { cuenta = ''; return entrada(sesion.user.email + ' no tiene acceso a este panel.', 'Probar con otra cuenta'); }
  } catch { cuenta = ''; return entrada('No se han podido cargar los datos. Inténtalo de nuevo.', 'Reintentar'); }
  $('entrada').hidden = true; $('panel').hidden = false;
  if (cargado) return pinta();
  cargado = true;
  const s = document.createElement('script'); s.src = 'panel.js';
  s.onload = () => { listo = true; Object.keys(dibujos).forEach((n) => dash.draw(n)); };
  document.body.append(s);
};

$('google').addEventListener('click', async () => {
  $('google').disabled = true;
  const {error} = await sb.auth.signInWithOAuth({provider: 'google', options: {redirectTo: location.origin + location.pathname, queryParams: {prompt: 'select_account'}}});
  if (error) entrada('Google no ha respondido. Inténtalo de nuevo.');
});
// Al salir se recarga la página para no dejar datos en memoria
$('salir').addEventListener('click', async () => { await sb.auth.signOut({scope: 'local'}); location.replace(location.pathname); });
// Fuera del aviso de sesión no se puede llamar a la base: se deja para después
sb.auth.onAuthStateChange((_, sesion) => { setTimeout(() => abrir(sesion), 0); });
document.addEventListener('visibilitychange', async () => {
  if (document.hidden || !cuenta || !cargado || Date.now() - leido < 3e5) return;
  try { if (await leer()) { pinta(); dash.draw('hora'); } else location.reload(); } catch { /* sin conexión: se queda lo último */ }
});
})();
