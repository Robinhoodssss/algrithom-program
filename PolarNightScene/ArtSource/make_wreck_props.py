"""Original and CC0 props for the wrecked ship."""
import math, random
from pathlib import Path
import bpy
from mathutils import Vector

root=Path(__file__).parent
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return {key:bpy.data.materials.new(key) for key in
            ('Wood','Iron','Brass','Stone','Linen','Crimson','Leather','Paper')}
def shade(obj,mat,bevel=0):
    obj.data.materials.append(mats[mat])
    if bevel:
        mod=obj.modifiers.new('Rounded edges','BEVEL')
        mod.width=bevel
        mod.segments=3
        obj.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    return obj
def block(xyz, dims, mat, bevel=.01):
    bpy.ops.mesh.primitive_cube_add(size=1,location=xyz)
    ob=bpy.context.object
    ob.dimensions=dims
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return shade(ob,mat,bevel)
def ellipsoid(xyz,dims,mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,location=xyz)
    ob=shade(bpy.context.object,mat)
    ob.scale=dims
    for face in ob.data.polygons: face.use_smooth=True
    return ob
def rod(a,b,width,mat):
    start,end=Vector(a),Vector(b)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=width,depth=(end-start).length,location=(start+end)/2)
    ob=shade(bpy.context.object,mat)
    ob.rotation_euler=(end-start).to_track_quat('Z','Y').to_euler()
    return ob
def export(name):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.fbx(filepath=str(root/(name+'.fbx')),use_selection=True,mesh_smooth_type='FACE',add_leaf_bones=False)

for slug in ('wooden_crate_02','food_apple_01','yellow_onion','wooden_cutting_board','brass_pan_01'):
    reset()
    bpy.ops.import_scene.gltf(filepath=str(root/slug/(slug+'_1k.gltf')))
    objects=[obj for obj in bpy.context.scene.objects if obj.type=='MESH']
    bounds=[obj.matrix_world@Vector(corner) for obj in objects for corner in obj.bound_box]
    offset=Vector(((min(v.x for v in bounds)+max(v.x for v in bounds))/2,
                   (min(v.y for v in bounds)+max(v.y for v in bounds))/2,min(v.z for v in bounds)))
    for obj in objects:
        matrix=obj.matrix_world.copy()
        matrix.translation-=offset
        obj.parent=None
        obj.matrix_world=matrix
    export('Wreck_'+slug)

mats=reset()
block((0,0,.39),(1.63,.87,.11),'Wood',.027)
for x in (-.64,.65):
    rod((x,-.57,.25),(x,.57,.25),.032,'Iron')
    for y in (-.50,.50):
        bpy.ops.mesh.primitive_torus_add(major_segments=32,minor_segments=10,
            location=(x,y,.25),rotation=(math.pi/2,0,0),major_radius=.201,minor_radius=.035)
        shade(bpy.context.object,'Iron')
        for i in range(8):
            angle=i*math.tau/8
            rod((x,y,.25),(x+.19*math.cos(angle),y,.25+.19*math.sin(angle)),.012,'Wood')
        rod((x,y-.045,.25),(x,y+.045,.25),.068,'Brass')
for y in (-.42,.42):
    block((0,y,.54),(1.59,.055,.21),'Wood')
    rod((-.74,y,.44),(-1.46,y*.78,.75),.034,'Iron')
    rod((-1.52,y*.76,.78),(-1.33,y*.80,.69),.048,'Wood')
for x in (-.48,.03,.43):
    for y in (-.20,.20):
        ob=block((x,y,.64),(.42,.31,.39),'Stone',.045)
        ob.rotation_euler.z=x*.18+y*.24
export('Loaded_Service_Trolley')

mats=reset()
# A sheet-covered period figure. The outline and folds convey its pose.
sections=[(-.94,.085,.085),(-.80,.132,.175),(-.63,.107,.150),(-.40,.235,.249),
          (-.12,.249,.214),(.12,.209,.183),(.30,.193,.214),(.51,.153,.178),
          (.68,.157,.127),(.85,.124,.109),(.94,.078,.071)]
vertices=[]
for k,(x,width,height) in enumerate(sections):
    for i in range(24):
        a=i*math.tau/24
        fold=1+.050*math.cos(i*1.35+k*.83)
        vertices.append((x,.03*math.sin(2*x)+width*math.cos(a)*fold,
                         .026+height*(max(0,math.sin(a))**.8)*fold))
faces=[(k*24+i,k*24+(i+1)%24,(k+1)*24+(i+1)%24,(k+1)*24+i)
       for k in range(len(sections)-1) for i in range(24)]
faces.extend([tuple(reversed(range(24))),tuple(range(len(vertices)-24,len(vertices)))])
data=bpy.data.meshes.new('Linen draped over figure')
data.from_pydata(vertices,[],faces)
ob=bpy.data.objects.new('Draped passenger',data)
bpy.context.collection.objects.link(ob)
shade(ob,'Linen')
for polygon in data.polygons: polygon.use_smooth=True
mod=ob.modifiers.new('Drape','SUBSURF')
mod.levels=2
for y in (-.067,.078):
    ellipsoid((.88,y,.057),(.16,.065,.06),'Leather')
export('Draped_Passenger')

mats=reset()
ob=block((0,0,.105),(.72,.53,.21),'Crimson',.095)
ob.modifiers[0].segments=6
for y in (-.227,.227):
    rod((-.265,y,.10),(.265,y,.10),.010,'Linen')
export('Suite_Dropped_Cushion')

mats=reset()
for z in (.025,.093):
    block((0,0,z),(.36,.248,.026),'Leather')
block((.012,0,.058),(.323,.222,.047),'Paper',.004)
block((-.163,0,.056),(.036,.254,.093),'Leather')
block((.054,0,.111),(.053,.273,.012),'Leather')
block((.055,-.093,.117),(.058,.049,.014),'Brass')
export('Passenger_Journal')

mats=reset()
block((0,0,.07),(.34,.12,.12),'Brass',.04)
rod((-.22,0,.063),(.52,0,.063),.038,'Iron')
rod((-.38,0,.07),(-.18,0,.07),.054,'Wood')
export('Galley_Long_Utensil')

mats=reset()
block((.075,0,.013),(.25,.112,.018),'Iron',.009)
block((.10,-.047,.012),(.27,.014,.012),'Stone',.004)
block((-.116,.020,.023),(.159,.035,.035),'Wood',.011)
for x in (-.17,-.09):
    ellipsoid((x,.020,.041),(.007,.007,.002),'Brass')
export('Galley_Fallen_Cleaver')

mats=reset()
rod((0,0,.15),(1.22,0,.15),.15,'Wood')
for x in (.02,.13,1.09,1.20):
    for i in range(18):
        a=i*math.tau/18
        b=(i+1)*math.tau/18
        rod((x,.151*math.cos(a),.15+.151*math.sin(a)),
            (x,.151*math.cos(b),.15+.151*math.sin(b)),.013,'Iron')
export('Deck_Loose_Spar')
