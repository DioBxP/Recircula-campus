"""RNF-01 accesibilidad básica: comprobaciones automáticas sobre la interfaz estática.

No reemplaza una revisión manual (teclado y lector de pantalla), documentada en docs/.
"""
from html.parser import HTMLParser
from pathlib import Path

ESTATICOS = Path(__file__).resolve().parents[2] / "app" / "static"


class Analizador(HTMLParser):
    def __init__(self):
        super().__init__()
        self.html_lang = None
        self.controles: list[str | None] = []
        self.labels_for: set[str] = set()
        self.ids: list[str] = []
        self.aria_live = False
        self.salto = False
        self.encabezados: list[str] = []
        self.imagenes_sin_alt = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "html":
            self.html_lang = a.get("lang")
        if tag in ("input", "select", "textarea"):
            self.controles.append(a.get("id"))
        if tag == "label" and a.get("for"):
            self.labels_for.add(a["for"])
        if a.get("aria-live"):
            self.aria_live = True
        if tag == "a" and a.get("href") == "#contenido":
            self.salto = True
        if tag in ("h1", "h2", "h3"):
            self.encabezados.append(tag)
        if tag == "img" and "alt" not in a:
            self.imagenes_sin_alt += 1


def analizar() -> Analizador:
    p = Analizador()
    p.feed((ESTATICOS / "index.html").read_text(encoding="utf-8"))
    return p


def test_idioma_declarado():
    assert analizar().html_lang == "es"


def test_todo_control_tiene_etiqueta_asociada():
    p = analizar()
    sin_etiqueta = [c for c in p.controles if c is None or c not in p.labels_for]
    assert sin_etiqueta == []


def test_ids_unicos():
    ids = analizar().ids
    assert len(ids) == len(set(ids))


def test_mensajes_se_anuncian_a_lectores_de_pantalla():
    assert analizar().aria_live


def test_enlace_para_saltar_al_contenido():
    assert analizar().salto


def test_un_solo_h1_y_jerarquia_inicia_en_h1():
    enc = analizar().encabezados
    assert enc[0] == "h1" and enc.count("h1") == 1


def test_imagenes_con_texto_alternativo():
    assert analizar().imagenes_sin_alt == 0


def test_script_no_inyecta_html():
    """Seguridad/robustez: el texto de usuarios se inserta con textContent, no innerHTML."""
    js = (ESTATICOS / "app.js").read_text(encoding="utf-8")
    assert ".innerHTML" not in js and "insertAdjacentHTML(" not in js


def test_foco_visible_definido():
    css = (ESTATICOS / "styles.css").read_text(encoding="utf-8")
    assert ":focus-visible" in css


# --- Contraste de color (WCAG 2.x, texto normal: mínimo 4,5:1) ---------------------

def _variables_css() -> dict[str, str]:
    import re

    css = (ESTATICOS / "styles.css").read_text(encoding="utf-8")
    raiz = css[css.index(":root"):css.index("}", css.index(":root"))]
    return dict(re.findall(r"--([\w-]+):\s*(#[0-9a-fA-F]{6})", raiz))


def _luminancia(hexa: str) -> float:
    canales = [int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lineal = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in canales]
    return 0.2126 * lineal[0] + 0.7152 * lineal[1] + 0.0722 * lineal[2]


def contraste(a: str, b: str) -> float:
    la, lb = sorted((_luminancia(a), _luminancia(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


PARES_DE_TEXTO = [
    ("texto", "fondo"), ("texto", "superficie"), ("texto-suave", "fondo"),
    ("texto-suave", "superficie"), ("error-texto", "error-fondo"), ("ok-texto", "ok-fondo"),
    ("primario", "superficie"),          # botones secundarios y enlaces
    ("primario", "primario-suave"),      # insignia de rol y «Es tu recurso»
    ("texto-suave", "superficie-2"),     # datos de disponibilidad
    ("aviso-texto", "aviso-fondo"), ("info-texto", "info-fondo"),    # insignias de estado
    ("activo-texto", "activo-fondo"), ("neutro-texto", "neutro-fondo"),
]


def test_contraste_de_texto_cumple_wcag_aa():
    v = _variables_css()
    resultados = {f"{t}/{f}": round(contraste(v[t], v[f]), 2) for t, f in PARES_DE_TEXTO}
    resultados["blanco/primario"] = round(contraste("#ffffff", v["primario"]), 2)
    resultados["blanco/primario-oscuro"] = round(contraste("#ffffff", v["primario-oscuro"]), 2)
    insuficientes = {k: r for k, r in resultados.items() if r < 4.5}
    assert insuficientes == {}, f"Contraste insuficiente: {insuficientes}"


def test_estado_de_carga_se_anuncia():
    js = (ESTATICOS / "app.js").read_text(encoding="utf-8")
    assert 'setAttribute("aria-busy", "true")' in js and "Cargando" in js


def test_dialogos_tienen_titulo_accesible():
    """Los formularios emergentes usan <dialog> nativo (foco atrapado, Esc) con título asociado."""
    html = (ESTATICOS / "index.html").read_text(encoding="utf-8")
    import re

    dialogos = re.findall(r"<dialog[^>]*>", html)
    assert dialogos and all("aria-labelledby=" in d for d in dialogos)


def test_no_se_usan_ventanas_prompt_ni_alert():
    """Los textos se piden en diálogos con etiqueta, no con prompt()/alert() del navegador."""
    js = (ESTATICOS / "app.js").read_text(encoding="utf-8")
    assert "prompt(" not in js and "alert(" not in js and "confirm(" not in js


def test_pestana_activa_se_marca_para_lectores():
    js = (ESTATICOS / "app.js").read_text(encoding="utf-8")
    assert 'setAttribute("aria-current", "page")' in js
