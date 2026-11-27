"""Casos de uso de ReCircula Campus (capa de aplicación).

Orquesta el dominio y la persistencia; aquí viven los permisos y las reglas que
necesitan ver varias solicitudes a la vez (conflictos, lista de espera).
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from app.dominio import (
    ConflictoDeFechas,
    ErrorValidacion,
    EstadoOrden,
    EstadoRecurso,
    EstadoSolicitud,
    NoEncontrado,
    OrdenReparacion,
    Periodo,
    PermisoDenegado,
    Recurso,
    Rol,
    Solicitud,
    TransicionInvalida,
    Usuario,
    hay_conflicto,
    validar_periodo_solicitado,
)
from app.repositorio import Repositorio

LARGO_MAXIMO_TEXTO = 300


def _texto(valor: str, campo: str, obligatorio: bool = True, maximo: int = 80) -> str:
    limpio = (valor or "").strip()
    if obligatorio and not limpio:
        raise ErrorValidacion(f"El campo '{campo}' es obligatorio")
    if len(limpio) > maximo:
        raise ErrorValidacion(f"El campo '{campo}' admite como máximo {maximo} caracteres")
    return limpio


@dataclass
class ResultadoDevolucion:
    solicitud: Solicitud
    promovidas: list[Solicitud]


class ServicioReCircula:
    def __init__(self, repo: Repositorio, reloj: Callable[[], datetime] = datetime.now):
        self.repo = repo
        self._reloj = reloj

    # --- utilidades -----------------------------------------------------------
    def hoy(self) -> date:
        return self._reloj().date()

    def _ahora(self) -> str:
        return self._reloj().isoformat(timespec="seconds")

    def usuario(self, usuario_id: int | None) -> Usuario:
        u = self.repo.obtener_usuario(usuario_id) if usuario_id else None
        if u is None:
            raise PermisoDenegado("Identifíquese con un usuario válido")
        return u

    def recurso(self, recurso_id: int) -> Recurso:
        r = self.repo.obtener_recurso(recurso_id)
        if r is None:
            raise NoEncontrado(f"No existe el recurso {recurso_id}")
        return r

    def solicitud(self, solicitud_id: int) -> Solicitud:
        s = self.repo.obtener_solicitud(solicitud_id)
        if s is None:
            raise NoEncontrado(f"No existe la solicitud {solicitud_id}")
        return s

    def _exigir_gestor(self, u: Usuario, r: Recurso) -> None:
        if not u.puede_gestionar(r):
            raise PermisoDenegado("Solo el propietario del recurso o un coordinador puede hacerlo")

    # --- HU-01 publicar recursos ---------------------------------------------
    def publicar_recurso(self, usuario_id: int, nombre: str, categoria: str,
                         descripcion: str = "") -> Recurso:
        u = self.usuario(usuario_id)
        if u.rol is Rol.SOLICITANTE:
            raise PermisoDenegado("Solo propietarios o coordinadores publican recursos")
        return self.repo.crear_recurso(
            _texto(nombre, "nombre"), _texto(categoria, "categoría", maximo=40).lower(),
            _texto(descripcion, "descripción", obligatorio=False, maximo=LARGO_MAXIMO_TEXTO),
            u.id,
        )

    def ocupaciones(self, recurso_id: int) -> list[Solicitud]:
        return [s for s in self.repo.solicitudes_de_recurso(recurso_id) if s.ocupa_calendario]

    def disponible_en(self, recurso: Recurso, periodo: Periodo) -> bool:
        return (recurso.estado is EstadoRecurso.DISPONIBLE
                and not hay_conflicto(periodo, self.repo.solicitudes_de_recurso(recurso.id)))

    # --- HU-02 solicitar ------------------------------------------------------
    def solicitar(self, usuario_id: int, recurso_id: int, inicio: date, fin: date) -> Solicitud:
        u = self.usuario(usuario_id)
        periodo = Periodo(inicio, fin)
        validar_periodo_solicitado(periodo, self.hoy())
        with self.repo.transaccion():
            r = self.recurso(recurso_id)
            if r.estado is EstadoRecurso.RETIRADO:
                raise TransicionInvalida(f"'{r.nombre}' fue retirado de circulación")
            if r.propietario_id == u.id:
                raise ErrorValidacion("No puede solicitar un recurso propio")
            ocupado = hay_conflicto(periodo, self.repo.solicitudes_de_recurso(r.id))
            if ocupado:  # HU-04: lista de espera
                estado, nota = EstadoSolicitud.EN_ESPERA, "Recurso ocupado: en lista de espera"
            else:
                estado, nota = EstadoSolicitud.PENDIENTE, ""
            if r.estado is not EstadoRecurso.DISPONIBLE:
                nota = (nota + " · " if nota else "") + (
                    f"Recurso {r.estado.value}: no podrá aprobarse hasta que vuelva a estar "
                    "disponible")
            return self.repo.crear_solicitud(r.id, u.id, periodo, estado, self._ahora(), nota)

    # --- HU-03 aprobar / rechazar --------------------------------------------
    def aprobar(self, usuario_id: int, solicitud_id: int) -> Solicitud:
        u = self.usuario(usuario_id)
        with self.repo.transaccion():  # serializa aprobaciones concurrentes (RN-01)
            s = self.solicitud(solicitud_id)
            r = self.recurso(s.recurso_id)
            self._exigir_gestor(u, r)
            s.exigir_transicion("aprobar")
            r.validar_prestable()  # RN-02
            todas = self.repo.solicitudes_de_recurso(r.id)
            if hay_conflicto(s.periodo, todas, excluir_id=s.id):  # RN-01
                raise ConflictoDeFechas(
                    "Ya existe un préstamo confirmado para ese recurso en fechas superpuestas")
            s.aprobar()
            s.nota = ""
            self.repo.guardar_solicitud(s)
            # Las demás pendientes que chocan pasan a lista de espera (no se pierden).
            for otra in todas:
                if (otra.id != s.id and otra.estado is EstadoSolicitud.PENDIENTE
                        and otra.periodo.se_superpone(s.periodo)):
                    otra.poner_en_espera()
                    otra.nota = f"En espera: la solicitud #{s.id} fue aprobada para esas fechas"
                    self.repo.guardar_solicitud(otra)
            return s

    def rechazar(self, usuario_id: int, solicitud_id: int, motivo: str = "") -> Solicitud:
        u = self.usuario(usuario_id)
        with self.repo.transaccion():
            s = self.solicitud(solicitud_id)
            self._exigir_gestor(u, self.recurso(s.recurso_id))
            s.rechazar()
            s.nota = _texto(motivo, "motivo", obligatorio=False, maximo=LARGO_MAXIMO_TEXTO)
            self.repo.guardar_solicitud(s)
            self._promover_lista_espera(s.recurso_id)
            return s

    # --- HU-05 entregar / devolver -------------------------------------------
    def entregar(self, usuario_id: int, solicitud_id: int) -> Solicitud:
        u = self.usuario(usuario_id)
        with self.repo.transaccion():
            s = self.solicitud(solicitud_id)
            r = self.recurso(s.recurso_id)
            self._exigir_gestor(u, r)
            s.exigir_transicion("entregar")
            r.validar_prestable()  # RN-02: un averiado/en mantenimiento no se entrega
            s.entregar()
            self.repo.guardar_solicitud(s)
            return s

    def devolver(self, usuario_id: int, solicitud_id: int) -> ResultadoDevolucion:
        u = self.usuario(usuario_id)
        with self.repo.transaccion():
            s = self.solicitud(solicitud_id)
            self._exigir_gestor(u, self.recurso(s.recurso_id))
            s.devolver(self.hoy())  # RN-03
            if s.fecha_devolucion and s.fecha_devolucion > s.periodo.fin:
                s.nota = "Devuelta con retraso"
            self.repo.guardar_solicitud(s)
            return ResultadoDevolucion(s, self._promover_lista_espera(s.recurso_id))

    def cancelar(self, usuario_id: int, solicitud_id: int) -> ResultadoDevolucion:
        u = self.usuario(usuario_id)
        with self.repo.transaccion():
            s = self.solicitud(solicitud_id)
            if s.solicitante_id != u.id and not u.es_coordinador:
                raise PermisoDenegado("Solo quien hizo la solicitud puede cancelarla")
            s.cancelar()
            self.repo.guardar_solicitud(s)
            return ResultadoDevolucion(s, self._promover_lista_espera(s.recurso_id))

    def _promover_lista_espera(self, recurso_id: int) -> list[Solicitud]:
        """La lista de espera avanza en orden de llegada (FIFO) cada vez que algo cambia.

        Una solicitud en espera vuelve a PENDIENTE (requiere aprobación humana) si sus
        fechas no chocan con un préstamo confirmado ni con una solicitud pendiente que
        llegó antes que ella. Se llama al devolver, cancelar y rechazar.
        """
        todas = self.repo.solicitudes_de_recurso(recurso_id)  # ordenadas por llegada (id)
        promovidas: list[Solicitud] = []
        for s in todas:
            if s.estado is not EstadoSolicitud.EN_ESPERA or s.periodo.fin < self.hoy():
                continue
            if hay_conflicto(s.periodo, todas) or self._pendiente_previa(s, todas):
                continue
            s.promover()  # muta el objeto en `todas`: cuenta para las siguientes
            s.nota = "Promovida desde la lista de espera: pendiente de aprobación"
            self.repo.guardar_solicitud(s)
            promovidas.append(s)
        return promovidas

    def info_espera(self, s: Solicitud) -> dict | None:
        """Explica una solicitud EN_ESPERA con datos actuales (no con una nota fija).

        posicion/total: lugar en la lista de espera del recurso (orden de llegada).
        ocupado_hasta/libre_desde: fin del préstamo confirmado que la bloquea, si existe.
        detras_de: id de la solicitud pendiente, llegada antes, que tiene prioridad.
        """
        if s.estado is not EstadoSolicitud.EN_ESPERA:
            return None
        todas = self.repo.solicitudes_de_recurso(s.recurso_id)
        en_espera = [x.id for x in todas if x.estado is EstadoSolicitud.EN_ESPERA]
        bloqueos = [x.periodo.fin for x in todas
                    if x.ocupa_calendario and x.periodo.se_superpone(s.periodo)]
        hasta = max(bloqueos) if bloqueos else None
        previa = self._pendiente_previa(s, todas)
        return {
            "posicion": en_espera.index(s.id) + 1,
            "total": len(en_espera),
            "ocupado_hasta": hasta.isoformat() if hasta else None,
            "libre_desde": (hasta + timedelta(days=1)).isoformat() if hasta else None,
            "detras_de": previa.id if previa else None,
        }

    @staticmethod
    def _pendiente_previa(s: Solicitud, todas: list[Solicitud]) -> Solicitud | None:
        """Primera solicitud PENDIENTE, llegada antes que `s`, cuyas fechas chocan con `s`."""
        return next((p for p in todas if p.id < s.id and p.estado is EstadoSolicitud.PENDIENTE
                     and p.periodo.se_superpone(s.periodo)), None)

    # --- HU-06 averías y reparaciones ----------------------------------------
    def reportar_averia(self, usuario_id: int, recurso_id: int,
                        descripcion: str) -> OrdenReparacion:
        u = self.usuario(usuario_id)
        texto = _texto(descripcion, "descripción", maximo=LARGO_MAXIMO_TEXTO)
        with self.repo.transaccion():
            r = self.recurso(recurso_id)
            r.marcar_averiado(texto)
            self.repo.guardar_recurso(r)
            return self.repo.crear_orden(r.id, texto, u.id, self._ahora())

    def avanzar_orden(self, usuario_id: int, orden_id: int, accion: str,
                      nota: str = "") -> OrdenReparacion:
        u = self.usuario(usuario_id)
        if not u.es_coordinador:
            raise PermisoDenegado("Solo un coordinador gestiona órdenes de reparación")
        with self.repo.transaccion():
            o = self.repo.obtener_orden(orden_id)
            if o is None:
                raise NoEncontrado(f"No existe la orden {orden_id}")
            o.transicionar(accion, u.id,
                           _texto(nota, "nota", obligatorio=False, maximo=LARGO_MAXIMO_TEXTO),
                           self._ahora())
            r = self.recurso(o.recurso_id)
            if o.estado is EstadoOrden.REPARADA:
                r.marcar_reparado()
            elif o.estado is EstadoOrden.DESCARTADA:
                r.retirar("Sin reparación posible")
            self.repo.guardar_recurso(r)
            self.repo.guardar_orden(o)
            return o

    # --- CR-01 mantenimiento temporal sin perder solicitudes ------------------
    def iniciar_mantenimiento(self, usuario_id: int, recurso_id: int, motivo: str) -> Recurso:
        u = self.usuario(usuario_id)
        with self.repo.transaccion():
            r = self.recurso(recurso_id)
            self._exigir_gestor(u, r)
            if any(s.estado is EstadoSolicitud.ENTREGADA
                   for s in self.repo.solicitudes_de_recurso(r.id)):
                raise TransicionInvalida(
                    "El recurso está prestado: registre la devolución antes del mantenimiento")
            r.iniciar_mantenimiento(_texto(motivo, "motivo", maximo=LARGO_MAXIMO_TEXTO))
            self.repo.guardar_recurso(r)
            return r  # las solicitudes no se tocan: se conservan tal cual

    def finalizar_mantenimiento(self, usuario_id: int, recurso_id: int) -> Recurso:
        u = self.usuario(usuario_id)
        with self.repo.transaccion():
            r = self.recurso(recurso_id)
            self._exigir_gestor(u, r)
            r.finalizar_mantenimiento()
            self.repo.guardar_recurso(r)
            return r

    # --- HU-07 panel -----------------------------------------------------------
    def panel(self) -> dict:
        c = self.repo.contar

        def solicitudes(estado: str) -> int:
            return c("SELECT COUNT(*) FROM solicitudes WHERE estado = ?", (estado,))

        def ordenes(*estados: str) -> int:
            marcas = ",".join("?" * len(estados))
            return c(f"SELECT COUNT(*) FROM ordenes WHERE estado IN ({marcas})", estados)

        return {
            "prestamos_completados": solicitudes("DEVUELTA"),
            "prestamos_activos": solicitudes("ENTREGADA"),
            "prestamos_aprobados_por_entregar": solicitudes("APROBADA"),
            "solicitudes_pendientes": solicitudes("PENDIENTE"),
            "en_lista_de_espera": solicitudes("EN_ESPERA"),
            "devoluciones_con_retraso": c(
                "SELECT COUNT(*) FROM solicitudes WHERE estado = 'DEVUELTA' "
                "AND fecha_devolucion > fecha_fin"),
            "reparaciones_completadas": ordenes("REPARADA"),
            "ordenes_abiertas": ordenes("ABIERTA", "EN_REPARACION"),
            "recursos_reutilizados": c(
                "SELECT COUNT(DISTINCT recurso_id) FROM solicitudes WHERE estado = 'DEVUELTA'"),
            "recursos_por_estado": {
                e.value: c("SELECT COUNT(*) FROM recursos WHERE estado = ?", (e.value,))
                for e in EstadoRecurso
            },
            "nota": ("Conteos sobre datos sintéticos del prototipo; no representan ahorro "
                     "ni reducción de residuos medidos."),
        }
