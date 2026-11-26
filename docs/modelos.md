# Modelos · ReCircula Campus

Los diagramas están en Mermaid: GitHub los dibuja directamente al abrir este archivo. Se mantienen junto al código (documentación viva). Si el código cambia, el diagrama se actualiza en el mismo *pull request*: es parte de la definición de terminado.

## 1. Modelo de dominio

```mermaid
classDiagram
    direction LR
    class Usuario {
      id
      nombre
      rol : Rol
      puede_gestionar(recurso) bool
    }
    class Rol {
      <<enumeration>>
      SOLICITANTE
      PROPIETARIO
      COORDINADOR
    }
    class Recurso {
      id
      nombre
      categoria
      descripcion
      estado : EstadoRecurso
      motivo_estado
      validar_prestable()
      marcar_averiado(motivo)
      marcar_reparado()
      iniciar_mantenimiento(motivo)
      finalizar_mantenimiento()
      retirar(motivo)
    }
    class Solicitud {
      id
      periodo : Periodo
      estado : EstadoSolicitud
      fecha_devolucion
      nota
      ocupa_calendario() bool
      aprobar() entregar() devolver(fecha)
      cancelar() rechazar()
      poner_en_espera() promover()
    }
    class Periodo {
      <<value object>>
      inicio : date
      fin : date
      se_superpone(otro) bool
    }
    class OrdenReparacion {
      id
      descripcion
      estado : EstadoOrden
      transicionar(accion, usuario, nota)
    }
    class EventoOrden {
      <<value object>>
      estado
      usuario_id
      nota
      registrado_en
    }

    Usuario "1" --> "0..*" Recurso : es propietario de
    Usuario "1" --> "0..*" Solicitud : solicita
    Recurso "1" --> "0..*" Solicitud : recibe
    Solicitud *-- Periodo
    Recurso "1" --> "0..*" OrdenReparacion : tiene
    Usuario "1" --> "0..*" OrdenReparacion : reporta
    OrdenReparacion *-- "1..*" EventoOrden : historial
    Usuario ..> Rol
```

**Invariantes del dominio**
- **RN-01.** Para un mismo recurso, nunca hay dos solicitudes en `APROBADA` o `ENTREGADA` con periodos que se superpongan. Las fechas son inclusivas.
- **RN-02.** Solo un recurso `DISPONIBLE` se aprueba o se entrega.
- **RN-03.** Una solicitud `DEVUELTA` deja de ocupar el calendario.
- Un recurso tiene a lo sumo una orden de reparación abierta (porque `AVERIADO → AVERIADO` no es una transición válida).

## 2. Diagramas de comportamiento

### 2.1 Estados de la solicitud

```mermaid
stateDiagram-v2
    [*] --> PENDIENTE : solicitar (fechas libres)
    [*] --> EN_ESPERA : solicitar (fechas ocupadas)
    PENDIENTE --> APROBADA : aprobar [recurso DISPONIBLE y sin conflicto]
    PENDIENTE --> EN_ESPERA : otra solicitud superpuesta fue aprobada
    EN_ESPERA --> PENDIENTE : promover (se liberaron fechas, FIFO)
    PENDIENTE --> RECHAZADA : rechazar
    EN_ESPERA --> RECHAZADA : rechazar
    PENDIENTE --> CANCELADA : cancelar
    EN_ESPERA --> CANCELADA : cancelar
    APROBADA --> CANCELADA : cancelar
    APROBADA --> ENTREGADA : entregar [recurso DISPONIBLE]
    ENTREGADA --> DEVUELTA : devolver (libera fechas)
    DEVUELTA --> [*]
    RECHAZADA --> [*]
    CANCELADA --> [*]
```

Al cancelar una solicitud APROBADA o al devolver una ENTREGADA se liberan sus fechas y la lista de espera avanza: las solicitudes en espera que ya caben vuelven a PENDIENTE, en orden de llegada.

### 2.2 Estados del recurso (incluye CR-01)

```mermaid
stateDiagram-v2
    [*] --> DISPONIBLE : publicar
    DISPONIBLE --> AVERIADO : reportar avería / abre orden
    EN_MANTENIMIENTO --> AVERIADO : reportar avería
    AVERIADO --> DISPONIBLE : orden REPARADA
    AVERIADO --> RETIRADO : orden DESCARTADA
    DISPONIBLE --> EN_MANTENIMIENTO : iniciar mantenimiento [no prestado] (CR-01)
    EN_MANTENIMIENTO --> DISPONIBLE : finalizar mantenimiento
    DISPONIBLE --> RETIRADO : retirar
    RETIRADO --> [*]
```

### 2.3 Estados de la orden de reparación

```mermaid
stateDiagram-v2
    [*] --> ABIERTA : reportar avería
    ABIERTA --> EN_REPARACION : iniciar
    EN_REPARACION --> REPARADA : completar / recurso DISPONIBLE
    ABIERTA --> DESCARTADA : descartar / recurso RETIRADO
    EN_REPARACION --> DESCARTADA : descartar / recurso RETIRADO
```

### 2.4 Secuencia: competencia por un recurso

```mermaid
sequenceDiagram
    actor Ana as Propietaria
    participant UI as Interfaz web
    participant API as API FastAPI
    participant S as ServicioReCircula
    participant D as Dominio
    participant DB as SQLite
    Ana->>UI: Aprobar solicitud #5
    UI->>API: POST /api/solicitudes/5/aprobar (X-Usuario-Id)
    API->>S: aprobar(usuario, 5)
    S->>DB: BEGIN IMMEDIATE (serializa aprobaciones)
    S->>D: usuario.puede_gestionar(recurso)
    S->>D: solicitud.exigir_transicion("aprobar")
    S->>D: recurso.validar_prestable()  (RN-02)
    S->>D: hay_conflicto(periodo, solicitudes)  (RN-01)
    alt hay conflicto
        S-->>API: ConflictoDeFechas
        API-->>UI: 409 {error, detalle}
    else sin conflicto
        S->>D: solicitud.aprobar()
        S->>DB: guardar #5 = APROBADA
        S->>DB: pendientes superpuestas → EN_ESPERA
        S->>DB: COMMIT
        API-->>UI: 200 solicitud aprobada
    end
```

## 3. Contexto y arquitectura

### 3.1 Contexto

```mermaid
flowchart LR
    Sol([Solicitante]) -->|busca, solicita, cancela, reporta averías| RC
    Pro([Propietario]) -->|publica, aprueba, entrega, recibe devoluciones, mantenimiento| RC
    Coo([Coordinador]) -->|gestiona reparaciones, supervisa panel| RC
    RC[ReCircula Campus<br/>MVP web]
    RC -. contrato JSON hipotético .-> EV[EventoVivo<br/>Proyecto 4, otro equipo]
    GH[GitHub: repositorio, Projects, Actions] --- RC
```

### 3.2 Arquitectura en capas (monolito simple)

```mermaid
flowchart TB
    subgraph Navegador
      UI[index.html + app.js + styles.css<br/>sin dependencias, accesible]
    end
    subgraph "Servidor Python (uvicorn)"
      API[app/api.py<br/>rutas REST, traducción de errores a HTTP]
      SRV[app/servicios.py<br/>casos de uso, permisos, lista de espera, transacciones]
      DOM[app/dominio.py<br/>entidades, estados, reglas RN-01..03 puras]
      REP[app/repositorio.py<br/>SQLite, BEGIN IMMEDIATE + candado]
    end
    DB[(recircula.db<br/>datos sintéticos)]
    UI -- JSON / HTTP + X-Usuario-Id --> API --> SRV --> DOM
    SRV --> REP --> DB
```

**Decisiones de diseño (diseño simple de XP)**
- **Monolito en capas, sin microservicios.** El problema y el tamaño del equipo no justifican más piezas.
- **El dominio no depende de nada.** Las reglas críticas se prueban en milisegundos, sin base de datos (TDD).
- **SQLite de la biblioteca estándar.** Sin ORM ni servicios pagos; la concurrencia se resuelve con `BEGIN IMMEDIATE` y un candado.
- **Identificación simulada con `X-Usuario-Id`.** Es suficiente para demostrar el control de acceso con identidades ficticias. En producción se reemplazaría por el SSO institucional.
- **Interfaz sin framework.** Es una sola página que no requiere un paso de compilación, y la CI es más simple.
