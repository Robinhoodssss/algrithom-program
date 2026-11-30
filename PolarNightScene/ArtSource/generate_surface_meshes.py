from pathlib import Path
import bpy, math, random, struct, zlib

root = Path(__file__).parent

bpy.ops.wm.open_mainfile(filepath=r'D:/algrithom program/teamprojectball/ArtSource/Titanic_Blockout.blend')
bpy.ops.object.select_all(action='DESELECT')
for obj in bpy.data.collections['Lower'].objects:
    if not obj.name.startswith(('Broken rail target','Mooring bollard')):
        obj.select_set(True)
assert len(bpy.context.selected_objects) == 5
bpy.ops.export_scene.fbx(filepath=str(root/'LowerDressed.fbx'), use_selection=True,
                         mesh_smooth_type='FACE', add_leaf_bones=False)
bpy.ops.wm.read_factory_settings(use_empty=True)

def export_mesh(name, vertices, polygons, uv_at=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], polygons)
    mesh.update()
    if uv_at:
        uv = mesh.uv_layers.new()
        for loop in mesh.loops:
            uv.data[loop.index].uv = uv_at(vertices[loop.vertex_index])
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(filepath=str(root/f'{name}.fbx'), use_selection=True,
                             mesh_smooth_type='FACE', add_leaf_bones=False)

rng = random.Random(11)
for idx in range(3):
    count = 9 + idx
    ring = []
    for j in range(count):
        angle = math.tau*(j+rng.uniform(-.19,.19))/count
        radius = rng.uniform(.76,1.18)
        ring.append((math.cos(angle)*radius, math.sin(angle)*radius, rng.uniform(-.02,.035)))
    vertices = [(x*.8,y*.83,z+.09) for x,y,z in ring]
    vertices += [(x,y,z) for x,y,z in ring]
    vertices += [(x*.88,y*.91,z-.14) for x,y,z in ring]
    vertices += [(0,0,.13)]
    faces = [(j,(j+1)%count,3*count) for j in range(count)]
    for row in range(2):
        n = count * row
        faces.extend((n+j,n+count+j,n+count+(j+1)%count,n+(j+1)%count) for j in range(count))
    export_mesh(f'Floe_{idx+1}', vertices, faces, lambda p: (.48*p[0]+.5,.48*p[1]+.5))

# Periodic height gradients give the water surface two independently scrolling normal samples.
n=256
rows=[]
waves=[(1,5,.68,.5),(4,-9,.29,2.1),(7,11,.16,3.7),(17,-15,.09,.82),(3,2,.48,1.4),(13,5,.08,2.6)]
for y in range(n):
    row=bytearray((0,))
    for x in range(n):
        gradients=[(a,b,w*math.cos(math.tau*(a*x+b*y)/n+p)) for a,b,w,p in waves]
        nx=-0.042*sum(a*v for a,b,v in gradients)
        ny=0.042*sum(b*v for a,b,v in gradients)
        mag=math.sqrt(nx*nx+ny*ny+1)
        row.extend(round((v/mag*.5+.5)*255) for v in (nx,ny,1))
    rows.append(row)
def block(typ,data):
    return struct.pack('>I',len(data))+typ+data+struct.pack('>I',zlib.crc32(typ+data))
png=b'\x89PNG\r\n\x1a\n'
png+=block(b'IHDR',struct.pack('>IIBBBBB',n,n,8,2,0,0,0))
png+=block(b'IDAT',zlib.compress(b''.join(rows),9))
(root/'Water_NormalDX.png').write_bytes(png+block(b'IEND',b''))



