"""Fase 5: entorno y luz (trigo, patio, camino, árbol seco, cerca, pinos, montañas, cielo).

Lo importa home.py; no se ejecuta solo.
"""
import math
import random

import bpy
from mathutils import Vector, noise

CENTRO_PATIO, RADIO_PATIO = (-1.0, 4.5), (12.5, 9.0)
BALDOSA = 2.0                      # lado de cada parche de trigo
RADIO_CAMPO = 64.0
ARBOL = (10.9, 1.2)

rnd = random.Random(21)


def material(h, nombre, color, rugosidad=0.9, variacion=0.0):
    """Color plano; con `variacion`, cada objeto copiado sale más claro u oscuro."""
    m = h["material"](nombre, color)
    t = m.node_tree
    b = t.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rugosidad
    if variacion:
        info = t.nodes.new("ShaderNodeObjectInfo")
        mezcla = t.nodes.new("ShaderNodeMix")
        mezcla.data_type = "RGBA"
        mezcla.inputs[6].default_value = (*(c * (1 - variacion) for c in color), 1)
        mezcla.inputs[7].default_value = (*(c * (1 + variacion) for c in color), 1)
        t.links.new(info.outputs["Random"], mezcla.inputs[0])
        t.links.new(mezcla.outputs[2], b.inputs["Base Color"])
    return m


def malla(nombre, v, f, *mats, indices=None):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(v, [], f)
    for m in mats:
        me.materials.append(m)
    if indices:
        me.polygons.foreach_set("material_index", indices)
    return me


def objeto(nombre, datos, col, pos=(0, 0, 0), giro=0.0, escala=1.0):
    o = bpy.data.objects.new(nombre, datos)
    o.location, o.rotation_euler.z, o.scale = pos, giro, (escala,) * 3
    col.objects.link(o)
    return o


# ---------------------------------------------------------------- hierba y trigo
def parche(nombre, mats, matas, lado, alto, espiga, hojas=9):
    """Una malla con muchas briznas; el viento las inclina hacia el mismo lado."""
    v, f, ind = [], [], []

    def tira(base, puntos, anchos, mat):
        perp = Vector((-base[1], base[0], 0)).normalized()
        n = len(v)
        for p, a in zip(puntos, anchos):
            v.extend((tuple(p - perp * a), tuple(p + perp * a)))
        for i in range(len(puntos) - 1):
            f.append((n + 2 * i, n + 2 * i + 1, n + 2 * i + 3, n + 2 * i + 2))
            ind.append(mat)

    for _ in range(matas):
        cx, cy = rnd.uniform(-lado / 2, lado / 2), rnd.uniform(-lado / 2, lado / 2)
        for _ in range(hojas):
            ang = rnd.uniform(0, 2 * math.pi)
            raiz = Vector((cx + rnd.uniform(-0.08, 0.08), cy + rnd.uniform(-0.08, 0.08), 0))
            h_ = alto * rnd.uniform(0.65, 1.2)
            caida = Vector((math.cos(ang) * 0.10 + 0.16, math.sin(ang) * 0.10 + 0.05, 0)) * h_ / 0.7
            puntos = [raiz + caida * s * s + Vector((0, 0, h_ * s)) for s in (0, 0.4, 0.75, 1)]
            direccion = (math.cos(ang), math.sin(ang))
            mat = rnd.choice((0, 0, 1))
            tira(direccion, puntos, (0.007, 0.006, 0.004, 0.0015), mat)
            if espiga and rnd.random() < 0.6:
                punta = puntos[-1]
                rumbo = (puntos[-1] - puntos[-2]).normalized()
                p2 = [punta, punta + rumbo * 0.045, punta + rumbo * 0.10]
                tira(direccion, p2, (0.003, 0.014, 0.001), 2)
    return malla(nombre, v, f, *mats, indices=ind)


def en_patio(x, y, margen=0.0):
    ruido = noise.noise(Vector((x * 0.35, y * 0.35, 0))) * 0.16
    return (((x - CENTRO_PATIO[0]) / (RADIO_PATIO[0] + margen)) ** 2 +
            ((y - CENTRO_PATIO[1]) / (RADIO_PATIO[1] + margen)) ** 2) < 1 + ruido


def x_camino(y):
    return -2.3 + 2.4 * math.sin((y + 0.6) / 9.0)


def en_camino(x, y, margen):
    return y < -0.5 and abs(x - x_camino(y)) < margen


def sembrar(h):
    col = h["coleccion"]("campo")
    trigo = [material(h, "paja_1", (0.40, 0.23, 0.055), 0.8, 0.28),
             material(h, "paja_2", (0.27, 0.15, 0.045), 0.8, 0.28),
             material(h, "espiga", (0.55, 0.34, 0.10), 0.7, 0.22)]
    pasto = [material(h, "pasto_1", (0.23, 0.17, 0.05), 0.9, 0.3),
             material(h, "pasto_2", (0.12, 0.11, 0.035), 0.9, 0.3), trigo[2]]
    altos = [parche(f"trigo_{i}", trigo, 62, BALDOSA, 0.68, True) for i in range(5)]
    sueltos = [parche(f"mata_{i}", trigo, 3, 0.35, 0.55, True) for i in range(4)]
    cortos = [parche(f"pasto_{i}", pasto, 1, 0.2, 0.13, False, 14) for i in range(4)]

    n = int(RADIO_CAMPO / BALDOSA)
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            x, y = i * BALDOSA + CENTRO_PATIO[0], j * BALDOSA - 4
            if math.hypot(x, y - 4) > RADIO_CAMPO or en_patio(x, y, 1.6) or en_camino(x, y, 2.2):
                continue
            o = objeto("trigo", rnd.choice(altos), col, (x, y, 0),
                       rnd.uniform(-0.25, 0.25), 1.0)
            o.scale = (1.05, 1.05, 0.85 + 0.55 * noise.noise(Vector((x * 0.11, y * 0.11, 7.0))) + rnd.uniform(-0.08, 0.08))
    puestos = 0
    while puestos < 2600:              # borde irregular entre el patio, el camino y el trigo
        x, y = rnd.uniform(-20, 18), rnd.uniform(-48, 18)
        borde = en_patio(x, y, 2.8) or en_camino(x, y, 2.4)
        if borde and not en_patio(x, y) and not en_camino(x, y, 0.95):
            objeto("mata", rnd.choice(sueltos), col, (x, y, 0), rnd.uniform(-0.4, 0.4),
                   rnd.uniform(0.7, 1.1))
            puestos += 1
    puestos = 0
    while puestos < 1100:              # pasto ralo del patio
        x, y = rnd.uniform(-15, 13), rnd.uniform(-6, 15)
        dentro_casa = (-9.2 < x < 6.7 and -0.2 < y < 11.2) or en_camino(x, y, 0.7)
        if en_patio(x, y, 1.0) and not dentro_casa:
            objeto("pasto", rnd.choice(cortos), col, (x, y, 0), rnd.uniform(0, 6.28),
                   rnd.uniform(0.6, 1.5))
            puestos += 1


def camino(h):
    col = h["coleccion"]("camino")
    m = material(h, "camino", (0.20, 0.12, 0.065))
    v, f = [], []
    y, paso = -0.7, 0.8
    while y > -52:
        c = x_camino(y)
        ancho = 0.75 + 0.18 * noise.noise(Vector((y * 0.4, 0, 0)))
        v.extend(((c - ancho, y, 0.006), (c + ancho, y, 0.006)))
        y -= paso
    for i in range(len(v) // 2 - 1):
        f.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    objeto("camino", malla("camino", v, f, m), col)


# ---------------------------------------------------------------- árbol seco
def arbol(h):
    col = h["coleccion"]("arbol")
    corteza = material(h, "corteza", (0.12, 0.095, 0.075))
    cu = bpy.data.curves.new("arbol_seco", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", 1.0, 2
    cu.use_fill_caps = True
    cu.materials.append(corteza)

    def rama(inicio, rumbo, largo, radio, nivel):
        puntos, d, p = [inicio], rumbo.normalized(), inicio.copy()
        for _ in range(4):
            d = (d + Vector((rnd.uniform(-0.28, 0.28), rnd.uniform(-0.28, 0.28),
                             rnd.uniform(-0.12, 0.2)))).normalized()
            p = p + d * (largo / 4)
            puntos.append(p)
        radios = [radio * (1 - 0.45 * i / 4) for i in range(5)]
        sp = cu.splines.new("POLY")
        sp.points.add(4)
        for punto, q, r in zip(sp.points, puntos, radios):
            punto.co, punto.radius = (*q, 1), r
        if nivel >= 7 or radio < 0.007:
            return
        hijos = 3 if nivel < 4 else 2
        for k in range(hijos):
            i = 4 if k == 0 else rnd.choice((2, 3, 4))
            giro = rnd.uniform(0, 2 * math.pi)
            lado = Vector((math.cos(giro), math.sin(giro), rnd.uniform(-0.05, 0.75)))
            nuevo = (puntos[i] - puntos[i - 1]).normalized() * 0.55 + lado * 0.85
            rama(puntos[i], nuevo, largo * rnd.uniform(0.62, 0.80),
                 radios[i] * rnd.uniform(0.58, 0.72), nivel + 1)

    base = Vector((ARBOL[0], ARBOL[1], -0.1))
    rama(base, Vector((-0.05, 0, 1)), 3.7, 0.46, 1)
    rama(base + Vector((0, 0, 1.7)), Vector((0.7, -0.2, 0.75)), 2.7, 0.24, 2)
    rama(base + Vector((0, 0, 2.3)), Vector((-0.35, -0.55, 0.8)), 2.4, 0.2, 2)
    for k in range(6):                 # raíces
        a = k * math.pi / 3 + rnd.uniform(-0.3, 0.3)
        sp = cu.splines.new("POLY")
        sp.points.add(2)
        for punto, (s, z, r) in zip(sp.points, ((0.1, 0.5, 0.3), (0.7, 0.07, 0.14), (1.3, -0.05, 0.03))):
            punto.co = (base.x + math.cos(a) * s, base.y + math.sin(a) * s, z, 1)
            punto.radius = r
    objeto("arbol_seco", cu, col)


# ---------------------------------------------------------------- cerca
def cerca(h):
    col = h["coleccion"]("cerca")
    m = material(h, "cerca", (0.16, 0.12, 0.085), 0.9, 0.3)
    caja = [(x, y, z) for z in (0, 1) for y in (-0.5, 0.5) for x in (-0.5, 0.5)]
    caras = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    poste = malla("poste", caja, caras, m)
    riel = malla("riel", [(x + 0.5, y, z - 0.5) for x, y, z in caja], caras, m)

    tramos = [((-18, -3), (-18, 17)), ((-18, 17), (17, 17)), ((17, 17), (17, -7)),
              ((17, -7), (4, -9))]
    for p, q in tramos:
        p, q = Vector((*p, 0)), Vector((*q, 0))
        n = max(1, round((q - p).length / 2.2))
        pts = [p.lerp(q, i / n) for i in range(n + 1)]
        for a in pts:
            o = objeto("cerca_poste", poste, col, a, rnd.uniform(-0.2, 0.2))
            o.scale = (0.14, 0.14, rnd.uniform(1.15, 1.35))
            o.rotation_euler.x = rnd.uniform(-0.05, 0.05)
        for a, b in zip(pts, pts[1:]):
            d = b - a
            for z in (0.45, 0.78, 1.05):
                o = objeto("cerca_riel", riel, col, (a.x, a.y, z + rnd.uniform(-0.04, 0.04)),
                           math.atan2(d.y, d.x))
                o.scale = (d.length, 0.05, 0.10)
                o.rotation_euler.y = rnd.uniform(-0.02, 0.02)


# ---------------------------------------------------------------- pinos y montañas
def pino(nombre, hoja, tronco):
    v, f, ind = [], [], []
    lados = 11

    def cono(z0, z1, r, mat, mellado):
        n = len(v)
        for k in range(lados):
            a = 2 * math.pi * k / lados
            rr = r * (rnd.uniform(1 - mellado, 1 + mellado))
            v.append((rr * math.cos(a), rr * math.sin(a), z0 + rnd.uniform(-0.15, 0.15)))
        v.append((0, 0, z1))
        for k in range(lados):
            f.append((n + k, n + (k + 1) % lados, n + lados))
            ind.append(mat)

    cono(0, 3.0, 0.22, 1, 0.0)
    z, r = 1.2, 2.1
    for _ in range(8):
        cono(z, z + 2.1, r, 0, 0.38)
        z += 0.95
        r *= 0.83
    return malla(nombre, v, f, hoja, tronco, indices=ind)


def bosque(h):
    col = h["coleccion"]("bosque")
    hoja = material(h, "pino", (0.018, 0.042, 0.028), 0.95, 0.45)
    tronco = material(h, "pino_tronco", (0.045, 0.03, 0.02))
    modelos = [pino(f"pino_{i}", hoja, tronco) for i in range(4)]
    puestos = 0
    while puestos < 4200:
        ang = rnd.uniform(0, 2 * math.pi)
        r = rnd.triangular(68, 165, 105)
        x, y = r * math.cos(ang), r * math.sin(ang)
        if noise.noise(Vector((x * 0.035, y * 0.035, 3.0))) < -0.12:
            continue
        objeto("pino", rnd.choice(modelos), col, (x, y, -0.2), rnd.uniform(0, 6.28),
               rnd.uniform(0.55, 1.15))
        puestos += 1
    for x, y, e in ((-36, 22, 0.9), (-41, 31, 1.15), (33, 37, 1.1), (41, 28, 0.8), (46, 46, 1.2)):
        objeto("pino", rnd.choice(modelos), col, (x, y, -0.1), rnd.uniform(0, 6.28), e)


def montanas(h):
    col = h["coleccion"]("montanas")
    roca = material(h, "montana", (0.09, 0.085, 0.10), 1.0)
    t = roca.node_tree
    geo = t.nodes.new("ShaderNodeNewGeometry")
    sep = t.nodes.new("ShaderNodeSeparateXYZ")
    sep_n = t.nodes.new("ShaderNodeSeparateXYZ")
    grano = t.nodes.new("ShaderNodeTexNoise")
    grano.inputs["Scale"].default_value = 0.11
    grano.inputs["Detail"].default_value = 9
    t.links.new(geo.outputs["Position"], sep.inputs[0])
    t.links.new(geo.outputs["Position"], grano.inputs["Vector"])
    t.links.new(geo.outputs["True Normal"], sep_n.inputs[0])

    def calc(op, a, b):
        n = t.nodes.new("ShaderNodeMath")
        n.operation = op
        for i, val in enumerate((a, b)):
            if isinstance(val, float):
                n.inputs[i].default_value = val
            else:
                t.links.new(val, n.inputs[i])
        return n.outputs[0]

    def mezcla(factor, a, b):
        n = t.nodes.new("ShaderNodeMix")
        n.data_type = "RGBA"
        n.clamp_factor = True
        t.links.new(factor, n.inputs[0])
        for entrada, val in ((n.inputs[6], a), (n.inputs[7], b)):
            if isinstance(val, tuple):
                entrada.default_value = (*val, 1)
            else:
                t.links.new(val, entrada)
        return n.outputs[2]

    # nieve: arriba, rota por el ruido y menos en las paredes empinadas
    nieve = calc("ADD", sep.outputs[2], calc("MULTIPLY", calc("SUBTRACT", grano.outputs[0], 0.5), 75.0))
    nieve = calc("ADD", nieve, calc("MULTIPLY", sep_n.outputs[2], 14.0))
    nieve = calc("MULTIPLY", calc("SUBTRACT", nieve, 40.0), 0.16)
    color = mezcla(nieve, (0.085, 0.075, 0.09), (0.80, 0.76, 0.78))
    bruma = calc("SUBTRACT", 0.62, calc("MULTIPLY", sep.outputs[2], 0.006))
    color = mezcla(bruma, color, (0.30, 0.30, 0.40))
    t.links.new(color, t.nodes["Principled BSDF"].inputs["Base Color"])

    na, nr = 640, 46
    r0, r1 = 185.0, 340.0
    v, f = [], []
    for i in range(na + 1):
        ang = 2 * math.pi * i / na
        aro = Vector((math.cos(ang), math.sin(ang), 0))
        cresta = 40 + 30 * noise.noise(aro * 3.4 + Vector((0, 0, 5.0))) + \
            16 * noise.noise(aro * 10.5 + Vector((0, 0, 9.0)))
        for j in range(nr + 1):
            s = j / nr
            r = r0 + (r1 - r0) * s
            x, y = r * math.cos(ang), r * math.sin(ang)
            perfil = math.sin(math.pi * min(1.0, s * 1.15)) ** 1.25
            arrugas = noise.fractal(Vector((x * 0.028, y * 0.028, 0)), 0.9, 2.1, 5)
            v.append((x, y, max(0.0, (cresta + arrugas * 17) * perfil) - 0.3))
    for i in range(na):
        for j in range(nr):
            p = i * (nr + 1) + j
            f.append((p, p + 1, p + nr + 2, p + nr + 1))
    me = malla("montanas", v, f, roca)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    objeto("montanas", me, col)


# ---------------------------------------------------------------- cielo y sol
def atardecer(scene):
    sol = bpy.data.objects["sol"]
    sol.rotation_euler = (math.radians(77), 0, math.radians(-48))
    sol.data.energy, sol.data.color = 5.2, (1.0, 0.62, 0.33)
    sol.data.angle = math.radians(1.2)

    mundo = bpy.data.worlds.new("atardecer")
    mundo.use_nodes = True
    scene.world = mundo
    t = mundo.node_tree
    fondo = t.nodes["Background"]
    coords = t.nodes.new("ShaderNodeTexCoord")
    sep = t.nodes.new("ShaderNodeSeparateXYZ")
    t.links.new(coords.outputs["Generated"], sep.inputs[0])
    rampa = t.nodes.new("ShaderNodeValToRGB")
    t.links.new(sep.outputs[2], rampa.inputs[0])
    e = rampa.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.90, 0.42, 0.20, 1)
    e[1].position, e[1].color = 0.75, (0.07, 0.12, 0.30, 1)
    for pos, color in ((0.12, (0.88, 0.52, 0.36, 1)), (0.28, (0.40, 0.37, 0.52, 1))):
        rampa.color_ramp.elements.new(pos).color = color

    escala = t.nodes.new("ShaderNodeVectorMath")
    escala.operation = "MULTIPLY"
    escala.inputs[1].default_value = (1.6, 1.6, 6.5)
    t.links.new(coords.outputs["Generated"], escala.inputs[0])
    nubes = t.nodes.new("ShaderNodeTexNoise")
    nubes.inputs["Scale"].default_value = 1.0
    nubes.inputs["Detail"].default_value = 11
    nubes.inputs["Roughness"].default_value = 0.66
    t.links.new(escala.outputs[0], nubes.inputs["Vector"])

    def rango(valor, de, a):
        n = t.nodes.new("ShaderNodeMapRange")
        n.clamp = True
        t.links.new(valor, n.inputs["Value"])
        n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = de, a
        return n.outputs[0]

    color_nube = t.nodes.new("ShaderNodeValToRGB")
    t.links.new(sep.outputs[2], color_nube.inputs[0])
    c = color_nube.color_ramp.elements
    c[0].position, c[0].color = 0.05, (1.15, 0.50, 0.26, 1)
    c[1].position, c[1].color = 0.45, (0.30, 0.20, 0.30, 1)
    mezcla = t.nodes.new("ShaderNodeMix")
    mezcla.data_type = "RGBA"
    t.links.new(rango(nubes.outputs[0], 0.47, 0.68), mezcla.inputs[0])
    t.links.new(rampa.outputs[0], mezcla.inputs[6])
    t.links.new(color_nube.outputs[0], mezcla.inputs[7])
    t.links.new(mezcla.outputs[2], fondo.inputs["Color"])
    fondo.inputs["Strength"].default_value = 0.95


def construir(g):
    sembrar(g)
    camino(g)
    arbol(g)
    cerca(g)
    bosque(g)
    montanas(g)
    atardecer(bpy.context.scene)
    for cam in bpy.data.cameras:
        cam.clip_end = 1000
