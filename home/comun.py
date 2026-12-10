"""Piezas que comparten los scripts posteriores al comedor (objetos, cocina, planta alta y extras)."""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.dont_write_bytecode = True
import materiales  # noqa: E402
from detalles import Lote, Muro, quitar  # noqa: E402

PRUEBA = "prueba" in sys.argv
rnd = random.Random(53)
col = None


def iniciar(nombre):
    global col
    col = bpy.data.collections.new(nombre)
    bpy.context.scene.collection.children.link(col)
    return col


def M(nombre):
    return bpy.data.materials[nombre]


def material(nombre, color, rugosidad=0.8, metal=0.0, grano=None):
    m = bpy.data.materials.get(nombre)
    if m:
        return m
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rugosidad
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*color, 1)
    if grano:
        materiales.granulado(nombre, grano[0], grano[1], 0.22, relieve=0.4, rugosidad=rugosidad)
    return m


def caja(nombre, x0, x1, y0, y1, z0, z1, mat, bisel=0.0):
    lote = Lote(nombre, col, mat)
    lote.caja(x0, x1, y0, y1, z0, z1)
    o = lote.cerrar()
    if bisel:
        mod = o.modifiers.new("bisel", "BEVEL")
        mod.width, mod.segments = bisel, 2
    return o


def pieza(nombre, v, f, mat, suave=True):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(v, [], f)
    me.materials.append(mat)
    me.polygons.foreach_set("use_smooth", [suave] * len(me.polygons))
    o = bpy.data.objects.new(nombre, me)
    col.objects.link(o)
    return o


def torno(nombre, centro, perfil, mat, lados=24):
    """Sólido de revolución. perfil = [(radio, altura relativa)]."""
    v, f = [], []
    for r, z in perfil:
        for k in range(lados):
            a = 2 * math.pi * k / lados
            v.append((centro[0] + r * math.cos(a), centro[1] + r * math.sin(a), centro[2] + z))
    for i in range(len(perfil) - 1):
        p = i * lados
        for k in range(lados):
            f.append((p + k, p + (k + 1) % lados, p + lados + (k + 1) % lados, p + lados + k))
    return pieza(nombre, v, f, mat)


def tubo(nombre, puntos, radio, mat):
    curva = bpy.data.curves.new(nombre, "CURVE")
    curva.dimensions, curva.bevel_depth, curva.use_fill_caps = "3D", radio, True
    tramo = curva.splines.new("POLY")
    tramo.points.add(len(puntos) - 1)
    for punto, co in zip(tramo.points, puntos):
        punto.co = (*co, 1)
    curva.materials.append(mat)
    o = bpy.data.objects.new(nombre, curva)
    col.objects.link(o)
    return o


def blando(nombre, centro, medidas, mat, redondez=0.3):
    """Caja de esquinas suaves y caras abombadas (colchones, almohadas, mantas)."""
    nu, nv = 40, 20
    ax, ay, az = (m / 2 for m in medidas)

    def pot(c, e):
        return math.copysign(abs(c) ** e, c)

    v, f = [], []
    for j in range(nv + 1):
        fi = -math.pi / 2 + math.pi * j / nv
        for i in range(nu):
            th = 2 * math.pi * i / nu
            v.append((ax * pot(math.cos(fi), redondez) * pot(math.cos(th), redondez),
                      ay * pot(math.cos(fi), redondez) * pot(math.sin(th), redondez),
                      az * pot(math.sin(fi), redondez)))
    for j in range(nv):
        for i in range(nu):
            p, q = j * nu, (j + 1) * nu
            f.append((p + i, p + (i + 1) % nu, q + (i + 1) % nu, q + i))
    o = pieza(nombre, v, f, mat)
    o.location = centro
    return o


def restar(objeto, x0, x1, y0, y1, z0, z1):
    c = caja("cortador", x0, x1, y0, y1, z0, z1, M("mortero"))
    mod = objeto.modifiers.new("resta", "BOOLEAN")
    mod.operation, mod.solver, mod.object = "DIFFERENCE", "EXACT", c
    bpy.context.view_layer.objects.active = objeto
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.meshes.remove(c.data)


def duela(nombre, x0, x1, y0, y1, piso):
    lote = Lote(nombre, col, *[M(f"duela_{i}") for i in (1, 2, 3)])
    y = y0
    while y < y1 - 0.001:
        x = x0 - rnd.uniform(0, 1.2)
        ancho = min(0.15, y1 - y)
        while x < x1:
            largo = rnd.uniform(1.1, 2.4)
            a, b = max(x, x0), min(x + largo - 0.004, x1)
            if b - a > 0.01:
                lote.caja(a, b, y, y + ancho - 0.004, piso - 0.015, piso, rnd.randrange(3))
            x += largo
        y += 0.15
    lote.cerrar()


def pared(nombre, eje, plano, dentro, ini, fin, piso, techo, huecos=(), friso=0.58):
    """Acabado de un muro. huecos = (centro, z0, ancho, alto). friso = alto sobre el piso o None."""
    muro = Muro(nombre, eje, plano, dentro, None)
    lote = Lote(nombre, col, M("papel"), M("friso"), M("moldura"))
    zf = piso + friso if friso else piso
    cortes = sorted({piso, zf, techo,
                     *(z for _, z0, _, al in huecos for z in (z0, min(z0 + al, techo)))})
    for b0, b1 in zip(cortes, cortes[1:]):
        medio = (b0 + b1) / 2
        tramos = [(ini, fin)]
        for c, z0, an, al in huecos:
            if z0 < medio < z0 + al:
                tramos = quitar(tramos, c - an / 2, c + an / 2)
        for a0, a1 in tramos:
            if medio > zf:
                muro.pieza(lote, a0, a1, b0, b1, 0, 0.004)
                continue
            a = a0
            while a < a1 - 0.02:
                muro.pieza(lote, a, min(a + 0.134, a1), b0, b1, 0, 0.014, 1)
                a += 0.14
    franjas = [(piso, piso + 0.13, 0.030)]
    if friso:
        franjas += [(zf, zf + 0.035, 0.026), (zf + 0.035, zf + 0.06, 0.045)]
    for z0_, z1_, d in franjas:
        tramos = [(ini, fin)]
        for c, z0, an, al in huecos:
            if z0 < z1_ and z0 + al > z0_:
                tramos = quitar(tramos, c - an / 2 - 0.09, c + an / 2 + 0.09)
        for a0, a1 in tramos:
            muro.pieza(lote, a0, a1, z0_, z1_, 0, d, 2)
    for d, alto in ((0.06, 0.04), (0.035, 0.09)):                                   # cornisa
        muro.pieza(lote, ini, fin, techo - alto, techo, 0, d, 2)
    for c, z0, an, al in huecos:
        a0, a1, z1 = c - an / 2, c + an / 2, z0 + al
        muro.pieza(lote, a0 - 0.09, a0, z0, z1, 0, 0.038, 2)
        muro.pieza(lote, a1, a1 + 0.09, z0, z1, 0, 0.038, 2)
        muro.pieza(lote, a0 - 0.11, a1 + 0.11, z1, z1 + 0.11, 0, 0.046, 2)
        if z0 > piso + 0.01:
            muro.pieza(lote, a0 - 0.12, a1 + 0.12, z0 - 0.035, z0, -0.03, 0.09, 2)
    lote.cerrar()
    return muro


def cortinas(muro, c, z0, an, al, tela, bronce):
    """Dos paños recogidos y su cortinero."""
    arriba, abajo = z0 + al + 0.17, z0 - 0.14
    for s in (-1, 1):
        nu, nv = 32, 32
        v, f = [], []
        for j in range(nv + 1):
            tz = j / nv
            amarre = math.exp(-((tz - 0.40) / 0.16) ** 2)
            abre = max(0.10, (0.28 + 0.5 * max(0.0, tz - 0.4) ** 1.2) * an * (1 - 0.55 * amarre))
            for i in range(nu + 1):
                u = i / nu
                a = c + s * (an / 2 + 0.11) - s * u * abre
                d = 0.095 + 0.022 * math.sin(u * 2 * math.pi * 5) * (1 - 0.4 * amarre)
                v.append(muro.punto(a, abajo + (arriba - abajo) * tz, d))
        for j in range(nv):
            for i in range(nu):
                p = j * (nu + 1) + i
                f.append((p, p + 1, p + nu + 2, p + nu + 1))
        pieza("cortina", v, f, tela)
    tubo("cortinero", [muro.punto(c - an / 2 - 0.2, arriba + 0.01, 0.1),
                       muro.punto(c + an / 2 + 0.2, arriba + 0.01, 0.1)], 0.012, bronce)


def cuadro(muro, a, z, ancho, alto, colores):
    """Marco con un paisaje de franjas."""
    marco = material("marco_cuadro", (0.12, 0.065, 0.022), 0.35)
    lote = Lote("cuadro", col, marco, *colores)
    n = len(colores)
    for k in range(n):
        muro.pieza(lote, a - ancho / 2, a + ancho / 2, z - alto / 2 + alto * k / n,
                   z - alto / 2 + alto * (k + 1) / n, 0.004, 0.014, k + 1)
    for a0, a1, z0, z1 in ((a - ancho / 2 - 0.05, a - ancho / 2, z - alto / 2 - 0.05, z + alto / 2 + 0.05),
                           (a + ancho / 2, a + ancho / 2 + 0.05, z - alto / 2 - 0.05, z + alto / 2 + 0.05),
                           (a - ancho / 2, a + ancho / 2, z - alto / 2 - 0.05, z - alto / 2),
                           (a - ancho / 2, a + ancho / 2, z + alto / 2, z + alto / 2 + 0.05)):
        muro.pieza(lote, a0, a1, z0, z1, 0, 0.04, 0)
    lote.cerrar()


def luz_area(nombre, pos, hacia, ancho, alto, energia, color=(1.0, 0.82, 0.62)):
    luz = bpy.data.lights.new(nombre, "AREA")
    luz.shape, luz.size, luz.size_y = "RECTANGLE", ancho, alto
    luz.energy, luz.color = energia, color
    o = bpy.data.objects.new(nombre, luz)
    o.location = pos
    o.rotation_euler = Vector(hacia).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False
    col.objects.link(o)


def camara(nombre, posicion, punto, lente):
    cam = bpy.data.objects.new(nombre, bpy.data.cameras.new(nombre))
    cam.data.lens, cam.data.clip_start, cam.data.clip_end = lente, 0.05, 2000
    cam.location = posicion
    cam.rotation_euler = (Vector(punto) - cam.location).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(cam)
    return cam


def terminar(vistas, prefijo, blend, exposicion=0.85):
    """Renderiza las vistas [(nombre, cámara)] y guarda la escena acumulada."""
    scene = bpy.context.scene
    materiales.usar_cycles(scene, muestras=48 if PRUEBA else 384)
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = (640, 360) if PRUEBA else (1600, 900)
    scene.view_settings.exposure = exposicion
    carpeta = os.path.join(AQUI, "render", "prueba" if PRUEBA else "")
    for nombre, cam in vistas:
        scene.camera = cam
        scene.render.filepath = os.path.join(carpeta, f"{prefijo}-{nombre}.png")
        bpy.ops.render.render(write_still=True)
    scene.render.filepath = "//render/casa.png"
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(AQUI, blend), copy=True)
