"""Editable round fishbowl and original goldfish, with a presentation camera."""
import math
from pathlib import Path
import random
import bpy
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
root=Path(__file__).resolve().parents[1]
out=root/'Hero'
out.mkdir(exist_ok=True)
def material(name,color,rough=.35,metal=0,transmission=0,ior=1.45):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1.)
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    for key,v in (('Base Color',(*color,1.)),('Roughness',rough),('Metallic',metal),
                  ('Transmission Weight',transmission),('IOR',ior)):
        bs.inputs[key].default_value=v
    return m
def finish(obj,name,mat):
    obj.name=name
    obj.data.materials.append(mat)
    for p in obj.data.polygons:p.use_smooth=True
    return obj
def orb(name,xyz,size,mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,location=xyz)
    ob=finish(bpy.context.object,name,mat)
    ob.scale=size
    return ob
def surface(name,verts,faces,mat):
    data=bpy.data.meshes.new(name)
    data.from_pydata(verts,[],faces)
    ob=bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(ob)
    return finish(ob,name,mat)
def lathe(name,profile,mat,inner=None):
    n=128
    verts,faces=[],[]
    for wall in (profile,inner):
        if wall is None:
            continue
        rings=[]
        for r,z in wall:
            start=len(verts)
            if r==0:
                verts.append((0,0,z))
                rings.append([start]*n)
            else:
                verts.extend((r*math.cos(i*math.tau/n),r*math.sin(i*math.tau/n),z) for i in range(n))
                rings.append(list(range(start,start+n)))
        for low,high in zip(rings,rings[1:]):
            for i in range(n):
                j=(i+1)%n
                faces.append(tuple(dict.fromkeys((low[i],low[j],high[j],high[i]))))
    ob=surface(name,verts,faces,mat)
    mod=ob.modifiers.new('Smooth glass profile','SUBSURF')
    mod.levels=2
    mod.render_levels=2
    return ob
def curve(name,points,r,mat,closed=False):
    data=bpy.data.curves.new(name,'CURVE')
    data.dimensions='3D'
    data.bevel_depth=r
    data.bevel_resolution=4
    spline=data.splines.new('BEZIER')
    spline.bezier_points.add(len(points)-1)
    for p,xyz in zip(spline.bezier_points,points):
        p.co=xyz
        p.handle_left_type=p.handle_right_type='AUTO'
    spline.use_cyclic_u=closed
    ob=bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(ob)
    data.materials.append(mat)
    return ob
def fin(name,center,points,mat):
    ob=surface(name,[center,*points],[(0,i+1,(i+1)%len(points)+1) for i in range(len(points))],mat)
    smooth=ob.modifiers.new('Rounded fin silhouette','SUBSURF')
    smooth.levels=smooth.render_levels=2
    mod=ob.modifiers.new('Fin thickness','SOLIDIFY')
    mod.thickness=.005
    return ob

glass=material('Hand-blown glass',(.982,.999,.995),.065,transmission=1.,ior=1.46)
water=material('Clear water',(.83,.985,.96),.035,transmission=1.,ior=1.333)
gold=material('Tangerine scales',(.94,.229,.027),.34)
belly=material('Gold underbelly',(1.,.52,.115),.42)
finmat=material('Vermilion fins',(.82,.142,.026),.41)
ribs=material('Gold fin rays',(1.,.34,.064),.4)
white=material('Warm ivory',(.97,.85,.57),.30)
iris=material('Brown iris',(.12,.037,.008),.22)
black=material('Dark pupil',(.007,.004,.009),.15)
brown=material('Fine mouth and gill line',(.25,.06,.02),.43)
glass_outside=[
 (0,.071),(.15,.071),(.233,.077),(.318,.12),(.422,.213),(.52,.348),
 (.566,.51),(.565,.65),(.521,.792),(.44,.921),(.334,1.012),(.212,1.067),
 (.095,1.094),(0,1.099)]
glass_inside=[
 (0,.102),(.15,.102),(.226,.105),(.307,.144),(.408,.227),(.504,.36),
 (.55,.51),(.549,.65),(.505,.785),(.427,.909),(.324,1.00),(.205,1.052),
 (.091,1.078),(0,1.083)]
lathe('Closed double-walled glass orb',glass_outside,glass,list(reversed(glass_inside)))
lathe('Water volume and meniscus',[
 (0,.118),(.22,.118),(.292,.151),(.393,.235),(.492,.372),(.538,.521),
 (.538,.653),(.518,.733),(.500,.739),(.477,.729),(.29,.728),(0,.728)],water)
bpy.ops.mesh.primitive_torus_add(major_segments=96,minor_segments=12,major_radius=.392,
                                minor_radius=.004,location=(0,0,.731))
finish(bpy.context.object,'Water surface ripple',water)
orb('Rounded goldfish',(.064,0,.426),(.272,.155,.179),gold)
orb('Soft golden belly',(.100,-.008,.365),(.231,.145,.114),belly)
orb('Warm snout',(.252,-.012,.405),(.105,.111,.065),gold)
fin('Split flowing tail',(-.359,.026,.437),[
 (-.146,.01,.428),(-.27,.044,.505),(-.393,.047,.620),(-.499,.012,.632),
 (-.49,-.005,.514),(-.435,-.016,.439),(-.478,-.040,.34),(-.463,-.045,.254),
 (-.365,-.017,.277),(-.239,.018,.36)],finmat)
fin('Raked dorsal fin',(-.037,.006,.566),[
 (.132,0,.548),(.064,.005,.613),(-.054,.021,.651),(-.098,.015,.618),
 (-.185,.005,.579),(-.203,0,.487)],finmat)
for sign in (-1,1):
    fin('Curved pectoral fin',(-.019,sign*.157,.374),[
     (.105,sign*.126,.426),(.005,sign*.179,.433),(-.111,sign*.220,.387),
     (-.175,sign*.227,.321),(-.096,sign*.209,.306),(.032,sign*.169,.350)],finmat)
    shift=0. if sign<0 else .012
    eye=orb('Sideways squint',(.192,sign*.128,.479+shift),(.083,.040,.057),white)
    eye.rotation_euler.y=-.19 if sign<0 else -.35
    orb('Side-looking iris',(.218,sign*.162,.473+shift),(.036,.015,.035),iris)
    orb('Pupil',(.226,sign*.174,.471+shift),(.026,.010,.027),black)
    orb('Catchlight',(.232,sign*.181,.480+shift),(.008,.003,.009),white)
    lid=orb('Half-closed upper eyelid',(.184,sign*.147,.518+shift),(.087,.031,.028),gold)
    lid.rotation_euler.y=.21 if sign<0 else .36
    curve('Crooked brow',[(.117,sign*.144,.541+shift),(.155,sign*.166,.554+shift),
                          (.205,sign*.173,.535+shift),(.256,sign*.149,.508+shift)],.016,gold)
    curve('Gill crease',[(.083,sign*.134,.511),(.063,sign*.152,.458),(.069,sign*.145,.398)],.005,brown)
curve('Asymmetric grin',[(.146,-.146,.412),(.176,-.152,.382),(.219,-.142,.370),
                       (.278,-.116,.379),(.337,-.069,.401),(.352,-.005,.407),
                       (.337,.063,.394),(.280,.104,.375)],.010,brown)
curve('Thin grin highlight',[(.171,-.154,.385),(.194,-.150,.377),
                            (.227,-.141,.375),(.255,-.130,.379)],.006,white)
curve('Raised smirk dimple',[(.139,-.145,.399),(.144,-.150,.414),(.163,-.153,.422)],.005,brown)
for end in ((-.453,.015,.565),(-.446,-.001,.505),(-.426,-.031,.344)):
    curve('Tail rib',[(-.221,.020,.426),((-0.221+end[0])/2,.031,(end[2]+.426)/2),end],.004,ribs)
rng=random.Random(3)
for i in range(8):
    z=.424+i*.036
    x=.365+.045*math.sin(i*.8)
    y=rng.uniform(-.118,.104)
    s=rng.uniform(.008,.020)
    orb('Water bubble',(x,y,z),(s,s,s),glass)

wood=material('Dark varnished walnut',(.13,.052,.025),.36)
nodes=wood.node_tree.nodes
links=wood.node_tree.links
noise=nodes.new('ShaderNodeTexNoise')
noise.inputs['Scale'].default_value=6
coords=nodes.new('ShaderNodeTexCoord')
stretch=nodes.new('ShaderNodeVectorMath');stretch.operation='MULTIPLY'
stretch.inputs[1].default_value=(4.,145.,1.)
links.new(coords.outputs['Generated'],stretch.inputs[0])
links.new(stretch.outputs[0],noise.inputs['Vector'])
ramp=nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].color=(.034,.015,.013,1)
ramp.color_ramp.elements[1].color=(.206,.081,.035,1)
links.new(noise.outputs['Fac'],ramp.inputs[0])
links.new(ramp.outputs[0],nodes.get('Principled BSDF').inputs['Base Color'])
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,-.015))
table=bpy.context.object;table.name='Walnut display surface';table.dimensions=(200,200,.18)
table.data.materials.append(wood)
table.location.z=-.019

def light(name,loc,energy,size,rgb,target=(0,0,.55),specular=1.):
    data=bpy.data.lights.new(name,'AREA')
    data.energy=energy
    data.shape='DISK'
    data.size=size
    data.color=rgb
    data.specular_factor=specular
    ob=bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(ob)
    ob.location=loc
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
light('Cream silk key',(.23,-1.52,2.75),215,1.6,(1.,.83,.61),specular=.27)
light('Moonlit rim',(-1.65,.88,1.72),215,1.34,(.41,.73,1.))
light('Warm back edge',(1.0,1.8,1.33),130,.75,(1.,.61,.33))
scene=bpy.context.scene
scene.world=bpy.data.worlds.new('Midnight studio')
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.035,.062,.088,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.26
camera=bpy.data.cameras.new('Portrait Camera')
ob=bpy.data.objects.new('Portrait Camera',camera)
bpy.context.collection.objects.link(ob)
ob.location=(1.53,-3.75,1.36)
ob.rotation_euler=(Vector((0,0,.565))-ob.location).to_track_quat('-Z','Y').to_euler()
camera.lens=84
scene.camera=ob
scene.render.engine='CYCLES'
scene.cycles.samples=36
scene.cycles.use_denoising=True
scene.cycles.transmission_bounces=12
scene.render.resolution_x=1280
scene.render.resolution_y=1050
scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'
scene.render.filepath='//Goldfish_Sealed.png'
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Goldfish_Sealed.blend'))
bpy.ops.render.render(write_still=True)
