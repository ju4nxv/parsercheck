#!/usr/bin/env python3
"""Regenera las semillas con ancho y alto DISTINTOS y poco frecuentes.

POR QUE: todas eran 32x32. Con eso el localizador no puede distinguir el campo
de ancho del de alto -- son el mismo numero -- y ademas 32 es 0x20, que sale por
casualidad en cualquier cabecera. Un barrido guiado por esa localizacion tocaria
campos equivocados y el resultado no querria decir nada.

37 x 53: primos, impares, y ninguno aparece por accidente en una cabecera.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config

import os, subprocess, sys
import gimp_caza as gc

W, H = 37, 53
DEST = os.path.join(config.RAIZ, "semillas")
os.makedirs(DEST, exist_ok=True)
EXTS = ["dds", "tga", "sgi", "fli", "icns", "fits", "tif", "pcx", "dpx", "hdr",
        "im", "bmp", "png", "xwd", "cel", "psd", "gif", "pnm", "xbm", "raw"]


def guion():
    partes = ['(let* ((img (car (gimp-image-new %d %d RGB)))' % (W, H),
              '       (lyr (car (gimp-layer-new img "L" %d %d RGB-IMAGE 100 LAYER-MODE-NORMAL))))' % (W, H),
              '  (gimp-image-insert-layer img lyr 0 0)',
              '  (gimp-context-set-foreground (list 200 90 40))',
              '  (gimp-drawable-edit-fill lyr FILL-FOREGROUND)']
    for e in EXTS:
        ruta = os.path.join(DEST, "semilla." + e).replace("\\", "/")
        partes.append('  (catch #t (gimp-file-save RUN-NONINTERACTIVE img "%s"))' % ruta)
    partes.append('  (gimp-image-delete img))')
    return "\n".join(partes)


def main():
    g = guion()
    r = subprocess.run([gc.GIMP, "-i", "-d", "-f", "--quit",
                        "--batch-interpreter", "plug-in-script-fu-eval", "-b", g],
                       capture_output=True, text=True, errors="replace", timeout=300,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    hechas = sorted(os.listdir(DEST)) if os.path.isdir(DEST) else []
    print("  generadas %d/%d en %s" % (len(hechas), len(EXTS), DEST))
    print("  " + ", ".join("%s(%dB)" % (f.split(".")[-1], os.path.getsize(os.path.join(DEST, f)))
                           for f in hechas))
    err = [l for l in ((r.stdout or "") + (r.stderr or "")).split("\n")
           if "rror" in l or "ailed" in l]
    if err:
        print("\n  avisos: %s" % " | ".join(x.strip()[:70] for x in err[:5]))


main()
