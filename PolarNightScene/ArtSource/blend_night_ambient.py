import bpy
from pathlib import Path
import numpy as np

root=Path(__file__).parent
size=(1024,512)
def linear(name):
    img=bpy.data.images.load(str(root/name),check_existing=False)
    img.scale(*size)
    px=np.empty(size[0]*size[1]*4,np.float32)
    img.pixels.foreach_get(px)
    return px.reshape((-1,4))
moon=linear('qwantani_moonrise_puresky.hdr')
aurora=linear('aurora_night_sky_004.hdr')
moon[:,:3]=np.maximum(.87*moon[:,:3]+.82*aurora[:,:3],0.)
moon[:,3]=1.
img=bpy.data.images.new('Moon and aurora ambient',width=size[0],height=size[1],alpha=False,float_buffer=True)
img.pixels.foreach_set(moon.reshape(-1))
img.file_format='HDR'
img.save(filepath=str(root/'Moon_Aurora_Ambient.hdr'))
assert tuple(bpy.data.images.load(str(root/'Moon_Aurora_Ambient.hdr')).size)==size

