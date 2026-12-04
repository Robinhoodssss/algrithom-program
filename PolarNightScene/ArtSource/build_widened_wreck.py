"""Build the extended route from the existing galley, suite and deck."""
import math
import sys
from pathlib import Path

import unreal as u
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build_scene as b
from polar_materials import import_file, model_surface, pbr, solid

SCALE=1.26
DECK_SHIFT=(1790+195)*(SCALE-1)
FOLDER='06 Wreck Dressing'
MAP='L1_WidenedWreck'


def load_props():
    for slug in ('wooden_crate_02','food_apple_01','yellow_onion','wooden_cutting_board','brass_pan_01'):
        model='Wreck_'+slug
        b.static[model]=import_file(model+'.fbx','Meshes',u.StaticMesh,True)
        name='Wreck_'+slug.title()
        path='/Game/SinkingShip/PolarNight/Materials/'+name
        if b.assets.does_asset_exist(path):
            mat=b.assets.load_asset(path)
        elif slug=='food_apple_01':
            stem=slug+'/textures/'+slug+'_'
            mat=pbr(name,stem+'diff_1k.jpg',stem+'rough_1k.jpg',stem+'nor_gl_1k.jpg',flip_gl=True)
        else:
            mat=model_surface(name,slug,slug)
        b.M[model]=mat
    for name in ('Loaded_Service_Trolley','Draped_Passenger','Suite_Dropped_Cushion',
                 'Passenger_Journal','Galley_Long_Utensil','Galley_Fallen_Cleaver','Deck_Loose_Spar'):
        b.static[name]=import_file(name+'.fbx','Meshes',u.StaticMesh,True)
    for name in ('Wreck_wooden_crate_02','Loaded_Service_Trolley','Deck_Loose_Spar','Suite_Dropped_Cushion'):
        asset=b.static[name]
        body=asset.get_editor_property('body_setup')
        flag=u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
        if body.get_editor_property('collision_trace_flag')!=flag:
            body.set_editor_property('collision_trace_flag',flag)
            assert b.assets.save_loaded_asset(asset)
    for key,name,rgb,rough in (
        ('stone','Crated_Slate',(.115,.130,.137),.73),
        ('linen','Salt_Stained_Shroud',(.31,.30,.24),.82),
        ('leather','Passenger_Worn_Leather',(.127,.052,.027),.62),
        ('paper','Passenger_Aged_Paper',(.49,.35,.21),.86),
    ):
        path='/Game/SinkingShip/PolarNight/Materials/'+name
        b.M[key]=b.assets.load_asset(path) if b.assets.does_asset_exist(path) else solid(name,rgb,rough)


def route_point(xyz,section):
    x,y,z=xyz
    if section=='galley':
        return x*SCALE,y*SCALE,z
    if section=='suite':
        return -195+(x+195)*SCALE,y*SCALE,z
    return 1790+(x-1790)*SCALE+DECK_SHIFT,y*SCALE,z


def expanded(build,section):
    existing={a.get_path_name() for a in b.actors.get_all_level_actors()}
    build()
    for actor in b.actors.get_all_level_actors():
        if actor.get_path_name() in existing:
            continue
        xyz=actor.get_actor_location()
        if str(actor.get_folder_path())=='05 Ice Sea & Sky':
            if section=='deck' and 'floe' in actor.get_actor_label().lower():
                actor.set_actor_location(u.Vector(xyz.x+DECK_SHIFT+600,xyz.y,xyz.z),False,True)
            continue
        if isinstance(actor,(u.SkyLight,u.DirectionalLight,u.PostProcessVolume)):
            if isinstance(actor,u.DirectionalLight):
                actor.light_component.set_intensity(.49)
            continue
        actor.set_actor_location(u.Vector(*route_point((xyz.x,xyz.y,xyz.z),section)),False,True)
        if isinstance(actor,(u.StaticMeshActor,u.TextRenderActor)):
            s=actor.get_actor_scale3d()
            actor.set_actor_scale3d(u.Vector(s.x*SCALE,s.y*SCALE,s.z))
        if isinstance(actor,(u.CameraActor,u.SpotLight,u.RectLight)):
            rot=actor.get_actor_rotation()
            rot.pitch=math.degrees(math.atan(math.tan(math.radians(rot.pitch))/SCALE))
            actor.set_actor_rotation(rot,True)
        if isinstance(actor,(u.PointLight,u.SpotLight,u.RectLight)):
            comp=actor.light_component
            comp.set_attenuation_radius(comp.get_editor_property('attenuation_radius')*SCALE)
            comp.set_intensity(comp.get_editor_property('intensity')*1.25)


FINISH={'Wood':'darkwood','Iron':'iron','Brass':'brass','Stone':'stone',
        'Linen':'linen','Crimson':'suite_crimson','Leather':'leather','Paper':'paper'}


def place(section,label,model,xyz,yaw=0,scale=1.,mat=None,collision=False,pitch=0,roll=0):
    return b.mesh(label,model,route_point(xyz,section),(scale,)*3,
                  mat or (model if model.startswith('Wreck_') else FINISH),FOLDER,
                  u.Rotator(pitch=pitch,yaw=yaw,roll=roll),collision)


def galley_props():
    section='galley'
    crate='Wreck_wooden_crate_02'
    b.room_channel=2
    for x,y,angle,scale in ((-2130,267,-21,1.35),(-1545,198,-21,1.7),
                            (-1080,-153,38,1.55),(-583,93,27,1.4),(-480,99,15,1.23)):
        place(section,'Shifted provisions chest',crate,(x,y,1000),angle,scale,collision=True)
    place(section,'Stone cargo trolley snagged in the passage','Loaded_Service_Trolley',
          (-843,193,1000),-32,1.12,collision=True)
    for x,y,angle in ((-1870,-179,27),(-1502,75,-33),(-1022,-93,105),(-694,291,7)):
        place(section,'Cutting board on the deck','Wreck_wooden_cutting_board',(x,y,1001),angle,1.5)
    for x,y,angle in ((-1830,-177,-25),(-1465,63,50),(-994,-53,80)):
        place(section,'Loose kitchen utensil','Galley_Long_Utensil',(x,y,1001),angle,.64)
    for x,y,angle in ((-1860,-150,16),(-1475,84,-51),(-1014,-78,27)):
        place(section,'Fallen kitchen cleaver','Galley_Fallen_Cleaver',(x,y,1001),angle,1.35)
    for x,y,angle in ((-1980,-222,-18),(-1320,119,81),(-967,-240,35),(-736,218,10)):
        place(section,'Fallen brass pan','Wreck_brass_pan_01',(x,y,1002),angle,1.2)
    for cx,cy in ((-1530,156),(-1070,-117),(-547,78)):
        for i,(dx,dy) in enumerate(((12,-48),(37,-17),(65,7),(82,28),(31,-64),(66,-43),(94,-5))):
            slug='food_apple_01' if i%3 else 'yellow_onion'
            place(section,'Spilled '+('apple' if i%3 else 'onion'),'Wreck_'+slug,
                  (cx+dx,cy+dy,1000),i*53,1.35)
    b.room_channel=0


def suite_props():
    section='suite'
    b.room_channel=1
    place(section,'Draped passenger beside the bulkhead','Draped_Passenger',(85,-325,501),-15)
    place(section,'Draped passenger near the breach','Draped_Passenger',(1320,301,501),12,1.04)
    case='Suitcase'
    for x,y,z,angle in ((267,8,501,-28),(862,116,503,40),(1243,-82,501,-12),(579,193,592,-22)):
        place(section,'Scattered leather travel case',case,(x,y,z),angle,1.,'case')
    for x,y,z,yaw,pitch in ((482,124,570,32,-31),(523,41,503,35,0),(740,-89,502,-24,0)):
        place(section,'Cushion slipped from the bed','Suite_Dropped_Cushion',(x,y,z),yaw,1.03,
              collision=z<510,pitch=pitch)
    for x,y,z,yaw in ((323,143,503,28),(713,-274,503,-37),(550,290,592,15),(1083,160,502,-19)):
        place(section,'Loose leather-bound passenger journal','Passenger_Journal',(x,y,z),yaw)
    for x,y,z,yaw in ((628,133,502,15),(372,99,501,-17),(1173,-147,501,42)):
        at=route_point((x,y,z+4),section)
        b.mesh('Unlit candle rolled across the floor','Cylinder',at,(.055,.055,.22),'suite_linen',
               FOLDER,u.Rotator(yaw=yaw,pitch=90))
    for x,y,yaw in ((722,125,19),(1038,-126,-28)):
        place(section,'Lid of a displaced travel chest','Wreck_wooden_crate_02',
              (x,y,501),yaw,1.15,collision=True)
    b.room_channel=0


def deck_props():
    section='deck'
    crate='Wreck_wooden_crate_02'
    for x,y,angle,sc in ((2835,171,21,1.85),(3080,-119,-23,1.72),(3140,-282,-6,1.36),
                         (3520,175,32,1.90),(3580,277,24,1.38),(3895,-118,-26,1.58)):
        place(section,'Cargo chest swept across deck',crate,(x,y,1),angle,sc,collision=True)
    place(section,'Unsecured deck trolley','Loaded_Service_Trolley',(3315,247,0),77,1.18,collision=True)
    for x,y,angle in ((2853,258,-23),(3070,-212,25),(3334,-180,-30),(3665,114,20),(3975,-153,19)):
        place(section,'Broken mooring timber','Deck_Loose_Spar',(x,y,1),angle,1.05,collision=True)


def build():
    expanded(lambda: b.galley(connected=True),'galley')
    expanded(lambda: b.cabin(standalone=False),'suite')
    expanded(lambda: b.deck(primary=False),'deck')
    galley_props()
    suite_props()
    deck_props()
    b.camera('10 Obstructed galley aisle',(-1545,-334,1270),(-823,82,1036),80)
    b.camera('11 Suite after the listing',(-321,-301,758),(990,52,554),79)
    b.camera('12 Loose deck cargo',(route_point((2810,-351,280),'deck')),
             route_point((3612,103,42),'deck'),82)
    b.camera('07 Open-top cabin layout',(455,-1660,1820),(500,-10,545),76)


if __name__=='__main__':
    load_props()
    b.create(MAP,build,route_point((-2200,-168,1140),'galley'))
