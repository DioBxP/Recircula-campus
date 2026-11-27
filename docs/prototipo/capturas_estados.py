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
        await como(pg, "Fernando Ríos · Estudiante")
        await pg.click("a[data-vista=solicitudes]")
        await pg.locator("#solicitudes").screenshot(path=f"{carpeta}/estado-vacio.png")

        # Recorrido principal: Carla pide la Casio desde el catálogo -> confirmación
        await como(pg, "Carla Mena · Estudiante")
        await pg.click("a[data-vista=catalogo]")
        await pg.get_by_role("button", name="Solicitar Calculadora Casio fx-991").click()
        await pg.fill("#dlg-ini", d(2))
        await pg.fill("#dlg-fin", d(3))
        await pg.locator("#dlg-solicitar").screenshot(path=f"{carpeta}/dialogo-solicitud.png")
        informe.append("Resumen previo: " + await pg.locator("#dlg-solicitar-resumen").inner_text())
        await pg.click("#dlg-solicitar-enviar")
        await pg.wait_for_timeout(800)
        await pg.locator("#estado").screenshot(path=f"{carpeta}/estado-confirmacion.png")
        aviso = await pg.locator("#estado .mensaje").inner_text()
        informe.append("Confirmación: " + aviso.replace("×", "").strip())

        # Estado de error: fechas invertidas (el diálogo lo indica antes de enviar)
        await pg.click("a[data-vista=catalogo]")
        await pg.get_by_role("button", name="Solicitar Calculadora gráfica TI-84").click()
        await pg.fill("#dlg-ini", d(5))
        await pg.fill("#dlg-fin", d(3))
        await pg.click("#dlg-solicitar-enviar")
        await pg.wait_for_timeout(800)
        await pg.locator("#dlg-solicitar").screenshot(path=f"{carpeta}/estado-error.png")
        rol = await pg.locator("#dlg-solicitar-error").get_attribute("role")
        error = await pg.locator("#dlg-solicitar-error").inner_text()
        informe.append(f"Error (role={rol}): {error}")
        await pg.keyboard.press("Escape")

        # Escenario alternativo: Ana aprueba a Diego y Carla queda en espera
        await como(pg, "Ana Torres · Propietario/a")
        await pg.click("a[data-vista=solicitudes]")
        await pg.click("button[aria-label='Aprobar solicitud 5']")
        await pg.wait_for_timeout(800)
        await como(pg, "Carla Mena · Estudiante")
        await pg.click("a[data-vista=solicitudes]")
        tarjeta = pg.locator("article.solicitud", has_text="En lista de espera").first
        await tarjeta.screenshot(path=f"{carpeta}/escenario-alternativo-espera.png")
        informe.append("Alternativo: " + (await tarjeta.inner_text()).replace("\n", " | "))

        # Estado de carga: se retrasan las respuestas de la API 1,5 s
        async def lenta(route):
            await asyncio.sleep(1.5)
            await route.continue_()
        await pg.route("**/api/**", lenta)
        await pg.click("a[data-vista=catalogo]")
        await pg.select_option("#usuario-actual", label="Diego Vera · Estudiante")
        await pg.wait_for_timeout(600)
        ocupado = await pg.get_attribute("#contenido", "aria-busy")
        recorte = {"x": 0, "y": 0, "width": 1280, "height": 760}
        await pg.screenshot(path=f"{carpeta}/estado-carga.png", clip=recorte)
        informe.append(f"Carga: aria-busy={ocupado}; texto visible: "
                       + (await pg.locator("#lista-recursos").inner_text()).strip())
        await pg.wait_for_timeout(4000)  # deja terminar las respuestas retrasadas
        await pg.unroute("**/api/**")

        # Vistas principales de la interfaz (versión 2)
        vistas = [("Carla Mena · Estudiante", "inicio"), ("Carla Mena · Estudiante", "catalogo"),
                  ("Ana Torres · Propietario/a", "solicitudes"),
                  ("Coordinación ReCircula · Coordinación", "reparaciones"),
                  ("Coordinación ReCircula · Coordinación", "panel")]
        for quien, vista in vistas:
            await como(pg, quien)
            await pg.click(f"a[data-vista={vista}]")
            await pg.evaluate("document.querySelector('#estado').replaceChildren()")
            await pg.wait_for_timeout(300)
            await pg.screenshot(path=f"{carpeta}/interfaz-{vista}.png", full_page=True)
        await nav.close()
    with open(f"{carpeta}/informe-estados-y-teclado.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(informe) + "\n")
    print("\n".join(informe))


if __name__ == "__main__":
    asyncio.run(principal(sys.argv[1]))
