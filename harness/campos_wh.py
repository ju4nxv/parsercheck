#!/usr/bin/env python3
"""Localiza ancho y alto en una cabecera BUSCANDO SU VALOR REAL.

POR QUE ASI Y NO POR OFFSET FIJO: cada formato pone las dimensiones en un sitio,
con un tamano y una endianidad distintos. Codificar la tabla de 20 formatos es
trabajo y se equivoca. Pero el ancho y el alto de la semilla se conocen -- los da
Pillow -- y basta buscar ESE numero en los primeros bytes. Lo que aparezca es el
campo, sea donde sea.

PARA QUE: el defecto que se busca es el producto de 32 bits: reservar con w*h*bpp calculado en 32
bits y luego recorrer con w*h calculado en 64. Para provocarlo no vale cualquier
numero grande: hacen falta PARES cuyo producto pase de 2^32 mientras cada factor
sigue siendo creible.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config

import struct

FORMATOS = [("<I", 4), (">I", 4), ("<H", 2), (">H", 2)]


def localizar(datos, ancho, alto, limite=256):
    """Devuelve [(nombre, offset, fmt)] donde aparecen las dimensiones."""
    fuera = []
    n = min(len(datos), limite)
    for fmt, an in FORMATOS:
        for off in range(0, n - an + 1):
            try:
                v = struct.unpack_from(fmt, datos, off)[0]
            except struct.error:
                continue
            if v == ancho:
                fuera.append(("ancho", off, fmt))
            elif v == alto:
                fuera.append(("alto", off, fmt))
    return fuera


def pares_desbordantes(an_max):
    """Pares (w,h) cuyo producto desborda 32 bits sin que ninguno parezca absurdo.

    Se incluyen adrede casos donde w*h*3 y w*h*4 desbordan pero w*h no, porque
    ahi es donde vive la asimetria: la reserva multiplica por los bytes por pixel
    y el recorrido no.
    """
    tope = 0xFFFF if an_max == 2 else 0xFFFFFFFF
    p = [(0x10000, 0x10000), (0x40000000, 4), (4, 0x40000000),
         (0x55555556, 3), (3, 0x55555556), (0x80000000, 2), (2, 0x80000000),
         (0xFFFFFFFF, 1), (1, 0xFFFFFFFF), (0xFFFF, 0xFFFF),
         (0x10000, 0xFFFF), (0x7FFFFFFF, 2), (0x20000000, 8),
         (0xAAAB, 0xAAAB), (0xFFFFFFFE, 2), (0x40000001, 4)]
    return [(w & tope, h & tope) for w, h in p if (w & tope) and (h & tope)]
