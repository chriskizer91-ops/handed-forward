# Bake soft ambient occlusion for Wick: unwrap all 77 of his parts into one atlas and bake shadowing
# from the assembled figure (plus the ground), then export the same geometry with its new UVs.
import bpy, math, os, json, struct, base64, time
import numpy as np
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
RES = int(os.environ.get('RES', 2048))
t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
SC = bpy.context.scene; SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = int(os.environ.get('AO_SAMPLES', 96))
bpy.ops.import_scene.gltf(filepath=os.path.join(OUT, 'wick_parts.glb'))
obs = [o for o in bpy.data.objects if o.type == 'MESH']
print('parts', len(obs))
# texel density: favour the parts that are big and seen up close
area = lambda o: sum(p.area for p in o.data.polygons) * max(o.scale) ** 2
for o in obs:
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.003, scale_to_bounds=False, correct_aspect=True)
    bpy.ops.object.mode_set(mode='OBJECT')
    uv = o.data.uv_layers.active.data; a = np.zeros(len(uv) * 2); uv.foreach_get('uv', a); a = a.reshape(-1, 2)
    s = max(o.scale) ; a = (a - a.mean(0)) * s; uv.foreach_set('uv', a.ravel())
bpy.ops.object.select_all(action='DESELECT')
for o in obs: o.select_set(True)
bpy.context.view_layer.objects.active = obs[0]
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.pack_islands(margin=0.003, rotate=True, scale=True)
bpy.ops.object.mode_set(mode='OBJECT')
img = bpy.data.images.new('ao', RES, RES, alpha=False); img.generated_color = (1, 1, 1, 1); img.colorspace_settings.name = 'Non-Color'
for o in obs:
    mat = bpy.data.materials.new(o.name + '_b'); nt = mat.node_tree; tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img; nt.nodes.active = tn
    o.data.materials.clear(); o.data.materials.append(mat)
bpy.ops.mesh.primitive_plane_add(size=4, location=(0, 0, 0)); ground = bpy.context.active_object
SC.world = SC.world or bpy.data.worlds.new('w'); SC.world.light_settings.distance = 0.12
for i, o in enumerate(obs):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type='AO', margin=4, use_clear=False)
print(f'baked in {time.time() - t0:.0f}s')
img.filepath_raw = os.path.join(OUT, 'wick_ao.png'); img.file_format = 'PNG'; img.save()
bpy.data.objects.remove(ground)
bpy.ops.object.select_all(action='DESELECT')
for o in obs: o.select_set(True); o.data.materials.clear()
glb = os.path.join(OUT, 'wick_uv.glb')
bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_materials='NONE', export_normals=True, export_texcoords=True, export_yup=True)
b = open(glb, 'rb').read(); _, _, length = struct.unpack('<III', b[:12]); off = 12; js = binc = None
while off < length:
    cl, ct = struct.unpack('<II', b[off:off + 8]); d = b[off + 8:off + 8 + cl]; off += 8 + cl
    if ct == 0x4E4F534A: js = json.loads(d.decode().rstrip(' \x00'))
    elif ct == 0x004E4942: binc = d
js['buffers'][0]['uri'] = 'data:application/octet-stream;base64,' + base64.b64encode(binc).decode()
open(os.path.join(OUT, 'wick_mesh.json'), 'w').write(json.dumps(js, separators=(',', ':')))
print('done', len(obs), 'parts')
