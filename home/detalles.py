"""Fase 3: relieve de la granja. Lo importa home.py; no se ejecuta solo.

`d` es siempre la distancia hacia afuera desde la cara de un muro (negativa: hacia dentro).
"""
import math
import random
from types import SimpleNamespace

import bmesh
import bpy

TABLA_ALTO, TABLA_SALIENTE = 0.17, 0.030
ZOCLO = 0.45                      # altura del cimiento de piedra
MARCO = 0.10
TEJA_LARGO, TEJA_ANCHO = 0.27, 0.34
LADRILLO_ALTO, LADRILLO_LARGO, JUNTA = 0.075, 0.23, 0.012
GAL_FONDO = 2.0                   # galería trasera con mosquitero


class Lote:
    """Junta muchas piezas pequeñas en una sola malla."""

    def __init__(self, nombre, col, *mats):
        self.nombre, self.col, self.mats = nombre, col, mats
        self.v, self.f, self.i = [], [], []

    def hexa(self, p, mat=0):
        """8 puntos: los 4 de una tapa y luego los 4 de la otra, en el mismo orden."""
        n = len(self.v)
        self.v.extend(p)
        for cara in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4),
                     (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            self.f.append([n + c for c in cara])
            self.i.append(mat)

    def caja(self, x0, x1, y0, y1, z0, z1, mat=0):
        self.hexa([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                   (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], mat)

    def cerrar(self):
        me = bpy.data.meshes.new(self.nombre)
        me.from_pydata(self.v, [], self.f)
        for m in self.mats:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", self.i)
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(self.nombre, me)
        self.col.objects.link(o)
        return o


class Muro:
    def __init__(self, nombre, eje, plano, fuera, limites, tapado=None):
        self.nombre, self.eje, self.plano, self.fuera = nombre, eje, plano, fuera
        self.limites, self.tapado = limites, tapado

    def punto(self, a, z, d):
        c = self.plano + self.fuera * d
        return (a, c, z) if self.eje == "x" else (c, a, z)

    def pieza(self, lote, a0, a1, z0, z1, d0, d1, mat=0, arriba=None, d1_arriba=None):
        """Prisma sobre el muro. `arriba` = (a0, a1) distintos en z1 (para frontones)."""
        b0, b1 = arriba or (a0, a1)
        e1 = d1 if d1_arriba is None else d1_arriba
        lote.hexa([self.punto(a0, z0, d0), self.punto(a1, z0, d0),
                   self.punto(a1, z0, d1), self.punto(a0, z0, d1),
                   self.punto(b0, z1, d0), self.punto(b1, z1, d0),
                   self.punto(b1, z1, e1), self.punto(b0, z1, e1)], mat)


def quitar(tramos, c0, c1):
    """Resta el intervalo (c0, c1) a una lista de intervalos."""
    res = []
    for a0, a1 in tramos:
        if c1 <= a0 or c0 >= a1:
            res.append((a0, a1))
            continue
        if c0 > a0:
            res.append((a0, c0))
        if c1 < a1:
            res.append((c1, a1))
    return res


def construir(g):
    h = SimpleNamespace(**g)
    rnd = random.Random(7)
    col = h.coleccion("relieve")

    def mat(nombre, color, rugosidad=0.85):
        m = h.material(nombre, color)
        m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = rugosidad
        return m

    tablas = [mat("tabla_1", (0.57, 0.55, 0.50)), mat("tabla_2", (0.50, 0.48, 0.43)),
              mat("tabla_3", (0.61, 0.59, 0.55))]
    marco = mat("marco", (0.74, 0.72, 0.67))
    piedra = [mat("piedra_1", (0.20, 0.18, 0.15)), mat("piedra_2", (0.26, 0.23, 0.19))]
    tejas = [mat("teja_1", (0.085, 0.073, 0.065)), mat("teja_2", (0.115, 0.098, 0.085)),
             mat("teja_3", (0.062, 0.052, 0.046))]
    ladrillos = [mat("ladrillo_1", (0.30, 0.075, 0.045)), mat("ladrillo_2", (0.22, 0.06, 0.04)),
                 mat("ladrillo_3", (0.36, 0.12, 0.065))]
    mortero = mat("mortero", (0.34, 0.30, 0.25))
    metal = mat("metal", (0.16, 0.17, 0.18), 0.4)
    laton = mat("laton", (0.40, 0.27, 0.08), 0.35)
    malla_mosq = mat("mosquitero", (0.05, 0.055, 0.055), 0.6)
    malla_mosq.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.35

    xm = h.P_FRENTE / 2
    cp = (h.P_CUMBRE - h.P_ALERO) / xm
    ca = (h.A_CUMBRE - h.A_ALERO) / (h.A_FONDO / 2)

    def fronton(z, a0, a1, alero, cumbre, caida):
        if z <= alero:
            return a0, a1
        medio, ancho = (a0 + a1) / 2, max(0.0, (cumbre - z) / caida)
        return medio - ancho, medio + ancho

    def lim_p(z):
        return fronton(z, 0, h.P_FRENTE, h.P_ALERO, h.P_CUMBRE, cp)

    def tapa_ala(z):                       # parte del muro principal que queda dentro del ala
        if z >= h.A_CUMBRE + h.GROSOR:
            return []
        if z <= h.A_ALERO:
            return [(h.A_Y0, h.A_Y1)]
        medio = (h.A_CUMBRE + h.GROSOR - z) / ca
        return [(max(h.A_Y0, h.A_YM - medio), min(h.A_Y1, h.A_YM + medio))]

    def medio_chimenea(z):
        b, a = h.CH_BASE / 2, h.CH_ARRIBA / 2
        if z <= h.CH_QUIEBRE:
            return b
        if z >= h.CH_QUIEBRE + 0.5:
            return a
        return b + (a - b) * (z - h.CH_QUIEBRE) / 0.5

    def tapa_chimenea(z):
        m = medio_chimenea(z)
        return [(h.A_YM - m, h.A_YM + m)]

    muros = [
        (Muro("principal_frente", "x", 0, -1, lim_p), h.P_CUMBRE),
        (Muro("principal_atras", "x", h.P_FONDO, 1, lim_p), h.P_CUMBRE),
        (Muro("principal_izquierda", "y", 0, -1, lambda z: (0, h.P_FONDO), tapa_ala), h.P_ALERO),
        (Muro("principal_derecha", "y", h.P_FRENTE, 1, lambda z: (0, h.P_FONDO)), h.P_ALERO),
        (Muro("ala_frente", "x", h.A_Y0, -1, lambda z: (-h.A_FRENTE, 0)), h.A_ALERO),
        (Muro("ala_atras", "x", h.A_Y1, 1, lambda z: (-h.A_FRENTE, 0)), h.A_ALERO),
        (Muro("ala_izquierda", "y", -h.A_FRENTE, -1,
              lambda z: fronton(z, h.A_Y0, h.A_Y1, h.A_ALERO, h.A_CUMBRE, ca), tapa_chimenea),
         h.A_CUMBRE),
    ]

    # ------------------------------------------------ tablas y cimiento
    for muro, alto in muros:
        huecos = h.HUECOS[muro.nombre]
        lote = Lote(f"tablas_{muro.nombre}", col, *tablas)
        z = ZOCLO
        while z < alto - 0.02:
            z1 = min(z + TABLA_ALTO, alto)
            tono = rnd.choice((0, 0, 0, 1, 2))
            cortes = {z, z1}
            for _, hz, _, ha, _ in huecos:
                cortes.update(c for c in (hz, hz + ha) if z < c < z1)
            cortes = sorted(cortes)
            for b0, b1 in zip(cortes, cortes[1:]):
                lo, hi = muro.limites(b0), muro.limites(b1)
                tramos = [lo]
                for centro, hz, ancho, ha, _ in huecos:
                    if hz < (b0 + b1) / 2 < hz + ha:
                        for t in [None]:
                            tramos = quitar(tramos, centro - ancho / 2, centro + ancho / 2)
                if muro.tapado:
                    for c0, c1 in muro.tapado((b0 + b1) / 2):
                        tramos = quitar(tramos, c0, c1)

                def saliente(zz):
                    return 0.008 + TABLA_SALIENTE * (z + TABLA_ALTO - zz) / TABLA_ALTO

                for a0, a1 in tramos:
                    u0 = hi[0] if a0 == lo[0] else a0
                    u1 = hi[1] if a1 == lo[1] else a1
                    muro.pieza(lote, a0, a1, b0, b1, 0, saliente(b0), tono,
                               arriba=(u0, u1), d1_arriba=saliente(b1))
            z += TABLA_ALTO
        lote.cerrar()

        lote = Lote(f"cimiento_{muro.nombre}", col, *piedra)
        inicio, fin = muro.limites(0)
        for fila in range(2):
            a = inicio - 0.25 * fila
            while a < fin:
                largo = rnd.uniform(0.35, 0.65)
                tramos = [(max(a, inicio), min(a + largo - 0.015, fin))]
                for c0, c1 in (muro.tapado(0.2) if muro.tapado else []):
                    tramos = quitar(tramos, c0, c1)
                for hc, hz, hw, _, _ in h.HUECOS[muro.nombre]:
                    if hz < ZOCLO + 0.2:
                        tramos = quitar(tramos, hc - hw / 2, hc + hw / 2) if fila else tramos
                for a0, a1 in tramos:
                    if a1 - a0 > 0.04:
                        muro.pieza(lote, a0, a1, fila * 0.225, fila * 0.225 + 0.21,
                                   0, rnd.uniform(0.045, 0.075), rnd.randrange(2))
                a += largo
        lote.cerrar()

    # ------------------------------------------------ esquineros
    lote = Lote("esquineros", col, marco)
    esquinas = [(0, 0, h.P_ALERO), (h.P_FRENTE, 0, h.P_ALERO), (0, h.P_FONDO, h.P_ALERO),
                (h.P_FRENTE, h.P_FONDO, h.P_ALERO), (-h.A_FRENTE, h.A_Y0, h.A_ALERO),
                (-h.A_FRENTE, h.A_Y1, h.A_ALERO)]
    for x, y, alto in esquinas:
        lote.caja(x - 0.065, x + 0.065, y - 0.065, y + 0.065, ZOCLO, alto)
    lote.cerrar()

    # ------------------------------------------------ marcos, cuadrículas, puertas y postigos
    tablero = mat("puerta_tablero", (0.22, 0.11, 0.05), 0.5)
    lote = Lote("carpinteria", col, marco, h.puerta, laton, tablero)
    postigos = Lote("postigos", col, marco)
    for muro, _ in muros:
        for centro, z0, ancho, alto, tipo in h.HUECOS[muro.nombre]:
            a0, a1, z1 = centro - ancho / 2, centro + ancho / 2, z0 + alto
            # marco exterior, dintel y repisa
            muro.pieza(lote, a0 - MARCO, a0, z0, z1, 0, 0.065)
            muro.pieza(lote, a1, a1 + MARCO, z0, z1, 0, 0.065)
            muro.pieza(lote, a0 - MARCO, a1 + MARCO, z1, z1 + 0.12, 0, 0.07)
            muro.pieza(lote, a0 - MARCO - 0.03, a1 + MARCO + 0.03, z1 + 0.12, z1 + 0.15, 0, 0.11)
            if tipo == "puerta":
                muro.pieza(lote, a0, a1, z0 - 0.04, z0, -0.14, 0.08)
                for i, (p0, p1) in enumerate(((0.12, 0.52), (0.66, 1.16), (1.30, 1.92))):
                    for lado in (0, 1):
                        q0 = a0 + 0.10 + lado * (ancho / 2 - 0.045)
                        muro.pieza(lote, q0, q0 + ancho / 2 - 0.155, z0 + p0, z0 + p1,
                                   -0.09, -0.055, 3)
                muro.pieza(lote, a1 - 0.13, a1 - 0.07, z0 + 1.0, z0 + 1.06, -0.09, -0.02, 2)
                continue
            muro.pieza(lote, a0 - MARCO - 0.04, a1 + MARCO + 0.04, z0 - 0.07, z0, 0, 0.12)
            muro.pieza(lote, a0 - MARCO, a1 + MARCO, z0 - 0.15, z0 - 0.07, 0, 0.05)
            # hoja: contorno, travesaño central y cuadrícula
            for b0, b1, c0, c1 in ((a0, a0 + 0.055, z0, z1), (a1 - 0.055, a1, z0, z1),
                                   (a0, a1, z0, z0 + 0.065), (a0, a1, z1 - 0.055, z1),
                                   (a0, a1, z0 + alto / 2 - 0.035, z0 + alto / 2 + 0.035)):
                muro.pieza(lote, b0, b1, c0, c1, -0.115, -0.065)
            muro.pieza(lote, centro - 0.012, centro + 0.012, z0, z1, -0.115, -0.085)
            for frac in (0.25, 0.75):
                muro.pieza(lote, a0, a1, z0 + alto * frac - 0.012, z0 + alto * frac + 0.012,
                           -0.115, -0.085)
            if muro.nombre in ("principal_derecha", "ala_izquierda"):
                w = ancho / 2 - 0.02
                for p0 in (a0 - MARCO - 0.01 - w, a1 + MARCO + 0.01):
                    for q0, q1 in ((p0, p0 + 0.05), (p0 + w - 0.05, p0 + w)):
                        muro.pieza(postigos, q0, q1, z0, z1, 0.035, 0.08)
                    for c0 in (z0, z0 + alto / 2 - 0.035, z1 - 0.07):
                        muro.pieza(postigos, p0 + 0.05, p0 + w - 0.05, c0, c0 + 0.07, 0.035, 0.08)
                    c = z0 + 0.09
                    while c < z1 - 0.1:
                        if abs(c - (z0 + alto / 2)) > 0.07:
                            muro.pieza(postigos, p0 + 0.05, p0 + w - 0.05, c, c + 0.035,
                                       0.04, 0.072, d1_arriba=0.05)
                        c += 0.065
    lote.cerrar()
    postigos.cerrar()

    # ------------------------------------------------ tejas, remates y canalones
    def agua(nombre, eje, a_alero, z_alero, a_cumbre, z_cumbre, t0, t1, remates=(True, True)):
        lote = Lote(f"tejas_{nombre}", col, *tejas)
        da, dz = a_cumbre - a_alero, z_cumbre - z_alero
        largo = math.hypot(da, dz)
        na, nz = -dz / largo, da / largo
        if nz < 0:
            na, nz = -na, -nz

        def pt(t, s, sube):
            a = a_alero + da * s / largo + na * sube
            z = z_alero + h.GROSOR + dz * s / largo + nz * sube
            return (t, a, z) if eje == "x" else (a, t, z)

        fila, s = 0, -0.05
        while s < largo - 0.03:
            s1 = min(s + TEJA_LARGO + 0.05, largo)
            t = t0 - (TEJA_ANCHO / 2) * (fila % 2)
            while t < t1:
                u0, u1 = max(t, t0), min(t + TEJA_ANCHO - 0.012, t1)
                if u1 - u0 > 0.03:
                    alza = rnd.uniform(0.022, 0.034)
                    lote.hexa([pt(u0, s, 0), pt(u1, s, 0), pt(u1, s, alza), pt(u0, s, alza),
                               pt(u0, s1, 0), pt(u1, s1, 0), pt(u1, s1, 0.005), pt(u0, s1, 0.005)],
                              rnd.choice((0, 0, 1, 2)))
                t += TEJA_ANCHO
            s += TEJA_LARGO
            fila += 1
        lote.cerrar()

        perfil = [(a_alero, z_alero - 0.13), (a_cumbre, z_cumbre - 0.13),
                  (a_cumbre, z_cumbre + h.GROSOR), (a_alero, z_alero + h.GROSOR)]
        eje_ext = "x" if eje == "x" else "y"
        for extremo, poner in zip((t0, t1), remates):
            if poner:
                h.prisma(f"remate_{nombre}", perfil, eje_ext, extremo - 0.03, extremo + 0.03,
                         marco, col)
        e = Lote(f"alero_{nombre}", col, marco, metal)
        signo = -1 if a_cumbre > a_alero else 1
        for d0, d1, z0, z1, m in ((0.0, 0.035, z_alero - 0.10, z_alero + 0.06, 0),
                                  (0.035, 0.13, z_alero - 0.06, z_alero - 0.045, 1),
                                  (0.115, 0.13, z_alero - 0.06, z_alero + 0.025, 1)):
            b0, b1 = sorted((a_alero + signo * d0, a_alero + signo * d1))
            if eje == "x":
                e.caja(t0, t1, b0, b1, z0, z1, m)
            else:
                e.caja(b0, b1, t0, t1, z0, z1, m)
        e.cerrar()

    v = h.VOLADO
    za, zb = h.P_ALERO - v * cp, h.A_ALERO - v * ca
    agua("principal_izq", "y", -v, za, xm, h.P_CUMBRE, -v, h.P_FONDO + v)
    agua("principal_der", "y", h.P_FRENTE + v, za, xm, h.P_CUMBRE, -v, h.P_FONDO + v)
    agua("ala_frente", "x", h.A_Y0 - v, zb, h.A_YM, h.A_CUMBRE, -h.A_FRENTE - v, 0, (True, False))
    agua("ala_atras", "x", h.A_Y1 + v, zb, h.A_YM, h.A_CUMBRE, -h.A_FRENTE - v, 0, (True, False))
    agua("porche", "x", -0.2, h.POR_TECHO - 0.35, h.A_Y0, h.POR_TECHO,
         -h.A_FRENTE - 0.15, 0, (True, False))

    lote = Lote("cumbreras", col, tejas[2])
    lote.caja(xm - 0.09, xm + 0.09, -v, h.P_FONDO + v, h.P_CUMBRE + 0.09, h.P_CUMBRE + 0.18)
    lote.caja(-h.A_FRENTE - v, 0, h.A_YM - 0.09, h.A_YM + 0.09,
              h.A_CUMBRE + 0.09, h.A_CUMBRE + 0.18)
    lote.cerrar()

    lote = Lote("bajantes", col, metal)
    for x, y, alto in ((h.P_FRENTE + 0.09, 0.2, za), (h.P_FRENTE + 0.09, h.P_FONDO - 0.2, za),
                       (-h.A_FRENTE - 0.09, h.A_Y1 - 0.2, zb)):
        lote.caja(x - 0.035, x + 0.035, y - 0.035, y + 0.035, 0.1, alto - 0.04)
    lote.cerrar()

    # ------------------------------------------------ porche delantero
    def torneado(lote, x, y, z0, z1):
        alto = z1 - z0
        perfil = [(0.0, 0.055), (0.05, 0.075), (0.09, 0.045), (0.45, 0.062), (0.80, 0.042),
                  (0.86, 0.072), (0.90, 0.048), (1.0, 0.055)]
        n, base = 16, len(lote.v)
        for f, r in perfil:
            for k in range(n):
                g_ = 2 * math.pi * k / n
                lote.v.append((x + r * math.cos(g_), y + r * math.sin(g_), z0 + f * alto))
        for i in range(len(perfil) - 1):
            for k in range(n):
                p = base + i * n
                lote.f.append([p + k, p + (k + 1) % n, p + n + (k + 1) % n, p + n + k])
                lote.i.append(0)

    z_viga = h.POR_TECHO - 0.40
    lote = Lote("porche_postes", col, marco)
    pilares = Lote("porche_pilares", col, *piedra)
    for x in h.POR_X:
        pilares.caja(x - 0.12, x + 0.12, -0.02, 0.22, 0, h.POR_PISO - 0.15, rnd.randrange(2))
        lote.caja(x - 0.08, x + 0.08, 0.02, 0.18, h.POR_PISO, h.POR_PISO + 0.95)
        torneado(lote, x, 0.10, h.POR_PISO + 0.95, z_viga - 0.42)
        lote.caja(x - 0.07, x + 0.07, 0.03, 0.17, z_viga - 0.42, z_viga - 0.16)
    lote.cerrar()
    pilares.cerrar()

    lote = Lote("barandal", col, marco)
    alto_r = h.POR_PISO + 0.88

    def barandal(p, q):
        largo = math.dist(p, q)
        if largo < 0.2:
            return
        en_x = abs(q[0] - p[0]) > abs(q[1] - p[1])
        for z0, z1, w in ((h.POR_PISO + 0.12, h.POR_PISO + 0.18, 0.03), (alto_r, alto_r + 0.07, 0.05)):
            if en_x:
                lote.caja(p[0], q[0], p[1] - w, p[1] + w, z0, z1)
            else:
                lote.caja(p[0] - w, p[0] + w, p[1], q[1], z0, z1)
        n = int(largo / 0.13)
        for k in range(1, n):
            x = p[0] + (q[0] - p[0]) * k / n
            y = p[1] + (q[1] - p[1]) * k / n
            lote.caja(x - 0.018, x + 0.018, y - 0.018, y + 0.018, h.POR_PISO + 0.18, alto_r)

    for i, (x0, x1) in enumerate(zip(h.POR_X, h.POR_X[1:])):
        if not (x0 < h.ESCALON_X < x1):          # el vano de la puerta queda libre
            barandal((x0 + 0.08, 0.10), (x1 - 0.08, 0.10))
    barandal((h.POR_X[0], 0.18), (h.POR_X[0], h.A_Y0))
    lote.cerrar()

    lote = Lote("porche_duela_y_celosia", col, marco)
    x = -h.A_FRENTE
    while x < -0.05:                              # canto de las tablas del piso
        lote.caja(x, min(x + 0.18, 0), -0.04, 0.0, h.POR_PISO - 0.05, h.POR_PISO)
        x += 0.19
    alto_c = h.POR_PISO - 0.15

    def celosia(x0, x1):
        for sentido in (1, -1):
            c = x0 - alto_c
            while c < x1 + alto_c:
                # recta x = c + sentido * z, recortada a [x0, x1] x [0, alto_c]
                z0, z1 = sorted(((x0 - c) * sentido, (x1 - c) * sentido))
                z0, z1 = max(0, z0), min(alto_c, z1)
                if z1 - z0 > 0.03:
                    p, q = c + sentido * z0, c + sentido * z1
                    y = 0.05 if sentido > 0 else 0.065
                    lote.hexa([(p - 0.018, y, z0), (p + 0.018, y, z0), (p + 0.018, y + 0.012, z0),
                               (p - 0.018, y + 0.012, z0), (q - 0.018, y, z1), (q + 0.018, y, z1),
                               (q + 0.018, y + 0.012, z1), (q - 0.018, y + 0.012, z1)])
                c += 0.14

    for x0, x1 in zip(h.POR_X, h.POR_X[1:]):
        if not (x0 < h.ESCALON_X < x1):
            celosia(x0 + 0.12, x1 - 0.12)
    lote.cerrar()

    # ------------------------------------------------ galería trasera con mosquitero
    y0, y1 = h.P_FONDO, h.P_FONDO + GAL_FONDO
    xf = h.P_FRENTE
    lote = Lote("galeria", col, marco, malla_mosq, *piedra)
    lote.caja(0, xf, y0, y1 + 0.05, h.POR_PISO - 0.15, h.POR_PISO)
    z_techo = h.POR_TECHO - 0.40
    xs = [0.06, 1.2, 2.4, 3.77, 5.13, xf - 0.06]       # el primer vano doble es la puerta
    for x in xs:
        lote.caja(x - 0.06, x + 0.06, y1 - 0.12, y1, h.POR_PISO, z_techo)
        lote.caja(x - 0.12, x + 0.12, y1 - 0.18, y1 + 0.06, 0, h.POR_PISO - 0.15, 2)
    lote.caja(0, xf, y1 - 0.12, y1, z_techo, z_techo + 0.14)
    for a, b in zip(xs, xs[1:]):
        puerta = abs(a - 1.2) < 0.01
        u0, u1 = a + 0.06, b - 0.06
        if puerta:
            for p, q, r, s in ((u0, u0 + 0.09, 0, 2.05), (u1 - 0.09, u1, 0, 2.05),
                               (u0, u1, 0, 0.18), (u0, u1, 0.95, 1.04), (u0, u1, 1.96, 2.05)):
                lote.caja(p, q, y1 - 0.08, y1 - 0.03, h.POR_PISO + r, h.POR_PISO + s)
        else:
            z = h.POR_PISO
            while z < h.POR_PISO + 0.78:                 # antepecho de tablas
                lote.caja(u0, u1, y1 - 0.09, y1 - 0.05 + (z % 0.02), z, z + 0.135)
                z += 0.14
            lote.caja(u0, u1, y1 - 0.12, y1 + 0.02, h.POR_PISO + 0.84, h.POR_PISO + 0.90)
        base = h.POR_PISO + (0 if puerta else 0.90)
        lote.caja(u0, u1, y1 - 0.066, y1 - 0.062, base, z_techo, 1)
        lote.caja((u0 + u1) / 2 - 0.015, (u0 + u1) / 2 + 0.015, y1 - 0.075, y1 - 0.05,
                  base, z_techo)
    for x in (0.03, xf - 0.03):                          # costados
        lote.caja(x - 0.03, x + 0.03, y0, y1 - 0.1, h.POR_PISO, h.POR_PISO + 0.85)
        lote.caja(x - 0.002, x + 0.002, y0, y1 - 0.1, h.POR_PISO + 0.85, z_techo, 1)
        lote.caja(x - 0.04, x + 0.04, (y0 + y1) / 2 - 0.04, (y0 + y1) / 2 + 0.04,
                  h.POR_PISO, z_techo)
    for i in range(2):
        z = h.POR_PISO - 0.2 * (i + 1)
        lote.caja(1.15, 2.45, y1 + 0.3 * i, y1 + 0.3 * (i + 1), 0, z)
    lote.cerrar()
    h.faldon("galeria_techo", y1 + 0.2, h.POR_TECHO - 0.35, y0, h.POR_TECHO,
             "x", -0.15, xf + 0.15, h.techo, col)
    agua("galeria", "x", y1 + 0.2, h.POR_TECHO - 0.35, y0, h.POR_TECHO, -0.15, xf + 0.15)

    # ------------------------------------------------ chimenea de ladrillo
    xo, xi = -h.A_FRENTE - h.CH_SALIENTE, -h.A_FRENTE
    caras = [(Muro("ch_fuera", "y", xo, -1, None), None),
             (Muro("ch_frente", "x", None, -1, None), -1),
             (Muro("ch_atras", "x", None, 1, None), 1),
             (Muro("ch_dentro", "y", xi, 1, None), None)]
    lote = Lote("chimenea_ladrillos", col, *ladrillos)
    z, fila = 0.0, 0
    while z < h.CH_ALTO - 0.02:
        z1 = min(z + LADRILLO_ALTO, h.CH_ALTO)
        m0, m1 = medio_chimenea(z), medio_chimenea(z1)
        for cara, lado in caras:
            if cara.nombre == "ch_dentro" and z < h.A_CUMBRE - ca * h.CH_ARRIBA / 2:
                continue                                     # pegada al muro, no se ve
            if lado is None:
                ini, fin = h.A_YM - m0, h.A_YM + m0
                arr = (h.A_YM - m1, h.A_YM + m1)
            else:
                ini, fin, arr = xo, xi, (xo, xi)
            a = ini - (LADRILLO_LARGO / 2) * (fila % 2)
            while a < fin:
                a0, a1 = max(a, ini), min(a + LADRILLO_LARGO - JUNTA, fin)
                if a1 - a0 > 0.02:
                    u0 = arr[0] if a0 == ini else min(max(a0, arr[0]), arr[1])
                    u1 = arr[1] if a1 == fin else min(max(a1, arr[0]), arr[1])
                    sale = rnd.uniform(0.010, 0.018)
                    if lado is None:
                        cara.pieza(lote, a0, a1, z, z1 - JUNTA, 0, sale,
                                   rnd.choice((0, 0, 1, 2)), arriba=(u0, u1))
                    else:
                        y_a, y_b = h.A_YM + lado * m0, h.A_YM + lado * m1
                        t = rnd.choice((0, 0, 1, 2))
                        lote.hexa([(a0, y_a, z), (a1, y_a, z), (a1, y_a + lado * sale, z),
                                   (a0, y_a + lado * sale, z), (a0, y_b, z1 - JUNTA),
                                   (a1, y_b, z1 - JUNTA), (a1, y_b + lado * sale, z1 - JUNTA),
                                   (a0, y_b + lado * sale, z1 - JUNTA)], t)
                a += LADRILLO_LARGO
        z += LADRILLO_ALTO
        fila += 1
    lote.cerrar()
    bpy.data.objects["chimenea"].data.materials[0] = mortero
    lote = Lote("chimenea_corona", col, piedra[1], ladrillos[1])
    m = h.CH_ARRIBA / 2
    lote.caja(xo - 0.07, xi + 0.07, h.A_YM - m - 0.07, h.A_YM + m + 0.07,
              h.CH_ALTO, h.CH_ALTO + 0.09)
    for y in (h.A_YM - 0.25, h.A_YM + 0.25):
        lote.caja(xo + 0.16, xi - 0.16, y - 0.13, y + 0.13, h.CH_ALTO + 0.09,
                  h.CH_ALTO + 0.32, 1)
    lote.cerrar()
