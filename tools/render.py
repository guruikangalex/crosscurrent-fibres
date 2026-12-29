"""Render the solved native scene. Do not disable or replace the Cloth solver."""
from pathlib import Path
import sys,hashlib,json,argparse
import bpy as b
import numpy as np
p=argparse.ArgumentParser()
p.add_argument('--out',required=True,type=Path)
p.add_argument('--device',choices=['CPU','CUDA','OPTIX'],default='CPU')
p.add_argument('--samples',type=int,default=64)
p.add_argument('--width',type=int,default=1920)
p.add_argument('--frames',default='A36,A51,A87,B1,C64')
p.add_argument('--record',type=Path)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
if not a.out.is_absolute() or (a.record and not a.record.is_absolute()): p.error('Use absolute output paths')
a.out.mkdir(parents=True,exist_ok=True)
s=b.context.scene;g=s.objects['LIVE | Bob ribbon cage'];w=s.objects['WIND | gain + signed signal']
m=s.objects['LIVE | 14850 copper fibres']
assert g.modifiers[0].point_cache.is_baked and len(g.data.vertices)==3135
if a.device!='CPU':
    prefs=b.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type=a.device;prefs.refresh_devices()
    for d in prefs.devices: d.use=d.type==a.device
    if not any(d.use for d in prefs.devices):raise RuntimeError('No render device')
    s.cycles.device='GPU'
s.render.use_persistent_data=True;s.cycles.samples=a.samples
s.cycles.denoiser='OPENIMAGEDENOISE';s.cycles.denoising_use_gpu=(a.device!='CPU')
s.cycles.use_adaptive_sampling=False
def get(block,prop):
    q=np.empty(len(block)*3,dtype='<f4');block.foreach_get(prop,q)
    return q.reshape((-1,3))
def sha(data):return hashlib.sha256(data).hexdigest()
records=[]
tip_ids=np.array([h*95+92 for h in range(9,24)])
for part in a.frames.split(','):
    cam=part[0];times=[int(n) for n in part[1:].split('-')]
    s.camera=next(o for o in s.objects if o.type=='CAMERA' and o.name.startswith(cam+' |'))
    b.data.collections['06 | PLATE | live readout'].hide_render=cam!='A'
    s.render.resolution_x=a.width;s.render.resolution_y=round(a.width*(9/16 if cam=='A' else 3/4))
    for fr in range(times[0],times[-1]+1):
        if not 1<=fr<=96: p.error('Frames must be within 1..96')
        s.frame_set(fr);dg=b.context.evaluated_depsgraph_get()
        v=get(g.evaluated_get(dg).data.vertices,'co')
        q=get(m.evaluated_get(dg).data.attributes['position'].data,'vector')
        target=a.out/f'CC07_{cam}_{fr:03}.png'
        s.render.filepath=str(target)
        row=dict(camera=cam,frame=fr,field=w.evaluated_get(dg).field.strength,
                 tip_x=float(v[tip_ids,0].mean()),cage_sha256=sha(v.tobytes()),
                 groom_sha256=sha(q.tobytes()),image=target.name)
        b.ops.render.render(write_still=True)
        row['png_sha256']=sha(target.read_bytes());records.append(row)
if a.record:
    a.record.parent.mkdir(parents=True,exist_ok=True)
    a.record.write_text(json.dumps(dict(model_sha256=sha(Path(b.data.filepath).read_bytes()),
        blender=b.app.version_string,width=a.width,samples=a.samples,frames=records),indent=2)+'\n',encoding='utf8')

