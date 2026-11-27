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

## 4. Arquitectura C4

Estilo de colores C4 (personas azul oscuro, sistema azul, contenedores azul medio, componentes azul claro, externos gris).

### 4.1 Nivel 1 · Contexto

```mermaid
flowchart TB
  classDef persona fill:#08427b,stroke:#052e56,color:#fff
  classDef sistema fill:#1168bd,stroke:#0b4884,color:#fff
  classDef externo fill:#999999,stroke:#6b6b6b,color:#fff
  sol["<b>Solicitante</b><br/>[Persona]<br/>Estudiante que necesita<br/>un recurso por pocos días"]:::persona
  pro["<b>Propietario</b><br/>[Persona]<br/>Estudiante, docente o<br/>laboratorio que presta"]:::persona
  coo["<b>Coordinador</b><br/>[Persona]<br/>Gestiona reparaciones<br/>y supervisa el programa"]:::persona
  rc["<b>ReCircula Campus</b><br/>[Sistema de software]<br/>Préstamo, lista de espera y<br/>reparación de tecnología"]:::sistema
  ev["<b>EventoVivo</b><br/>[Sistema externo · Proyecto 4]<br/>Reserva kits para talleres"]:::externo
  gh["<b>GitHub</b><br/>[Sistema externo]<br/>Repositorio, tablero Kanban y CI"]:::externo
  sol -- "Busca, solicita, cancela,<br/>reporta averías [HTTPS]" --> rc
  pro -- "Publica, aprueba, entrega,<br/>registra devoluciones [HTTPS]" --> rc
  coo -- "Gestiona órdenes,<br/>ve el panel [HTTPS]" --> rc
  ev -. "Consulta disponibilidad y reserva<br/>[JSON/HTTPS, contrato hipotético]" .-> rc
  gh -. "Ejecuta pruebas en<br/>cada cambio [Actions]" .-> rc
```

### 4.2 Nivel 2 · Contenedores

```mermaid
flowchart LR
  classDef persona fill:#08427b,stroke:#052e56,color:#fff
  classDef contenedor fill:#438dd5,stroke:#2e6295,color:#fff
  u["<b>Usuario</b><br/>[Persona]<br/>Solicitante, propietario<br/>o coordinador"]:::persona
  subgraph rc["ReCircula Campus [Sistema de software]"]
    spa["<b>Interfaz web</b><br/>[Contenedor: HTML, CSS, JS]<br/>Catálogo, solicitudes,<br/>reparaciones y panel"]:::contenedor
    api["<b>API ReCircula</b><br/>[Contenedor: Python, FastAPI]<br/>Reglas de negocio,<br/>permisos y REST"]:::contenedor
    db[("<b>Base de datos</b><br/>[Contenedor: SQLite]<br/>Usuarios, recursos,<br/>solicitudes, órdenes")]:::contenedor
  end
  u -- "Usa [navegador]" --> spa
  spa -- "Llama<br/>[JSON/HTTP + X-Usuario-Id]" --> api
  api -- "Lee y escribe<br/>[sqlite3, BEGIN IMMEDIATE]" --> db
```

### 4.3 Nivel 3 · Componentes de la API

```mermaid
flowchart LR
  classDef contenedor fill:#438dd5,stroke:#2e6295,color:#fff
  classDef componente fill:#85bbf0,stroke:#5d82a8,color:#000
  spa["<b>Interfaz web</b><br/>[Contenedor]"]:::contenedor
  db[("<b>Base de datos</b><br/>[Contenedor: SQLite]")]:::contenedor
  subgraph api["API ReCircula [Contenedor]"]
    direction LR
    rutas["<b>Rutas y errores</b><br/>[Componente: app/api.py]<br/>Endpoints REST; errores de<br/>dominio → 400/403/404/409"]:::componente
    srv["<b>Casos de uso</b><br/>[Componente: app/servicios.py]<br/>Permisos, conflictos, lista de<br/>espera, reparaciones, panel"]:::componente
    dom["<b>Dominio</b><br/>[Componente: app/dominio.py]<br/>Entidades, estados y<br/>reglas RN-01 a RN-04"]:::componente
    repo["<b>Repositorio</b><br/>[Componente: app/repositorio.py]<br/>Persistencia y transacciones<br/>serializadas"]:::componente
  end
  spa -- "JSON/HTTP" --> rutas
  rutas -- "Invoca" --> srv
  srv -- "Aplica reglas" --> dom
  srv -- "Lee y guarda" --> repo
  repo -- "SQL" --> db
```

### 4.4 Nivel 4 · Vista de código focalizada (aprobar una solicitud)

```mermaid
classDiagram
  direction LR
  class ServicioReCircula {
    +aprobar(usuario_id, solicitud_id) Solicitud
    -_exigir_gestor(usuario, recurso)
    -_promover_lista_espera(recurso_id) list
  }
  class Repositorio {
    +transaccion() contexto
    +solicitudes_de_recurso(id) list
    +guardar_solicitud(s)
  }
  class Solicitud {
    +periodo : Periodo
    +estado : EstadoSolicitud
    +exigir_transicion(accion)
    +aprobar()
    +poner_en_espera()
    +ocupa_calendario() bool
  }
  class Recurso {
    +estado : EstadoRecurso
    +validar_prestable()
  }
  class Periodo {
    +inicio : date
    +fin : date
    +se_superpone(otro) bool
  }
  ServicioReCircula --> Repositorio : transaccion() serializa
  ServicioReCircula ..> Solicitud : exigir_transicion, aprobar
  ServicioReCircula ..> Recurso : validar_prestable (RN-02)
  Solicitud *-- Periodo : RN-01 se_superpone
```

Orden de validación en `ServicioReCircula.aprobar`: permiso → estado de la solicitud → RN-02 (recurso disponible) → RN-01 (sin conflicto) → aprobar → pasar las pendientes superpuestas a EN_ESPERA, todo dentro de `Repositorio.transaccion()`.

Decisión de arquitectura: ver [`docs/adr/0001-concurrencia-sqlite.md`](adr/0001-concurrencia-sqlite.md).

## 5. Proceso BPMN

Archivo editable: [`docs/modelos/proceso-prestamo.bpmn`](modelos/proceso-prestamo.bpmn) (BPMN 2.0; abrir en https://demo.bpmn.io o Camunda Modeler). Imagen: `docs/diagramas/08-bpmn-prestamo.png`.

## Historial de versiones de los modelos

| Versión | Fecha | Cambio |
|---|---|---|
| v1 | 25-nov-2026 | Dominio, estados de solicitud/recurso/orden, secuencia de aprobación, contexto y capas |
| v2 | 25-nov-2026 | CR-01: estado `EN_MANTENIMIENTO` en el recurso (antes/después en `docs/diagramas/13-estados-recurso-antes.png` y `03-estados-recurso.png`) |
| v3 | 27-nov-2026 | C4 completo (contexto, contenedores, componentes, código), BPMN del préstamo, ADR-0001 |
