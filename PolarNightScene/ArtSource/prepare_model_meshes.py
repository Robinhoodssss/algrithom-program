import bpy
from mathutils import Vector
from pathlib import Path

root = Path(__file__).parent
sources = (
  ('Stove','cast_iron_stove_lod0.glb',''),
  ('BrassPot','brass_pot_01/brass_pot_01.gltf',''),
  ('DayBed','vintage_day_bed/vintage_day_bed.gltf',''),
  ('Suitcase','vintage_suitcase/vintage_suitcase.gltf','vintage_suitcase_01'),
  ('Lantern','Lantern_01/Lantern_01.gltf',''),
)
for name, source, prefix in sources:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(root/source))
    bpy.ops.object.select_all(action='DESELECT')
    meshes = [obj for obj in bpy.context.scene.objects
              if obj.type == 'MESH' and (not prefix or obj.name.startswith(prefix))]
    assert meshes, name
    for obj in meshes:
        matrix = obj.matrix_world.copy()
        obj.parent = None
        obj.matrix_world = matrix
        obj.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes)>1:
        bpy.ops.object.join()
    obj=bpy.context.object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    low=Vector([min(v.co[i] for v in obj.data.vertices) for i in range(3)])
    high=Vector([max(v.co[i] for v in obj.data.vertices) for i in range(3)])
    offset=Vector(((low.x+high.x)/2,(low.y+high.y)/2,low.z))
    for vert in obj.data.vertices:
        vert.co-=offset
    obj.name=name
    print('MODEL',name,[round(v,3) for v in high-low],[slot.name for slot in obj.material_slots])
    bpy.ops.export_scene.fbx(filepath=str(root/f'{name}.fbx'), use_selection=True,
                             mesh_smooth_type='FACE', add_leaf_bones=False)

