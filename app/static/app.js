// ReCircula Campus · interfaz web sin dependencias.
// Todo el texto se inserta con textContent (nunca innerHTML) para evitar inyección de HTML.
"use strict";

const estado = { usuarios: [], usuario: null, recursos: [] };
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

const insignia = (valor) => h("span", { class: `insignia ${valor}` }, valor.replace(/_/g, " "));
const rango = (p) => `${p.inicio} → ${p.fin}`;
const ETIQUETAS_ROL = { SOLICITANTE: "Solicitante", PROPIETARIO: "Propietario", COORDINADOR: "Coordinador" };

function avisar(texto, tipo = "ok") {
  const zona = $("#estado");
  zona.replaceChildren(h("p", { class: `mensaje ${tipo}`, role: tipo === "error" ? "alert" : null }, texto));
  if (tipo === "error") zona.focus();
}

async function api(metodo, ruta, cuerpo) {
  const opciones = { method: metodo, headers: { "Content-Type": "application/json" } };
  if (estado.usuario) opciones.headers["X-Usuario-Id"] = String(estado.usuario.id);
  if (cuerpo !== undefined) opciones.body = JSON.stringify(cuerpo);
  let respuesta;
  try {
    respuesta = await fetch(ruta, opciones);
  } catch {
    throw new Error("No se pudo conectar con el servidor. Verifique que esté en ejecución.");
  }
  const datos = await respuesta.json().catch(() => ({}));
  if (!respuesta.ok) throw new Error(datos.detalle || `Error ${respuesta.status}`);
  return datos;
}

async function accion(promesa, exito) {
  try {
    const r = await promesa;
    avisar(typeof exito === "function" ? exito(r) : exito, "ok");
    await refrescar();
  } catch (e) {
    avisar(e.message, "error");
  }
}

const esGestor = (recurso) =>
  estado.usuario && (estado.usuario.rol === "COORDINADOR" || recurso.propietario_id === estado.usuario.id
    || (recurso.propietario && recurso.propietario.id === estado.usuario.id));

// ---------------------------------------------------------------- catálogo
async function cargarRecursos() {
  const params = new URLSearchParams();
  const cat = $("#filtro-categoria").value, desde = $("#filtro-desde").value, hasta = $("#filtro-hasta").value;
  if (cat) params.set("categoria", cat);
  if (desde && hasta) { params.set("desde", desde); params.set("hasta", hasta); }
  estado.recursos = await api("GET", `/api/recursos?${params}`);
  const lista = $("#lista-recursos");
  lista.replaceChildren(...(estado.recursos.length
    ? estado.recursos.map(tarjetaRecurso)
    : [h("p", { class: "vacio" }, "No hay recursos con esos filtros.")]));
}

function tarjetaRecurso(r) {
  const id = `r${r.id}`;
  const disponibilidad = "disponible_en_periodo" in r
    ? h("p", { class: "meta" }, r.disponible_en_periodo ? "✔ Libre en las fechas filtradas" : "✖ Ocupado o no disponible en esas fechas")
    : null;

  const formSolicitud = h("form", {
    "aria-label": `Solicitar ${r.nombre}`,
    on: { submit: (e) => {
      e.preventDefault();
      accion(api("POST", "/api/solicitudes", {
        recurso_id: r.id, fecha_inicio: $(`#${id}-ini`).value, fecha_fin: $(`#${id}-fin`).value,
      }), (s) => s.estado === "EN_ESPERA"
        ? `Solicitud #${s.id} registrada en lista de espera: el recurso está ocupado en esas fechas.` +
          (s.espera ? ` Estás en el puesto ${s.espera.posicion} de ${s.espera.total}.` : "")
        : `Solicitud #${s.id} enviada. ${s.nota || "Queda pendiente de aprobación."}`);
    } },
  },
    h("div", { class: "campo" }, h("label", { for: `${id}-ini` }, "Desde"),
      h("input", { type: "date", id: `${id}-ini`, required: true })),
    h("div", { class: "campo" }, h("label", { for: `${id}-fin` }, "Hasta"),
      h("input", { type: "date", id: `${id}-fin`, required: true })),
    h("button", { type: "submit" }, "Solicitar"));

  const acciones = h("div", { class: "acciones" },
    r.estado !== "RETIRADO" && r.estado !== "AVERIADO" && h("button", {
      type: "button", class: "peligro",
      on: { click: () => {
        const texto = prompt(`Describe la avería de "${r.nombre}":`);
        if (texto !== null) accion(api("POST", `/api/recursos/${r.id}/averias`, { texto }),
          (o) => `Avería registrada. Orden de reparación #${o.id} abierta.`);
      } },
    }, "Reportar avería"),
    esGestor(r) && r.estado === "DISPONIBLE" && h("button", {
      type: "button", class: "secundario",
      on: { click: () => {
        const texto = prompt(`Motivo del mantenimiento de "${r.nombre}":`);
        if (texto !== null) accion(api("POST", `/api/recursos/${r.id}/mantenimiento`, { texto }),
          "Recurso retirado temporalmente. Sus solicitudes se conservan.");
      } },
    }, "Poner en mantenimiento"),
    esGestor(r) && r.estado === "EN_MANTENIMIENTO" && h("button", {
      type: "button", class: "secundario",
      on: { click: () => accion(api("POST", `/api/recursos/${r.id}/reactivar`), "Recurso disponible nuevamente.") },
    }, "Finalizar mantenimiento"));

  return h("article", { class: "tarjeta", "aria-labelledby": `${id}-titulo` },
    h("h3", { id: `${id}-titulo` }, r.nombre),
    h("p", { class: "meta" }, insignia(r.estado), ` · ${r.categoria} · de ${r.propietario.nombre}`),
    r.motivo_estado && h("p", { class: "meta" }, `Motivo: ${r.motivo_estado}`),
    r.descripcion && h("p", {}, r.descripcion),
    h("p", { class: "meta" }, r.ocupado_en.length
      ? `Ocupado: ${r.ocupado_en.map(rango).join(", ")}` : "Sin préstamos confirmados"),
    r.en_lista_de_espera > 0 && h("p", { class: "meta" }, `En lista de espera: ${r.en_lista_de_espera}`),
    disponibilidad,
    r.estado !== "RETIRADO" && estado.usuario && estado.usuario.id !== r.propietario.id && formSolicitud,
    acciones);
}

// ---------------------------------------------------------------- solicitudes
async function cargarSolicitudes() {
  const todas = await api("GET", "/api/solicitudes");
  const u = estado.usuario;
  const filtro = $("#filtro-solicitudes").value;
  const visibles = filtro === "todas" ? todas : todas.filter((s) =>
    s.solicitante.id === u.id || u.rol === "COORDINADOR" || s.recurso.propietario_id === u.id);
  const cuerpo = $("#tabla-solicitudes");
  if (!visibles.length) {
    const mensaje = filtro !== "todas" && u.rol === "SOLICITANTE"
      ? "Todavía no tienes solicitudes. Busca un recurso en el catálogo y pulsa «Solicitar»."
      : "No hay solicitudes para mostrar.";
    cuerpo.replaceChildren(h("tr", {}, h("td", { colspan: 7, class: "vacio" }, mensaje)));
    return;
  }
  cuerpo.replaceChildren(...visibles.slice().reverse().map(filaSolicitud));
}

function filaSolicitud(s) {
  const u = estado.usuario;
  const gestor = u.rol === "COORDINADOR" || s.recurso.propietario_id === u.id;
  const propia = s.solicitante.id === u.id;
  const boton = (texto, ruta, mensaje, clase = "") => h("button", {
    type: "button", class: clase, "aria-label": `${texto} solicitud ${s.id}`,
    on: { click: () => accion(api("POST", `/api/solicitudes/${s.id}/${ruta}`), mensaje) },
  }, texto);
  const tras = (base) => (r) => base + (r.promovidas && r.promovidas.length
    ? ` Lista de espera: ${r.promovidas.map((p) => `#${p.id}`).join(", ")} pasa(n) a pendiente.` : "");

  const acciones = [];
  if (gestor && s.estado === "PENDIENTE") {
    acciones.push(boton("Aprobar", "aprobar", `Solicitud #${s.id} aprobada.`));
    acciones.push(boton("Rechazar", "rechazar", `Solicitud #${s.id} rechazada.`, "peligro"));
  }
  if (gestor && s.estado === "EN_ESPERA") acciones.push(boton("Rechazar", "rechazar", `Solicitud #${s.id} rechazada.`, "peligro"));
  if (gestor && s.estado === "APROBADA") acciones.push(boton("Entregar", "entregar", `Recurso entregado (solicitud #${s.id}).`));
  if (gestor && s.estado === "ENTREGADA") acciones.push(boton("Registrar devolución", "devolver", tras(`Devolución registrada; fechas liberadas.`)));
  if ((propia || u.rol === "COORDINADOR") && ["PENDIENTE", "EN_ESPERA", "APROBADA"].includes(s.estado)) {
    acciones.push(boton("Cancelar", "cancelar", tras(`Solicitud #${s.id} cancelada.`), "secundario"));
  }

  return h("tr", {},
    h("td", {}, s.id), h("td", {}, s.recurso.nombre), h("td", {}, s.solicitante.nombre),
    h("td", {}, rango(s.periodo), s.fecha_devolucion ? h("div", { class: "nota" }, `Devuelta: ${s.fecha_devolucion}`) : null),
    h("td", {}, insignia(s.estado)), h("td", {}, s.espera ? explicarEspera(s) : (s.nota || "—")),
    h("td", {}, acciones.length ? h("div", { class: "acciones" }, acciones) : "—"));
}

const fecha = (iso) => { const [a, m, d] = iso.split("-"); return `${d}/${m}/${a}`; };

// Mejora del experimento Lean Startup: la espera se explica con datos actuales.
function explicarEspera(s) {
  const e = s.espera;
  const motivo = e.ocupado_hasta
    ? `Esas fechas ya están confirmadas para otra persona hasta el ${fecha(e.ocupado_hasta)}.`
    : `La solicitud #${e.detras_de}, que llegó antes, tiene prioridad para esas fechas.`;
  return h("div", { class: "espera" },
    h("strong", {}, `Puesto ${e.posicion} de ${e.total} en la lista de espera.`), " ", motivo,
    h("div", { class: "nota" }, estado.usuario && estado.usuario.id === s.solicitante.id
      ? "Si esas fechas se liberan, tu solicitud vuelve a Pendiente y la propietaria decide; no se aprueba sola. Si la necesitas antes, busca otro recurso de la misma categoría en el catálogo."
      : "Si esas fechas se liberan, vuelve a Pendiente para que la apruebes o la rechaces; no se aprueba sola."));
}

// ---------------------------------------------------------------- reparaciones
async function cargarOrdenes() {
  const ordenes = await api("GET", "/api/ordenes");
  const coord = estado.usuario.rol === "COORDINADOR";
  const lista = $("#lista-ordenes");
  if (!ordenes.length) { lista.replaceChildren(h("p", { class: "vacio" }, "No hay órdenes de reparación.")); return; }
  lista.replaceChildren(...ordenes.slice().reverse().map((o) => {
    const boton = (accionOrden, texto, clase = "") => h("button", {
      type: "button", class: clase, "aria-label": `${texto} orden ${o.id}`,
      on: { click: () => {
        const nota = prompt(`Nota para "${texto}" (opcional):`) ?? "";
        accion(api("POST", `/api/ordenes/${o.id}/acciones`, { accion: accionOrden, nota }), `Orden #${o.id} actualizada.`);
      } },
    }, texto);
    const botones = [];
    if (coord && o.estado === "ABIERTA") botones.push(boton("iniciar", "Iniciar reparación"));
    if (coord && o.estado === "EN_REPARACION") botones.push(boton("completar", "Marcar reparada"));
    if (coord && ["ABIERTA", "EN_REPARACION"].includes(o.estado)) botones.push(boton("descartar", "Descartar (retirar)", "peligro"));
    return h("article", { class: "tarjeta", "aria-labelledby": `o${o.id}` },
      h("h3", { id: `o${o.id}` }, `Orden #${o.id} · ${o.recurso.nombre}`),
      h("p", { class: "meta" }, insignia(o.estado), ` · reportada por ${o.reportada_por.nombre}`),
      h("p", {}, o.descripcion),
      h("details", {}, h("summary", {}, `Historial (${o.historial.length} eventos)`),
        h("ol", {}, o.historial.map((e) => h("li", {}, `${e.registrado_en} · ${e.estado} · ${e.usuario}${e.nota ? ` — ${e.nota}` : ""}`)))),
      botones.length ? h("div", { class: "acciones" }, botones) : null);
  }));
}

// ---------------------------------------------------------------- panel
const INDICADORES = [
  ["prestamos_completados", "Préstamos completados"],
  ["prestamos_activos", "Préstamos en curso"],
  ["solicitudes_pendientes", "Solicitudes pendientes"],
  ["en_lista_de_espera", "En lista de espera"],
  ["recursos_reutilizados", "Recursos reutilizados"],
  ["reparaciones_completadas", "Reparaciones completadas"],
  ["ordenes_abiertas", "Órdenes abiertas"],
  ["devoluciones_con_retraso", "Devoluciones con retraso"],
];

async function cargarPanel() {
  const p = await api("GET", "/api/panel");
  $("#indicadores").replaceChildren(...INDICADORES.map(([clave, texto]) =>
    h("div", { class: "indicador" }, h("span", { class: "valor" }, p[clave]), h("span", { class: "etiqueta" }, texto))));
  $("#nota-panel").textContent = p.nota;
}

// ---------------------------------------------------------------- arranque
// Estado de carga: solo aparece si la respuesta tarda más de 250 ms (evita parpadeos).
function mostrarCarga() {
  const cargando = () => h("p", { class: "cargando" }, "Cargando…");
  $("#lista-recursos").replaceChildren(cargando());
  $("#tabla-solicitudes").replaceChildren(h("tr", {}, h("td", { colspan: 7 }, cargando())));
  $("#lista-ordenes").replaceChildren(cargando());
  $("#indicadores").replaceChildren(cargando());
}

async function refrescar() {
  const u = estado.usuario;
  $("#publicar").hidden = !u || u.rol === "SOLICITANTE";
  const principal = $("#contenido");
  principal.setAttribute("aria-busy", "true");
  const temporizador = setTimeout(mostrarCarga, 250);
  try {
    await Promise.all([cargarRecursos(), cargarSolicitudes(), cargarOrdenes(), cargarPanel()]);
  } finally {
    clearTimeout(temporizador);
    principal.setAttribute("aria-busy", "false");
  }
}

function recordarUsuario(id) {
  try { localStorage.setItem("recircula-usuario", String(id)); } catch { /* almacenamiento no disponible */ }
}
function usuarioRecordado() {
  try { return Number(localStorage.getItem("recircula-usuario")); } catch { return 0; }
}

async function iniciar() {
  try {
    estado.usuarios = await api("GET", "/api/usuarios");
  } catch (e) { avisar(e.message, "error"); return; }
  const selector = $("#usuario-actual");
  selector.replaceChildren(...estado.usuarios.map((u) =>
    h("option", { value: u.id }, `${u.nombre} · ${ETIQUETAS_ROL[u.rol]}`)));
  const recordado = estado.usuarios.find((u) => u.id === usuarioRecordado());
  estado.usuario = recordado || estado.usuarios.find((u) => u.rol === "SOLICITANTE") || estado.usuarios[0];
  selector.value = String(estado.usuario.id);
  selector.addEventListener("change", () => {
    estado.usuario = estado.usuarios.find((u) => u.id === Number(selector.value));
    recordarUsuario(estado.usuario.id);
    avisar(`Ahora actúas como ${estado.usuario.nombre}.`);
    refrescar();
  });
  $("#filtros").addEventListener("submit", (e) => { e.preventDefault(); cargarRecursos().catch((x) => avisar(x.message, "error")); });
  $("#filtro-solicitudes").addEventListener("change", () => cargarSolicitudes());
  $("#form-publicar").addEventListener("submit", (e) => {
    e.preventDefault();
    accion(api("POST", "/api/recursos", {
      nombre: $("#pub-nombre").value, categoria: $("#pub-categoria").value, descripcion: $("#pub-descripcion").value,
    }), (r) => { e.target.reset(); return `"${r.nombre}" publicado en el catálogo.`; });
  });
  await refrescar().catch((e) => avisar(e.message, "error"));
}

iniciar();
