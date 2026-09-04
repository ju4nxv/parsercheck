#!/usr/bin/env python3
"""Arnes de IrfanView. Un solo proceso, y por eso aqui SI funciona Page Heap.

LA DIFERENCIA ESTRUCTURAL CON GIMP:
IrfanView carga sus 55 plug-ins como DLL DENTRO de i_view64.exe. Page Heap sobre
ese ejecutable cubre los 55 decodificadores. GIMP lanza cada plug-in como proceso
aparte, asi que el Page Heap del padre no cubre nada del decodificado.

INVOCACION: el fichero va PRIMERO. Poner /silent antes del nombre hace que
IrfanView no produzca salida alguna, y con eso se corrieron 24.000 pruebas que no
midieron nada.

DETECCION: cdb con Page Heap. Se distingue LECTURA de ESCRITURA por el primer
parametro de la excepcion, que es lo que decide el valor: una escritura fuera de
rango vale mucho mas que una lectura.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config

import os, re, subprocess, sys

RAIZ = config.RAIZ
EXE = os.path.join(RAIZ, "targets", "irfanview", "app", "i_view64.exe")
CDB = config.CDB
WORK = os.path.join(RAIZ, "work", "iv")
os.makedirs(WORK, exist_ok=True)

DE_MEMORIA = {"c0000005": "VIOLACION_ACCESO", "c00000fd": "DESBORDE_PILA",
              "c0000374": "MONTON_CORRUPTO", "c0000409": "COOKIE_PILA"}


def analizar(ruta, timeout=150, salida=None):
    """Corre IrfanView bajo cdb. Devuelve dict con clase, lectura/escritura, sitio."""
    # RUTA ABSOLUTA Y CON BARRAS DE WINDOWS, siempre. Con una ruta relativa o con
    # barras normales IrfanView no abre el fichero, no convierte, y el arnes lo
    # lee como "ok": una campana entera de ceros que no midio nada.
    ruta = os.path.abspath(ruta).replace("/", "\\")
    if salida is None:
        salida = os.path.join(WORK, "out.bmp")
    if os.path.exists(salida):
        try:
            os.remove(salida)
        except OSError:
            pass
    # SIN sxe ch. Rompe en la primera excepcion de handle invalido, y como la
    # lista de comandos sigue hasta q, MATA IrfanView antes de que convierta.
    # Sintoma: fichero de salida de 0 bytes en TODAS las entradas, PoC conocidos
    # incluidos. Es el mismo error que ya cometi con GIMP hace un rato.
    cmds = "sxe av; sxe sov; g; .lastevent; .exr -1; r rip,rsp; k 12; q"
    try:
        ent = dict(os.environ, _NT_SYMBOL_PATH="")   # sin bajar simbolos
        r = subprocess.run([CDB, "-g", "-G", "-c", cmds, EXE, ruta,
                            "/convert=" + salida, "/silent"],
                           capture_output=True, text=True, errors="replace",
                           timeout=timeout, env=ent,
                           creationflags=subprocess.CREATE_NO_WINDOW)
        o = (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired:
        return {"clase": "CUELGUE", "salida_existe": False}

    v = {"clase": "ok", "salida_existe": os.path.exists(salida),
         "bytes_salida": os.path.getsize(salida) if os.path.exists(salida) else 0}
    cods = [c for c in re.findall(r"ExceptionCode: ([0-9a-f]{8})", o) if c in DE_MEMORIA]
    if not cods:
        cods = [c for c in re.findall(r"code ([0-9a-f]{8})", o) if c in DE_MEMORIA]
    if not cods:
        return v
    v["clase"] = DE_MEMORIA[cods[0]]
    v["codigo"] = cods[0]
    # Parameter[0]: 0 = lectura, 1 = escritura, 8 = DEP. Es lo que decide el valor.
    m = re.search(r"Parameter\[0\]: 0{0,15}([0-9a-f]+)", o)
    if m:
        v["acceso"] = {"0": "LECTURA", "1": "ESCRITURA", "8": "EJECUCION"}.get(
            m.group(1).lstrip("0") or "0", m.group(1))
    m = re.search(r"Parameter\[1\]: ([0-9a-f`]+)", o)
    if m:
        v["direccion"] = m.group(1)
    ms = re.findall(r"\n([A-Za-z_0-9]+![^\s+\n]+)", o)
    v["sitio"] = ms[0] if ms else ""
    v["pila"] = " <- ".join(dict.fromkeys(ms[:5]))
    v["bruto"] = o[-7000:]
    return v


def sano(ruta):
    """Control de entrada: convierte y produce salida no vacia?"""
    v = analizar(ruta)
    return v["clase"] == "ok" and v.get("bytes_salida", 0) > 0


def resumen(v):
    if v["clase"] == "ok":
        return "ok (salida %d B)" % v.get("bytes_salida", 0)
    return "%s %s  %s  %s" % (v["clase"], v.get("acceso", ""),
                              v.get("direccion", ""), v.get("sitio", ""))


if __name__ == "__main__":
    print("  ejecutable: %s  %s" % (EXE, "existe" if os.path.exists(EXE) else "NO EXISTE"))
    for p in sys.argv[1:]:
        v = analizar(p)
        print("  %-46s %s" % (os.path.basename(p), resumen(v)))
