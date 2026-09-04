#!/usr/bin/env python3
"""Guardia: se niega a medir si la maquina no esta en reposo.

POR QUE ES UNA GUARDIA Y NO UNA NOTA MENTAL: ya paso dos veces esta sesion. El
comando de matar fallo en silencio, la salida decia 'gimp=3', lo lei, y medi
igual. El censo entero dio 'correcto' para dos cargadores que media hora
antes habian reservado 7,4 GB cada uno.

Un instrumento que mide la memoria de la FAMILIA de procesos no puede fiarse de
que el operador se acuerde de limpiar: restos de otra campana inflan el control
y hacen que un cargador defectuoso parezca sano. Lo comprueba el instrumento.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config

import subprocess as sp

CNW = getattr(sp, "CREATE_NO_WINDOW", 0)
_PS_N = ("@(Get-Process gimp-console-3.2,script-fu*,file-*,cdb "
         "-ErrorAction SilentlyContinue).Count")
_PS_M = ("(Get-Process gimp-console-3.2,file-*,script-fu* -ErrorAction SilentlyContinue |"
         " Measure-Object -Property WorkingSet64 -Sum).Sum")


def _ps(cmd):
    r = sp.run(["powershell", "-NoProfile", "-Command", cmd],
               capture_output=True, text=True, timeout=40, creationflags=CNW)
    return (r.stdout or "").strip()


def estado():
    try:
        n = int(_ps(_PS_N) or 0)
    except ValueError:
        n = -1
    try:
        m = float(_ps(_PS_M) or 0) / 1048576
    except ValueError:
        m = 0.0
    return n, m


def exigir(max_mb=60):
    n, m = estado()
    if n or m > max_mb:
        raise SystemExit(
            "  ABORTADO: la maquina no esta en reposo (%d procesos, %.0f MB).\n"
            "  Medir con restos de otra campana infla el control y hace que un\n"
            "  cargador defectuoso parezca correcto. Limpiar y repetir." % (n, m))
    print("  reposo comprobado: 0 procesos, %.0f MB\n" % m)
