import bpy, math
from pathlib import Path

root=Path(__file__).parent
bpy.ops.wm.read_factory_settings(use_empty=True)
mats={key:bpy.data.materials.new(key) for key in ('Mahogany','Ivory','Crimson','Gilt','Patina')}
def tag(obj, name, mat):
    obj.name=name
    obj.data.materials.append(mats[mat])
    return obj

def block(name, xyz, sizes, bevel, mat, rotation=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=xyz,rotation=(0,0,rotation))
    obj=tag(bpy.context.object,name,mat)
    obj.dimensions=sizes
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    mod=obj.modifiers.new('Rounded edges','BEVEL')
    mod.width=bevel
    mod.segments=4
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if bevel >= .035:
        for poly in obj.data.polygons:
            poly.use_smooth=True
    return obj

def spindle(name,xyz,r1,r2,length,mat):
    bpy.ops.mesh.primitive_cone_add(vertices=20,radius1=r1,radius2=r2,depth=length,location=xyz)
    return tag(bpy.context.object,name,mat)

def orb(name,xyz,scale,mat,tilt=0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=1,location=xyz)
    obj=tag(bpy.context.object,name,mat)
    obj.scale=scale
    obj.rotation_euler.y=tilt
    for poly in obj.data.polygons:
        poly.use_smooth=True
    return obj

def torus(name,xyz,major,minor,mat,scale=(1,1,1)):
    bpy.ops.mesh.primitive_torus_add(major_segments=36,minor_segments=10,location=xyz,
                                    rotation=(math.pi/2,0,0),major_radius=major,minor_radius=minor)
    obj=tag(bpy.context.object,name,mat)
    obj.scale=scale
    return obj

def export(name):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.fbx(filepath=str(root/f'{name}.fbx'),use_selection=True,
                            mesh_smooth_type='FACE',add_leaf_bones=False)

block('Bedstead rails',(0,0,.34),(1.86,2.22,.23),.037,'Mahogany')
block('Ivory mattress',(0,.01,.55),(1.75,2.09,.24),.10,'Ivory')
block('Crimson coverlet',(0,-.26,.687),(1.78,1.52,.11),.045,'Crimson')
for x in (-.87,.87):
    block('Coverlet drape',(x,-.30,.562),(.070,1.41,.27),.032,'Crimson')
    block('Woven piping',(x,-.30,.728),(.023,1.41,.018),.007,'Gilt')
block('Folded ivory top sheet',(0,.43,.735),(1.74,.29,.075),.026,'Ivory')
for x in (-.44,.44):
    pillow=block('Soft sleeping pillow',(x,.761,.74),(.71,.45,.19),.084,'Ivory')
    pillow.rotation_euler.z=.105 if x<0 else -.10
block('Recessed headboard',(0,1.06,.97),(1.82,.15,.98),.047,'Mahogany')
block('Ivory headboard central inset',(0,.977,1.016),(1.52,.042,.66),.025,'Ivory')
block('Gilt headboard pediment',(0,1.063,1.48),(1.94,.22,.10),.030,'Gilt')
block('Footboard raised panel',(0,-1.09,.54),(1.75,.14,.49),.036,'Mahogany')
block('Gilt footboard bead',(0,-1.173,.765),(1.71,.037,.033),.012,'Gilt')
for x in (-.86,.86):
    for y,top in ((-1.03,.84),(1.03,1.59)):
        spindle('Tapered wooden bed post',(x,y,.5*top),.066,.082,top,'Mahogany')
        for z in (.14,top-.04):
            spindle('Gilt bed-post collar',(x,y,z),.094,.086,.075,'Gilt')
        orb('Turned finial',(x,y,top+.045),(.091,.091,.092),'Gilt')
torus('Headboard medallion',(0,.943,1.06),.15,.016,'Gilt')
orb('Medallion boss',(0,.94,1.06),(.075,.022,.075),'Gilt')
export('Empire_Bedstead')

bpy.ops.wm.read_factory_settings(use_empty=True)
mats={key:bpy.data.materials.new(key) for key in ('Gilt',)}
torus('Neoclassical wreath',(0,0,0),.219,.013,'Gilt',(.90,1.14,1))
for side in (-1,1):
    for j in range(8):
        a=math.radians(16+j*15)
        x=side*.196*math.sin(a)
        z=-.238*math.cos(a)
        orb('Laurel leaf',(x,0,z),(.063,.012,.025),'Gilt',side*(a-math.pi/2))
    for j in range(3):
        orb('Ribbon tie',(side*(.04+j*.038),-.013,-.258-j*.019),(.051,.014,.014),'Gilt',side*.55)
torus('Medallion ring',(0,-.007,0),.065,.012,'Gilt')
orb('Medallion center',(0,-.014,0),(.036,.013,.036),'Gilt')
export('Empire_Laurel')

bpy.ops.wm.read_factory_settings(use_empty=True)
mats={key:bpy.data.materials.new(key) for key in ('Patina',)}
vertices=[(0,0,0),(.72,-.06,0),(.38,.54,-.21),(0,0,-.057),(.72,-.06,-.05),(.38,.54,-.25)]
faces=[(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(0,2,5,3)]
data=bpy.data.meshes.new('Bent original deck plate')
data.from_pydata(vertices,[],faces)
data.update()
obj=bpy.data.objects.new('Torn plate',data)
bpy.context.collection.objects.link(obj)
tag(obj,'Torn plate','Patina')
export('Torn_Deck_Plate')

