import time, traceback
import unreal as u

levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
editor=u.get_editor_subsystem(u.UnrealEditorSubsystem)
V=u.Vector
cases=[
 ('L1_Upper',[(-1610,0,1200,960,True),(-195,0,1050,931,False)]),
 ('L2_Middle',[(40,0,750,450,True),(2480,0,570,440,False)]),
 ('L3_Lower',[(2360,0,430,-20,True),(4010,0,85,-70,True),(4200,0,100,-250,False)]),
]
index=0
phase='load'
handle=None
until=time.monotonic()+100

def update(_dt):
    global index,phase
    try:
        if time.monotonic()>until:
            raise RuntimeError(f'PIE timeout at {index} {phase}')
        world=editor.get_game_world()
        if phase=='exit':
            if world is None:
                u.unregister_slate_post_tick_callback(handle)
                u.SystemLibrary.execute_console_command(editor.get_editor_world(),'QUIT_EDITOR')
            return
        if phase=='load' and world is None:
            name,_=cases[index]
            assert levels.load_level('/Game/SinkingShip/Maps/'+name)
            phase='verify'
            levels.editor_request_begin_play()
        elif phase=='verify' and world is not None and u.GameplayStatics.get_player_controller(world,0):
            name,rays=cases[index]
            assert u.GameplayStatics.get_current_level_name(world)==name
            for x,y,top,bottom,expected in rays:
                hit=u.SystemLibrary.line_trace_single(world,V(x,y,top),V(x,y,bottom),
                    u.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[],u.DrawDebugTrace.NONE,True)
                if (hit is not None)!=expected:
                    detail=u.GameplayStatics.break_hit_result(hit) if hit else None
                    hit_actor=detail[9].get_actor_label() if detail and detail[9] else None
                    raise AssertionError(f'PIE {name} {(x,y,top,bottom)} {hit_actor} {detail}')
            u.log(f'POLAR_PIE_VERIFIED {name}: {len(rays)} collision rays')
            index+=1
            phase='exit' if index==len(cases) else 'load'
            levels.editor_request_end_play()
    except Exception:
        u.log_error('POLAR_PIE_FAIL '+traceback.format_exc())
        phase='exit'
        if editor.get_game_world():
            levels.editor_request_end_play()

handle=u.register_slate_post_tick_callback(update)


