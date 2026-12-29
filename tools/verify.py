"""Measure a native CC07 simulation in a new Blender 5.3.1 process.
No CSV is used as solver input. A fresh no-wind run accompanies every grade.
"""
from pathlib import Path
import sys,json,csv,hashlib,math,argparse
import bpy as b
import numpy as np
p=argparse.ArgumentParser()
p.add_argument('--case',required=True,choices=['cached','fresh','exercise','solve','zero','pins','loose',
                                               'stale','frozen','r62','old_input'])
p.add_argument('--out',type=Path,required=True)
p.add_argument('--save',type=Path,help='New absolute .blend path for exercise or solve')
p.add_argument('--expect',choices=['pass','fail','either'],default=None)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
mode=a.case
if not a.out.is_absolute(): p.error('Use an absolute output directory')
if a.save and (mode not in ('exercise','solve') or not a.save.is_absolute() or
               a.save.suffix.lower()!='.blend' or a.save.exists()): p.error('Choose a fresh .blend path')
folder=a.out/mode
folder.mkdir(parents=True,exist_ok=True)
s=b.context.scene;g=s.objects['LIVE | Bob ribbon cage'];w=s.objects['WIND | gain + signed signal']
m=s.objects['LIVE | 14850 copper fibres'];lining=s.objects['LIVE | satin lining']
marker=s.objects['Nape tips | marker'];pointer=s.objects['Wind field | marker']
cloth=g.modifiers[0];cs=cloth.settings;cache=cloth.point_cache
def check(test,reason):
    if not test:raise RuntimeError(reason)
def sha(buf):return hashlib.sha256(buf).hexdigest()
def vec(block,prop):
    q=np.empty(len(block)*3,dtype='<f4')
    block.foreach_get(prop,q)
    return q.reshape((-1,3))
def scalar(name,kind='<f4'):
    q=np.empty(282150,dtype=kind)
    m.data.attributes[name].data.foreach_get('value',q)
    return q
def mag(x): return float(np.max(np.linalg.norm(x,axis=-1)))
def table(name,data):
    with (folder/(name+'.csv')).open('w',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=data[0].keys())
        writer.writeheader();writer.writerows(data)
def ids(label):
    i=g.vertex_groups['MEASURE | '+label].index
    return np.array([v.index for v in g.data.vertices if any(j.group==i and j.weight>.999 for j in v.groups)])
def curves():
    return [fc for layer in w.animation_data.action.layers for strip in layer.strips
            for bag in strip.channelbags for fc in bag.fcurves]
def config():
    return {k:getattr(cs,k) for k in ['mass','quality','time_scale','air_damping','bending_stiffness',
        'tension_stiffness','compression_stiffness','shear_stiffness','bending_damping',
        'tension_damping','compression_damping','shear_damping']}|{'wind_weight':cs.effector_weights.wind}
def geometry_check():
    check((s.frame_start,s.frame_end,s.render.fps,s.render.fps_base)==(1,96,24,1.),'Timing')
    check(np.allclose(tuple(s.gravity),[0,0,-6.2]),'Gravity changed')
    check(cloth.type=='CLOTH' and cloth.show_render and cloth.show_viewport and len(g.modifiers)==1,'Cloth stage')
    check([md.type for md in lining.modifiers]==['NODES','SUBSURF','SOLIDIFY'],'Missing finishing branch')
    check(all(md.show_render for md in lining.modifiers) and not lining.hide_render,'Lining disabled')
    check(m.type=='CURVES' and m.modifiers[0].type=='NODES' and m.modifiers[0].show_render and
          m.modifiers[0].show_viewport and not m.hide_render and not m.hide_viewport,'Groom missing')
    check(cache.is_baked and not cache.use_external and not cache.use_disk_cache and
          (cache.frame_start,cache.frame_end)==(1,96),'An internal 96-frame bake is required')
    check(len(g.data.vertices)==3135 and len(g.data.polygons)==2376,'Cage topology')
    check(len(m.data.curves)==14850 and len(m.data.points)==282150,'Hair topology')
    check(len(s.objects['Crown | 9800 swept filaments'].data.curves)==9800,'Crown topology')
    check(not b.data.libraries and not b.data.images and not b.data.texts and not b.utils.blend_paths()
          and not b.data.cache_files and not b.data.movieclips and not (s.sequence_editor and s.sequence_editor.strips),
          'Unexpected external assets, scripts, sequence or mesh cache')
    check([o.name for o in s.objects if o.animation_data and o.animation_data.action]==[w.name],'Object animation')
    check(w.field.type=='WIND' and w.field.noise==0. and abs(w.rotation_euler.y-math.pi/2)<1.e-6,'Wind axis')
    check(len([o for o in s.objects if any(q.type=='COLLISION' for q in o.modifiers)])==3,'Collider count')
    check(cloth.collision_settings.use_collision and not cloth.collision_settings.use_self_collision,'Contact model')
    for ob in (g,m,lining):
        check(not (ob.animation_data or ob.data.animation_data or ob.constraints or ob.parent),'Unexpected motion')
        check(np.max(np.abs(np.asarray(ob.matrix_world)-np.eye(4)))<1e-6,'World axes changed')
    check(not g.data.shape_keys and not m.modifiers[0].node_group.animation_data,'Override')
    check(len(curves())==1 and curves()[0].data_path=='["signal"]','Input curve')
    seq=[(round(k.co.x),round(k.co.y),k.interpolation) for k in curves()[0].keyframe_points]
    check(seq==[(f,x,'LINEAR') for f,x in zip(KEYF,KEYY)],'Missing or changed signal')
    check(cs.vertex_group_mass=='PIN | scalp to hinge','Root group')
    pin=g.vertex_groups[cs.vertex_group_mass]
    for v in g.data.vertices:
        row=(v.index//5)%19;t=row/18
        want=1 if t<=.32 else min(.97,max(0.,(.60-t)/.28))**2
        found=next((e.weight for e in v.groups if e.group==pin.index),0.)
        check(abs(found-want)<1.e-5,'Pin profile changed')
    check(np.array_equal(ids('roots'),[95*h+k for h in range(33) for k in range(5)]),'Roots changed')
    check(np.array_equal(ids('back tips'),[95*h+92 for h in range(9,24)]),'Tip probes')
    check(np.array_equal(ids('back mid'),[95*h+62 for h in range(9,24)]),'Mid probes')
    check(np.array_equal(ids('all tips'),[95*h+90+k for h in range(33) for k in range(5)]),'Hem probes')
    cfg=config()
    inherited=s['material_pass']=='Inherited R62'
    target=[.012,4,1.9,1.1,.47,55.,55.,24.,.7,8.,8.,6.,1.] if inherited else [
            .012,5,1.9,.94,2.,95.,95.,41.8,.6,8.,8.,6.,.38]
    check(np.allclose(list(cfg.values()),target,rtol=1.e-5),'Physical settings have changed')
KEYF=[1,9,15,38,44,47,50,76,90,96];KEYY=[0,0,850,850,850,0,-2380,-2380,-2380,-2380]
geometry_check()
pin=g.vertex_groups[cs.vertex_group_mass]
root=ids('roots');tip=ids('back tips');mid=ids('back mid')
rest=vec(g.data.vertices,'co');rest_hair=vec(m.data.attributes['position'].data,'vector')
indices=np.arange(len(rest_hair))
sample=np.flatnonzero((indices%19==0)|(indices%19==18)|((indices//19)%450==0))
lo=scalar('lane_0','<i4')[sample];hi=scalar('lane_1','<i4')[sample]
frac=scalar('lane_mix')[sample,None]
basis=vec(m.data.attributes['rest_lane'].data,'vector')[sample]
check(mag(rest[lo]*(1.-frac)+rest[hi]*frac-basis)<1.e-5,'Rest binding')
check(not np.any(scalar('soften')[sample]),'Probe rows must bypass smoothing')
w0=float(w['gain'])
def release():
    s.frame_set(1);b.context.view_layer.objects.active=g;b.context.view_layer.update()
    if cache.is_baked:
        with b.context.temp_override(active_object=g,object=g,point_cache=cache):
            result=b.ops.ptcache.free_bake()
        check('FINISHED' in result and not cache.is_baked,'Release failed')
def gain(value):
    w['gain']=float(value);w.update_tag();b.context.view_layer.update()
def solve():
    s.frame_set(1);b.context.view_layer.update()
    with b.context.temp_override(active_object=g,object=g,point_cache=cache):
        result=b.ops.ptcache.bake(bake=True)
    check('FINISHED' in result and cache.is_baked,'Bake failed')
    s.frame_set(1)
def trace(what,detail):
    rows=[];init=None
    for f in range(1,97):
        s.frame_set(f);dg=b.context.evaluated_depsgraph_get()
        q=vec(g.evaluated_get(dg).data.vertices,'co')
        if init is None:init=q[root].copy()
        field=w.evaluated_get(dg).field.strength
        check(np.isfinite(q).all() and math.isfinite(field),'Nonfinite cage')
        expected=float(np.interp(f,KEYF,KEYY))*float(w['gain'])
        check(abs(field-expected)<.002,'Field driver mismatch at '+str(f))
        nape=float(q[tip,0].mean())
        row=dict(frame=f,field=field,root_max_drift_BU=mag(q[root]-init),
                 mid_x=float(q[mid,0].mean()),tip_x=nape,
                 adjacent_distance_BU=mag(np.diff(q[tip],axis=0)),cage_sha256=sha(q.tobytes()))
        if detail:
            h=vec(m.evaluated_get(dg).data.attributes['position'].data,'vector')
            check(np.isfinite(h).all() and h.shape==rest_hair.shape,'Bad groom')
            prediction=rest_hair[sample]+(q[lo]*(1.-frac)+q[hi]*frac-basis)
            displayed=vec(marker.evaluated_get(dg).data.vertices,'co')[:,0].mean()
            dial=pointer.evaluated_get(dg).location.x
            row.update(hair_root_max_BU=mag(h[::19]-rest_hair[::19]),
                  binding_error_BU=mag(h[sample]-prediction),
                  witness_error_BU=mag(h.reshape(33,450,19,3)[:,0]-q[2::5].reshape(33,19,3)),
                  wind_dial_error=abs(dial-(-2.264-.656*max(-1.,min(1.,field/2500.)))),
                  tip_dial_error=abs(float(displayed)+nape*.656/.6),
                  groom_sha256=sha(h.tobytes()))
        rows.append(row)
    table(what,rows)
    return rows
def maximum(data,name):return max(float(row[name]) for row in data)
def grade(candidate,neutral):
    x=np.array([r['tip_x'] for r in candidate])-np.array([r['tip_x'] for r in neutral])
    y=np.array([r['mid_x'] for r in candidate])-np.array([r['mid_x'] for r in neutral])
    drive=next((r['frame'] for r in candidate if r['field']<-.001),None)
    cross=None
    if drive is not None:
        cross=next((j+1 for j in range(drive-1,94) if np.all(x[j:j+3]<-.001)),None)
    lag=cross-drive if cross is not None else None
    pos=float(x[32:43].mean());neg=float(x[75:88].mean());drift=maximum(candidate,'root_max_drift_BU')
    scores=dict(roots=drift<.003,positive=pos>.060,negative=neg<-.060,lag=lag is not None and 1<=lag<=25)
    return dict(score=sum(scores.values())*25,checks=scores,root_drift_BU=drift,positive_mean_BU=pos,
        negative_mean_BU=neg,input_negative=drive,three_frame_crossing=cross,lag_frames=lag,
        peak_adjacent_distance_BU=maximum(candidate,'adjacent_distance_BU')),x,y

# Case preparation. Never trust a passed value in place of a measured solve.
if mode=='stale':
    check(abs(w0-1.)<1.e-6,'Stale-control setup requires gain 1')
    gain(.035)  # keep the old baked positions on purpose
elif mode=='frozen':
    m.modifiers[0].show_viewport=False
    m.modifiers[0].show_render=False
elif mode not in ('cached','fresh'):
    release()
    if mode=='exercise':gain(.035)
    if mode=='solve':
        check(abs(w0-.035)<1.e-6,'A saved 0.035 exercise is required')
        gain(1.)
    if mode=='zero':gain(0.)
    if mode=='pins':pin.add(list(range(3135)),1.,'REPLACE');g.update_tag()
    if mode=='loose':cs.vertex_group_mass='';g.update_tag()
    if mode in ('r62','old_input'):
        cs.quality=4;cs.air_damping=1.1;cs.bending_stiffness=.47
        cs.tension_stiffness=55.;cs.compression_stiffness=55.;cs.shear_stiffness=24.
        cs.bending_damping=.7;cs.effector_weights.wind=1.
        if mode=='old_input':
            KEYY=[-1445 if v<0 else v for v in KEYY]
            fc=curves()[0]
            for key,value in zip(fc.keyframe_points,KEYY): key.co.y=float(value)
            fc.update();w.update_tag()
    solve()
input_hash=sha(Path(b.data.filepath).read_bytes())
if a.save:
    a.save.parent.mkdir(parents=True,exist_ok=True)
    s.frame_set(1 if mode=='exercise' else 51)
    b.context.view_layer.objects.active=w
    b.ops.wm.save_as_mainfile(filepath=str(a.save),compress=True,relative_remap=False,copy=True)
candidate_gain=float(w['gain'])
cfg=config()
candidate=trace('candidate',True)
difference=None
if mode in ('fresh','stale'):
    release();solve()
    redone=trace('rebaked',True)
    difference=max(abs(r['tip_x']-n['tip_x']) for r,n in zip(candidate,redone))
release()
if mode=='pins':
    pin.remove(list(range(3135)))
    for row in range(19):
        u=row/18
        value=1. if u<=.32 else min(.97,max(0.,(.60-u)/.28))**2
        if value:pin.add([i*95+5*row+k for i in range(33) for k in range(5)],value,'REPLACE')
    g.update_tag()
if mode=='loose':cs.vertex_group_mass=pin.name;g.update_tag()
if mode=='frozen':m.modifiers[0].show_viewport=True;m.modifiers[0].show_render=True
gain(0.)
solve()
neutral=trace('neutral',False)
check(all(row['field']==0 for row in neutral),'Not a neutral solve')
metrics,x,y=grade(candidate,neutral)
table('response',[dict(frame=j+1,field=candidate[j]['field'],tip_dx_BU=float(x[j]),
    mid_dx_BU=float(y[j]),root_max_drift_BU=candidate[j]['root_max_drift_BU']) for j in range(96)])
visual={k:maximum(candidate,k) for k in ('hair_root_max_BU','binding_error_BU','witness_error_BU',
                                        'wind_dial_error','tip_dial_error')}
gates=dict(anchor_and_binding=max(visual.values())<2.e-5,
           consistent_bake=difference is None or difference<.025)
result=dict(blender=b.app.version_string,case=mode,input_sha256=input_hash,frames=96,fps=24,
            gain=candidate_gain,signal_min=min(KEYY),signal_max=max(KEYY),settings=cfg,
            rubric=metrics,integrity=gates,max_errors=visual,rebake_max_tip_delta_BU=difference,
            passed=bool(metrics['score']==100 and all(gates.values())))
if difference is not None:
    result['rebaked_rubric']=grade(redone,neutral)[0]
    result['passed'] &= result['rebaked_rubric']['score']==100
if a.save:result['saved_sha256']=sha(a.save.read_bytes())
(folder/'grade.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf8')
print('RESULT',mode,json.dumps(metrics),json.dumps(gates),json.dumps(visual),flush=True)
want=a.expect or ('fail' if mode in ('exercise','zero','pins','loose','stale','frozen','old_input') else 'pass')
if want!='either': check(result['passed']==(want=='pass'),'Unexpected acceptance result')
if mode=='stale':check(not gates['consistent_bake'],'Stale cache was not caught')
if mode=='frozen':check(not gates['anchor_and_binding'],'Frozen render was not caught')
print('EXPECTED',mode,'accepted' if result['passed'] else 'rejected',flush=True)

