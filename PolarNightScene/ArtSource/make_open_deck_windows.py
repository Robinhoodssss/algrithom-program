import bpy, math
from pathlib import Path

root = Path(__file__).parent
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(root/'UpperArt.fbx'))
bpy.ops.object.select_all(action='DESELECT')
for obj in bpy.context.scene.objects:
    if obj.type == 'MESH' and 'ceiling rib' not in obj.name.lower():
        obj.select_set(True)
removed = [obj.name for obj in bpy.context.scene.objects if 'ceiling rib' in obj.name.lower()]
assert len(removed) == 2, removed
bpy.ops.export_scene.fbx(filepath=str(root/'Galley_OpenStructure.fbx'),use_selection=True,
                         mesh_smooth_type='FACE',add_leaf_bones=False)

for name, radius in [('Suite_Round_Window_Bay',.525),('Galley_Round_Window_Bay',.325)]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ivory=bpy.data.materials.new('Ivory')
    frame=bpy.data.materials.new('Bronze')
    gilt=bpy.data.materials.new('Gilt')
    n=64
    angles=[math.tau*i/n for i in range(n)]
    angles+= [math.atan2(z,x)%math.tau for z in (-.8,.8) for x in (-.95,.95)]
    angles=sorted(set(angles))
    n=len(angles)
    v=[]
    for y in (-.09,.09):
        for outer in (True,False):
            for a in angles:
                x,z=math.cos(a),math.sin(a)
                r=min(.95/max(abs(x),1e-5),.8/max(abs(z),1e-5)) if outer else radius
                v.append((x*r,y,z*r))
    faces=[]
    for i in range(n):
        j=(i+1)%n
        faces.extend([(i,j,j+n,i+n),(2*n+i,3*n+i,3*n+j,2*n+j),
                      (i,2*n+i,2*n+j,j),(n+i,n+j,3*n+j,3*n+i)])
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(v,[],faces)
    mesh.update()
    wall=bpy.data.objects.new('Window bay with open circular aperture',mesh)
    bpy.context.collection.objects.link(wall)
    mesh.materials.append(ivory)
    def torus(major,minor,y,mat):
        bpy.ops.mesh.primitive_torus_add(major_segments=64,minor_segments=12,location=(0,y,0),
                                         rotation=(math.pi/2,0,0),major_radius=major,minor_radius=minor)
        obj=bpy.context.object
        obj.data.materials.append(mat)
        for face in obj.data.polygons:
            face.use_smooth=True
    for y in (-.105,.105):
        torus(radius+.044,.047,y,frame)
        torus(radius+.084,.015,y,gilt)
        torus(radius+.019,.012,y,gilt)
        for j in range(12):
            a=j*math.tau/12
            bpy.ops.mesh.primitive_uv_sphere_add(segments=10,ring_count=6,radius=.021,
                           location=((radius+.076)*math.cos(a),y*1.31,(radius+.076)*math.sin(a)))
            rivet=bpy.context.object
            rivet.scale=(1.,.57,1.)
            rivet.data.materials.append(gilt)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.fbx(filepath=str(root/f'{name}.fbx'),use_selection=True,
                             mesh_smooth_type='FACE',add_leaf_bones=False)

