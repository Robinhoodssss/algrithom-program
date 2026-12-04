import os, time, traceback
from pathlib import Path
import unreal as u

root = Path(os.environ['POLAR_PROJECT_DIR'])
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
queue = [
    ('L1_ServiceGalley','01 Galley at the stove','01_Galley'),
    ('L1_ServiceGalley','02 First drop shaft','02_Galley_Shaft'),
    ('L1_ServiceGalley','03 First-class Empire bedroom','03_Cabin'),
    ('L1_ServiceGalley','04 Suite breach leading to the deck','04_Cabin_Exit'),
    ('L1_ServiceGalley','01 Deck beneath the aurora','05_Aurora_Deck'),
    ('L1_ServiceGalley','02 Waterline and the broken railing','06_Ice_Waterline'),
    ('L1_ServiceGalley','07 Open-top cabin layout','07_OpenTop'),
    ('L1_ServiceGalley','09 Scullery and service aisle','09_Scullery'),
    ('L1_ServiceGalley','08 Window light and brass wall candelabra','08_Wall_Candelabra'),
]
keepalive = None
task = None
current = None
index = 0
until = time.monotonic()+140
last_map = None

def close():
    u.unregister_slate_post_tick_callback(keepalive)
    u.SystemLibrary.execute_console_command(editor.get_editor_world(), 'QUIT_EDITOR')

def update(_dt):
    global task, current, index, until, last_map
    try:
        if time.monotonic()>until:
            raise RuntimeError(f'Capture timeout at {index}')
        if task:
            if not task.is_task_done() or not current.is_file():
                return
            u.log(f'POLAR_CAPTURE_DONE {current}')
            task = None
            index += 1
        if index==len(queue):
            close()
            return
        map_name, camera_name, filename = queue[index]
        first_camera = map_name != last_map
        if first_camera:
            assert levels.load_level('/Game/SinkingShip/Maps/'+map_name)
            last_map = map_name
            u.SystemLibrary.execute_console_command(editor.get_editor_world(),'r.HighResScreenshotDelay 16')
        camera = next(a for a in actors.get_all_level_actors() if a.get_actor_label()==camera_name)
        if first_camera:
            editor.set_level_viewport_camera_info(camera.get_actor_location(),camera.get_actor_rotation())
            assert levels.save_current_level()
        current = root/'Previews'/(filename+'.png')
        until = time.monotonic()+150
        task = u.AutomationLibrary.take_high_res_screenshot(1440,810,str(current),camera,
                    delay=1.8,force_game_view=True)
    except Exception:
        u.log_error('POLAR_CAPTURE_FAIL '+traceback.format_exc())
        close()

keepalive = u.register_slate_post_tick_callback(update)
