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
