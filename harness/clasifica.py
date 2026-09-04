#!/usr/bin/env python3
"""Clasificacion compartida de una corrida: crash, CUELGUE, o nada.

POR QUE EXISTE ESTE FICHERO: los barridos de hoy comprobaban solo
`"Access violation" in salida`. Pero gimp_caza.cargar() devuelve "@@TIMEOUT"
cuando el proceso agota el tiempo, y esa marca se estaba tirando en cada prueba.

Consecuencia medida: ~1.400 pruebas de GIMP corridas hoy eran CIEGAS a los
cuelgues. Un bucle infinito no es una violacion de acceso, asi que nadie lo vio.

UN CUELGUE NO ES UN HALLAZGO TODAVIA. Hay que separar dos cosas que se parecen:
  gira        consume CPU -> bucle sin salida. Eso si es defecto.
  quieto      no consume  -> dialogo modal en escritorio invisible, o espera de
              entrada. De IrfanView salieron 1.148 "cuelgues" que eran esto.
La diferencia se ve muestreando CPU, no mirando el reloj.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config

CUELGUE = "@@TIMEOUT"


def clase(salida, senales=("Access violation",)):
    """-> 'crash', 'cuelgue' o 'ok'."""
    if not salida:
        return "ok"
    if any(s.lower() in salida.lower() for s in senales):
        return "crash"
    if CUELGUE in salida:
        return "cuelgue"
    return "ok"


def verificar_cuelgue(ruta_fichero, gimp, timeout=70):
    """Repite bajo vigilancia de CPU. Devuelve (es_bucle, cpu_por_segundo, dict)."""
    import deteccion
    g = ('(gimp-file-load RUN-NONINTERACTIVE "%s" "x")'
         % ruta_fichero.replace("\\", "/"))
    v = deteccion.analizar([gimp, "-i", "-d", "-f", "--quit",
                            "--batch-interpreter", "plug-in-script-fu-eval", "-b", g],
                           timeout=timeout, vigilar="gimp-console-3.2.exe")
    cpu = float(v.get("cpu_por_segundo", 0) or 0)
    return (cpu > 0.5), cpu, v


# ---------------------------------------------------------------------------
# SENAL DE MEMORIA. Anadida despues de encontrar la reserva sin validar de
# Sun Raster: ~3.000 pruebas de ayer no la tenian, asi que un fichero de 256
# bytes que hace reservar 7,4 GB solo era visible si ADEMAS agotaba el tiempo.
# Un cargador que reserva de mas y luego termina habria pasado invisible.
#
# Se mide la familia entera (nucleo + plug-ins), porque quien reserva es el
# plug-in hijo, no el proceso que se lanza.
import subprocess as _sp

_PS_MEM = ("(Get-Process gimp-console-3.2,file-*,script-fu* -ErrorAction SilentlyContinue |"
           " Measure-Object -Property WorkingSet64 -Sum).Sum")


def memoria_familia():
    """MB residentes de GIMP y sus plug-ins. 0 si no hay ninguno."""
    try:
        r = _sp.run(["powershell", "-NoProfile", "-Command", _PS_MEM],
                    capture_output=True, text=True, timeout=25,
                    creationflags=getattr(_sp, "CREATE_NO_WINDOW", 0))
        return int((r.stdout or "0").strip() or 0) / 1048576
    except Exception:
        return 0.0


def clase_con_memoria(salida, pico_mb, base_mb=900, senales=("Access violation",)):
    """Como clase(), pero anade 'reserva' cuando la memoria se dispara.

    base_mb: lo que consume una carga sana en esta maquina, medido. El control
    sano de GIMP 3.2.4 aqui hace pico entre 570 y 1.050 MB, asi que el umbral se
    pone MUY por encima de ese ruido para no marcar variacion normal.
    """
    c = clase(salida, senales)
    if c != "ok":
        return c
    if pico_mb > base_mb * 2.5:
        return "reserva"
    return "ok"
