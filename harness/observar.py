#!/usr/bin/env python3
"""Observa un cargado de GIMP en el TIEMPO: memoria y CPU de toda la familia.

DOS ARREGLOS sobre la primera version, ambos errores de medicion mios:

1. Lanzaba un PowerShell NUEVO por muestra. Cada lanzamiento cuesta ~13 s, asi
   que la "curva cada 400 ms" era en realidad UN punto por corrida. Ahora se
   lanza UN solo PowerShell que emite en bucle y se lee su salida.

2. Se medira con la maquina EN REPOSO. La primera verificacion corrio con el
   barrido de 3 trabajadores encima, que es justo la condicion que fabrica
   cuelgues falsos. Verificar bajo contencion no vale para nada.

Un dialogo modal da memoria PLANA. Una reserva guiada por la entrada da RAMPA.
Esa es la diferencia que una sola muestra no puede ver.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config

import os, subprocess, sys, threading, time
import gimp_caza as gc

BUCLE = (
    "while($true){"
    " $p = Get-Process gimp-console-3.2,file-*,script-fu* -ErrorAction SilentlyContinue;"
    " $m = ($p | Measure-Object -Property WorkingSet64 -Sum).Sum;"
    " $c = ($p | Measure-Object -Property CPU -Sum).Sum;"
    " Write-Output \"$([math]::Round($m/1MB,1))|$c|$($p.Count)\";"
    " Start-Sleep -Milliseconds 350 }"
)


def observar(ruta, timeout=70):
    ps = subprocess.Popen(["powershell", "-NoProfile", "-Command", BUCLE],
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          text=True, creationflags=subprocess.CREATE_NO_WINDOW)
    curva = []
    t0 = time.time()

    def leer():
        for l in ps.stdout:
            p = l.strip().split("|")
            if len(p) == 3:
                try:
                    curva.append((round(time.time() - t0, 1), float(p[0] or 0),
                                  float((p[1] or "0").replace(",", ".")), int(p[2] or 0)))
                except ValueError:
                    pass

    h = threading.Thread(target=leer, daemon=True)
    h.start()
    time.sleep(1.2)                      # linea base antes de lanzar nada
    base = curva[-1][1] if curva else 0
    salida = gc.cargar(ruta, timeout=timeout, slot=5)
    dt = time.time() - t0
    time.sleep(0.6)
    ps.kill()
    return salida, dt, curva, base


def informe(et, ruta, timeout=70):
    s, dt, c, base = observar(ruta, timeout)
    if not c:
        print("  %-24s SIN MUESTRAS (el observador fallo)" % et); return None
    pico = max(m for _, m, _, _ in c)
    cpu = max(x for _, _, x, _ in c) - min(x for _, _, x, _ in c)
    estado = "TIMEOUT" if "@@TIMEOUT" in s else ("CRASH" if "Access violation" in s else "termino")
    print("  %-24s %-8s %5.1fs  %d muestras  base %.0f -> pico %.0f MB  (+%.0f)  CPU %.2fs"
          % (et, estado, dt, len(c), base, pico, pico - base, cpu))
    paso = max(1, len(c) // 10)
    print("       %s" % "  ".join("%.0fs:%.0f" % (t, m) for t, m, _, _ in c[::paso][:10]))
    return estado, pico, base


if __name__ == "__main__":
    # uso: python observar.py <fichero_sano> <fichero_sospechoso>
    if len(sys.argv) < 3:
        print("uso: observar.py <sano> <sospechoso>")
        raise SystemExit(1)
    SEM, MUT = sys.argv[1], sys.argv[2]
    print("\n  maquina en reposo, control e hipotesis INTERCALADOS\n")
    for i in range(3):
        informe("control sano #%d" % (i + 1), SEM)
        informe("mutante ras #%d" % (i + 1), MUT)
