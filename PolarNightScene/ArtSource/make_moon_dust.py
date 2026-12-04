import math
import random
from pathlib import Path
import bpy

# A single draw per window. The UE material moves each mote in world space.
bpy.ops.wm.read_factory_settings(use_empty=True)
rng=random.Random(1912)
vertices=[]
faces=[]
for i in range(43):
    x=rng.uniform(.08,3.25)
    angle=rng.uniform(0,math.tau)
    radius=(.21+.09*x)*math.sqrt(rng.random())
    y,z=radius*math.cos(angle),radius*math.sin(angle)
    size=rng.uniform(.002,.006)
    start=len(vertices)
    vertices.extend((x+a*size,y+b*size,z+c*size) for a,b,c in
                    ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)))
    for a,b in ((0,2),(2,1),(1,3),(3,0)):
        faces.extend(((start+a,start+b,start+4),(start+b,start+a,start+5)))
data=bpy.data.meshes.new('Suspended dust')
data.from_pydata(vertices,[],faces)
obj=bpy.data.objects.new('Illuminated dust motes',data)
bpy.context.collection.objects.link(obj)
obj.select_set(True)
bpy.ops.export_scene.fbx(filepath=str(Path(__file__).with_name('Moonlit_Dust.fbx')),use_selection=True)
