"""Capturas de los estados del prototipo y recorrido con teclado (evidencia del portafolio U4).

Uso (con la app corriendo en el puerto 8767 y una base recién creada):
    RECIRCULA_DB=/tmp/estados.db PORT=8767 python -m app &
    python docs/prototipo/capturas_estados.py docs/prototipo/capturas
Requiere playwright y Chrome; no forma parte de las dependencias del proyecto.
"""
import asyncio
import datetime
import sys

from playwright.async_api import async_playwright

URL = "http://localhost:8767/"


async def como(pg, etiqueta):
    await pg.select_option("#usuario-actual", label=etiqueta)
    await pg.wait_for_timeout(700)


async def principal(carpeta: str) -> None:
    hoy = datetime.date.today()
    d = lambda n: (hoy + datetime.timedelta(days=n)).isoformat()  # noqa: E731
    informe = []
    async with async_playwright() as p:
        nav = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        pg = await nav.new_page(viewport={"width": 1280, "height": 900}, device_scale_factor=1.5)
        await pg.goto(URL)
        await pg.wait_for_timeout(1000)

        # Navegación con teclado: orden de foco y foco visible
        informe.append("Recorrido con Tab desde el inicio de la página:")
        for i in range(1, 13):
            await pg.keyboard.press("Tab")
            datos = await pg.evaluate("""() => { const e = document.activeElement;
                const st = getComputedStyle(e);
                const etiqueta = e.labels && e.labels.length ? e.labels[0].innerText
                  : (e.getAttribute('aria-label') || e.innerText || e.value || '').trim();
                return [e.tagName.toLowerCase(), etiqueta.slice(0, 40),
                        st.outlineStyle, st.outlineWidth]; }""")
            informe.append(f"  {i:2}. <{datos[0]}> {datos[1]!r} · foco: {datos[2]} {datos[3]}")
        await pg.keyboard.press("Escape")

        # Estado vacío: usuario nuevo sin solicitudes
        await como(pg, "Fernando Ríos (estudiante nuevo) · Solicitante")
        await pg.locator("#solicitudes").screenshot(path=f"{carpeta}/estado-vacio.png")

        # Recorrido principal: Carla pide la Casio -> confirmación
        await como(pg, "Carla Mena (estudiante) · Solicitante")
        await pg.fill("#r1-ini", d(2))
        await pg.fill("#r1-fin", d(3))
        await pg.click("form[aria-label='Solicitar Calculadora Casio fx-991'] button")
        await pg.wait_for_timeout(800)
        await pg.locator("#estado").screenshot(path=f"{carpeta}/estado-confirmacion.png")
        informe.append("Confirmación: " + await pg.locator("#estado").inner_text())

        # Estado de error: fechas invertidas
        await pg.fill("#r2-ini", d(5))
        await pg.fill("#r2-fin", d(3))
        await pg.click("form[aria-label='Solicitar Calculadora gráfica TI-84'] button")
        await pg.wait_for_timeout(800)
        await pg.locator("#estado").screenshot(path=f"{carpeta}/estado-error.png")
        rol = await pg.locator("#estado .mensaje").get_attribute("role")
        informe.append(f"Error (role={rol}): " + await pg.locator("#estado").inner_text())

        # Escenario alternativo: Ana aprueba a Diego y Carla queda en espera
        await como(pg, "Ana Torres (propietaria) · Propietario")
        await pg.click("button[aria-label='Aprobar solicitud 5']")
        await pg.wait_for_timeout(800)
        await como(pg, "Carla Mena (estudiante) · Solicitante")
        fila = pg.locator("#tabla-solicitudes tr", has_text="EN ESPERA").first
        await fila.screenshot(path=f"{carpeta}/escenario-alternativo-espera.png")
        informe.append("Alternativo: " + (await fila.inner_text()).replace("\n", " | "))

        # Estado de carga: se retrasan las respuestas de la API 1,5 s
        async def lenta(route):
            await asyncio.sleep(1.5)
            await route.continue_()
        await pg.route("**/api/**", lenta)
        await pg.select_option("#usuario-actual", label="Diego Vera (estudiante) · Solicitante")
        await pg.wait_for_timeout(600)
        ocupado = await pg.get_attribute("#contenido", "aria-busy")
        recorte = {"x": 0, "y": 150, "width": 1280, "height": 420}
        await pg.screenshot(path=f"{carpeta}/estado-carga.png", clip=recorte)
        informe.append(f"Carga: aria-busy={ocupado}; texto visible: "
                       + (await pg.locator("#lista-recursos").inner_text()).strip())
        await pg.unroute("**/api/**")
        await nav.close()
    with open(f"{carpeta}/informe-estados-y-teclado.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(informe) + "\n")
    print("\n".join(informe))


if __name__ == "__main__":
    asyncio.run(principal(sys.argv[1]))
