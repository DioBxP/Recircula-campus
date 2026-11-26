#!/usr/bin/env bash
# Crea las etiquetas y las historias del backlog como issues en GitHub.
# Uso:  bash scripts/crear_issues_github.sh <usuario-u-organizacion>/<repositorio>
# Requiere GitHub CLI autenticado (gh auth login). Luego agregue los issues al Project.
set -euo pipefail

REPO="${1:?Indique el repositorio, por ejemplo: miusuario/recircula-campus}"

etiqueta() { gh label create "$1" --repo "$REPO" --color "$2" --force >/dev/null; }
etiqueta "historia" "1f6b4a"
etiqueta "mvp" "0e8a16"
etiqueta "no-mvp" "cccccc"
etiqueta "cambio-requisito" "b54708"
etiqueta "bloqueada" "d73a4a"
etiqueta "dependencia-externa" "5319e7"

historia() {
  local titulo="$1" etiquetas="$2" cuerpo="$3"
  gh issue create --repo "$REPO" --title "$titulo" --label "$etiquetas" --body "$cuerpo" >/dev/null
  echo "✔ $titulo"
}

historia "HU-01 Publicar un recurso" "historia,mvp" "Como **propietario** quiero publicar un recurso con categoría y estado para que otros puedan pedirlo prestado.

**Criterios:** queda DISPONIBLE · solicitante recibe 403 · nombre obligatorio ≤ 80.
Ver docs/backlog.md"
historia "HU-02 Solicitar un préstamo con fechas" "historia,mvp" "Como **solicitante** quiero pedir un recurso indicando fechas para no tener que comprarlo.

**Criterios:** queda PENDIENTE si está libre · sin fechas pasadas/invertidas · máx. 30 días · no un recurso propio."
historia "HU-03 Aprobar o rechazar sin dobles reservas" "historia,mvp" "Como **propietario/coordinador** quiero aprobar o rechazar solicitudes para controlar a quién presto.

**Criterios (RN-01, RN-02):** nunca dos confirmadas superpuestas (incluso concurrentes) · superpuestas pasan a EN_ESPERA · averiado no se aprueba · solo gestor."
historia "HU-04 Lista de espera" "historia,mvp" "Como **solicitante** quiero quedar en lista de espera si el recurso está ocupado para obtenerlo cuando se libere.

**Criterios:** EN_ESPERA si choca · FIFO · promovida vuelve a PENDIENTE, nunca se aprueba sola."
historia "HU-05 Entrega y devolución" "historia,mvp" "Como **propietario** quiero registrar entrega y devolución para liberar el recurso.

**Criterios (RN-03):** solo se entrega lo APROBADA · devolución libera fechas · marca retraso."
historia "HU-06 Avería y orden de reparación" "historia,mvp" "Como **solicitante/coordinador** quiero reportar averías y seguir su reparación para reutilizar en lugar de desechar.

**Criterios:** AVERIADO + orden ABIERTA · historial de estados · REPARADA→DISPONIBLE · DESCARTADA→RETIRADO · solo coordinador."
historia "HU-07 Panel de circulación" "historia,mvp" "Como **coordinador** quiero ver préstamos completados, reparaciones y recursos reutilizados para evaluar el programa."
historia "HU-08 Filtrar catálogo por categoría y fechas" "historia,mvp" "Como **solicitante** quiero filtrar por categoría y ver disponibilidad en mis fechas."
historia "HU-09 Mantenimiento temporal sin perder solicitudes (CR-01)" "historia,mvp,cambio-requisito" "Como **propietario/coordinador** quiero retirar temporalmente un recurso por mantenimiento sin perder sus solicitudes.

Ver docs/cambio-requisito.md"
historia "HU-10 Cancelar una solicitud propia" "historia,mvp" "Como **solicitante** quiero cancelar mi solicitud; si estaba aprobada, se libera para la lista de espera."
historia "HU-11 Notificaciones por correo" "historia,no-mvp" "Como **solicitante** quiero recibir avisos de cambios de estado. (Could · fuera del MVP)"
historia "HU-12 Calificar estado al devolver" "historia,no-mvp" "Como **propietario** quiero calificar el estado del recurso al devolverlo. (Could · fuera del MVP)"

echo "Listo. Ahora agregue los issues al Project (Add item → #) y ubíquelos en sus columnas."
