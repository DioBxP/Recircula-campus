// ReCircula Campus · interfaz web sin dependencias.
// Todo el texto se inserta con textContent o nodos de texto (nunca como HTML) para evitar inyección.
"use strict";

const estado = {
  usuarios: [], usuario: null, hoy: null,
  recursos: [], solicitudes: [], ordenes: [], panel: null,
  vista: "inicio",
};
const $ = (sel) => document.querySelector(sel);

function h(etiqueta, attrs = {}, ...hijos) {
  const el = document.createElement(etiqueta);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "on") Object.entries(v).forEach(([evento, fn]) => el.addEventListener(evento, fn));
    else if (k === "class") el.className = v;
    else if (v !== false && v != null) el.setAttribute(k, v === true ? "" : v);
  }
  for (const hijo of hijos.flat()) {
    if (hijo != null && hijo !== false) el.append(hijo instanceof Node ? hijo : String(hijo));
  }
  return el;
}

// ---------------------------------------------------------------- vocabulario
// Los estados internos se muestran siempre con palabras de uso diario.
const ESTADO_SOLICITUD = {
  PENDIENTE: { texto: "Pendiente de aprobación", tono: "info",
    ayuda: "La pidió alguien y espera que la propietaria (o Coordinación) la apruebe o la rechace." },
  EN_ESPERA: { texto: "En lista de espera", tono: "aviso",
    ayuda: "Esas fechas ya estaban tomadas. Si se liberan, vuelve a «Pendiente» por orden de llegada; nunca se aprueba sola." },
  APROBADA: { texto: "Aprobada · por entregar", tono: "ok",
    ayuda: "Las fechas quedan reservadas. Falta que la propietaria entregue el recurso." },
  ENTREGADA: { texto: "En préstamo", tono: "activo",
    ayuda: "La persona tiene el recurso y debe devolverlo hasta la fecha final." },
  DEVUELTA: { texto: "Devuelta", tono: "neutro", ayuda: "El préstamo terminó y las fechas quedaron libres." },
  RECHAZADA: { texto: "Rechazada", tono: "error", ayuda: "La propietaria o Coordinación no la aprobó." },
  CANCELADA: { texto: "Cancelada", tono: "neutro", ayuda: "Quien la pidió (o Coordinación) la retiró." },
};
const ESTADO_RECURSO = {
  DISPONIBLE: { texto: "Disponible", tono: "ok" },
  EN_MANTENIMIENTO: { texto: "En mantenimiento", tono: "aviso" },
  AVERIADO: { texto: "Averiado", tono: "error" },
  RETIRADO: { texto: "Retirado", tono: "neutro" },
};
const ESTADO_ORDEN = {
  ABIERTA: { texto: "Reportada", tono: "aviso" },
  EN_REPARACION: { texto: "En reparación", tono: "info" },
  REPARADA: { texto: "Reparada", tono: "ok" },
  DESCARTADA: { texto: "Sin arreglo · retirado", tono: "neutro" },
};
const CATEGORIAS = {
  calculadora: { nombre: "Calculadora", icono: "🧮" },
  kit: { nombre: "Kit de electrónica", icono: "🔌" },
  periferico: { nombre: "Periférico", icono: "⌨️" },
  herramienta: { nombre: "Herramienta", icono: "🔧" },
};
const ROLES = {
  SOLICITANTE: { nombre: "Estudiante",
    descripcion: "Puedes pedir recursos prestados, seguir el estado de tus solicitudes y reportar averías." },
  PROPIETARIO: { nombre: "Propietario/a",
    descripcion: "Prestas tus recursos: apruebas o rechazas lo que te piden, registras la entrega y la devolución. También puedes pedir recursos de otras personas." },
  COORDINADOR: { nombre: "Coordinación",
    descripcion: "Gestionas todo el catálogo: apruebas préstamos de cualquier recurso, atiendes las reparaciones y revisas el panel." },
};
const DIAS_MAXIMOS = 30;

const insignia = (mapa, valor) => {
  const e = mapa[valor] || { texto: valor, tono: "neutro" };
  return h("span", { class: `insignia tono-${e.tono}` }, e.texto);
};

// ---------------------------------------------------------------- fechas
const aFecha = (iso) => new Date(`${iso}T00:00:00`);
const fecha = (iso) => { const [a, m, d] = iso.slice(0, 10).split("-"); return `${d}/${m}/${a}`; };
const fechaCorta = (iso) => { const [, m, d] = iso.slice(0, 10).split("-"); return `${d}/${m}`; };
const diasEntre = (ini, fin) => Math.round((aFecha(fin) - aFecha(ini)) / 86400000) + 1;
const rango = (p) => `del ${fecha(p.inicio)} al ${fecha(p.fin)}`;
const plural = (n, uno, varios) => `${n} ${n === 1 ? uno : varios}`;
const seCruzan = (a, b) => a.inicio <= b.fin && b.inicio <= a.fin;
function fechaHora(texto) {
  if (!texto) return "";
  const [f, t] = String(texto).split("T");
  return t ? `${fecha(f)} ${t.slice(0, 5)}` : fecha(f);
}

// ---------------------------------------------------------------- avisos y API
function avisar(texto, tipo = "ok") {
  const zona = $("#estado");
  const mensaje = h("p", { class: `mensaje ${tipo}`, role: tipo === "error" ? "alert" : null }, texto,
    h("button", { type: "button", class: "cerrar", "aria-label": "Cerrar aviso",
      on: { click: () => mensaje.remove() } }, "×"));
  zona.replaceChildren(mensaje);
  if (tipo === "error") zona.focus();
  else setTimeout(() => mensaje.remove(), 6000);
}

async function api(metodo, ruta, cuerpo) {
  const opciones = { method: metodo, headers: { "Content-Type": "application/json" } };
  if (estado.usuario) opciones.headers["X-Usuario-Id"] = String(estado.usuario.id);
  if (cuerpo !== undefined) opciones.body = JSON.stringify(cuerpo);
  let respuesta;
  try {
    respuesta = await fetch(ruta, opciones);
  } catch {
    throw new Error("No se pudo conectar con el servidor. Verifica que esté en ejecución.");
  }
  const datos = await respuesta.json().catch(() => ({}));
  if (!respuesta.ok) throw new Error(datos.detalle || `Error ${respuesta.status}`);
  return datos;
}

async function accion(promesa, exito, despues) {
  try {
    const r = await promesa;
    avisar(typeof exito === "function" ? exito(r) : exito, "ok");
    await refrescar();
    if (despues) despues(r);
    return r;
  } catch (e) {
    avisar(e.message, "error");
    return null;
  }
}

// ---------------------------------------------------------------- permisos (solo para mostrar)
const recursoPorId = (id) => estado.recursos.find((r) => r.id === id);
const esCoordinador = () => estado.usuario && estado.usuario.rol === "COORDINADOR";
const gestionaRecurso = (r) => estado.usuario && r && (esCoordinador() || r.propietario.id === estado.usuario.id);
const gestionaSolicitud = (s) => esCoordinador() || s.recurso.propietario_id === estado.usuario.id;
const esMia = (s) => s.solicitante.id === estado.usuario.id;
const propietarioDe = (s) => {
  const r = recursoPorId(s.recurso.id);
  return r ? r.propietario.nombre : "la propietaria";
};
const nombreCorto = (nombre) => nombre.replace(/\s*\(.*\)\s*$/, "");

function accionesDe(s) {
  const lista = [];
  const gestor = gestionaSolicitud(s);
  if (gestor && s.estado === "PENDIENTE") lista.push("aprobar", "rechazar");
  if (gestor && s.estado === "EN_ESPERA") lista.push("rechazar");
  if (gestor && s.estado === "APROBADA") lista.push("entregar");
  if (gestor && s.estado === "ENTREGADA") lista.push("devolver");
  if ((esMia(s) || esCoordinador()) && ["PENDIENTE", "EN_ESPERA", "APROBADA"].includes(s.estado)) lista.push("cancelar");
  return lista;
}
// "Te toca": la solicitud espera una acción de gestión de quien está usando la app.
const teToca = (s) => accionesDe(s).some((a) => ["aprobar", "entregar", "devolver"].includes(a));

// ---------------------------------------------------------------- navegación por pestañas
const VISTAS = ["inicio", "catalogo", "solicitudes", "reparaciones", "panel"];

function mostrarVista(nombre, { enfocar = true } = {}) {
  if (!VISTAS.includes(nombre)) nombre = "inicio";
  estado.vista = nombre;
  for (const v of VISTAS) $(`#${v}`).hidden = v !== nombre;
  document.querySelectorAll(".pestanas a").forEach((a) => {
    if (a.dataset.vista === nombre) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  if (enfocar) {
    const titulo = $(`#${nombre} h2`);
    if (titulo) titulo.focus({ preventScroll: true });
    window.scrollTo({ top: 0 });
  }
}

function irA(vista, idElemento) {
  if (location.hash !== `#${vista}`) history.pushState(null, "", `#${vista}`);
  mostrarVista(vista, { enfocar: !idElemento });
  if (idElemento) {
    const el = document.getElementById(idElemento);
    if (el) {
      el.scrollIntoView({ block: "center" });
      el.focus({ preventScroll: true });
      el.classList.remove("resaltada");
      void el.offsetWidth;
      el.classList.add("resaltada");
    }
  }
}

// ---------------------------------------------------------------- diálogos
function abrirDialogo(dlg) {
  dlg.querySelectorAll(".dialogo-error").forEach((e) => { e.hidden = true; });
  if (typeof dlg.showModal === "function") dlg.showModal(); else dlg.setAttribute("open", "");
}
function cerrarDialogo(dlg) {
  if (typeof dlg.close === "function") dlg.close(); else dlg.removeAttribute("open");
}
function errorEnDialogo(id, texto) {
  const p = $(id);
  p.textContent = texto;
  p.hidden = false;
}

// Diálogo genérico: confirmar, con texto opcional u obligatorio.
let alConfirmarTexto = null;
function pedirTexto({ titulo, ayuda = "", etiqueta = "", requerido = false, campo = true, boton, peligro = false, alConfirmar }) {
  $("#dlg-texto-titulo").textContent = titulo;
  $("#dlg-texto-ayuda").textContent = ayuda;
  $("#dlg-texto-ayuda").hidden = !ayuda;
  $("#dlg-texto-etiqueta").textContent = etiqueta;
  $("#dlg-texto-grupo").hidden = !campo;
  const area = $("#dlg-texto-campo");
  area.value = "";
  area.required = requerido;
  const enviar = $("#dlg-texto-enviar");
  enviar.textContent = boton;
  enviar.className = peligro ? "peligro-lleno" : "";
  alConfirmarTexto = alConfirmar;
  abrirDialogo($("#dlg-texto"));
  (campo ? area : enviar).focus();
}

// ---------------------------------------------------------------- inicio
function pintarInicio() {
  const u = estado.usuario;
  const rol = ROLES[u.rol];
  $("#titulo-inicio").textContent = `Hola, ${nombreCorto(u.nombre)}`;
  $("#rol-descripcion").textContent = rol.descripcion;
  $("#rol-insignia").textContent = rol.nombre;

  const items = [];
  const item = (icono, titulo, detalle, boton, destino, clase = "") => items.push(
    h("div", { class: `atencion ${clase}` },
      h("span", { class: "atencion-icono", "aria-hidden": "true" }, icono),
      h("div", { class: "atencion-texto" }, h("strong", {}, titulo), h("span", {}, detalle)),
      h("button", { type: "button", class: "secundario", on: { click: destino } }, boton)));

  for (const s of estado.solicitudes) {
    const ir = () => irA("solicitudes", `sol-${s.id}`);
    const quien = nombreCorto(s.solicitante.nombre);
    if (gestionaSolicitud(s) && !esMia(s)) {
      if (s.estado === "PENDIENTE") item("📥", `${quien} pide «${s.recurso.nombre}»`, `${rango(s.periodo)} · decide si la apruebas`, "Revisar", ir);
      if (s.estado === "APROBADA") item("🤝", `Entregar «${s.recurso.nombre}» a ${quien}`, `Préstamo ${rango(s.periodo)}`, "Ver", ir);
      if (s.estado === "ENTREGADA") {
        const atrasado = estado.hoy > s.periodo.fin;
        item(atrasado ? "⏰" : "↩️", `${quien} tiene «${s.recurso.nombre}»`,
          atrasado ? `Atrasado: debía devolverlo el ${fecha(s.periodo.fin)}` : `Debe devolverlo hasta el ${fecha(s.periodo.fin)}`,
          "Ver", ir, atrasado ? "urgente" : "");
      }
    }
    if (esMia(s)) {
      if (s.estado === "PENDIENTE") item("⏳", `Tu solicitud de «${s.recurso.nombre}» espera respuesta`, `${rango(s.periodo)} · decide ${nombreCorto(propietarioDe(s))}`, "Ver", ir);
      if (s.estado === "EN_ESPERA") item("🕒", `Estás en lista de espera para «${s.recurso.nombre}»`,
        s.espera ? `Puesto ${s.espera.posicion} de ${s.espera.total} · ${rango(s.periodo)}` : rango(s.periodo), "Ver", ir, "espera");
      if (s.estado === "APROBADA") item("✅", `¡Aprobada! «${s.recurso.nombre}»`, `Coordina con ${nombreCorto(propietarioDe(s))} para recogerlo el ${fecha(s.periodo.inicio)}`, "Ver", ir);
      if (s.estado === "ENTREGADA") {
        const atrasado = estado.hoy > s.periodo.fin;
        item(atrasado ? "⏰" : "📦", `Tienes «${s.recurso.nombre}» en préstamo`,
          atrasado ? `Atrasado: debías devolverlo el ${fecha(s.periodo.fin)}` : `Devuélvelo hasta el ${fecha(s.periodo.fin)}`,
          "Ver", ir, atrasado ? "urgente" : "");
      }
    }
  }
  if (esCoordinador()) {
    for (const o of estado.ordenes.filter((x) => ["ABIERTA", "EN_REPARACION"].includes(x.estado))) {
      item("🛠️", `Reparación de «${o.recurso.nombre}»`, `${ESTADO_ORDEN[o.estado].texto}: ${o.descripcion}`, "Atender",
        () => irA("reparaciones", `orden-${o.id}`));
    }
  }

  $("#pendientes-inicio").replaceChildren(...(items.length ? items : [
    h("div", { class: "vacio-bloque" },
      h("p", {}, "No tienes nada pendiente por ahora."),
      h("p", {}, h("button", { type: "button", on: { click: () => irA("catalogo") } }, "Explorar el catálogo"))),
  ]));

  const p = estado.panel;
  const cifra = (valor, etiqueta, explicacion) => h("div", { class: "indicador" },
    h("span", { class: "valor" }, valor), h("span", { class: "etiqueta" }, etiqueta),
    h("span", { class: "explicacion" }, explicacion));
  $("#impacto-inicio").replaceChildren(
    cifra(p.prestamos_completados, "Préstamos completados", "Compras que no hizo falta hacer"),
    cifra(p.recursos_reutilizados, "Recursos reutilizados", "Pasaron por más de una persona"),
    cifra(p.reparaciones_completadas, "Reparaciones", "Equipos que volvieron a circular"));
}

// ---------------------------------------------------------------- catálogo
async function cargarRecursos() {
  const params = new URLSearchParams();
  const desde = $("#filtro-desde").value, hasta = $("#filtro-hasta").value;
  if (desde && hasta) { params.set("desde", desde); params.set("hasta", hasta); }
  estado.recursos = await api("GET", `/api/recursos?${params}`);
}

function pintarCatalogo() {
  const texto = $("#filtro-texto").value.trim().toLowerCase();
  const cat = $("#filtro-categoria").value;
  const desde = $("#filtro-desde").value, hasta = $("#filtro-hasta").value;
  const visibles = estado.recursos.filter((r) => (!cat || r.categoria === cat)
    && (!texto || `${r.nombre} ${r.descripcion || ""}`.toLowerCase().includes(texto)));

  let resumen = `${plural(visibles.length, "recurso", "recursos")}`;
  if (desde && hasta) {
    const libres = visibles.filter((r) => r.disponible_en_periodo).length;
    resumen += ` · ${plural(libres, "libre", "libres")} ${rango({ inicio: desde, fin: hasta })}`;
  } else if (desde || hasta) {
    resumen += " · indica las dos fechas para ver la disponibilidad";
  }
  $("#resumen-catalogo").textContent = resumen;

  $("#lista-recursos").replaceChildren(...(visibles.length ? visibles.map(tarjetaRecurso) : [
    h("div", { class: "vacio-bloque" }, h("p", {}, "No hay recursos que coincidan con la búsqueda."),
      h("p", {}, h("button", { type: "button", class: "secundario", on: { click: limpiarFiltros } }, "Ver todo el catálogo"))),
  ]));
}

function tarjetaRecurso(r) {
  const cat = CATEGORIAS[r.categoria] || { nombre: r.categoria, icono: "📦" };
  const propio = estado.usuario.id === r.propietario.id;
  const gestor = gestionaRecurso(r);
  const id = `r${r.id}`;

  const datos = [];
  if ("disponible_en_periodo" in r) {
    datos.push(r.disponible_en_periodo
      ? h("li", { class: "libre" }, "Libre en las fechas que buscas")
      : h("li", { class: "ocupado" }, r.estado === "DISPONIBLE"
        ? "Ocupado en esas fechas: entrarías en lista de espera"
        : "No se puede prestar en esas fechas"));
  }
  if (r.estado !== "DISPONIBLE" && r.motivo_estado) datos.push(h("li", { class: "problema" }, `Motivo: ${r.motivo_estado}`));
  if (r.ocupado_en.length) {
    datos.push(h("li", {}, `Reservado ${r.ocupado_en.map((p) => `${fechaCorta(p.inicio)}–${fechaCorta(p.fin)}`).join(", ")}`));
  } else if (r.estado === "DISPONIBLE") {
    datos.push(h("li", {}, "Sin reservas: libre por ahora"));
  }
  if (r.en_lista_de_espera > 0) datos.push(h("li", {}, `${plural(r.en_lista_de_espera, "persona", "personas")} en lista de espera`));

  const acciones = [];
  if (propio) acciones.push(h("span", { class: "propio" }, "Es tu recurso"));
  else if (r.estado === "RETIRADO") acciones.push(h("span", { class: "nota" }, "Ya no se presta."));
  else acciones.push(h("button", { type: "button", "aria-label": `Solicitar ${r.nombre}`,
    on: { click: () => abrirSolicitud(r) } }, "Solicitar préstamo"));
  if (!["RETIRADO", "AVERIADO"].includes(r.estado)) {
    acciones.push(h("button", { type: "button", class: "texto peligro", "aria-label": `Reportar avería de ${r.nombre}`,
      on: { click: () => pedirTexto({
        titulo: `Reportar avería de «${r.nombre}»`,
        ayuda: "Se abrirá una orden de reparación y el recurso no se prestará hasta que Coordinación lo arregle.",
        etiqueta: "¿Qué le pasa?", requerido: true, boton: "Reportar avería", peligro: true,
        alConfirmar: (texto) => accion(api("POST", `/api/recursos/${r.id}/averias`, { texto }),
          (o) => `Avería registrada. Se abrió la orden de reparación #${o.id}.`),
      }) } }, "Reportar avería"));
  }

  const gestion = [];
  if (gestor && r.estado === "DISPONIBLE") {
    gestion.push(h("button", { type: "button", class: "secundario", on: { click: () => pedirTexto({
      titulo: `Poner «${r.nombre}» en mantenimiento`,
      ayuda: "Se retira del préstamo por un tiempo. Las solicitudes que ya tiene se conservan.",
      etiqueta: "Motivo", requerido: true, boton: "Poner en mantenimiento",
      alConfirmar: (texto) => accion(api("POST", `/api/recursos/${r.id}/mantenimiento`, { texto }),
        "Recurso en mantenimiento. Sus solicitudes se conservan."),
    }) } }, "Poner en mantenimiento"));
  }
  if (gestor && r.estado === "EN_MANTENIMIENTO") {
    gestion.push(h("button", { type: "button", class: "secundario",
      on: { click: () => accion(api("POST", `/api/recursos/${r.id}/reactivar`), `«${r.nombre}» vuelve a estar disponible.`) } },
    "Finalizar mantenimiento"));
  }

  return h("article", { class: `recurso${r.estado === "DISPONIBLE" ? "" : " no-prestable"}`, "aria-labelledby": `${id}-titulo` },
    h("div", { class: "recurso-cabecera" },
      h("span", { class: `icono-cat ${r.categoria}`, "aria-hidden": "true" }, cat.icono),
      h("div", { class: "recurso-titulo" },
        h("h3", { id: `${id}-titulo` }, r.nombre),
        h("p", {}, `${cat.nombre} · de ${nombreCorto(r.propietario.nombre)}`),
        insignia(ESTADO_RECURSO, r.estado))),
    r.descripcion && h("p", { class: "recurso-descripcion" }, r.descripcion),
    h("ul", { class: "datos", "aria-label": "Disponibilidad" }, datos),
    h("div", { class: "recurso-acciones" }, acciones),
    gestion.length ? h("div", { class: "gestion" }, h("span", { class: "gestion-etiqueta" }, "Gestionar"), gestion) : null);
}

function limpiarFiltros() {
  $("#filtros").reset();
  cargarRecursos().then(pintarTodo).catch((e) => avisar(e.message, "error"));
}

// ---- diálogo de solicitud
let recursoEnSolicitud = null;
function abrirSolicitud(r) {
  recursoEnSolicitud = r;
  const cat = CATEGORIAS[r.categoria];
  $("#dlg-solicitar-titulo").textContent = `Solicitar «${r.nombre}»`;
  $("#dlg-solicitar-recurso").textContent = `${cat ? cat.nombre : r.categoria} de ${nombreCorto(r.propietario.nombre)} · máximo ${DIAS_MAXIMOS} días`;
  const contexto = [];
  if (r.estado !== "DISPONIBLE") contexto.push(h("p", { class: "tono-error" },
    `Ahora está ${ESTADO_RECURSO[r.estado].texto.toLowerCase()}. Puedes dejar la solicitud, pero no se aprobará hasta que vuelva a estar disponible.`));
  if (r.ocupado_en.length) contexto.push(h("p", { class: "tono-neutro" },
    `Ya reservado: ${r.ocupado_en.map((p) => `${fecha(p.inicio)} – ${fecha(p.fin)}`).join("; ")}.`));
  $("#dlg-solicitar-contexto").replaceChildren(...contexto);
  const ini = $("#dlg-ini"), fin = $("#dlg-fin");
  ini.min = estado.hoy; fin.min = estado.hoy;
  ini.value = $("#filtro-desde").value || "";
  fin.value = $("#filtro-hasta").value || "";
  resumirSolicitud();
  abrirDialogo($("#dlg-solicitar"));
  ini.focus();
}

function resumirSolicitud() {
  const r = recursoEnSolicitud;
  const ini = $("#dlg-ini").value, fin = $("#dlg-fin").value;
  const salida = $("#dlg-solicitar-resumen");
  $("#dlg-solicitar-error").hidden = true;
  const poner = (texto, tono) => { salida.textContent = texto; salida.className = `dialogo-resumen ${tono}`; };
  if (!ini || !fin) return poner("Elige la fecha de inicio y la de fin.", "");
  if (ini < estado.hoy) return poner("La fecha de inicio no puede estar en el pasado.", "error");
  if (fin < ini) return poner("La fecha final debe ser igual o posterior a la inicial.", "error");
  const dias = diasEntre(ini, fin);
  if (dias > DIAS_MAXIMOS) return poner(`Son ${dias} días: el máximo es ${DIAS_MAXIMOS}.`, "error");
  const choque = r.ocupado_en.find((p) => seCruzan(p, { inicio: ini, fin }));
  if (choque) return poner(`${plural(dias, "día", "días")}. Se cruza con una reserva (${fecha(choque.inicio)} – ${fecha(choque.fin)}): quedarás en lista de espera.`, "aviso");
  return poner(`${plural(dias, "día", "días")}, ${rango({ inicio: ini, fin })}. No se cruzan con ninguna reserva confirmada.`, "ok");
}

async function enviarSolicitud(e) {
  e.preventDefault();
  const r = recursoEnSolicitud;
  const ini = $("#dlg-ini").value, fin = $("#dlg-fin").value;
  if (!ini || !fin) return errorEnDialogo("#dlg-solicitar-error", "Completa las dos fechas.");
  const resumen = $("#dlg-solicitar-resumen");
  if (resumen.classList.contains("error")) { // se avisa una sola vez, sin consultar al servidor
    errorEnDialogo("#dlg-solicitar-error", resumen.textContent);
    resumen.textContent = "";
    return;
  }
  try {
    const s = await api("POST", "/api/solicitudes", { recurso_id: r.id, fecha_inicio: ini, fecha_fin: fin });
    cerrarDialogo($("#dlg-solicitar"));
    avisar(s.estado === "EN_ESPERA"
      ? `Solicitud #${s.id} registrada en lista de espera: esas fechas ya estaban reservadas.`
        + (s.espera ? ` Estás en el puesto ${s.espera.posicion} de ${s.espera.total}.` : "")
      : `Solicitud #${s.id} enviada. ${s.nota || `Ahora decide ${nombreCorto(r.propietario.nombre)}.`}`);
    await refrescar();
    irA("solicitudes", `sol-${s.id}`);
  } catch (error) {
    errorEnDialogo("#dlg-solicitar-error", error.message);
  }
}

// ---------------------------------------------------------------- solicitudes
const PRIORIDAD = { PENDIENTE: 0, APROBADA: 1, ENTREGADA: 2, EN_ESPERA: 3 };

function opcionesFiltroSolicitudes() {
  const sel = $("#filtro-solicitudes");
  const ops = estado.usuario.rol === "SOLICITANTE"
    ? [["mias", "Mis solicitudes"], ["todas", "Todas las del campus"]]
    : [["gestionar", esCoordinador() ? "Todas las que gestiono" : "Las de mis recursos"], ["mias", "Las que yo pedí"], ["todas", "Todas las del campus"]];
  sel.replaceChildren(...ops.map(([v, t]) => h("option", { value: v }, t)));
  sel.value = ops[0][0]; // al cambiar de persona se vuelve a la vista principal de su rol
}

function pintarSolicitudes() {
  const filtro = $("#filtro-solicitudes").value;
  const u = estado.usuario;
  const visibles = estado.solicitudes.filter((s) => filtro === "todas"
    || (filtro === "mias" && esMia(s))
    || (filtro === "gestionar" && gestionaSolicitud(s)));

  const activas = visibles.filter((s) => s.estado in PRIORIDAD)
    .sort((a, b) => (teToca(b) - teToca(a)) || (PRIORIDAD[a.estado] - PRIORIDAD[b.estado])
      || (a.estado === "EN_ESPERA" ? a.id - b.id : b.id - a.id)); // la lista de espera, por orden de llegada
  const finalizadas = visibles.filter((s) => !(s.estado in PRIORIDAD)).sort((a, b) => b.id - a.id);

  const contenedor = $("#lista-solicitudes");
  if (!visibles.length) {
    const sinHistorial = filtro === "mias" || u.rol === "SOLICITANTE";
    contenedor.replaceChildren(h("div", { class: "vacio-bloque" },
      h("p", {}, sinHistorial
        ? "Todavía no tienes solicitudes. Busca un recurso en el catálogo y pulsa «Solicitar préstamo»."
        : "No hay solicitudes para mostrar."),
      sinHistorial && h("p", {}, h("button", { type: "button", on: { click: () => irA("catalogo") } }, "Ir al catálogo"))));
    return;
  }
  contenedor.replaceChildren(
    h("div", { class: "grupo-solicitudes" },
      h("h3", {}, "En curso", h("span", { class: "cuenta" }, `(${activas.length})`)),
      activas.length ? h("div", { class: "lista-tarjetas" }, activas.map(tarjetaSolicitud))
        : h("p", { class: "vacio" }, "No hay solicitudes en curso.")),
    finalizadas.length ? h("details", { class: "grupo-solicitudes finalizadas" },
      h("summary", {}, `Finalizadas (${finalizadas.length}): devueltas, rechazadas o canceladas`),
      h("div", { class: "lista-tarjetas" }, finalizadas.map(tarjetaSolicitud))) : null);
}

// Barra de progreso: los pasos cumplidos se marcan como hechos y el siguiente, como el paso que se espera.
// `enEspera[k]` es el texto del paso k cuando es el que se está esperando (p. ej. «Por aprobar»).
function pasosConEstado(nombres, cumplidos, enEspera) {
  return nombres.map((n, k) => k < cumplidos ? [n, "hecho"] : k === cumplidos ? [enEspera[k], "actual"] : [n, ""]);
}
function listaPasos(etiqueta, pasos) {
  return h("ol", { class: "progreso", "aria-label": etiqueta }, pasos.map(([nombre, clase]) =>
    h("li", { class: clase, "aria-current": clase.startsWith("actual") ? "step" : null }, nombre,
      clase === "hecho" ? h("span", { class: "solo-lector" }, " (hecho)") : null,
      clase.startsWith("actual") ? h("span", { class: "solo-lector" }, " (pendiente)") : null)));
}
function progreso(s) {
  if (["RECHAZADA", "CANCELADA"].includes(s.estado)) return null;
  if (s.estado === "EN_ESPERA") {
    return listaPasos("Progreso del préstamo",
      [["Solicitada", "hecho"], ["Esperando fechas libres", "actual espera"], ["Aprobada", ""], ["Entregada", ""], ["Devuelta", ""]]);
  }
  const cumplidos = { PENDIENTE: 1, APROBADA: 2, ENTREGADA: 3, DEVUELTA: 4 }[s.estado];
  return listaPasos("Progreso del préstamo", pasosConEstado(["Solicitada", "Aprobada", "Entregada", "Devuelta"], cumplidos,
    ["Por solicitar", "Por aprobar", "Por entregar", "Por devolver"]));
}

function queSigue(s) {
  const gestor = gestionaSolicitud(s);
  const mia = esMia(s);
  const dueno = nombreCorto(propietarioDe(s));
  const quien = nombreCorto(s.solicitante.nombre);
  const notaExtra = (s.nota || "").replace("Recurso ocupado: en lista de espera", "").replace(/^\s*·\s*/, "").trim();
  const bloque = (texto, tono = "", extra = null) => h("p", { class: `que-sigue ${tono}` },
    h("span", { class: "etiqueta" }, ["RECHAZADA", "CANCELADA", "DEVUELTA"].includes(s.estado) ? "Resultado:" : "Qué sigue:"), texto,
    notaExtra && !["DEVUELTA", "RECHAZADA"].includes(s.estado) && !texto.includes(notaExtra)
      ? h("span", { class: "nota" }, notaExtra) : null, extra);

  switch (s.estado) {
    case "PENDIENTE":
      if (gestor && !mia) {
        const rivales = estado.solicitudes.filter((o) => o.id !== s.id && o.recurso.id === s.recurso.id
          && o.estado === "PENDIENTE" && seCruzan(o.periodo, s.periodo));
        return bloque(rivales.length
          ? `Revisa las fechas y apruébala o recházala. Ojo: se cruza con ${rivales.map((o) => `la #${o.id} (${nombreCorto(o.solicitante.nombre)})`).join(" y ")}; si apruebas esta, ${rivales.length === 1 ? "esa pasa" : "esas pasan"} a la lista de espera.`
          : "Revisa las fechas y apruébala o recházala. No se cruza con otras solicitudes pendientes.");
      }
      return bloque(`Esperando la respuesta de ${dueno}. Te avisaremos aquí cuando cambie.`);
    case "EN_ESPERA":
      return explicarEspera(s, bloque);
    case "APROBADA":
      if (gestor && !mia) return bloque(`Entrega el recurso a ${quien} a partir del ${fecha(s.periodo.inicio)} y pulsa «Marcar como entregado».`, "");
      return bloque(`Coordina con ${dueno} para recogerlo a partir del ${fecha(s.periodo.inicio)}.`);
    case "ENTREGADA": {
      const atrasado = estado.hoy > s.periodo.fin;
      const limite = atrasado ? `Atrasado: debía devolverse el ${fecha(s.periodo.fin)}.` : `Debe devolverse hasta el ${fecha(s.periodo.fin)}.`;
      if (gestor && !mia) return bloque(`${limite} Cuando te lo devuelvan, pulsa «Registrar devolución» para liberar las fechas.`, atrasado ? "error" : "");
      return bloque(`${limite} Devuélvelo a ${dueno}.`, atrasado ? "error" : "");
    }
    case "DEVUELTA":
      return bloque(`Devuelta el ${fecha(s.fecha_devolucion || s.periodo.fin)}${s.nota ? ` (${s.nota.toLowerCase()})` : ""}.`, "neutro");
    case "RECHAZADA":
      return bloque(`No se aprobó.${s.nota ? ` Motivo: ${s.nota}` : ""}`, "error");
    default:
      return bloque("La solicitud se retiró.", "neutro");
  }
}

// Mejora del experimento Lean Startup: la espera se explica con datos actuales.
function explicarEspera(s, bloque) {
  const e = s.espera;
  if (!e) return bloque(s.nota || "El recurso está ocupado en esas fechas.", "aviso");
  const motivo = e.ocupado_hasta
    ? `Esas fechas ya están reservadas para otra persona hasta el ${fecha(e.ocupado_hasta)}.`
    : `La solicitud #${e.detras_de}, que llegó antes, tiene prioridad para esas fechas.`;
  const consejo = esMia(s)
    ? "Si esas fechas se liberan, tu solicitud vuelve a «Pendiente» y la propietaria decide; no se aprueba sola. Si la necesitas antes, busca otro recurso de la misma categoría en el catálogo."
    : "Si esas fechas se liberan, vuelve a «Pendiente» para que la apruebes o la rechaces; no se aprueba sola.";
  return h("div", { class: "que-sigue aviso espera" },
    h("strong", {}, `Puesto ${e.posicion} de ${e.total} en la lista de espera.`), " ", motivo,
    h("span", { class: "nota" }, consejo));
}

function tarjetaSolicitud(s) {
  const acciones = accionesDe(s);
  const boton = (texto, clase, alPulsar) => h("button", { type: "button", class: clase,
    "aria-label": `${texto} solicitud ${s.id}`, on: { click: alPulsar } }, texto);
  const tras = (base) => (r) => base + (r.promovidas && r.promovidas.length
    ? ` De la lista de espera, ${r.promovidas.map((p) => `#${p.id}`).join(", ")} vuelve(n) a «Pendiente».` : "");
  const botones = [];
  if (acciones.includes("aprobar")) botones.push(boton("Aprobar", "",
    () => accion(api("POST", `/api/solicitudes/${s.id}/aprobar`), `Solicitud #${s.id} aprobada: las fechas quedan reservadas.`)));
  if (acciones.includes("entregar")) botones.push(boton("Marcar como entregado", "",
    () => accion(api("POST", `/api/solicitudes/${s.id}/entregar`), `«${s.recurso.nombre}» entregado a ${nombreCorto(s.solicitante.nombre)}.`)));
  if (acciones.includes("devolver")) botones.push(boton("Registrar devolución", "",
    () => accion(api("POST", `/api/solicitudes/${s.id}/devolver`), tras("Devolución registrada; las fechas quedan libres."))));
  if (acciones.includes("rechazar")) botones.push(boton("Rechazar", "peligro", () => pedirTexto({
    titulo: `Rechazar la solicitud #${s.id}`,
    ayuda: `${nombreCorto(s.solicitante.nombre)} pidió «${s.recurso.nombre}» ${rango(s.periodo)}.`,
    etiqueta: "Motivo (opcional, lo verá quien la pidió)", boton: "Rechazar solicitud", peligro: true,
    alConfirmar: (texto) => accion(api("POST", `/api/solicitudes/${s.id}/rechazar`, texto ? { texto } : undefined),
      `Solicitud #${s.id} rechazada.`),
  })));
  if (acciones.includes("cancelar")) botones.push(boton("Cancelar solicitud", "secundario", () => pedirTexto({
    titulo: `¿Cancelar la solicitud #${s.id}?`,
    ayuda: `«${s.recurso.nombre}» ${rango(s.periodo)}. Si tenía fechas reservadas, se liberan para la lista de espera.`,
    campo: false, boton: "Sí, cancelar", peligro: true,
    alConfirmar: () => accion(api("POST", `/api/solicitudes/${s.id}/cancelar`), tras(`Solicitud #${s.id} cancelada.`)),
  })));

  const dias = diasEntre(s.periodo.inicio, s.periodo.fin);
  return h("article", { class: `solicitud${teToca(s) ? " te-toca" : ""}`, id: `sol-${s.id}`, tabindex: "-1",
    "aria-labelledby": `sol-${s.id}-titulo` },
    h("div", { class: "solicitud-cabecera" },
      h("h3", { id: `sol-${s.id}-titulo` }, s.recurso.nombre, h("span", { class: "numero" }, `Solicitud #${s.id}`)),
      h("div", { class: "marcas" }, teToca(s) ? h("span", { class: "marca-te-toca" }, "Te toca") : null,
        insignia(ESTADO_SOLICITUD, s.estado))),
    h("p", { class: "solicitud-meta" },
      h("span", {}, "Pide: ", h("strong", {}, esMia(s) ? "tú" : nombreCorto(s.solicitante.nombre))),
      h("span", {}, "Fechas: ", h("strong", {}, `${fecha(s.periodo.inicio)} – ${fecha(s.periodo.fin)}`), ` (${plural(dias, "día", "días")})`),
      h("span", {}, "Presta: ", h("strong", {}, s.recurso.propietario_id === estado.usuario.id ? "tú" : nombreCorto(propietarioDe(s))))),
    progreso(s),
    queSigue(s),
    botones.length ? h("div", { class: "acciones" }, botones) : null);
}

function pintarLeyenda() {
  const filas = [];
  for (const [clave, e] of Object.entries(ESTADO_SOLICITUD)) {
    filas.push(h("dt", {}, insignia(ESTADO_SOLICITUD, clave)), h("dd", {}, e.ayuda));
  }
  $("#leyenda-estados").replaceChildren(...filas);
}

// ---------------------------------------------------------------- reparaciones
function pintarOrdenes() {
  const coord = esCoordinador();
  $("#ayuda-reparaciones").textContent = coord
    ? "Atiende las averías reportadas: inicia la reparación, márcala como reparada o descártala si no tiene arreglo (el recurso se retira)."
    : "Aquí ves las averías reportadas y en qué va cada reparación. Las gestiona Coordinación; tú puedes reportar una desde el catálogo.";
  const activas = estado.ordenes.filter((o) => ["ABIERTA", "EN_REPARACION"].includes(o.estado)).sort((a, b) => b.id - a.id);
  const cerradas = estado.ordenes.filter((o) => !["ABIERTA", "EN_REPARACION"].includes(o.estado)).sort((a, b) => b.id - a.id);
  const contenedor = $("#lista-ordenes");
  if (!estado.ordenes.length) {
    contenedor.replaceChildren(h("div", { class: "vacio-bloque" }, h("p", {}, "No hay órdenes de reparación. ¡Todo funciona!")));
    return;
  }
  contenedor.replaceChildren(
    h("div", { class: "grupo-solicitudes" },
      h("h3", {}, "Abiertas", h("span", { class: "cuenta" }, `(${activas.length})`)),
      activas.length ? h("div", { class: "lista-tarjetas" }, activas.map(tarjetaOrden))
        : h("p", { class: "vacio" }, "No hay reparaciones pendientes.")),
    cerradas.length ? h("details", { class: "grupo-solicitudes finalizadas", open: true },
      h("summary", {}, `Cerradas (${cerradas.length})`),
      h("div", { class: "lista-tarjetas" }, cerradas.map(tarjetaOrden))) : null);
}

function tarjetaOrden(o) {
  const coord = esCoordinador();
  const boton = (accionOrden, texto, clase, ayuda) => h("button", { type: "button", class: clase,
    "aria-label": `${texto} orden ${o.id}`,
    on: { click: () => pedirTexto({
      titulo: `${texto} · orden #${o.id}`, ayuda, etiqueta: "Nota para el historial (opcional)", boton: texto,
      peligro: clase === "peligro",
      alConfirmar: (nota) => accion(api("POST", `/api/ordenes/${o.id}/acciones`, { accion: accionOrden, nota }),
        `Orden #${o.id} actualizada: ${texto.toLowerCase()}.`),
    }) } }, texto);
  const botones = [];
  if (coord && o.estado === "ABIERTA") botones.push(boton("iniciar", "Iniciar reparación", "", "El recurso sigue sin prestarse mientras se repara."));
  if (coord && o.estado === "EN_REPARACION") botones.push(boton("completar", "Marcar como reparada", "", "El recurso vuelve a estar disponible en el catálogo."));
  if (coord && ["ABIERTA", "EN_REPARACION"].includes(o.estado)) botones.push(boton("descartar", "Descartar", "peligro", "No tiene arreglo: el recurso se retira del catálogo y no se podrá volver a prestar."));

  const pasos = o.estado === "DESCARTADA"
    ? [["Reportada", "hecho"], ["Sin arreglo · retirado", "hecho"]]
    : o.estado === "REPARADA"
      ? [["Reportada", "hecho"], ["Reparación", "hecho"], ["Reparada", "hecho"]]
      : [["Reportada", "hecho"], [o.estado === "ABIERTA" ? "Reparación por iniciar" : "Reparación en curso", "actual"], ["Reparada", ""]];

  return h("article", { class: "solicitud", id: `orden-${o.id}`, tabindex: "-1", "aria-labelledby": `o${o.id}` },
    h("div", { class: "solicitud-cabecera" },
      h("h3", { id: `o${o.id}` }, o.recurso.nombre, h("span", { class: "numero" }, `Orden #${o.id}`)),
      insignia(ESTADO_ORDEN, o.estado)),
    h("p", { class: "solicitud-meta" },
      h("span", {}, "Falla: ", h("strong", {}, o.descripcion)),
      h("span", {}, "Reportó: ", h("strong", {}, nombreCorto(o.reportada_por.nombre)))),
    listaPasos("Progreso de la reparación", pasos),
    h("details", { class: "detalle" }, h("summary", {}, `Historial (${plural(o.historial.length, "evento", "eventos")})`),
      h("ol", { class: "historial" }, o.historial.map((e) => h("li", {},
        h("strong", {}, ESTADO_ORDEN[e.estado] ? ESTADO_ORDEN[e.estado].texto : e.estado),
        ` · ${fechaHora(e.registrado_en)} · ${nombreCorto(e.usuario)}${e.nota ? ` — ${e.nota}` : ""}`)))),
    botones.length ? h("div", { class: "acciones" }, botones) : null);
}

// ---------------------------------------------------------------- panel
const GRUPOS_PANEL = [
  ["Préstamos", [
    ["solicitudes_pendientes", "Pendientes de aprobación", "Esperan respuesta de quien presta"],
    ["prestamos_aprobados_por_entregar", "Aprobados por entregar", "Fechas reservadas, aún sin entregar"],
    ["prestamos_activos", "En préstamo ahora", "Recursos que alguien tiene en sus manos"],
    ["en_lista_de_espera", "En lista de espera", "Pedidos para fechas ya ocupadas"],
    ["prestamos_completados", "Préstamos completados", "Devueltos al terminar"],
    ["devoluciones_con_retraso", "Devoluciones con retraso", "Devueltos después de la fecha final", true],
  ]],
  ["Reutilización y reparaciones", [
    ["recursos_reutilizados", "Recursos reutilizados", "Prestados al menos una vez"],
    ["reparaciones_completadas", "Reparaciones completadas", "Volvieron a circular"],
    ["ordenes_abiertas", "Reparaciones abiertas", "Reportadas o en reparación"],
  ]],
];

function pintarPanel() {
  const p = estado.panel;
  const grupos = GRUPOS_PANEL.map(([titulo, lista]) => h("div", { class: "grupo-indicadores" },
    h("h3", {}, titulo),
    h("div", { class: "rejilla-indicadores" }, lista.map(([clave, etiqueta, explicacion, alerta]) =>
      h("div", { class: `indicador${alerta && p[clave] > 0 ? " alerta" : ""}` },
        h("span", { class: "valor" }, p[clave] ?? 0), h("span", { class: "etiqueta" }, etiqueta),
        h("span", { class: "explicacion" }, explicacion))))));

  const porEstado = p.recursos_por_estado || {};
  const total = Object.values(porEstado).reduce((a, b) => a + b, 0) || 1;
  const barra = h("div", { class: "grupo-indicadores" },
    h("h3", {}, "Estado del catálogo"),
    h("div", { class: "tarjeta-blanca" },
      h("div", { class: "barra-estados", role: "img", "aria-label": Object.entries(porEstado)
        .map(([e, n]) => `${ESTADO_RECURSO[e].texto}: ${n}`).join(", ") },
      Object.entries(porEstado).filter(([, n]) => n > 0).map(([e, n]) =>
        h("span", { class: `c-${e}`, style: `width:${(n / total) * 100}%` }))),
      h("ul", { class: "leyenda-barra" }, Object.entries(porEstado).map(([e, n]) =>
        h("li", {}, h("span", { class: `muestra c-${e}`, "aria-hidden": "true" }), `${ESTADO_RECURSO[e].texto}: ${n}`)))));
  $("#indicadores").replaceChildren(...grupos, barra);
  $("#nota-panel").textContent = p.nota;
}

// ---------------------------------------------------------------- contadores en pestañas
function pintarContadores() {
  const pon = (sel, n, texto) => {
    const el = $(sel);
    el.hidden = !n;
    el.textContent = n ? String(n) : "";
    el.setAttribute("aria-label", n ? texto : "");
  };
  const pendientes = estado.solicitudes.filter(teToca).length;
  pon("#contador-solicitudes", pendientes, `${pendientes} por atender`);
  const ordenes = esCoordinador() ? estado.ordenes.filter((o) => ["ABIERTA", "EN_REPARACION"].includes(o.estado)).length : 0;
  pon("#contador-reparaciones", ordenes, `${ordenes} abiertas`);
}

// ---------------------------------------------------------------- carga
// Estado de carga: solo aparece si la respuesta tarda más de 250 ms (evita parpadeos).
function mostrarCarga() {
  const cargando = () => h("p", { class: "cargando" }, "Cargando…");
  ["#pendientes-inicio", "#lista-recursos", "#lista-solicitudes", "#lista-ordenes", "#indicadores"]
    .forEach((sel) => $(sel).replaceChildren(cargando()));
}

function pintarTodo() {
  pintarInicio();
  pintarCatalogo();
  pintarSolicitudes();
  pintarOrdenes();
  pintarPanel();
  pintarContadores();
}

async function refrescar() {
  const u = estado.usuario;
  $("#btn-publicar").hidden = !u || u.rol === "SOLICITANTE";
  const principal = $("#contenido");
  principal.setAttribute("aria-busy", "true");
  const temporizador = setTimeout(mostrarCarga, 250);
  try {
    const [, solicitudes, ordenes, panel] = await Promise.all([
      cargarRecursos(), api("GET", "/api/solicitudes"), api("GET", "/api/ordenes"), api("GET", "/api/panel")]);
    estado.solicitudes = solicitudes;
    estado.ordenes = ordenes;
    estado.panel = panel;
    clearTimeout(temporizador);
    pintarTodo();
  } finally {
    clearTimeout(temporizador);
    principal.setAttribute("aria-busy", "false");
  }
}

// ---------------------------------------------------------------- usuario
function recordarUsuario(id) {
  try { localStorage.setItem("recircula-usuario", String(id)); } catch { /* almacenamiento no disponible */ }
}
function usuarioRecordado() {
  try { return Number(localStorage.getItem("recircula-usuario")); } catch { return 0; }
}
function pintarIdentidad() {
  const n = nombreCorto(estado.usuario.nombre).split(/\s+/);
  $("#avatar").textContent = (n[0][0] + (n[1] ? n[1][0] : "")).toUpperCase();
  opcionesFiltroSolicitudes();
}

// ---------------------------------------------------------------- arranque
async function iniciar() {
  try {
    const [usuarios, salud] = await Promise.all([api("GET", "/api/usuarios"), api("GET", "/api/salud")]);
    estado.usuarios = usuarios;
    estado.hoy = salud.hoy;
  } catch (e) { avisar(e.message, "error"); return; }

  const selector = $("#usuario-actual");
  selector.replaceChildren(...estado.usuarios.map((u) =>
    h("option", { value: u.id }, `${nombreCorto(u.nombre)} · ${ROLES[u.rol].nombre}`)));
  const recordado = estado.usuarios.find((u) => u.id === usuarioRecordado());
  estado.usuario = recordado || estado.usuarios.find((u) => u.rol === "SOLICITANTE") || estado.usuarios[0];
  selector.value = String(estado.usuario.id);
  selector.addEventListener("change", async () => {
    estado.usuario = estado.usuarios.find((u) => u.id === Number(selector.value));
    recordarUsuario(estado.usuario.id);
    pintarIdentidad();
    await refrescar().catch((e) => avisar(e.message, "error"));
    avisar(`Ahora usas la app como ${nombreCorto(estado.usuario.nombre)} (${ROLES[estado.usuario.rol].nombre}).`);
  });

  // Filtros del catálogo: el texto y la categoría filtran al instante; las fechas consultan al servidor.
  $("#filtros").addEventListener("submit", (e) => {
    e.preventDefault();
    cargarRecursos().then(pintarTodo).catch((x) => avisar(x.message, "error"));
  });
  $("#filtro-texto").addEventListener("input", pintarCatalogo);
  $("#filtro-categoria").addEventListener("change", pintarCatalogo);
  $("#limpiar-filtros").addEventListener("click", limpiarFiltros);
  $("#filtro-solicitudes").addEventListener("change", pintarSolicitudes);

  // Diálogos
  document.querySelectorAll("[data-cerrar]").forEach((b) =>
    b.addEventListener("click", () => cerrarDialogo(b.closest("dialog"))));
  $("#form-solicitar").addEventListener("submit", enviarSolicitud);
  $("#dlg-ini").addEventListener("input", () => {
    if ($("#dlg-ini").value && (!$("#dlg-fin").value || $("#dlg-fin").value < $("#dlg-ini").value)) $("#dlg-fin").value = $("#dlg-ini").value;
    $("#dlg-fin").min = $("#dlg-ini").value || estado.hoy;
    resumirSolicitud();
  });
  $("#dlg-fin").addEventListener("input", resumirSolicitud);
  $("#form-texto").addEventListener("submit", async (e) => {
    e.preventDefault();
    const area = $("#dlg-texto-campo");
    const texto = area.value.trim();
    if (area.required && !$("#dlg-texto-grupo").hidden && !texto) {
      errorEnDialogo("#dlg-texto-error", "Escribe una descripción breve.");
      area.focus();
      return;
    }
    cerrarDialogo($("#dlg-texto"));
    if (alConfirmarTexto) await alConfirmarTexto(texto);
  });
  $("#btn-publicar").addEventListener("click", () => { $("#form-publicar").reset(); abrirDialogo($("#dlg-publicar")); $("#pub-nombre").focus(); });
  $("#form-publicar").addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!$("#pub-nombre").value.trim()) return errorEnDialogo("#dlg-publicar-error", "Escribe el nombre del recurso.");
    try {
      const r = await api("POST", "/api/recursos", {
        nombre: $("#pub-nombre").value, categoria: $("#pub-categoria").value, descripcion: $("#pub-descripcion").value,
      });
      cerrarDialogo($("#dlg-publicar"));
      avisar(`«${r.nombre}» publicado en el catálogo.`);
      await refrescar();
      irA("catalogo");
    } catch (error) {
      errorEnDialogo("#dlg-publicar-error", error.message);
    }
  });

  // Pestañas
  window.addEventListener("hashchange", () => {
    const destino = location.hash.slice(1);
    if (VISTAS.includes(destino)) mostrarVista(destino); // el enlace «Saltar al contenido» no cambia de pestaña
  });
  window.addEventListener("popstate", () => {
    const destino = location.hash.slice(1) || "inicio";
    if (VISTAS.includes(destino)) mostrarVista(destino);
  });
  mostrarVista(location.hash.slice(1) || "inicio", { enfocar: false });

  pintarLeyenda();
  pintarIdentidad();
  await refrescar().catch((e) => avisar(e.message, "error"));
}

iniciar();
