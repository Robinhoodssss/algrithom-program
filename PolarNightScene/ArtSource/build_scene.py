import math, random, sys
from pathlib import Path
import unreal as u

sys.path.insert(0, str(Path(__file__).parent))
from polar_materials import assets, import_file, build_assets

levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
V = u.Vector
M, moon = build_assets()
static = {}
for name in ['Upper','Middle','Goldfish']:
    static[name] = assets.load_asset(f'/Game/SinkingShip/Meshes/{name}')
for name in ['UpperArt','MiddleArt','LowerDressed','Floe_1','Floe_2','Floe_3','Stove','BrassPot','DayBed','Suitcase','Lantern']:
    static[name] = import_file(name+'.fbx','Meshes',u.StaticMesh,True)
for name in ['Cube','Cylinder','Sphere','Plane']:
    static[name] = assets.load_asset(f'/Engine/BasicShapes/{name}')
for name in ('UpperArt','MiddleArt','LowerDressed'):
    static[name].get_editor_property('body_setup').set_editor_property(
        'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    assert assets.save_loaded_asset(static[name])

def spawn(cls, name, xyz, folder, rotation=None):
    actor=actors.spawn_actor_from_class(cls,V(*xyz),rotation or u.Rotator())
    assert actor, name
    actor.set_actor_label(name)
    actor.set_folder_path(folder)
    actor.set_editor_property('tags',['PolarNightGenerated'])
    return actor

def mesh(name, form, xyz, size=None, mat=None, folder='02 Dressing', rot=None, collision=False):
    actor=spawn(u.StaticMeshActor,name,xyz,folder,rot)
    component=actor.static_mesh_component
    component.set_static_mesh(static[form])
    if size:
        actor.set_actor_scale3d(V(*size))
    if isinstance(mat,str):
        component.set_material(0,M[mat])
    elif mat:
        for i, slot in enumerate(static[form].get_editor_property('static_materials')):
            label=str(slot.get_editor_property('imported_material_slot_name')).replace(' ','_')
            component.set_material(i,M[mat.get(label,next(iter(mat.values())))])
    if not collision:
        component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        actor.set_actor_enable_collision(False)
    return actor

def box(name, xyz, dimensions, mat, folder='02 Dressing', rot=None):
    return mesh(name,'Cube',xyz,tuple(x/100 for x in dimensions),mat,folder,rot)

def cyl(name, xyz, diameter, length, mat, sideways=False, folder='02 Dressing'):
    return mesh(name,'Cylinder',xyz,(diameter/100,diameter/100,length/100),mat,folder,
                u.Rotator(roll=90) if sideways else None)

def aim(pt, target):
    return u.MathLibrary.find_look_at_rotation(V(*pt),V(*target))

def light(name, xyz, strength, rgb, radius=800, target=None, width=115, height=40):
    cls=u.RectLight if target else u.PointLight
    actor=spawn(cls,name,xyz,'03 Lighting',aim(xyz,target) if target else None)
    lc=actor.light_component
    lc.set_mobility(u.ComponentMobility.MOVABLE)
    lc.set_intensity(strength)
    lc.set_light_color(u.LinearColor(*rgb,1))
    lc.set_attenuation_radius(radius)
    if target:
        lc.set_source_width(width)
        lc.set_source_height(height)
    else:
        lc.set_source_radius(22)
    return actor

warm=(1.,.67,.38)
cool=(.47,.69,1.)

def wall_lamp(x, y, z, strength=160):
    side=1 if y>0 else -1
    box('Lamp brass plinth',(x,y,z),(28,10,46),'brass')
    cyl('Caged lamp globe',(x,y-side*11,z),18,28,'warm')
    for height in (-15,15):
        cyl('Lamp brass cage',(x,y-side*11,z+height),23,5,'brass')
    light('Wall lamp warm pool',(x,y-side*53,z-7),strength,warm,560)

def porthole(x,y,z, size=64):
    side=1 if y>0 else -1
    cyl('Porthole brass frame',(x,y,z),size,17,'brass',True)
    cyl('Porthole blue glazing',(x,y-side*11,z),size*.78,5,'cold',True)
    for i in range(8):
        a=i*math.tau/8
        cyl('Porthole rivet',(x+math.cos(a)*size*.45,y-side*10,z+math.sin(a)*size*.45),
            3.7,5,'iron',True)

def arch(x,z,half_width,mat):
    for y in (-half_width,half_width):
        box('Riveted doorway upright',(x,y,z+130),(21,21,260),mat)
        for dz in (22,70,118,166,214):
            cyl('Door frame rivet',(x+12,y,z+dz),5,5,'brass',True)
    box('Doorway lintel',(x,0,z+254),(24,2*half_width+22,24),mat)

def camera(name, xyz, target, fov=68, primary=False):
    actor=spawn(u.CameraActor,name,xyz,'04 Review Cameras',aim(xyz,target))
    actor.get_component_by_class(u.CameraComponent).set_editor_property('field_of_view',fov)
    if primary:
        actor.set_editor_property('auto_activate_for_player',u.AutoReceiveInput.PLAYER0)
    return actor

def exposure(ev):
    actor=spawn(u.PostProcessVolume,'Locked Night Exposure',(0,0,0),'03 Lighting')
    actor.set_editor_property('unbound',True)
    pp=actor.get_editor_property('settings')
    for prop in ('auto_exposure_min_brightness','auto_exposure_max_brightness'):
        pp.set_editor_property('override_'+prop,True)
        pp.set_editor_property(prop,ev)
    pp.set_editor_property('override_bloom_intensity',True)
    pp.set_editor_property('bloom_intensity',.21)
    actor.set_editor_property('settings',pp)

def layer(name, form, floor, bulk, hull='hull', coll=True):
    return mesh(name,form,(0,0,0),mat={'Hull':hull,'Deck':floor,'Bulkheads':bulk,'Cargo':'wood','Counter':'darkwood','Route_markers':'steel'},
                folder='01 Deck Structure', collision=coll)

def closed_room(x1,x2,ground,head,upper,lower):
    mid=(x1+x2)*.5
    length=x2-x1
    width=966
    for y in [-483,483]:
        box('Continuous cabin side wall',(mid,y,ground+184),(length,19,205),upper,'01 Deck Structure')
        box('Continuous lower wall',(mid,y,ground+54),(length,22,108),lower,'01 Deck Structure')
        box('Wainscot cap rail',(mid,y*.974,ground+108),(length,15,11),'darkwood')
        box('Ceiling cove beam',(mid,y*.974,head-24),(length,18,18),'hull')
    box('Closed ship overhead',(mid,0,head),(length,width,24),'enamel','01 Deck Structure')
    for x in range(int(x1)+130,int(x2),240):
        box('Painted overhead rib',(x,0,head-21),(18,width,30),'enamel')
    for y in [-405,405]:
        box('Overhead service pipe',(mid,y,head-50),(length,15,15),'steel')

def galley():
    layer('Existing upper level and drop shaft','UpperArt','galleyfloor','enamel')
    layer('Middle deck visible through shaft','MiddleArt','cabin_floor','wood',coll=False)
    closed_room(-2290,-16,1000,1319,'enamel','enamel')
    for x in range(-2170,-320,220):
        for y in (-362,362):
            box('Galley baseboard seam',(x,y,1000.7),(1.5,196,1.4),'iron')
            box('Riveted wall strip',(x,484 if y>0 else -484,1173),(8,24,190),'steel')
    for x in (-2105,-1840,-1575,-1130,-695):
        porthole(x,468,1215,61)
    box('Prep table oiled timber top',(-2015,0,1204),(269,250,17),'darkwood')
    for x in (-2130,-1895):
        for y in (-105,105):
            box('Prep table angle iron leg',(x,y,1090),(14,14,185),'iron')
    box('Long galley range cast enclosure',(-1905,-316,1041),(356,125,82),'iron')
    box('Range top plate',(-1905,-316,1088),(366,135,12),'steel')
    for x in (-2045,-1945,-1845,-1745):
        cyl('Cast stove lid',(x,-314,1097),79,9,'iron')
        box('Range door', (x,-245,1040),(69,10,49),'hull')
        box('Brass door handle',(x,-233,1050),(25,13,7),'brass')
    for x in (-2045,-1890,-1775):
        mesh('Scanned brass cooking pot','BrassPot',(x,-316,1102),(1.6,1.6,1.6),'pot')
    box('Galley overhead range hood',(-1905,-340,1247),(373,125,30),'steel')
    box('Range backplate',(-1905,-376,1164),(350,10,148),'steel')
    mesh('CC0 Cast-iron side stove','Stove',(-1592,-369,1001),(1.38,1.38,1.38),
         {'stove_iron_0':'iron','stove_glass_0':'fire','stove_fire_0':'fire'},rot=u.Rotator(yaw=90))
    arch(-1298,1000,154,'steel')
    for y in (-152,152):
        box('Shaft edge scuffed metal',(-204,y,1013),(392,14,23),'steel')
    box('Landing wall visible through shaft',(-142,231,664),(360,22,227),'wood','01 Deck Structure')
    box('Drop shaft back frame',(-15,0,858),(12,292,260),'steel','01 Deck Structure')
    wall_lamp(-192,211,710,185)
    for x in (-2120,-1590,-985,-360):
        box('Ceiling lamp fixture',(x,0,1300),(87,47,15),'brass')
        box('Milk glass diffuser',(x,0,1289),(70,37,9),'warm')
    light('3000 K galley task key',(-1925,30,1293),920,warm,800,(-1930,-310,1085),206,74)
    light('Range door grazing light',(-1995,-109,1171),150,warm,425)
    light('Galley route fill',(-1530,53,1250),510,warm,860,(-1030,0,1000),130,47)
    light('Shaft lip falloff',(-370,30,1210),340,warm,650,(-165,0,966))
    exposure(3.05)
    camera('01 Galley at the stove',(-2210,-159,1185),(-1730,-263,1120),81,True)
    camera('02 First drop shaft',(-550,52,1170),(-184,0,865),65)

def cabin():
    layer('Existing passenger level and transfer opening','MiddleArt','cabin_floor','enamel')
    lower_details(preview=True)
    closed_room(-292,2240,500,805,'trim','wood')
    for side in (-1,1):
        for x in range(-150,2130,155):
            y=side*466
            box('Cabin walnut panel',(x,y,555),(141,16,100),'wood')
            box('Wood panel mullion',(x-74,y*.995,552),(11,19,105),'darkwood')
        for i,x in enumerate((56,580,1100,1690,2080)):
            porthole(x,side*458,695,56)
            if i in (0,2,3):
                wall_lamp(x-80,side*448,703,115 if i<2 else 80)
    for x, length in ((405,750),(1135,665),(1895,550)):
        box('Cabin wool runner',(x,0,500.9),(length,132,1.8),'carpet')
    for x in (210,1015,1598):
        arch(x,500,188,'darkwood' if x<1500 else 'steel')
    for x,y in ((452,-379),(1092,388)):
        mesh('Scanned vintage day bed','DayBed',(x,y,503),(1.05,1.05,1.05),'bed',
             rot=u.Rotator(yaw=180 if y>0 else 0))
        mesh('Leather suitcase','Suitcase',(x+142,y+20,504),(1.,1.,1.),'case',rot=u.Rotator(yaw=14))
        box('Berth side table',(x-151,y,533),(47,44,63),'darkwood')
        mesh('Lantern beside berth','Lantern',(x-151,y,565),(1.,1.,1.),
             {'Lantern_01_brass':'lantern','Lantern_01_glass':'warm'})
    for x,y in ((400,-200),(900,200),(1300,-200)):
        box('Cargo chest timber face',(x,y,640),(171,181,12),'wood')
        for yy in (-58,58):
            box('Cargo metal binding',(x,y+yy,649),(175,11,8),'steel')
    light('Amber landing and berth key',(305,34,783),630,warm,680,(440,-300,557),173,50)
    light('Cabin path fading warmth',(1030,-35,759),335,warm,780,(1330,28,531),135,46)
    light('Moonlight entering through broken bulkhead',(2350,-155,690),555,cool,1030,(1575,90,544),182,85)
    for y in (-246,246):
        box('Torn doorway deck lip',(2335,y,514),(47,160,29),'steel')
    exterior(middle=True)
    exposure(3.35)
    camera('01 Passenger berth',(77,-295,661),(517,-360,570),71,True)
    camera('02 Doorway and cold break',(1140,30,625),(2280,0,550),70)
    camera('03 Drop to the deck',(2250,105,610),(2720,0,165),72)

def lower_details(preview=False):
    layer('Existing lower deck and slope','LowerDressed','deck','trim',coll=not preview)
    start=2200 if preview else 1510
    posts=range(start,4070,153)
    for y in (-465,465):
        length=4100-start
        box('Raised weathered deck margin',((start+4100)*.5,y,22),(length,83,44),'hull')
        for i,x in enumerate(posts):
            if i%2 == 0:
                for j in range(2):
                    mesh('Snow drift at deck edge',f'Floe_{(i+j)%3+1}',(x+j*41,y+(-12 if y>0 else 12),5),
                         (.63+(i%4)*.13,.29,.22),'snow')
            cyl('Deck handrail stanchion',(x,y,88),11,132,'steel')
            cyl('Stanchion foot plate',(x,y,48),23,9,'iron')
        box('Deck railing top rail',((start+4050)*.5,y,157),(4050-start,12,11),'steel')
        box('Deck railing center rail',((start+4050)*.5,y,109),(4050-start,8,7),'hull')
        for x in (2710,3250,3690):
            box('Deck scupper recess',(x,y*.952,37),(38,42,2),'iron')
    for x in (2800,3200,3600):
        for d in (-20,20):
            cyl('Mooring bitts and head cap',(x+d,360,99),36,54,'hull')
            cyl('Mooring bollard mushroom head',(x+d,360,130),52,18,'iron')
    for y in (-352,352):
        box('End rail interrupted top',(4078,y,133),(16,205,12),'steel',
            rot=u.Rotator(roll=11 if y>0 else -11))
        for d in (-87,82):
            cyl('Broken end rail upright',(4078,y+d,65),12,130,'steel')
    box('Aft hull plating top at waterline',(4074,0,-124),(46,952,247),'hull')
    box('Aft rub rail',(4100,0,-12),(19,940,25),'steel')
    if not preview:
        for y in (-389,389):
            box('Aft service bulkhead',(1720,y,150),(55,202,296),'enamel')
        arch(1744,0,214,'enamel')
        wall_lamp(1784,391,222,245)
        mesh('Brass lantern under shelter','Lantern',(2030,414,94),(1.55,1.55,1.55),
             {'Lantern_01_brass':'lantern','Lantern_01_glass':'warm'})

def exterior(middle=False):
    sphere=mesh('Visible aurora sky','Sphere',(4100,0,0),(6500,6500,6500),'sky','05 Ice Sea & Sky')
    sphere.static_mesh_component.set_editor_property('cast_shadow',False)
    sea=mesh('Open ocean below the waterline','Plane',(15700,0,-201),(420,475,1),'sea','05 Ice Sea & Sky')
    sea.static_mesh_component.set_editor_property('cast_shadow',False)
    obj=spawn(u.SkyLight,'Single moonlit cubemap light',(3500,0,300),'03 Lighting')
    sl=obj.light_component
    sl.set_mobility(u.ComponentMobility.MOVABLE)
    sl.set_editor_property('source_type',u.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP)
    sl.set_cubemap(moon)
    sl.set_editor_property('source_cubemap_angle',-32)
    sl.set_intensity(.46 if not middle else .28)
    s=spawn(u.DirectionalLight,'Cool moon rake',(5000,-5000,1200),'03 Lighting',u.Rotator(pitch=-24,yaw=122))
    lc=s.light_component
    lc.set_mobility(u.ComponentMobility.MOVABLE)
    lc.set_light_color(u.LinearColor(.40,.62,1.,1))
    lc.set_intensity(.31 if not middle else .20)
    lc.set_editor_property('light_source_angle',5.)
    fog=spawn(u.ExponentialHeightFog,'Distant blue sea mist',(5400,0,-145),'05 Ice Sea & Sky')
    fc=fog.get_component_by_class(u.ExponentialHeightFogComponent)
    fc.set_editor_property('fog_density',.014)
    fc.set_editor_property('fog_height_falloff',.68)
    fc.set_editor_property('fog_inscattering_luminance',u.LinearColor(.021,.034,.070,1.))
    fc.set_editor_property('start_distance',1950.)
    fc.set_editor_property('fog_cutoff_distance',31000.)
    rng=random.Random(310)
    for i in range(64):
        side=1 if i%2 else -1
        x=rng.uniform(4250,19100)
        center=rng.uniform(430,1120)+(x-4250)*.19
        y=side*center
        radius=rng.uniform(.65,2.5)+(x-4250)*.00014
        obj=mesh('Irregular floe',f'Floe_{i%3+1}',(x,y,-198),
                 (radius,radius*rng.uniform(.57,.88),rng.uniform(.61,1.32)),
                 'ice','05 Ice Sea & Sky',u.Rotator(yaw=rng.uniform(-180,180)))
        if i%4==0:
            mesh('Windblown snow on ice',f'Floe_{i%3+1}',(x-20,y+side*31,-186),
                 (radius*.56,radius*.41,.44),'snow','05 Ice Sea & Sky',u.Rotator(yaw=30))
    for i,(x,y,w,h) in enumerate([(17500,4600,23,22),(20600,1620,28,16),(22600,-2800,36,24),
                                   (18200,-5900,30,17),(25400,5800,46,28)]):
        mesh('Distant pack ice silhouettes',f'Floe_{i%3+1}',(x,y,-192),(w,w*.44,h),
             'snow','05 Ice Sea & Sky',u.Rotator(yaw=15+i*26))

def deck():
    lower_details()
    exterior()
    wall_lamp(2700,-465,151,156)
    wall_lamp(3680,465,152,116)
    light('Warm escape hatch lantern',(2032,414,129),82,warm,510)
    exposure(4.9)
    camera('01 Deck beneath the aurora',(2330,-221,231),(3850,0,116),80,True)
    camera('02 Waterline and the broken railing',(3700,-116,191),(5820,-84,-65),72)

def create(name, content, start):
    path=f'/Game/SinkingShip/Maps/{name}'
    if assets.does_asset_exist(path):
        assert levels.load_level(path)
        for actor in actors.get_all_level_actors():
            if 'PolarNightGenerated' in [str(tag) for tag in actor.tags]:
                actors.destroy_actor(actor)
    else:
        assert levels.new_level(path)
    spawn(u.PlayerStart,'Route start',start,'01 Deck Structure')
    content()
    shot=next(a for a in actors.get_all_level_actors() if isinstance(a,u.CameraActor))
    editor.set_level_viewport_camera_info(shot.get_actor_location(),shot.get_actor_rotation())
    assert levels.save_current_level()
    u.log(f'POLAR_MAP_SAVED {name} {len(actors.get_all_level_actors())} actors')

for name, builder, start in [('L1_Upper',galley,(-2000,0,1260)),
                              ('L2_Middle',cabin,(0,0,800)),('L3_Lower',deck,(2360,0,410))]:
    create(name,builder,start)




