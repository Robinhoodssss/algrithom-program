from pathlib import Path
import bpy
root = Path(__file__).parent
bpy.ops.wm.open_mainfile(filepath=r'D:/algrithom program/teamprojectball/ArtSource/Titanic_Blockout.blend')
for collection, filename, edits in (
    ('Upper','UpperArt',{'Captain desk':'Counter'}),
    ('Middle','MiddleArt',{'Cargo crate':'Cargo'}),
):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in bpy.data.collections[collection].objects:
        for prefix, surface in edits.items():
            if obj.name.startswith(prefix):
                material=bpy.data.materials.get(surface) or bpy.data.materials.new(surface)
                obj.data.materials.clear()
                obj.data.materials.append(material)
                break
        obj.select_set(True)
    bpy.ops.export_scene.fbx(filepath=str(root/f'{filename}.fbx'), use_selection=True,
                             mesh_smooth_type='FACE', add_leaf_bones=False)

