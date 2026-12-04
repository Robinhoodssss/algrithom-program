from pathlib import Path
import unreal as u

root = Path(__file__).parent
base = '/Game/SinkingShip/PolarNight'
assets = u.get_editor_subsystem(u.EditorAssetSubsystem)
tools = u.AssetToolsHelpers.get_asset_tools()
lib = u.MaterialEditingLibrary
P = u.MaterialProperty

def import_file(source, group, expected, force_fbx=False):
    source = Path(source)
    folder = (base+'/'+group.replace('-', '_')).rstrip('/')
    old = folder+'/'+source.stem
    if assets.does_asset_exist(old):
        found = assets.load_asset(old)
        assert isinstance(found, expected), old
        return found
    task = u.AssetImportTask()
    task.filename = str(root / source)
    task.destination_path = folder
    task.automated = True
    task.save = False
    if force_fbx:
        settings = u.FbxImportUI()
        settings.automated_import_should_detect_type = False
        settings.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
        settings.import_materials = False
        settings.import_textures = False
        settings.static_mesh_import_data.combine_meshes = True
        settings.static_mesh_import_data.auto_generate_collision = False
        task.options = settings
    tools.import_asset_tasks([task])
    found = next((obj for obj in task.get_objects() if isinstance(obj, expected)), None)
    assert found, f'Import returned no {expected}: {source}'
    assert assets.save_loaded_asset(found)
    return found

def texture(source, kind='color'):
    tex = import_file(source, 'Textures/'+Path(source).parent.name, u.Texture2D)
    settings = {
        'color': (True, u.TextureCompressionSettings.TC_DEFAULT, u.MaterialSamplerType.SAMPLERTYPE_COLOR),
        'data': (False, u.TextureCompressionSettings.TC_MASKS, u.MaterialSamplerType.SAMPLERTYPE_MASKS),
        'normal': (False, u.TextureCompressionSettings.TC_NORMALMAP, u.MaterialSamplerType.SAMPLERTYPE_NORMAL),
    }
    srgb, compression, sampler = settings[kind]
    tex.set_editor_property('compression_settings', compression)
    tex.set_editor_property('srgb', srgb)
    assert assets.save_loaded_asset(tex)
    return tex, sampler

def material(name):
    folder = f'{base}/Materials'
    path = f'{folder}/{name}'
    if assets.does_asset_exist(path):
        mat = assets.load_asset(path)
        lib.delete_all_material_expressions(mat)
        return mat
    return tools.create_asset(name, folder, u.Material, u.MaterialFactoryNew())

def node(mat, cls, x=-350, y=0, **properties):
    result = lib.create_material_expression(mat, cls, x, y)
    for key, value in properties.items():
        result.set_editor_property(key, value)
    return result

def plug(start, end, slot, output=''):
    assert lib.connect_material_expressions(start, output, end, slot), slot

def output(expr, prop, channel=''):
    assert lib.connect_material_property(expr, channel, prop), prop

def value(mat, number, x=-320, y=0):
    return node(mat, u.MaterialExpressionConstant, x, y, r=number)

def color(mat, rgb, x=-320, y=0):
    return node(mat, u.MaterialExpressionConstant3Vector, x, y, constant=u.LinearColor(*rgb,1))

def finish(mat):
    lib.recompile_material(mat)
    assert assets.save_loaded_asset(mat)
    return mat

def solid(name, rgb, rough, metallic=0., emissive=None):
    m = material(name)
    output(color(m,rgb), P.MP_BASE_COLOR)
    output(value(m,rough,-300,120),P.MP_ROUGHNESS)
    output(value(m,metallic,-300,230),P.MP_METALLIC)
    if emissive:
        output(color(m,emissive,-290,355),P.MP_EMISSIVE_COLOR)
    return finish(m)

def moon_ripple(m):
    position=node(m,u.MaterialExpressionWorldPosition,-1450,500)
    axis=node(m,u.MaterialExpressionDotProduct,-1210,500)
    plug(position,axis,'A')
    plug(color(m,(.0013,.0017,.0021),-1450,650),axis,'B')
    phase=node(m,u.MaterialExpressionAdd,-950,500)
    plug(axis,phase,'A')
    plug(multiply(m,node(m,u.MaterialExpressionTime,-1450,800),
                  value(m,.068,-1450,940),x=-1210,y=800),phase,'B')
    wave=node(m,u.MaterialExpressionSine,-740,510)
    plug(phase,wave,'')
    return wave

def moon_surface(name, dust=False):
    m=material(name)
    wave=moon_ripple(m)
    if dust:
        m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
        output(multiply(m,wave,color(m,(3.8,-1.2,4.6))),P.MP_WORLD_POSITION_OFFSET)
    else:
        m.set_editor_property('material_domain',u.MaterialDomain.MD_LIGHT_FUNCTION)
    shimmer=node(m,u.MaterialExpressionAdd,-260,360,const_b=.78)
    plug(multiply(m,wave,value(m,.20)),shimmer,'A')
    output(multiply(m,shimmer,color(m,(.62,.69,.73))) if dust else shimmer,P.MP_EMISSIVE_COLOR)
    return finish(m)

def draught_candle(name, flame=False):
    m=material(name)
    if not flame:
        m.set_editor_property('material_domain',u.MaterialDomain.MD_LIGHT_FUNCTION)
    # One draught per 23-second cycle, with a brief dip and a longer recovery.
    clock=node(m,u.MaterialExpressionTime,-1150,50,override_period=True,period=23.)
    onset=node(m,u.MaterialExpressionSubtract,-930,0,const_b=12.3)
    plug(clock,onset,'A')
    tail=node(m,u.MaterialExpressionSubtract,-930,200,const_a=16.1)
    plug(clock,tail,'B')
    ramps=[]
    for expr,rate,y in ((onset,2.5,0),(tail,.32,200)):
        limited=node(m,u.MaterialExpressionSaturate,-510,y)
        plug(multiply(m,expr,value(m,rate,-900,y+90),x=-695,y=y),limited,'')
        ramps.append(limited)
    dip=multiply(m,*ramps,x=-320,y=90)
    brightness=node(m,u.MaterialExpressionSubtract,40,90,const_a=1.)
    plug(multiply(m,dip,value(m,.57),x=-140,y=90),brightness,'B')
    if flame:
        output(color(m,(.45,.26,.085)),P.MP_BASE_COLOR)
        output(value(m,.35),P.MP_ROUGHNESS)
        brightness=multiply(m,brightness,color(m,(3.8,1.71,.53)),x=200)
    output(brightness,P.MP_EMISSIVE_COLOR)
    return finish(m)

def window_shaft(name, rgb):
    m=material(name)
    m.set_editor_property('blend_mode',u.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property('two_sided',True)
    m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
    uv=node(m,u.MaterialExpressionTextureCoordinate,-840,0)
    along=node(m,u.MaterialExpressionComponentMask,-670,0,r=True,g=False,b=False,a=False)
    plug(uv,along,'')
    edge=node(m,u.MaterialExpressionFresnel,-840,190,exponent=1.,base_reflect_fraction=0.)
    facing=node(m,u.MaterialExpressionOneMinus,-670,190)
    plug(edge,facing,'')
    length_fade=node(m,u.MaterialExpressionSine,-510,0,period=2.)
    plug(along,length_fade,'')
    wave=moon_ripple(m)
    drift=multiply(m,wave,along,x=-520,y=760)
    output(multiply(m,drift,color(m,(4.,0.,6.))),P.MP_WORLD_POSITION_OFFSET)
    soft_edge=node(m,u.MaterialExpressionPower,-510,190,const_exponent=1.7)
    plug(facing,soft_edge,'Base')
    profile=multiply(m,length_fade,soft_edge,x=-330,y=40)
    fade=node(m,u.MaterialExpressionDepthFade,-170,50,fade_distance_default=64.)
    plug(profile,fade,'Opacity')
    output(fade,P.MP_OPACITY)
    crest=node(m,u.MaterialExpressionSaturate,-545,-320)
    plug(wave,crest,'')
    tint=node(m,u.MaterialExpressionLinearInterpolate,-180,-240)
    plug(color(m,rgb,-440,-195),tint,'A')
    plug(color(m,(.014,.045,.034),-440,-95),tint,'B')
    plug(crest,tint,'Alpha')
    output(tint,P.MP_EMISSIVE_COLOR)
    return finish(m)

def sample(mat, source, kind, uv=None, y=0):
    tex, sampler = texture(source, kind)
    t = node(mat,u.MaterialExpressionTextureSample,-590,y,texture=tex,sampler_type=sampler)
    if uv:
        plug(uv,t,'UVs')
    return t

def multiply(mat, a, b, channel='', x=-210, y=0):
    op=node(mat,u.MaterialExpressionMultiply,x,y)
    plug(a,op,'A',channel)
    plug(b,op,'B')
    return op

def texcoords(mat, meter):
    position = node(mat,u.MaterialExpressionWorldPosition,-1280,0)
    xy = node(mat,u.MaterialExpressionComponentMask,-1080,0,r=True,g=True)
    plug(position,xy,'')
    return multiply(mat, xy, value(mat,1/(100*meter),-1080,130),x=-865)

def pbr(name, diff, rough, normal, metallic=None, arm=None, world_tile=None,
        tint=(1.,1.,1.), wetness=1., flip_gl=False):
    m=material(name)
    uv=texcoords(m,world_tile) if world_tile else None
    basecolor=sample(m,diff,'color',uv)
    output(multiply(m,basecolor,color(m,tint,-570,140),'RGB'),P.MP_BASE_COLOR)
    normalmap=sample(m,normal,'normal',uv,280)
    if flip_gl:
        source=normalmap.get_editor_property('texture')
        source.set_editor_property('flip_green_channel',True)
        assets.save_loaded_asset(source)
    output(normalmap,P.MP_NORMAL,'RGB')
    if arm:
        maps=sample(m,arm,'data',uv,510)
        output(maps,P.MP_AMBIENT_OCCLUSION,'R')
        output(maps,P.MP_ROUGHNESS,'G')
        output(maps,P.MP_METALLIC,'B')
    else:
        maps=sample(m,rough,'data',uv,510)
        output(multiply(m,maps,value(m,wetness,-530,690),'R',y=490),P.MP_ROUGHNESS)
        if metallic:
            output(sample(m,metallic,'data',uv,800),P.MP_METALLIC,'R')
    return finish(m)

def poly(name, key, **opts):
    return pbr(name, f'{key}/{key}_diff_1k.jpg', f'{key}/{key}_rough_1k.jpg',
               f'{key}/{key}_nor_dx_1k.jpg', **opts)

def model_surface(name, folder, key):
    def filename(channel):
        return f'{folder}/textures/{key}_{channel}_1k.jpg'
    return pbr(name, filename('diff'), None, filename('nor_gl'), arm=filename('arm'), flip_gl=True)

def build_assets():
    mats={}
    mats['enamel']=solid('Warm_Enamel',(.485,.42,.31),.36,.16)
    mats['trim']=solid('Cream_Paint',(.68,.58,.42),.37,.06)
    mats['iron']=solid('Cast_Iron',(.032,.045,.047),.44,.69)
    mats['hull']=solid('Midnight_Blue_Painted_Steel',(.034,.066,.082),.43,.53)
    mats['brass']=solid('Aged_Brass',(.39,.206,.069),.38,.71)
    mats['darkwood']=solid('Baked_Walnut_Edges',(.065,.029,.015),.45)
    mats['galleyfloor']=solid('Galley_Slip_Resistant_Tiles',(.105,.093,.074),.57)
    mats['warm']=solid('Amber_Lamp_Glass',(.45,.26,.085),.35,0,(3.8,1.71,.53))
    mats['cold']=solid('Porthole_Blue_Glass',(.065,.17,.25),.21,0,(.098,.24,.38))
    mats['fire']=solid('Stove_Ember',(.18,.057,.009),.29,0,(2.,.29,.023))
    mats['wood']=poly('Cabin_Wood_Panel','dark_paneled_wood')
    mats['deck']=poly('Wet_Deck','wood_floor_deck',world_tile=2.8,tint=(.62,.71,.80),wetness=.41)
    mats['cabin_floor']=poly('Cabin_Worn_Oak','wood_floor_deck',world_tile=2.7,
        tint=(.40,.32,.28),wetness=1.35)
    mats['carpet']=solid('Muted_Oxblood_Cabin_Runner',(.074,.021,.018),.9)
    mats['steel']=poly('Oxidized_Metal','metal_plate_02',metallic='metal_plate_02/metal_plate_02_metal_1k.jpg',tint=(.68,.82,.90))
    mats['snow']=poly('Thin_Snow','snow_02',world_tile=1.7,tint=(.7,.84,.98))
    ice='Ice001_1K-JPG/Ice001_1K-JPG_'
    mats['ice']=pbr('Cracked_Floe_Ice',ice+'Color.jpg',ice+'Roughness.jpg',ice+'NormalDX.jpg',world_tile=3.,tint=(.66,.86,1.))
    mats['pot']=model_surface('Brass_Pot_Scan','brass_pot_01','brass_pot_01')
    mats['bed']=model_surface('Vintage_Day_Bed_Scan','vintage_day_bed','vintage_day_bed')
    mats['case']=model_surface('Vintage_Suitcase_Scan','vintage_suitcase','vintage_suitcase_01')
    mats['lantern']=model_surface('Lantern_Brass_Scan','Lantern_01','Lantern_01_brass')

    aurora=import_file('aurora_night_sky_004.hdr','Lighting',u.TextureCube)
    moon=import_file('qwantani_moonrise_puresky.hdr','Lighting',u.TextureCube)
    sky=material('Aurora_Visible_Sky')
    sky.set_editor_property('two_sided',True)
    sky.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
    sky.set_editor_property('is_sky',True)
    cam=node(sky,u.MaterialExpressionCameraVectorWS,-1130,0)
    direc=multiply(sky,cam,value(sky,-1,-1120,140),x=-885)
    tex=node(sky,u.MaterialExpressionTextureSample,-630,0,texture=aurora,
             sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    rotation=node(sky,u.MaterialExpressionRotateAboutAxis,-790,160)
    plug(color(sky,(0.,1.,0.),-1150,300),rotation,'NormalizedRotationAxis')
    plug(value(sky,-.108,-1150,415),rotation,'RotationAngle')
    plug(color(sky,(0.,0.,0.),-1150,510),rotation,'PivotPoint')
    plug(direc,rotation,'Position')
    rotated=node(sky,u.MaterialExpressionAdd,-650,190)
    plug(direc,rotated,'A')
    plug(rotation,rotated,'B')
    plug(rotated,tex,'UVs')
    output(multiply(sky,tex,value(sky,2.05,-520,170),'RGB'),P.MP_EMISSIVE_COLOR)
    mats['sky']=finish(sky)

    sea=material('Dark_Polar_Sea')
    output(color(sea,(.010,.025,.045)),P.MP_BASE_COLOR)
    output(value(sea,.27,-300,130), P.MP_ROUGHNESS)
    output(value(sea,.20,-300,250), P.MP_METALLIC)
    output(value(sea,.52,-300,355),P.MP_SPECULAR)
    uv=texcoords(sea,7.)
    panner=node(sea,u.MaterialExpressionPanner,-640,500,speed_x=.024,speed_y=-.011)
    plug(uv,panner,'Coordinate')
    sample_a=sample(sea,'Water_NormalDX.png','normal',panner,510)
    output(sample_a,P.MP_NORMAL,'RGB')
    mats['sea']=finish(sea)
    return mats, moon





