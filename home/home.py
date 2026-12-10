"""La granja (inspirada en The Last of Us Part II). Fase 5: volumen, huecos, relieve (detalles.py), materiales (materiales.py) y entorno (entorno.py).

Uso, desde esta carpeta:
    blender -b --factory-startup --python home.py
    blender -b --factory-startup --python home.py -- portada     (solo esa vista)

Sobrescribe home.blend y render/: los cambios hechos a mano se pierden.

Ejes: X = ancho del frente, Y = fondo (el frente mira hacia -Y), Z = altura.
Medidas en metros, estimadas a ojo a partir de las referencias.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

# ---------------------------------------------------------------- medidas
# Volumen principal (2 pisos, frontón al frente)
P_FRENTE, P_FONDO, P_ALERO, P_CUMBRE = 6.5, 9.0, 5.9, 8.6
# Ala (1 piso, retirada, a la izquierda)
A_FRENTE, A_FONDO, A_ALERO, A_CUMBRE = 8.5, 6.0, 3.4, 5.4
# Porche
POR_FONDO, POR_PISO, POR_TECHO = 2.2, 0.6, 3.15
POR_X = [-8.4, -5.85, -3.1, -1.5, -0.1]  # postes; el vano de la puerta va entre -3.1 y -1.5
ESCALON_X = -2.3                      # centro de los escalones (frente a la puerta)
# Chimenea
CH_BASE, CH_ARRIBA, CH_SALIENTE, CH_QUIEBRE, CH_ALTO = 1.8, 1.15, 0.6, 3.0, 6.3
# Techos
VOLADO, GROSOR = 0.35, 0.12
MURO = 0.2                            # grosor de los muros
PISO = POR_PISO                       # piso de la planta baja
# Huecos: (centro a lo largo del muro, altura inferior, ancho, alto, tipo)
# En muros frontal/trasero el centro es X; en los laterales es Y.
HUECOS = {
    "principal_frente": [(3.25, 3.90, 0.90, 1.30, "ventana"),
                         (2.80, 1.35, 0.80, 1.45, "ventana"), (3.70, 1.35, 0.80, 1.45, "ventana")],
    "principal_derecha": [(2.3, 1.35, 1.0, 1.45, "ventana"), (6.4, 1.35, 1.0, 1.45, "ventana"),
                          (2.3, 3.90, 0.9, 1.30, "ventana"), (6.4, 3.90, 0.9, 1.30, "ventana")],
    "principal_izquierda": [(1.1, 3.90, 0.9, 1.30, "ventana")],
    "principal_atras": [(1.8, 3.90, 0.9, 1.30, "ventana"), (4.7, 3.90, 0.9, 1.30, "ventana"),
                        (1.8, PISO, 0.95, 2.1, "puerta"), (4.5, 1.35, 1.0, 1.45, "ventana")],
    "ala_frente": [(-6.75, 1.30, 0.90, 1.45, "ventana"), (-5.75, 1.30, 0.90, 1.45, "ventana"),
                   (-2.30, PISO, 0.95, 2.10, "puerta"), (-0.95, 1.30, 0.90, 1.45, "ventana")],
    "ala_atras": [(-6.5, 1.35, 1.0, 1.35, "ventana"), (-4.0, 1.35, 1.0, 1.35, "ventana"),
                  (-1.6, 1.35, 1.0, 1.35, "ventana")],
    "ala_izquierda": [(3.30, 1.35, 0.8, 1.35, "ventana"), (7.10, 1.35, 0.8, 1.35, "ventana")],
}

AQUI = os.path.dirname(os.path.abspath(__file__))
A_Y0 = POR_FONDO                      # frente del ala
A_Y1 = A_Y0 + A_FONDO
A_YM = (A_Y0 + A_Y1) / 2


# ---------------------------------------------------------------- utilidades
def material(nombre, color):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = 0.85
    m.diffuse_color = (*color, 1)
    return m


def coleccion(nombre):
    c = bpy.data.collections.new(nombre)
    bpy.context.scene.collection.children.link(c)
    return c


def malla(nombre, vertices, caras, mat, col):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(vertices, [], caras)
    me.validate()
    me.materials.append(mat)
    o = bpy.data.objects.new(nombre, me)
    col.objects.link(o)
    # Normales hacia afuera
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    o.select_set(False)
    return o


def prisma(nombre, perfil, eje, desde, hasta, mat, col):
    """Extruye un perfil 2D. eje="y": perfil en (x, z). eje="x": perfil en (y, z)."""
    n = len(perfil)
    if eje == "y":
        v = [(a, t, z) for t in (desde, hasta) for a, z in perfil]
    else:
        v = [(t, a, z) for t in (desde, hasta) for a, z in perfil]
    caras = [list(range(n)), list(range(n, 2 * n))]
    caras += [[i, (i + 1) % n, (i + 1) % n + n, i + n] for i in range(n)]
    return malla(nombre, v, caras, mat, col)


def caja(nombre, x0, x1, y0, y1, z0, z1, mat, col):
    return prisma(nombre, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], "y", y0, y1, mat, col)


def faldon(nombre, a_alero, z_alero, a_cumbre, z_cumbre, eje, desde, hasta, mat, col):
    """Un agua del techo: placa inclinada con grosor."""
    perfil = [(a_alero, z_alero), (a_cumbre, z_cumbre),
              (a_cumbre, z_cumbre + GROSOR), (a_alero, z_alero + GROSOR)]
    return prisma(nombre, perfil, eje, desde, hasta, mat, col)


def restar(objeto, cortador):
    """Resta un sólido a otro y borra el cortador."""
    mod = objeto.modifiers.new("resta", "BOOLEAN")
    mod.operation, mod.solver, mod.object = "DIFFERENCE", "EXACT", cortador
    bpy.context.view_layer.objects.active = objeto
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.meshes.remove(cortador.data)


def abrir(muros, lado, plano, hacia_dentro, col):
    """Corta los huecos de un lado y coloca vidrio u hoja de puerta."""
    eje_x = lado.endswith(("frente", "atras"))
    for n, (centro, z0, ancho, alto, tipo) in enumerate(HUECOS[lado], 1):
        a0, a1 = centro - ancho / 2, centro + ancho / 2

        def placa(nombre, desde, hasta, mat, destino):
            d0, d1 = sorted((plano + hacia_dentro * desde, plano + hacia_dentro * hasta))
            if eje_x:
                return caja(nombre, a0, a1, d0, d1, z0, z0 + alto, mat, destino)
            return caja(nombre, d0, d1, a0, a1, z0, z0 + alto, mat, destino)

        restar(muros, placa("cortador", -0.1, MURO + 0.1, muro, col))
        if tipo == "puerta":
            placa(f"{lado}_puerta_{n}", 0.09, 0.14, puerta, c_huecos)
        else:
            placa(f"{lado}_vidrio_{n}", 0.11, 0.13, vidrio, c_huecos)


def mirar(objeto, punto):
    objeto.rotation_euler = (Vector(punto) - objeto.location).to_track_quat("-Z", "Y").to_euler()


# ---------------------------------------------------------------- escena
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
for bloque in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
    for d in list(bloque):
        bloque.remove(d)
for c in list(bpy.data.collections):
    bpy.data.collections.remove(c)

scene = bpy.context.scene
scene.name = "home"
scene.unit_settings.system = "METRIC"

muro = material("muro", (0.55, 0.53, 0.49))
techo = material("techo", (0.09, 0.095, 0.11))
ladrillo = material("ladrillo", (0.28, 0.08, 0.05))
madera = material("porche", (0.72, 0.70, 0.65))
tierra = material("terreno", (0.22, 0.17, 0.09))

c_principal, c_ala = coleccion("principal"), coleccion("ala")
c_porche, c_chimenea = coleccion("porche"), coleccion("chimenea")
c_entorno = coleccion("entorno")
c_huecos = coleccion("puertas_y_vidrios")

vidrio = material("vidrio", (0.025, 0.04, 0.055))
vidrio.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.08
puerta = material("puerta", (0.16, 0.09, 0.05))

caja("terreno", -400, 400, -400, 400, -0.2, 0, tierra, c_entorno)

# Volumen principal: x de 0 a P_FRENTE, y de 0 a P_FONDO
xm = P_FRENTE / 2
p_muros = prisma("principal_muros",
       [(0, 0), (P_FRENTE, 0), (P_FRENTE, P_ALERO), (xm, P_CUMBRE), (0, P_ALERO)],
       "y", 0, P_FONDO, muro, c_principal)
restar(p_muros, prisma("cortador",
                       [(MURO, PISO), (P_FRENTE - MURO, PISO), (P_FRENTE - MURO, P_ALERO),
                        (xm, P_CUMBRE - 0.25), (MURO, P_ALERO)],
                       "y", MURO, P_FONDO - MURO, muro, c_principal))
abrir(p_muros, "principal_frente", 0, 1, c_principal)
abrir(p_muros, "principal_atras", P_FONDO, -1, c_principal)
abrir(p_muros, "principal_izquierda", 0, 1, c_principal)
abrir(p_muros, "principal_derecha", P_FRENTE, -1, c_principal)
caida = (P_CUMBRE - P_ALERO) / xm
for nombre, borde in (("principal_techo_izq", -VOLADO), ("principal_techo_der", P_FRENTE + VOLADO)):
    faldon(nombre, borde, P_ALERO - VOLADO * caida, xm, P_CUMBRE,
           "y", -VOLADO, P_FONDO + VOLADO, techo, c_principal)

# Ala: x de -A_FRENTE a 0, cumbrera a lo largo de X
a_muros = prisma("ala_muros",
       [(A_Y0, 0), (A_Y1, 0), (A_Y1, A_ALERO), (A_YM, A_CUMBRE), (A_Y0, A_ALERO)],
       "x", -A_FRENTE, 0, muro, c_ala)
restar(a_muros, prisma("cortador",
                       [(A_Y0 + MURO, PISO), (A_Y1 - MURO, PISO), (A_Y1 - MURO, A_ALERO),
                        (A_YM, A_CUMBRE - 0.25), (A_Y0 + MURO, A_ALERO)],
                       "x", -A_FRENTE + MURO, -MURO, muro, c_ala))
abrir(a_muros, "ala_frente", A_Y0, 1, c_ala)
abrir(a_muros, "ala_atras", A_Y1, -1, c_ala)
abrir(a_muros, "ala_izquierda", -A_FRENTE, 1, c_ala)
caida = (A_CUMBRE - A_ALERO) / (A_FONDO / 2)
for nombre, borde in (("ala_techo_frente", A_Y0 - VOLADO), ("ala_techo_atras", A_Y1 + VOLADO)):
    faldon(nombre, borde, A_ALERO - VOLADO * caida, A_YM, A_CUMBRE,
           "x", -A_FRENTE - VOLADO, 0, techo, c_ala)

# Porche a lo largo del frente del ala
caja("porche_piso", -A_FRENTE, 0, 0, A_Y0, POR_PISO - 0.15, POR_PISO, madera, c_porche)
faldon("porche_techo", -0.2, POR_TECHO - 0.35, A_Y0, POR_TECHO,
       "x", -A_FRENTE - 0.15, 0, techo, c_porche)
z_viga = POR_TECHO - 0.40
caja("porche_viga", -A_FRENTE, 0, 0.03, 0.17, z_viga - 0.16, z_viga, madera, c_porche)
for i in range(2):                    # escalones
    z = POR_PISO - 0.2 * (i + 1)
    caja(f"porche_escalon_{i + 1}", ESCALON_X - 0.7, ESCALON_X + 0.7, -0.3 * (i + 1), -0.3 * i, 0, z, madera, c_porche)

# Chimenea en el costado izquierdo del ala
x0, x1 = -A_FRENTE - CH_SALIENTE, -A_FRENTE
b, a = CH_BASE / 2, CH_ARRIBA / 2
prisma("chimenea",
       [(A_YM - b, 0), (A_YM + b, 0), (A_YM + b, CH_QUIEBRE), (A_YM + a, CH_QUIEBRE + 0.5),
        (A_YM + a, CH_ALTO), (A_YM - a, CH_ALTO), (A_YM - a, CH_QUIEBRE + 0.5), (A_YM - b, CH_QUIEBRE)],
       "x", x0, x1, ladrillo, c_chimenea)

# ---------------------------------------------------------------- relieve
sys.path.insert(0, AQUI)
sys.dont_write_bytecode = True
import detalles  # noqa: E402

detalles.construir(globals())

# ---------------------------------------------------------------- luz y cámaras
sol = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
sol.data.energy, sol.data.angle, sol.data.color = 3.2, math.radians(2), (1.0, 0.92, 0.80)
sol.rotation_euler = (math.radians(55), 0, math.radians(-30))
c_entorno.objects.link(sol)

mundo = bpy.data.worlds.new("cielo")
mundo.use_nodes = True
fondo = mundo.node_tree.nodes["Background"]
fondo.inputs["Color"].default_value = (0.42, 0.55, 0.75, 1)
fondo.inputs["Strength"].default_value = 0.7
scene.world = mundo


def camara(nombre, posicion, punto, lente):
    cam = bpy.data.objects.new(nombre, bpy.data.cameras.new(nombre))
    cam.data.lens = lente
    cam.location = posicion
    mirar(cam, punto)
    c_entorno.objects.link(cam)
    return cam


vistas = {
    "portada": camara("cam_portada", (-11.5, -27, 2.7), (0.6, 3, 4.1), 40),
    "aerea": camara("cam_aerea", (-25, -31, 17), (-0.5, 5, 1.5), 40),
    "esquina": camara("cam_esquina", (-17, -19, 4.5), (-1.2, 3, 3.4), 40),
    "frente": camara("cam_frente", (-1.3, -28, 3.8), (-1.3, 0, 3.8), 45),
    "lateral": camara("cam_lateral", (19, -17, 6.0), (-0.5, 3.5, 3.4), 42),
    "atras": camara("cam_atras", (16, 28, 7.0), (-1.0, 4.5, 3.0), 45),
    "chimenea": camara("cam_chimenea", (-24, -8, 4.0), (-5.0, 4.5, 3.2), 45),
    "porche": camara("cam_porche", (-9.5, -7.5, 2.4), (-3.2, 1.5, 1.8), 40),
}

import materiales  # noqa: E402

materiales.aplicar(globals())
materiales.usar_cycles(scene)
import entorno  # noqa: E402

entorno.construir(globals())
scene.render.resolution_x, scene.render.resolution_y = 1280, 720
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
SOLO = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
for nombre, cam in vistas.items():
    if SOLO and nombre not in SOLO:
        continue
    scene.camera = cam
    scene.render.filepath = os.path.join(AQUI, "render", f"fase5-{nombre}.png")
    bpy.ops.render.render(write_still=True)

PLANOS = {"principal_frente": (0, 1), "principal_atras": (P_FONDO, -1),
          "principal_izquierda": (0, 1), "principal_derecha": (P_FRENTE, -1),
          "ala_frente": (A_Y0, 1), "ala_atras": (A_Y1, -1), "ala_izquierda": (-A_FRENTE, 1)}
tapados = []
bpy.context.view_layer.update()
grafo = bpy.context.evaluated_depsgraph_get()
for lado, huecos in HUECOS.items():
    plano, dentro = PLANOS[lado]
    for centro, z0, ancho, alto, _ in huecos:
        a, z, o = centro + ancho * 0.18, z0 + alto * 0.37, plano - dentro * 0.2
        if lado.endswith(("frente", "atras")):
            origen, rumbo = Vector((a, o, z)), Vector((0, dentro, 0))
        else:
            origen, rumbo = Vector((o, a, z)), Vector((dentro, 0, 0))
        dio, _, _, _, obj, _ = scene.ray_cast(grafo, origen, rumbo, distance=0.45)
        if not dio or not (obj.name.startswith(("carpinteria", lado + "_"))):
            tapados.append((lado, centro, z0, obj.name if dio else None))
print("HUECOS", sum(map(len, HUECOS.values())), "TAPADOS", tapados)
print("OBJETOS", len(scene.objects), "CARAS", sum(len(o.data.polygons) for o in scene.objects if o.type == "MESH"))

scene.camera = vistas["portada"]
scene.render.filepath = "//render/home.png"
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(AQUI, "home.blend"))
