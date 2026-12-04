"""Check static clearance in the expanded map using Unreal collision."""
from collections import deque
import math
import unreal as u

levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
editor=u.get_editor_subsystem(u.UnrealEditorSubsystem)
assert levels.load_level('/Game/SinkingShip/Maps/L1_WidenedWreck')
world=None
V=u.Vector
trace=u.TraceTypeQuery.TRACE_TYPE_QUERY1
draw=u.DrawDebugTrace.NONE

def hit_floor(x,y,top,bottom):
    return u.SystemLibrary.line_trace_single(world,V(x,y,top),V(x,y,bottom),trace,True,[],draw,True)
def can_cross(a,b):
    return u.SystemLibrary.sphere_trace_single(world,a,b,trace_radius,trace,True,[],draw,True) is None

def route(label,xs,ys,ztop,zbottom,start_y,end_y,allowed):
    cells={}
    for x in xs:
        for y in ys:
            hit=hit_floor(x,y,ztop,zbottom)
            if hit is None:
                continue
            result=hit.to_tuple()
            if result[9] is None or result[9].get_actor_label()!=allowed:
                continue
            z=result[4].z
            first=V(x,y,z+39)
            if can_cross(first,V(x,y,z+40)):
                cells[x,y]=first
    start=xs[0],start_y
    end=xs[-1],end_y
    queue=deque([start])
    previous={start:None}
    assert start in cells and end in cells,(label,'endpoint',start in cells,end in cells)
    while queue:
        node=queue.popleft()
        if node==end:
            distance=0.
            while previous[node] is not None:
                parent=previous[node]
                distance+=math.dist(node,parent)
                node=parent
            u.log(f'WRECK_ROUTE_OK {label} {distance/100:.1f}m with {2*trace_radius} cm clearance')
            return
        x,y=node
        for dx,dy in ((50,0),(-50,0),(0,50),(0,-50),(50,50),(-50,50),(50,-50),(-50,-50)):
            nxt=x+dx,y+dy
            if nxt not in cells or nxt in previous:
                continue
            if abs(cells[node].z-cells[nxt].z)<45 and can_cross(cells[node],cells[nxt]):
                previous[nxt]=node
                queue.append(nxt)
    raise AssertionError((label,'no connected path',len(cells),len(previous)))

trace_radius=32
def run_checks():
    route('Galley',range(-2750,-549,50),range(-500,501,50),1340,975,-300,0,'Existing upper level and drop shaft')
    route('Suite',range(-200,2101,50),range(-450,451,50),805,473,0,0,'Suite floor and landing')
    route('Deck',range(2320,5071,50),range(-550,551,50),420,-10,0,0,'Existing lower deck and slope')
    for x,top,bottom,target in ((-195,1060,470,'Suite floor and landing'),
                                 (2305,530,-10,'Existing lower deck and slope')):
        impact=hit_floor(x,0,top,bottom)
        assert impact and impact.to_tuple()[9].get_actor_label()==target
    assert not hit_floor(5520,0,176,-120)
    u.log('WRECK_DROPS_OK')

import traceback
finished=False
def verify_when_ready(_dt):
    global world,finished
    world=editor.get_game_world()
    if finished and world is None:
        u.unregister_slate_post_tick_callback(handle)
        u.SystemLibrary.execute_console_command(editor.get_editor_world(),'QUIT_EDITOR')
        return
    if world is None or not u.GameplayStatics.get_player_controller(world,0):
        return
    try:
        run_checks()
    except Exception:
        u.log_error('WRECK_VERIFY_FAIL '+traceback.format_exc())
    finished=True
    levels.editor_request_end_play()

handle=u.register_slate_post_tick_callback(verify_when_ready)
levels.editor_request_begin_play()
