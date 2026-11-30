import sys
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from polar_materials import import_file

light_map=import_file('Moon_Aurora_Ambient.hdr','Lighting',u.TextureCube)
levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
for level in ('L2_Middle','L3_Lower'):
    assert levels.load_level(f'/Game/SinkingShip/Maps/{level}')
    lights=[a for a in actors.get_all_level_actors() if isinstance(a,u.SkyLight)]
    assert len(lights)==1
    lights[0].set_actor_label('Moonlight and aurora ambient')
    lights[0].light_component.set_cubemap(light_map)
    assert levels.save_current_level()
    u.log(f'POLAR_AMBIENT_SAVED {level}')

