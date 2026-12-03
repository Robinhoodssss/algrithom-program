import math
import bpy
from pathlib import Path


bpy.ops.wm.read_factory_settings(use_empty=True)
materials = {name: bpy.data.materials.new(name) for name in ('Brass', 'Wax', 'Flame')}


def finish_mesh(name, finish):
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(materials[finish])
    for face in obj.data.polygons:
        face.use_smooth = len(face.vertices) < 12
    return obj


def oval(name, position, scale, finish='Brass'):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, location=position)
    finish_mesh(name, finish).scale = scale


def turned(name, position, bottom, top, height, finish='Brass'):
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=bottom, radius2=top,
                                   depth=height, location=position)
    finish_mesh(name, finish)


def branch(name, points, radius):
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.resolution_u = 10
    curve.bevel_depth = radius
    curve.bevel_resolution = 3
    curve.use_fill_caps = True
    curve.materials.append(materials['Brass'])
    spline = curve.splines.new('BEZIER')
    spline.bezier_points.add(len(points)-1)
    for point, xyz in zip(spline.bezier_points, points):
        point.co = xyz
        point.handle_left_type = 'AUTO'
        point.handle_right_type = 'AUTO'
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)


oval('Mounting plate', (0,.024,.07), (.125,.029,.218))
oval('Raised oval escutcheon', (0,.045,.07), (.088,.025,.173))
oval('Upper rosette', (0,.069,.214), (.047,.028,.044))
oval('Turned lower finial', (0,.045,-.148), (.032,.026,.068))
branch('Swept wall bracket', [(0,.051,-.074),(0,.16,-.088),(0,.25,-.018),(0,.277,.043)], .026)
oval('Central collar', (0,.274,.018), (.066,.038,.057))
for side in (-1,1):
    branch('Cast brass scroll', [(0,.272,.017),(side*.147,.30,-.031),
           (side*.227,.29,.015),(side*.190,.282,.072),(side*.141,.273,.043)], .013)

for i in range(-3,4):
    x = i*.157
    y = .36-abs(i)*.045
    z = .320-abs(i)*.045
    branch('Curved candle arm', [(0,.272,.027),(x*.62,(y+.27)*.5,.058),
           (x,y,z-.085),(x,y,z-.018)], .018)
    turned('Flared drip tray', (x,y,z), .042,.063,.028)
    turned('Candle socket', (x,y,z+.025), .035,.038,.036)
    height = .116 + (.012 if i in (-2,0,3) else 0)
    turned('Ivory beeswax taper', (x,y,z+.043+height/2), .027,.023,height,'Wax')
    oval('Flame', (x,y,z+.057+height), (.014,.011,.034),'Flame')

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.convert(target='MESH')
bpy.ops.export_scene.fbx(filepath=str(Path(__file__).with_name('Empire_Wall_Candelabra.fbx')),
                         use_selection=True, mesh_smooth_type='FACE',add_leaf_bones=False)

# The open frustum follows the porthole light. Its UV runs along the beam.
bpy.ops.wm.read_factory_settings(use_empty=True)
segments = 40
vertices = [(x, radius*math.cos(i*math.tau/segments), radius*math.sin(i*math.tau/segments))
            for x, radius in ((0.,.32),(1.,.91)) for i in range(segments)]
faces = [(i,(i+1)%segments,(i+1)%segments+segments,i+segments) for i in range(segments)]
data = bpy.data.meshes.new('Soft porthole beam')
data.from_pydata(vertices, [], faces)
data.update()
uv = data.uv_layers.new()
for face in data.polygons:
    face.use_smooth = True
    for loop in face.loop_indices:
        uv.data[loop].uv = (float(data.loops[loop].vertex_index >= segments), .5)
beam = bpy.data.objects.new('Soft porthole beam', data)
bpy.context.collection.objects.link(beam)
beam.select_set(True)
bpy.ops.export_scene.fbx(filepath=str(Path(__file__).with_name('Suite_Window_Shaft.fbx')),
                         use_selection=True, mesh_smooth_type='FACE',add_leaf_bones=False)
