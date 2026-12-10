"""Fase 4: materiales procedurales (pintura gastada, madera, ladrillo, teja, piedra, vidrio).

Lo importa home.py; no se ejecuta solo. Las texturas usan la posición en el mundo,
así que no hacen falta mapas UV ni imágenes externas.
"""
import bpy


class Arbol:
    """Atajos para armar nodos sobre un material ya creado."""

    def __init__(self, nombre):
        m = bpy.data.materials[nombre]
        self.t = m.node_tree
        self.bsdf = self.t.nodes["Principled BSDF"]
        self.base = tuple(self.bsdf.inputs["Base Color"].default_value)[:3]
        self.pos = self.nodo("ShaderNodeNewGeometry").outputs["Position"]

    def nodo(self, tipo):
        return self.t.nodes.new(tipo)

    def une(self, salida, entrada):
        self.t.links.new(salida, entrada)

    def ruido(self, escala, detalle=6.0, aspereza=0.6):
        """Ruido con escala distinta por eje: escala = (x, y, z) en repeticiones por metro."""
        mult = self.nodo("ShaderNodeVectorMath")
        mult.operation = "MULTIPLY"
        mult.inputs[1].default_value = escala
        self.une(self.pos, mult.inputs[0])
        n = self.nodo("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = 1.0
        n.inputs["Detail"].default_value = detalle
        n.inputs["Roughness"].default_value = aspereza
        self.une(mult.outputs[0], n.inputs["Vector"])
        return n.outputs[0]

    def rango(self, valor, de, a, hacia=(0.0, 1.0)):
        r = self.nodo("ShaderNodeMapRange")
        r.clamp = True
        self.une(valor, r.inputs["Value"])
        r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = de, a
        r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = hacia
        return r.outputs[0]

    def por(self, a, b):
        m = self.nodo("ShaderNodeMath")
        m.operation = "MULTIPLY"
        self.une(a, m.inputs[0])
        if isinstance(b, float):
            m.inputs[1].default_value = b
        else:
            self.une(b, m.inputs[1])
        return m.outputs[0]

    def mezcla(self, factor, a, b):
        m = self.nodo("ShaderNodeMix")
        m.data_type = "RGBA"
        self.une(factor, m.inputs[0])
        for entrada, valor in ((m.inputs[6], a), (m.inputs[7], b)):
            if isinstance(valor, tuple):
                entrada.default_value = (*valor, 1)
            else:
                self.une(valor, entrada)
        return m.outputs[2]

    def altura(self, z0, z1, hacia=(1.0, 0.0)):
        sep = self.nodo("ShaderNodeSeparateXYZ")
        self.une(self.pos, sep.inputs[0])
        return self.rango(sep.outputs[2], z0, z1, hacia)

    def fin(self, color, rugosidad, relieve=None, fuerza=0.4, distancia=0.01):
        self.une(color, self.bsdf.inputs["Base Color"])
        self.bsdf.inputs["Roughness"].default_value = rugosidad
        if relieve is not None:
            b = self.nodo("ShaderNodeBump")
            b.inputs["Strength"].default_value = fuerza
            b.inputs["Distance"].default_value = distancia
            self.une(relieve, b.inputs["Height"])
            self.une(b.outputs[0], self.bsdf.inputs["Normal"])


def tono(c, f):
    return tuple(min(1.0, v * f) for v in c)


def pintura(nombre, desconchado):
    a = Arbol(nombre)
    veta = a.ruido((1.6, 1.6, 38.0))
    manchas = a.ruido((0.55, 0.55, 0.75))
    chorreo = a.ruido((9.0, 9.0, 0.5), 4.0)
    color = a.mezcla(a.rango(manchas, 0.42, 0.68), a.base, tono(a.base, 0.66))
    color = a.mezcla(a.rango(chorreo, 0.55, 0.75, (0.0, 0.7)), color, (0.17, 0.14, 0.10))
    # salpicadura de tierra cerca del suelo
    sucio = a.por(a.altura(0.35, 1.5), a.rango(a.ruido((3.0, 3.0, 3.0)), 0.35, 0.65))
    color = a.mezcla(sucio, color, (0.15, 0.10, 0.055))
    # pintura caída: asoma la madera gris
    pelado = a.rango(a.ruido((2.6, 2.6, 17.0), 8.0, 0.68), 0.66 - desconchado, 0.69 - desconchado)
    madera = a.mezcla(a.rango(veta, 0.35, 0.65), (0.10, 0.078, 0.055), (0.23, 0.19, 0.14))
    color = a.mezcla(pelado, color, madera)
    a.fin(color, 0.82, veta, 0.45, 0.006)


def madera(nombre, c1, c2, escala, rugosidad=0.75, tablas=None):
    a = Arbol(nombre)
    veta = a.ruido(escala)
    color = a.mezcla(a.rango(veta, 0.35, 0.65), c1, c2)
    desgaste = a.rango(a.ruido((1.1, 1.1, 1.1)), 0.45, 0.7)
    color = a.mezcla(desgaste, color, tono(c2, 1.35))
    if tablas:                                  # juntas entre duelas, a lo largo de Y
        sep = a.nodo("ShaderNodeSeparateXYZ")
        a.une(a.pos, sep.inputs[0])
        fr = a.nodo("ShaderNodeMath")
        fr.operation = "FRACT"
        a.une(a.por(sep.outputs[0], 1.0 / tablas), fr.inputs[0])
        color = a.mezcla(a.rango(fr.outputs[0], 0.0, 0.07, (1.0, 0.0)), color, (0.02, 0.015, 0.01))
    a.fin(color, rugosidad, veta, 0.4, 0.006)


def granulado(nombre, escala, grano, contraste, extra=None, rugosidad=0.9, relieve=0.5):
    """Ladrillo, teja, piedra y mortero: variación de tono, manchas y grano."""
    a = Arbol(nombre)
    manchas = a.ruido((escala,) * 3)
    fino = a.ruido((grano,) * 3, 3.0)
    color = a.mezcla(a.rango(manchas, 0.38, 0.62), tono(a.base, 1 - contraste),
                     tono(a.base, 1 + contraste))
    if extra:
        extra_color, esc, desde, hasta = extra
        color = a.mezcla(a.rango(a.ruido((esc,) * 3, 8.0, 0.7), desde, hasta), color, extra_color)
    a.fin(color, rugosidad, fino, relieve, 0.008)


def cielo(scene):
    """Cielo en degradado cálido: da color a la luz de relleno y reflejo a los vidrios."""
    t = scene.world.node_tree
    fondo = t.nodes["Background"]
    coords = t.nodes.new("ShaderNodeTexCoord")
    sep = t.nodes.new("ShaderNodeSeparateXYZ")
    rampa = t.nodes.new("ShaderNodeValToRGB")
    t.links.new(coords.outputs["Generated"], sep.inputs[0])
    t.links.new(sep.outputs[2], rampa.inputs[0])
    e = rampa.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.80, 0.55, 0.36, 1)
    e[1].position, e[1].color = 0.55, (0.16, 0.27, 0.52, 1)
    medio = rampa.color_ramp.elements.new(0.16)
    medio.color = (0.66, 0.64, 0.68, 1)
    t.links.new(rampa.outputs[0], fondo.inputs["Color"])
    fondo.inputs["Strength"].default_value = 0.85


def aplicar(g):
    for nombre in ("muro", "tabla_1", "tabla_2", "tabla_3"):
        pintura(nombre, 0.065)
    pintura("marco", 0.045)
    madera("porche", (0.13, 0.10, 0.072), (0.27, 0.22, 0.16), (14.0, 1.4, 14.0), tablas=0.19)
    madera("puerta", (0.075, 0.032, 0.014), (0.20, 0.095, 0.04), (22.0, 22.0, 1.6), 0.55)
    madera("puerta_tablero", (0.12, 0.055, 0.022), (0.30, 0.15, 0.065), (22.0, 22.0, 1.6), 0.5)
    for i in (1, 2, 3):
        granulado(f"ladrillo_{i}", 5.0, 70.0, 0.35, ((0.05, 0.032, 0.026), 1.3, 0.56, 0.72))
        granulado(f"teja_{i}", 2.4, 55.0, 0.32, ((0.10, 0.11, 0.045), 1.1, 0.60, 0.74))
    for i in (1, 2):
        granulado(f"piedra_{i}", 3.5, 28.0, 0.38, ((0.055, 0.075, 0.025), 2.2, 0.58, 0.70),
                  relieve=0.9)
    granulado("mortero", 4.0, 90.0, 0.2)
    granulado("metal", 3.0, 60.0, 0.25, ((0.20, 0.07, 0.02), 3.0, 0.52, 0.66), rugosidad=0.5,
              relieve=0.2)
    granulado("terreno", 0.35, 9.0, 0.5, ((0.30, 0.22, 0.09), 1.6, 0.46, 0.66), relieve=0.8)

    v = Arbol("vidrio")
    polvo = v.rango(v.ruido((3.0, 3.0, 2.0)), 0.45, 0.75, (0.02, 0.22))
    v.une(polvo, v.bsdf.inputs["Roughness"])
    v.bsdf.inputs["Base Color"].default_value = (0.012, 0.018, 0.022, 1)
    v.bsdf.inputs["IOR"].default_value = 2.1       # más reflejo que un vidrio real

    cielo(bpy.context.scene)


def usar_cycles(scene, muestras=128):
    """Activa Cycles en la GPU si se puede; si no, queda en CPU."""
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for tipo in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = tipo
        except TypeError:
            continue
        prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == tipo]
        if gpus:
            for d in prefs.devices:
                d.use = d.type == tipo
            scene.cycles.device = "GPU"
            print("CYCLES", tipo, [d.name for d in gpus])
            break
    else:
        print("CYCLES CPU")
    scene.cycles.samples = muestras
    scene.cycles.use_denoising = True
