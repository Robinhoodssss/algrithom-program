"""Original range hood, glazed splashback and scullery fittings, in metres."""
import math
from pathlib import Path
import bpy

root=Path(__file__).parent
def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return {m:bpy.data.materials.new(m) for m in ('Ivory','Iron','Copper','Wood','Brass')}
def finish(obj,mat,r=.008):
    obj.data.materials.append(mats[mat])
    if r:
        mod=obj.modifiers.new('Rolled edge','BEVEL')
        mod.width=r
        mod.segments=3
        obj.modifiers.new('Face normals','WEIGHTED_NORMAL')
def block(x,y,z,w,d,h,mat,r=.008):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z))
    obj=bpy.context.object
    obj.dimensions=(w,d,h)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    finish(obj,mat,r)
def ring(x,y,z,r,thick,mat):
    bpy.ops.mesh.primitive_torus_add(location=(x,y,z),major_radius=r,minor_radius=thick,
                                    major_segments=32,minor_segments=8)
    finish(bpy.context.object,mat,0)
def tube(points,r,mat):
    curve=bpy.data.curves.new('Bent pipe','CURVE')
    curve.dimensions='3D'
    curve.bevel_depth=r
    curve.bevel_resolution=3
    spline=curve.splines.new('POLY')
    spline.points.add(len(points)-1)
    for vertex,point in zip(spline.points,points): vertex.co=(*point,1)
    obj=bpy.data.objects.new('Pipe',curve)
    bpy.context.collection.objects.link(obj)
    curve.materials.append(mats[mat])
def export(name):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.convert(target='MESH')
    bpy.ops.export_scene.fbx(filepath=str(root/(name+'.fbx')),use_selection=True,mesh_smooth_type='FACE')

mats=start()
block(0,0,1.61,3.88,.065,1.04,'Iron')
for row in range(6):
    # Clipped half tiles at the ends of alternating courses.
    edges=[-1.89]+[x*.38+(.19 if row%2 else 0) for x in range(-5,6)
                    if -1.88<x*.38+(.19 if row%2 else 0)<1.88]+[1.89]
    for a,b in zip(edges,edges[1:]):
        block((a+b)/2,-.047,1.18+row*.161,b-a-.011,.047,.150,'Ivory')
verts=[(x,y,z) for z,w,ys in ((2.09,1.98,(-1.18,.08)),(2.62,1.58,(-.44,.04)))
       for x,y in ((-w,ys[0]),(w,ys[0]),(w,ys[1]),(-w,ys[1]))]
data=bpy.data.meshes.new('Pressed sheet canopy')
data.from_pydata(verts,[],[(0,3,2,1),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)])
obj=bpy.data.objects.new('Range canopy',data)
bpy.context.collection.objects.link(obj)
finish(obj,'Iron',.024)
block(0,-1.18,2.09,4.0,.065,.085,'Copper')
for x in (-1.84,-.68,.68,1.84):
    tube([(x,-1.18,2.12),(x*.80,-.445,2.63)],.012,'Copper')
for x in (-.98,.98):
    block(x,-.18,2.84,.39,.40,.45,'Iron')
tube([(-1.87,-.11,1.80),(1.87,-.11,1.80)],.018,'Brass')
for x in (-1.4,-.75,-.29,.92,1.44):
    tube([(x,-.10,1.80),(x,-.131,1.62),(x,-.13,1.52)],.010,'Iron')
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,location=(x,-.14,1.51))
    bpy.context.object.scale=(.040,.021,.064)
    finish(bpy.context.object,'Copper',0)
export('Galley_Range_Canopy')

mats=start()
block(0,0,.48,3.16,.73,.90,'Wood',.018)
for x in (-1.15,-.38,.38,1.15):
    block(x,-.38,.49,.70,.04,.72,'Iron')
    block(x,-.404,.49,.59,.025,.59,'Wood')
    block(x,-.433,.72,.14,.05,.022,'Brass')
block(.65,0,.955,1.9,.81,.055,'Ivory')
# Deep enamel basin with a visible interior and a drain.
for x in (-1.57,-.32): block(x,0,.91,.06,.81,.16,'Ivory')
for y in (-.385,.385): block(-.95,y,.91,1.25,.055,.16,'Ivory')
block(-.95,0,.847,1.23,.70,.024,'Iron')
ring(-.95,0,.863,.045,.009,'Brass')
tube([(-.96,.32,.98),(-.96,.32,1.32)]+
     [(-.96,.16+.16*math.cos(i*math.pi/16),1.32+.16*math.sin(i*math.pi/16)) for i in range(17)]+
     [(-.96,0,1.24)],.018,'Brass')
for y in (.28,-.28): block(.67,y,.99,1.70,.023,.014,'Brass')
for x in (.60,1.15):
    for i in range(5): ring(x,.04,1.005+i*.022,.176-i*.001,.015,'Ivory')
block(0,.38,1.78,3.20,.36,.055,'Wood')
for x in (-1.25,0,1.25):
    tube([(x,.48,1.53),(x,.24,1.74)],.020,'Brass')
for i in range(7):
    x=-1.13+i*.37
    bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=.09,depth=.19,location=(x,.36,1.90))
    finish(bpy.context.object,'Ivory')
    ring(x,.36,2.0,.083,.010,'Copper')
export('Galley_Scullery')
