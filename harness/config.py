#!/usr/bin/env python3
"""Rutas de la maquina, por variable de entorno.

Nada de rutas absolutas dentro del codigo: el arnes tiene que correr en la
maquina de otro sin editar ficheros.

    PARSERCHECK_ROOT    carpeta de trabajo (semillas, temporales, hallazgos)
    PARSERCHECK_CDB     ruta a cdb.exe   (Debugging Tools for Windows)
    PARSERCHECK_GFLAGS  ruta a gflags.exe
    PARSERCHECK_TARGET  ejecutable a auditar
"""
import os

RAIZ = os.environ.get(
    "PARSERCHECK_ROOT",
    os.path.join(os.path.expanduser("~"), "parsercheck"))

_KITS = r"C:\Program Files (x86)\Windows Kits\10\Debuggers\x64"
CDB = os.environ.get("PARSERCHECK_CDB", os.path.join(_KITS, "cdb.exe"))
GFLAGS = os.environ.get("PARSERCHECK_GFLAGS", os.path.join(_KITS, "gflags.exe"))
OBJETIVO = os.environ.get("PARSERCHECK_TARGET", "")

WORK = os.path.join(RAIZ, "work")
HALLAZGOS = os.path.join(RAIZ, "findings")
SEMILLAS = os.path.join(RAIZ, "semillas")

for _d in (RAIZ, WORK, HALLAZGOS, SEMILLAS):
    os.makedirs(_d, exist_ok=True)


def comprobar():
    """Avisa de lo que falta antes de que una campana entera no mida nada."""
    faltan = []
    if not os.path.exists(CDB):
        faltan.append("cdb.exe no encontrado en %s (PARSERCHECK_CDB)" % CDB)
    if OBJETIVO and not os.path.exists(OBJETIVO):
        faltan.append("el objetivo %s no existe (PARSERCHECK_TARGET)" % OBJETIVO)
    return faltan


if __name__ == "__main__":
    print("  RAIZ     %s" % RAIZ)
    print("  CDB      %s  %s" % (CDB, "ok" if os.path.exists(CDB) else "NO EXISTE"))
    print("  GFLAGS   %s  %s" % (GFLAGS, "ok" if os.path.exists(GFLAGS) else "NO EXISTE"))
    print("  OBJETIVO %s" % (OBJETIVO or "(sin definir)"))
    for f in comprobar():
        print("  AVISO: %s" % f)
