import time, traceback
import unreal as u

levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
editor=u.get_editor_subsystem(u.UnrealEditorSubsystem)
V=u.Vector
cases=[
 ('L1_ServiceGalley',[
    ('Galley work floor',(-1610,0,1180),(-1610,0,940),1000),
    ('Galley hole through to bedroom',(-195,0,1050),(-195,0,440),500),
    ('Clear bedroom pathway',(820,0,760),(820,0,440),500),
    ('Bedroom front breach through to deck',(1790,0,555),(1790,0,-25),0),
    ('Deck end and ocean',(4220,0,100),(4220,0,-250),None),
    ('Galley roof is clear',(-1150,0,1110),(-1150,0,1410),None),
    ('Suite ceiling is clear',(820,0,553),(820,0,1010),None),
    ('Port window is a real opening',(875,500,700),(875,353,700),None),
    ('Starboard window is a real opening',(875,-500,700),(875,-353,700),None),
 ]),
 ('L2_MoonlitSuite',[
    ('Bedroom floor below ceiling opening',(-195,0,900),(-195,0,440),500),
    ('Isolated bedroom front opening',(1790,0,560),(1790,0,380),None),
 ]),
 ('L3_SkyDeck',[('Exposed deck at lower end',(4010,0,85),(4010,0,-55),0)]),
]
index=0
phase='load'
handle=None
until=time.monotonic()+120

def update(_dt):
    global index,phase
    world=editor.get_game_world()
    try:
        if phase=='exit':
            if world is None:
                u.unregister_slate_post_tick_callback(handle)
                u.SystemLibrary.execute_console_command(editor.get_editor_world(),'QUIT_EDITOR')
            return
        if time.monotonic()>until:
            raise RuntimeError(f'PIE timeout at {index} {phase}')
        if phase=='load' and world is None:
            name,_=cases[index]
            assert levels.load_level('/Game/SinkingShip/Maps/'+name)
            phase='verify'
            levels.editor_request_begin_play()
        elif phase=='verify' and world is not None and u.GameplayStatics.get_player_controller(world,0):
            name,rays=cases[index]
            for cls in (u.RectLight,u.PointLight,u.SpotLight):
                items=u.GameplayStatics.get_all_actors_of_class(world,cls)
                assert all(a.get_actor_location().x < 1674 for a in items),(name,cls)
                if name=='L3_SkyDeck':
                    assert not items,(name,cls,'Only sky and moon are allowed on deck')
                elif cls==u.SpotLight:
                    beams=[a for a in items if 'through window' in a.get_actor_label()]
                    assert len(beams)==5,(name,'Missing window light')
                    assert all(a.get_actor_location().y>419
                        for a in beams),(name,'Window light must project from outside')
            if name!='L3_SkyDeck':
                candlelights=[a for a in u.GameplayStatics.get_all_actors_of_class(world,u.PointLight)
                    if a.get_actor_label()=='Soft seven-flame candlelight']
                affected=[a for a in candlelights if a.light_component.get_editor_property('light_function_material')]
                assert len(candlelights)==3 and len(affected)==1 and affected[0].get_actor_location().x==650,name
                meshes=u.GameplayStatics.get_all_actors_of_class(world,u.StaticMeshActor)
                fixtures=[a for a in meshes if a.get_actor_label()=='Seven-arm brass wall candelabra']
                shafts=[a for a in meshes if a.get_actor_label().endswith('shaft inside porthole')]
                assert len(shafts)==5 and all(not a.get_actor_enable_collision() for a in shafts),name
                assert all(a.static_mesh_component.get_material(0).get_name()=='Starboard_Sea_Glass_Haze'
                    for a in shafts),name
                assert len([a for a in meshes if a.get_actor_label()=='Dust drifting in moonlight'])==5,name
                assert len(fixtures)==3,(name,'Expected three wall candelabra')
                assert all(abs(a.get_actor_location().y)==386 and not a.get_actor_enable_collision()
                    for a in fixtures),(name,'Wall candelabra must stay clear of the marble')
                u.log(f'SUITE_LIGHTING_OK {name}')
            assert u.GameplayStatics.get_current_level_name(world)==name
            for label,start,end,expected in rays:
                def blocked(point):
                    return u.SystemLibrary.line_trace_single(world,V(*start),V(*point),
                        u.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[],u.DrawDebugTrace.NONE,True) is not None
                if expected is None:
                    assert not blocked(end), (name,label,'unexpected obstruction')
                else:
                    assert not blocked((end[0],end[1],expected+6)), (name,label,'blocked above target floor')
                    assert blocked((end[0],end[1],expected-6)), (name,label,'target floor missing')
                u.log(f'OPEN_DECK_TRACE_OK {name}: {label} at z={expected}')
            index+=1
            phase='exit' if index==len(cases) else 'load'
            levels.editor_request_end_play()
    except Exception:
        u.log_error('OPEN_DECK_FAIL '+traceback.format_exc())
        phase='exit'
        if editor.get_game_world():
            levels.editor_request_end_play()

handle=u.register_slate_post_tick_callback(update)
