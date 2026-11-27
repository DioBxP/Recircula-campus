"""Datos sintéticos para la demo. Todas las personas y recursos son ficticios."""
from __future__ import annotations

from datetime import timedelta

from app.dominio import EstadoSolicitud, Periodo, Rol
from app.servicios import ServicioReCircula


def sembrar_datos(srv: ServicioReCircula) -> None:
    repo, hoy = srv.repo, srv.hoy()

    def dia(n: int):
        return hoy + timedelta(days=n)

    coord = repo.crear_usuario("Coordinación ReCircula", Rol.COORDINADOR)
    ana = repo.crear_usuario("Ana Torres (propietaria)", Rol.PROPIETARIO)
    bruno = repo.crear_usuario("Bruno Paredes (propietario)", Rol.PROPIETARIO)
    carla = repo.crear_usuario("Carla Mena (estudiante)", Rol.SOLICITANTE)
    diego = repo.crear_usuario("Diego Vera (estudiante)", Rol.SOLICITANTE)
    elena = repo.crear_usuario("Elena Ruiz (estudiante)", Rol.SOLICITANTE)
    # Usuario nuevo, sin historial: muestra el estado vacío de "Mis solicitudes".
    repo.crear_usuario("Fernando Ríos (estudiante nuevo)", Rol.SOLICITANTE)

    calc = repo.crear_recurso("Calculadora Casio fx-991", "calculadora",
                              "Científica, con estuche. Ideal para Cálculo y Física.", ana.id)
    ti84 = repo.crear_recurso("Calculadora gráfica TI-84", "calculadora",
                              "Incluye cable USB.", bruno.id)
    arduino = repo.crear_recurso("Kit Arduino Uno", "kit",
                                 "Placa, protoboard, cables y sensores básicos.", coord.id)
    raspberry = repo.crear_recurso("Kit Raspberry Pi 4", "kit",
                                   "Con fuente y tarjeta microSD de 32 GB.", coord.id)
    repo.crear_recurso("Mouse inalámbrico", "periferico", "Receptor USB incluido.", ana.id)
    teclado = repo.crear_recurso("Teclado USB", "periferico", "Distribución latinoamericana.",
                                 bruno.id)
    repo.crear_recurso("Multímetro digital", "herramienta", "Con puntas de prueba.", coord.id)
    repo.crear_recurso("Audífonos con micrófono", "periferico", "Conector 3,5 mm.", ana.id)

    creada = srv._ahora()  # noqa: SLF001 - marca de tiempo de la semilla

    # Historial: préstamos ya completados (alimentan el panel de reutilización)
    historial = ((calc, carla, -20, -15, -15), (arduino, diego, -12, -8, -7),
                 (ti84, elena, -10, -6, -4))
    for recurso, quien, ini, fin, dev in historial:
        s = repo.crear_solicitud(recurso.id, quien.id, Periodo(dia(ini), dia(fin)),
                                 EstadoSolicitud.DEVUELTA, creada)
        s.fecha_devolucion = dia(dev)
        s.nota = "Devuelta con retraso" if dev > fin else ""
        repo.guardar_solicitud(s)

    # Préstamo en curso
    repo.crear_solicitud(raspberry.id, carla.id, Periodo(dia(-2), dia(5)),
                         EstadoSolicitud.ENTREGADA, creada)
    # Solicitudes que compiten por la calculadora (para la demo de competencia)
    repo.crear_solicitud(calc.id, diego.id, Periodo(dia(1), dia(4)), EstadoSolicitud.PENDIENTE,
                         creada)
    repo.crear_solicitud(calc.id, elena.id, Periodo(dia(3), dia(6)), EstadoSolicitud.PENDIENTE,
                         creada)

    # Una reparación ya completada y una avería abierta
    orden = srv.reportar_averia(diego.id, arduino.id, "Un sensor de temperatura no responde")
    srv.avanzar_orden(coord.id, orden.id, "iniciar", "Se reemplaza el sensor DHT11")
    srv.avanzar_orden(coord.id, orden.id, "completar", "Probado con el sketch de ejemplo")
    srv.reportar_averia(elena.id, teclado.id, "La tecla Enter se queda trabada")
