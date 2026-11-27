"""Prueba piloto SIMULADA: la ejecuta la IA con un navegador automatizado; NO es un participante.

Recorre las tareas T1–T3 del guion y guarda capturas. Con la app corriendo en el puerto 8765:

    python docs/lean-startup/piloto_simulado.py docs/lean-startup/capturas antes

Requiere `playwright` y un Chrome local; no forma parte de las dependencias del proyecto.
"""
import asyncio
import datetime
import sys

from playwright.async_api import async_playwright

URL = "http://localhost:8765/"
CARLA = "Carla Mena (estudiante) · Solicitante"
ANA = "Ana Torres (propietaria) · Propietario"


async def como(pagina, etiqueta: str) -> None:
    await pagina.select_option("#usuario-actual", label=etiqueta)
    await pagina.wait_for_timeout(700)


async def principal(carpeta: str, prefijo: str) -> None:
    hoy = datetime.date.today()
    inicio = (hoy + datetime.timedelta(days=2)).isoformat()
    fin = (hoy + datetime.timedelta(days=3)).isoformat()

    async def captura(selector: str, nombre: str) -> None:
        await pg.locator(selector).screenshot(path=f"{carpeta}/{prefijo}-{nombre}.png")

    async with async_playwright() as p:
        navegador = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        pg = await navegador.new_page(viewport={"width": 1280, "height": 900})
        await pg.goto(URL)
        await pg.wait_for_timeout(1000)

        # T1 (Carla): solicitar la Casio (recurso 1)
        await como(pg, CARLA)
        await pg.fill("#r1-ini", inicio)
        await pg.fill("#r1-fin", fin)
        await pg.click("form[aria-label='Solicitar Calculadora Casio fx-991'] button")
        await pg.wait_for_timeout(800)
        print("T1:", await pg.locator("#estado").inner_text())
        await captura("article:has(h3:text('Calculadora Casio fx-991'))", "t1-tarjeta")
        await captura("#estado", "t1-mensaje")

        # Paso del facilitador (Ana): aprobar la solicitud de Diego (#5)
        await como(pg, ANA)
        await pg.click("button[aria-label='Aprobar solicitud 5']")
        await pg.wait_for_timeout(800)

        # T2 (Carla): interpretar su solicitud en espera
        await como(pg, CARLA)
        fila = pg.locator("#tabla-solicitudes tr:has(td:text-is('7'))")
        print("T2:", (await fila.inner_text()).replace("\n", " | "))
        await captura("#solicitudes", "t2-solicitudes")
        await fila.screenshot(path=f"{carpeta}/{prefijo}-t2-fila.png")

        # T3 (Ana): entregar y registrar la devolución de #5
        await como(pg, ANA)
        await pg.click("button[aria-label='Entregar solicitud 5']")
        await pg.wait_for_timeout(700)
        await pg.click("button[aria-label='Registrar devolución solicitud 5']")
        await pg.wait_for_timeout(800)
        print("T3:", await pg.locator("#estado").inner_text())
        await captura("#estado", "t3-mensaje")
        await captura("#solicitudes", "t3-solicitudes")
        await navegador.close()


if __name__ == "__main__":
    asyncio.run(principal(sys.argv[1], sys.argv[2]))
