import math, random, sys
from pathlib import Path
import unreal as u

sys.path.insert(0, str(Path(__file__).parent))
from polar_materials import assets, import_file, poly, solid, window_shaft, moon_surface, draught_candle

levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
V = u.Vector
existing = {
    'enamel':'Warm_Enamel', 'trim':'Cream_Paint', 'iron':'Cast_Iron',
    'hull':'Midnight_Blue_Painted_Steel', 'brass':'Aged_Brass', 'darkwood':'Baked_Walnut_Edges',
    'galleyfloor':'Galley_Slip_Resistant_Tiles', 'warm':'Amber_Lamp_Glass',
    'cold':'Porthole_Blue_Glass', 'wood':'Cabin_Wood_Panel',
    'deck':'Wet_Deck', 'steel':'Oxidized_Metal',
    'snow':'Thin_Snow', 'ice':'Cracked_Floe_Ice', 'pot':'Brass_Pot_Scan',
    'case':'Vintage_Suitcase_Scan', 'lantern':'Lantern_Brass_Scan',
    'sky':'Aurora_Visible_Sky', 'sea':'Dark_Polar_Sea',
}
M={key:assets.load_asset(f'/Game/SinkingShip/PolarNight/Materials/{name}') for key,name in existing.items()}
assert all(M.values())
moon = import_file('Moon_Aurora_Ambient.hdr','Lighting',u.TextureCube)
suite_materials = {
    'suite_ivory':'Empire_Painted_Ivory', 'suite_panel':'Empire_Warm_Fielded_Panels',
    'suite_gold':'Empire_Aged_Gilt', 'suite_mahogany':'Empire_Polished_Mahogany',
    'suite_linen':'Empire_Cream_Linen', 'suite_crimson':'Empire_Crimson_Damask',
    'suite_mirror':'Empire_Aged_Mirror', 'suite_rug':'Empire_Wool_Rug',
}
M.update({key:assets.load_asset(f'/Game/SinkingShip/PolarNight/Materials/{name}')
          for key,name in suite_materials.items()})
assert all(M.values())
bronze_path='/Game/SinkingShip/PolarNight/Materials/Aged_Porthole_Bronze'
M['suite_window_bronze'] = (assets.load_asset(bronze_path) if assets.does_asset_exist(bronze_path)
                           else solid('Aged_Porthole_Bronze',(.242,.126,.049),.47,.65))
for key, name, make in (
    ('suite_floor','Suite_Polished_Oak',lambda name: poly(name,'wood_floor_deck',world_tile=2.7,
        tint=(.42,.33,.28),wetness=.34)),
    ('suite_candelabra','Suite_Cast_Brass',lambda name: solid(name,(.48,.255,.074),.25,.72)),
    ('moon_shaft','Starboard_Sea_Glass_Haze',lambda name: window_shaft(name,(.013,.021,.026))),
    ('draught_light','Suite_Draught_Candlelight',lambda name: draught_candle(name)),
    ('draught_flame','Suite_Draught_Flame',lambda name: draught_candle(name,flame=True)),
    ('moon_filter','Moon_Surface_Ripple',lambda name: moon_surface(name)),
    ('dust','Moonlit_Suspended_Dust',lambda name: moon_surface(name,dust=True)),
    ('glaze','Galley_Ivory_Glaze',lambda name: solid(name,(.60,.56,.45),.23,.03)),
    ('copper','Galley_Oxidised_Copper',lambda name: solid(name,(.31,.135,.061),.35,.72)),
):
    path=f'/Game/SinkingShip/PolarNight/Materials/{name}'
    M[key]=assets.load_asset(path) if assets.does_asset_exist(path) else make(name)
static = {}
for name in ['Upper','Middle','Goldfish']:
    static[name] = assets.load_asset(f'/Game/SinkingShip/Meshes/{name}')
for name in ['Galley_OpenStructure','Suite_Round_Window_Bay','Galley_Round_Window_Bay','LowerDressed','Empire_Bedstead','Empire_Laurel','Torn_Deck_Plate','Floe_1','Floe_2','Floe_3','Stove','BrassPot','Moonlit_Dust','Galley_Range_Canopy','Galley_Scullery','DayBed','Suitcase','Lantern']:
    static[name] = import_file(name+'.fbx','Meshes',u.StaticMesh,True)
static['Empire_Wall_Candelabra']=import_file('Empire_Wall_Candelabra.fbx','Meshes',u.StaticMesh,True)
static['Suite_Window_Shaft']=import_file('Suite_Window_Shaft.fbx','Meshes',u.StaticMesh,True)
for name in ['Cube','Cylinder','Sphere','Plane']:
    static[name] = assets.load_asset(f'/Engine/BasicShapes/{name}')
for name in ('Galley_OpenStructure','Suite_Round_Window_Bay','Galley_Round_Window_Bay'):
    body=static[name].get_editor_property('body_setup')
    flag=u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    if body.get_editor_property('collision_trace_flag') != flag:
        body.set_editor_property('collision_trace_flag',flag)
        assert assets.save_loaded_asset(static[name])

room_channel = 0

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
    if room_channel:
        component.set_mobility(u.ComponentMobility.MOVABLE)
        component.set_lighting_channels(False,room_channel==1,room_channel==2)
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

def box(name, xyz, dimensions, mat, folder='02 Dressing', rot=None, collision=False):
    return mesh(name,'Cube',xyz,tuple(x/100 for x in dimensions),mat,folder,rot,collision)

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
    if room_channel:
        lc.set_lighting_channels(False,room_channel==1,room_channel==2)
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

def arch(x,z,half_width,mat):
    for y in (-half_width,half_width):
        box('Riveted doorway upright',(x,y,z+130),(21,21,260),mat)
        for dz in (22,70,118,166,214):
            cyl('Door frame rivet',(x+12,y,z+dz),5,5,'brass',True)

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

def window_band(x0,x1,y,z,centres,bay,wall_material):
    start=x0
    for x in centres:
        left=x-95
        box('Bulkhead infill beside opening',((start+left)/2,y,z),(left-start,18,160),
            wall_material,'01 Deck Structure',collision=True)
        mesh('Open round window with cast bronze surround',bay,(x,y,z),mat={
            'Ivory':wall_material,'Bronze':'suite_window_bronze','Gilt':'suite_gold'},
            folder='01 Deck Structure',collision=True)
        start=x+95
    box('Bulkhead end beside opening',((start+x1)/2,y,z),(x1-start,18,160),
        wall_material,'01 Deck Structure',collision=True)

def edge_lantern(x,y,z,lumens):
    box('Wall shelf beneath kerosene lantern',(x,y,z-5),(54,36,10),'iron')
    mesh('Kerosene lantern','Lantern',(x,y,z),(1.28,1.28,1.28),
        {'Lantern_01_brass':'lantern','Lantern_01_glass':'warm'})
    light('Kerosene lantern flame',(x,y-(1 if y>0 else -1)*20,z+17),lumens,(1.,.62,.32),465)

def candle(x,y,z,lumens):
    cyl('Candle brass saucer',(x,y,z+1.5),18,3,'suite_gold')
    cyl('Pale candle wax',(x,y,z+7),6,12,'suite_linen')
    mesh('Candle flame','Sphere',(x,y,z+16),(.031,.031,.057),'warm')
    light('Low candlelight',(x,y-(1 if y>0 else -1)*10,z+16),lumens,(1.,.62,.31),308)

def wall_candelabra(x,sign):
    by_bed=x==650 and sign==1
    mesh('Seven-arm brass wall candelabra','Empire_Wall_Candelabra',(x,sign*386,660),
        mat={'Brass':'suite_candelabra','Wax':'suite_linen','Flame':'draught_flame' if by_bed else 'warm'},
        rot=u.Rotator(yaw=0 if sign==1 else 180))
    flame=light('Soft seven-flame candlelight',(x,sign*324,718),14,(1.,.61,.32),365)
    flame.light_component.set_source_radius(17)
    if by_bed:
        flame.light_component.set_light_function_material(M['draught_light'])

def window_spill(x):
    at=(x-22,541,755)
    target=(x+67,34,525)
    direction=aim(at,target)
    lamp=spawn(u.SpotLight,'Starboard moon through window',at,'03 Lighting',direction)
    lc=lamp.light_component
    lc.set_mobility(u.ComponentMobility.MOVABLE)
    lc.set_lighting_channels(False,True,False)
    lc.set_intensity(460)
    lc.set_light_color(u.LinearColor(.73,.935,.965,1))
    lc.set_attenuation_radius(990)
    lc.set_inner_cone_angle(11)
    lc.set_outer_cone_angle(33)
    lc.set_source_radius(26)
    lc.set_light_function_material(M['moon_filter'])
    aperture=(x+3,401,691)
    for label,form,size,mat in (
        ('Silver shaft inside porthole','Suite_Window_Shaft',(3.7,.80,.80),'moon_shaft'),
        ('Dust drifting in moonlight','Moonlit_Dust',None,'dust')):
        fx=mesh(label,form,aperture,size,mat,'03 Lighting',direction)
        fx.static_mesh_component.set_editor_property('cast_shadow',False)


def galley(connected=False):
    global room_channel
    room_channel=2
    layer('Existing upper level and drop shaft','Galley_OpenStructure','galleyfloor','enamel')
    for side in (-1,1):
        y=side*483
        box('Galley solid side below windows',(-1156,y,1058),(2272,20,116),'enamel',
            '01 Deck Structure',collision=True)
        window_band(-2292,-20,y,1196,(-1085,), 'Galley_Round_Window_Bay','enamel')
        box('Galley wall cap',(-1156,y,1297),(2272,22,42),'enamel','01 Deck Structure',collision=True)
        box('Galley side wainscot rail',(-1156,y*.974,1106),(2272,15,10),'darkwood')

    box('Galley enclosed forward bulkhead',(-12,0,1162),(19,950,321),'enamel','01 Deck Structure',collision=True)
    box('Brass ship identification plate',(-25,0,1217),(4,202,34),'brass')
    sign=spawn(u.TextRenderActor,'RMS Titanic identification engraving',(-28,-88,1223),'02 Dressing',u.Rotator(yaw=180))
    inscription=sign.get_component_by_class(u.TextRenderComponent)
    inscription.set_text('R.M.S. TITANIC')
    inscription.set_world_size(18.)
    inscription.set_text_render_color(u.Color(63,40,21,255))
    for i,(x,y) in enumerate(((-380,-139),(-276,142),(-138,-142),(-78,122))):
        mesh('Bent deck plate on galley breach','Torn_Deck_Plate',(x,y,1003),
            (.85,.70,.8),'steel',rot=u.Rotator(yaw=15 if i%2==0 else 200))
    for x in range(-2170,-320,220):
        for y in (-362,362):
            box('Galley baseboard seam',(x,y,1000.7),(1.5,196,1.4),'iron')
            box('Riveted wall strip',(x,484 if y>0 else -484,1173),(8,24,190),'steel')
    finishes={'Ivory':'glaze','Iron':'iron','Copper':'copper','Wood':'suite_mahogany','Brass':'brass'}
    mesh('Glazed stove surround and riveted extraction canopy','Galley_Range_Canopy',
         (-1905,-382,1000),mat=finishes)
    mesh('Enamel scullery with dish rack','Galley_Scullery',(-1880,408,1000),mat=finishes,
         rot=u.Rotator(yaw=180))
    box('Galley serving counter',(-790,418,1050),(306,82,99),'darkwood')
    box('Serving shelf in enamel',(-790,412,1103),(314,99,7),'glaze')
    for x in (-893,-790,-687):
        box('Serving cabinet door',(x,374,1052),(95,5,86),'hull')
        box('Serving cabinet handle',(x,369,1081),(16,5,3),'brass')
        for n in range(5):
            cyl('Stacked china plate',(x,404,1108+n*1.7),31,1.5,'glaze')
    for sign in (-1,1):
        for x in range(-2180,-100,172):
            box('Lower steel lining panel',(x,sign*466,1050),(162,7,86),'hull')
            box('Lower lining stile',(x+83,sign*460,1051),(7,9,92),'iron')
        for z in (1255,1271):
            mesh('Wall steam main','Cylinder',(-1194,sign*463,z),(.062,.062,21.1),'copper',
                 rot=u.Rotator(pitch=90))
        for x in range(-2140,-80,259):
            box('Steam main pipe clip',(x,sign*464,1263),(4,10,24),'iron')
    box('Butcher block landing top',(-2015,0,1121),(285,273,4),'suite_floor')
    box('Long galley range cast enclosure',(-1905,-316,1041),(356,125,82),'iron')
    box('Range top plate',(-1905,-316,1088),(366,135,12),'steel')
    for x in (-2045,-1945,-1845,-1745):
        cyl('Cast stove lid',(x,-314,1097),79,9,'iron')
        box('Range door', (x,-245,1040),(69,10,49),'hull')
        box('Brass door handle',(x,-233,1050),(25,13,7),'brass')
    for x in (-2045,-1890,-1775):
        mesh('Scanned brass cooking pot','BrassPot',(x,-316,1102),(1.6,1.6,1.6),'pot')
    edge_lantern(-2113,-352,1160,36)
    edge_lantern(-1706,-365,1156,29)
    mesh('CC0 Cast-iron side stove','Stove',(-1592,-369,1001),(1.38,1.38,1.38),
         {'stove_iron_0':'iron','stove_glass_0':'iron','stove_fire_0':'iron'},rot=u.Rotator(yaw=90))
    arch(-1298,1000,154,'steel')
    for y in (-152,152):
        box('Shaft edge scuffed metal',(-204,y,1013),(392,14,23),'steel')
    box('Drop shaft torn steel lining',(-15,0,938),(12,292,110),'steel','01 Deck Structure')
    for x,y,z,watt in ((-1550,-402,1140,78),(-1960,375,1158,53),(-905,393,1140,94),(-455,-390,1080,195)):
        edge_lantern(x,y,z,watt)
    for x,y in ((-1820,400),(-1290,-400),(-275,400)):
        candle(x,y,1001,31)
    room_channel=0
    if not connected:
        exposure(3.9)
    camera('01 Galley at the stove',(-2220,90,1190),(-1850,-306,1148),82,True)
    camera('09 Scullery and service aisle',(-2190,143,1160),(-1820,412,1122),79)
    camera('02 First drop shaft',(-550,52,1170),(-184,0,865),65)

def cabin(standalone=True):
    global room_channel
    room_channel=1
    # The suite is directly underneath the kitchen. Its forward edge overlaps the next deck.
    x0, x1, floor, side = -345, 1674, 500, 419
    window_x = (-25,425,875,1325,1550)
    fixtures = {-1:(200,),1:(650,1100)}
    length = x1-x0
    mid=(x0+x1)/2
    box('Suite floor and landing', (mid,0,floor-19),(length,838,38),'suite_floor',
        '01 Deck Structure',collision=True)
    box('Suite rear bulkhead',(x0,0,660),(17,838,319),'suite_ivory','01 Deck Structure',collision=True)
    for sign in (-1,1):
        y=sign*side
        box('Suite bulkhead below windows',(mid,y,560),(length,18,120),'suite_ivory',
            '01 Deck Structure',collision=True)
        window_band(x0,x1,y,700,window_x,'Suite_Round_Window_Bay','suite_ivory')
        box('Suite cap above windows',(mid,y,800),(length,18,40),'suite_ivory',
            '01 Deck Structure',collision=True)
        for x in window_x:
            if sign==1:
                window_spill(x)
            mesh('Small laurel crest above bronze window','Empire_Laurel',(x,sign*401,777),
                 (.32,.45,.34),'suite_gold',rot=u.Rotator(yaw=0 if sign==1 else 180))
        box('Mahogany dado',(mid,sign*405,555),(length,11,110),'suite_mahogany')
        box('Gilt bead above dado',(mid,sign*396,613),(length,5,4),'suite_gold')
        box('Raised chair rail',(mid,sign*397,609),(length,9,7),'suite_ivory')
        box('Ivory cornice',(mid,sign*402,794),(length,24,21),'suite_ivory')
        box('Gilt cornice fillet',(mid,sign*387,789),(length,4,4),'suite_gold')
        for x in (-250,-25,200,425,650,875,1100,1325,1550):
            if x in window_x:
                continue
            face=sign*395
            box('Fielded cream wall panel',(x,face,696),(188,12,140),'suite_panel')
            for dx in (-94,94):
                box('Gilt vertical molding',(x+dx,sign*385,696),(2.5,4,147),'suite_gold')
            for dz in (-72,72):
                box('Gilt horizontal molding',(x,sign*385,696+dz),(190,4,2.7),'suite_gold')
            if x in fixtures[sign]:
                wall_candelabra(x,sign)
            elif x in (200,425,650,875,1325):
                mesh('Modeled laurel and ribbon relief','Empire_Laurel',(x,sign*379,733),(.86,.9,.86),
                    'suite_gold',rot=u.Rotator(yaw=0 if sign==1 else 180))
            box('Panel pilaster',(x+111,sign*391,699),(13,22,163),'suite_ivory')
        box('Forward bulkhead flanking breach',(x1,sign*292,645),(19,254,289),'suite_ivory',
            '01 Deck Structure',collision=True)
    for y in (-175,175):
        box('Dressing room doorjamb',(1420,y,636),(31,26,268),'suite_mahogany')
        box('Doorjamb gilt bead',(1403,y,636),(3,8,266),'suite_gold')
    mesh('Edwardian patterned wool rug','Plane',(410,-55,501),(6.0,4.0,1.),'suite_rug')
    mesh('Primary Empire double bed','Empire_Bedstead',(449,246,501),(1.,1.,1.),
        {'Mahogany':'suite_mahogany','Ivory':'suite_linen','Crimson':'suite_crimson','Gilt':'suite_gold'},
        rot=u.Rotator(yaw=180))
    for x in (308,588):
        box('Mahogany nightstand',(x,347,535),(64,52,70),'suite_mahogany')
        box('Gilt drawer outline',(x,317,546),(53,4,25),'suite_panel')
        box('Nightstand drawer pull',(x,312,546),(21,8,5),'suite_gold')
    box('Dressing table with shaped mahogany apron',(728,-356,548),(136,56,35),'suite_mahogany')
    for x in (670,785):
        for y in (-375,-337):
            cyl('Dressing table turned leg',(x,y,524),12,49,'suite_mahogany')
    cyl('Oval dressing mirror gilt frame',(728,-398,649),83,17,'suite_gold',True)
    cyl('Smoked mirror insert',(728,-387,649),70,6,'suite_mirror',True)
    box('Full height mahogany armoire',(1109,-359,612),(176,99,224),'suite_mahogany')
    for x in (1065,1153):
        box('Routed wardrobe door',(x,-305,612),(77,13,198),'suite_panel')
        box('Wardrobe handle',(x+24,-297,604),(12,8,24),'suite_gold')
    box('Armoire crown',(1109,-351,730),(195,125,17),'suite_mahogany')
    mesh('Cabin travel case against the dresser','Suitcase',(822,-333,503),(1.,1.,1.),'case',rot=u.Rotator(yaw=12))
    for i,y in enumerate((-135,131)):
        mesh('Torn floor at bedroom exit','Torn_Deck_Plate',(1640,y,499),(.63,.48,.8),
            'steel',rot=u.Rotator(yaw=35+177*i))
        box('Jagged deckhouse breach jamb',(1669,y,672),(19,27,216),'steel',
            '01 Deck Structure',u.Rotator(roll=(-13 if y>0 else 13)))
    room_channel=0
    if standalone:
        lower_details(preview=True)
        exterior(middle=True)
        exposure(3.88)
    camera('03 First-class Empire bedroom',(-242,-262,666),(475,157,643),77,standalone)
    camera('04 Suite breach leading to the deck',(1530,40,686),(2460,0,115),75)
    camera('08 Window light and brass wall candelabra',(500,58,700),(750,402,637),71)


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

def deck(primary=True):
    lower_details()
    exterior()
    exposure(4.9)
    camera('01 Deck beneath the aurora',(2330,-221,231),(3850,0,116),80,primary)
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

def continuous_route():
    galley(connected=True)
    cabin(standalone=False)
    deck(primary=False)
    camera('07 Open-top cabin layout',(365,-1230,1595),(487,-10,556),75)

if __name__=='__main__':
    create('L1_ServiceGalley',continuous_route,(-2200,-168,1140))
    create('L2_MoonlitSuite',cabin,(-228,0,613))
    create('L3_SkyDeck',deck,(2360,0,410))
