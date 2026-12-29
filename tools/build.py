"""CROSSCURRENT 07 | Copper bob. Native rebuild for Blender 5.3.1.
Analytic 33-lock cage, probes and signed-input convention follow the supplied
CROSSCURRENT 07 R62 study. Groom and presentation rebuilt locally.
"""
from pathlib import Path
from mathutils import Vector as V
from math import pi, sin, cos, radians, exp, sqrt, atan2, acos, tanh
from random import Random
from array import array
import bpy as b
import argparse, sys
p=argparse.ArgumentParser()
p.add_argument('--out',type=Path,required=True)
p.add_argument('--gain',type=float,default=1.0)
p.add_argument('--inherited',action='store_true',help='Restore R62 material settings for comparison')
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
if not a.out.is_absolute() or a.out.suffix.lower()!='.blend' or a.out.exists():
    p.error('Choose a new absolute file path ending in .blend')
if not 0.<=a.gain<=1.: p.error('Expected gain in 0..1')
a.out.parent.mkdir(parents=True,exist_ok=True)
b.ops.wm.read_factory_settings(use_empty=True)
b.context.preferences.filepaths.save_version=0
s=b.context.scene
s.name='Crosscurrent 07 | Copper bob'
s.frame_start=1;s.frame_end=96;s.render.fps=24;s.render.fps_base=1.
s.gravity=(0,0,-6.2);s.unit_settings.system='NONE';s.sync_mode='NONE'
s.render.engine='CYCLES';s.cycles.samples=64;s.cycles.use_denoising=True
s.cycles.max_bounces=5;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=3
s.cycles.sample_clamp_indirect=4
s.cycles.caustics_refractive=False;s.cycles.caustics_reflective=False
s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.render.filepath='//renders/CC07_'
for flag in ['use_stamp','use_stamp_filename','use_stamp_hostname','use_stamp_date','use_stamp_render_time']:
    setattr(s.render,flag,False)
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.world=b.data.worlds.new('Dusk | ambient')
s.world.node_tree.nodes['Background'].inputs[0].default_value=(.12,.19,.22,1.)
s.world.node_tree.nodes['Background'].inputs[1].default_value=.32
R=Random(23771);U=R.uniform;X=V((1,0,0));Y=V((0,1,0));Z=V((0,0,1));TAU=2*pi
def coll(name):
    c=b.data.collections.new(name)
    s.collection.children.link(c)
    return c
drive=coll('01 | FIELD | gain and signal')
rig=coll('02 | SOLVER | Cloth and probes')
hair=coll('03 | FIBRE | groom and lining')
bust=coll('04 | BISQUE | porcelain and jade')
studio=coll('05 | STUDIO | light and camera')
plate=coll('06 | PLATE | live readout')
def obj(name,data,c):
    o=b.data.objects.new(name,data)
    c.objects.link(o)
    return o
def move(o,c):
    c.objects.link(o)
    for cc in list(o.users_collection):
        if cc!=c: cc.objects.unlink(o)
    return o
def mesh(name,vs,fs,c,mat=None,smooth=True):
    m=b.data.meshes.new(name)
    m.from_pydata(vs,[],fs);m.update()
    if smooth: m.polygons.foreach_set('use_smooth',[True]*len(fs))
    o=obj(name,m,c)
    if mat: m.materials.append(mat)
    return o
def sub(o,n=2):
    md=o.modifiers.new('Silhouette | Catmull-Clark','SUBSURF')
    md.levels=n;md.render_levels=n
    return md
def shade(name,col,rough=.45,metal=0,sheen=0,coat=0):
    m=b.data.materials.new(name)
    m.diffuse_color=(*col,1)
    p=m.node_tree.nodes['Principled BSDF']
    for key,val in [('Base Color',(*col,1)),('Roughness',rough),('Metallic',metal),
                    ('Sheen Weight',sheen),('Coat Weight',coat)]:
        p.inputs[key].default_value=val
    return m
def rings(name,rows,m,c=bust,count=64,level=2):
    v=[];f=[]
    for j,(z,rx,ry,y0) in enumerate(rows):
        for k in range(count):
            q=k*TAU/count
            v.append((rx*sin(q),y0-ry*cos(q),z))
            if j:
                i=(j-1)*count+k;l=(j-1)*count+(k+1)%count
                f.append((i,l,l+count,i+count))
    f+=[tuple(reversed(range(count))),tuple(range(len(v)-count,len(v)))]
    o=mesh(name,v,f,c,m)
    if level: sub(o,level)
    return o
def ball(name,at,r,mat,c=bust,seg=36,rot=(0,0,0)):
    b.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=seg//2,location=at)
    o=move(b.context.object,c);o.name=name;o.data.name=name
    o.scale=r;o.rotation_euler=rot;o.data.materials.append(mat)
    o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons))
    return o
def path(name,pts,r,mat,c=bust,radii=None,cyclic=False,bevel=3,bezier=False):
    data=b.data.curves.new(name,'CURVE')
    data.dimensions='3D';data.resolution_u=10;data.bevel_depth=r;data.bevel_resolution=bevel;data.use_fill_caps=True
    sp=data.splines.new('BEZIER' if bezier else 'POLY')
    control=sp.bezier_points if bezier else sp.points
    control.add(len(pts)-1)
    for k,(pt,pos) in enumerate(zip(control,pts)):
        if bezier:
            pt.co=pos;pt.handle_left_type='AUTO';pt.handle_right_type='AUTO'
        else: pt.co=(*pos,1.)
        if radii: pt.radius=radii[k]
    sp.use_cyclic_u=cyclic
    data.materials.append(mat)
    return obj(name,data,c)

bisque=shade('01 | warm ivory',(.732,.507,.339),.43,0,.07,.17)
jade=shade('02 | celadon glaze',(.009,.075,.077),.39,.15,0,.12)
brass=shade('03 | hand gilt',(.94,.502,.143),.232,.84,0,.1)
ink=shade('04 | umber',(.101,.019,.009),.36)
copper=shade('05 | auburn silk',(.091,.014,.004),.81,.0,.033)
# Preserve the three R62 collider profiles and their subdivision order.
HEAD=[(1.47,.035,.08,-.09),(1.51,.139,.194,-.08),(1.56,.208,.248,-.064),
 (1.66,.302,.306,-.04),(1.77,.365,.351,-.015),(1.90,.414,.377,-.005),
 (2.04,.441,.396,.004),(2.18,.447,.406,.008),(2.31,.425,.399,.022),
 (2.44,.371,.342,.029),(2.55,.245,.25,.023),(2.60,.051,.081,.014)]
NECK=[(1.06,.30,.241,.026),(1.13,.261,.217,.023),(1.27,.174,.177,.028),
 (1.44,.166,.153,.04),(1.59,.188,.176,.051),(1.67,.215,.181,.06)]
BODY=[(.42,.31,.245,.05),(.47,.465,.321,.047),(.64,.655,.34,.036),(.84,.807,.336,.042),
 (.94,.861,.313,.057),(1.,.789,.293,.059),(1.09,.517,.237,.047),(1.15,.322,.198,.026),(1.21,.240,.181,.026)]
head=rings('Porcelain | head',HEAD,bisque)
neck=rings('Porcelain | neck',NECK,bisque)
shoulders=rings('Celadon | shoulders',BODY,jade)
for o in (head,neck,shoulders):
    o.modifiers.new('Polished surface | collider','COLLISION')
    o.collision.thickness_outer=.012;o.collision.damping=.38;o.collision.cloth_friction=3.
# 33 independent ribbons, 19 rows from scalp to tip, 5 lanes per row.
N=33;ROWS=19;LANES=5
qmin=radians(43);sp=(TAU-2*qmin)/N
verts=[];faces=[];pinned=[];roots=[];tips=[];mids=[];hem=[];back=[]
def ix(h,j,k): return (h*ROWS+j)*LANES+k
for h in range(N):
    qc=qmin+(h+.5)*sp;jitter=sin(h*15.31+.7);posterior=(1-cos(qc))*.5
    if posterior>.72: back.append(h)
    for j in range(ROWS):
        t=j/(ROWS-1)
        start=radians(38+2.5*sin(h*1.83))
        ph=start+(radians(96)-start)*min(1,t/.41)
        if t<=.41:
            rx=.501*sin(ph);ry=.471*sin(ph);z=2.097+.566*cos(ph)
        else:
            u=(t-.41)/.59
            low=1.64-.28*posterior+.039*sin(h*1.8)+.019*sin(h*3.2)
            z=(2.097+.566*cos(radians(96)))*(1-u)+low*u
            rx=.501*sin(radians(96))+.042*sin(pi*u)-.012*u+.006*jitter*u
            ry=.471*sin(radians(96))+.05*sin(pi*u)-.006*u
        center=qc+.12*(1-t)*sin(qc+.30)+.044*sin(pi*t*1.8+h*.39)*t+.061*t*t*jitter
        width=.551*(1+.042*jitter)*sp
        if t>.73: width*=1-.93*((t-.73)/.27)**1.6
        for k,side in enumerate((-1.,-.46,0.,.47,1.)):
            i=ix(h,j,k);q=center+width*side
            relief=(.002+.013*(1-side*side))*(.36+.64*sin(pi*(.04+.90*t)))
            verts.append(((rx+relief)*sin(q),.012-(ry+relief)*cos(q),z+.015*side*t**3*jitter))
            weight=1. if t<=.32 else min(.97,max(0,(.60-t)/.28))**2
            if weight: pinned.append((i,weight))
            if j==0: roots.append(i)
            if j==18: hem.append(i)
            if k==2 and posterior>.72:
                if j==18: tips.append(i)
                if j==12: mids.append(i)
            if j and k: faces.append((i-6,i-1,i,i-5))
guide=mesh('LIVE | Bob ribbon cage',verts,faces,rig,copper)
guide.hide_render=True;guide.display_type='WIRE'
guide['lock_count']=33;guide['rows_per_lock']=19;guide['lanes_per_row']=5
uv=guide.data.uv_layers.new(name='Fibre UV')
for loop in guide.data.loops:
    i=loop.vertex_index
    uv.data[loop.index].uv=(i%5/4,(i//5)%19/18)
pin=guide.vertex_groups.new(name='PIN | scalp to hinge')
for i,weight in pinned: pin.add([i],weight,'REPLACE')
for key,ids in [('roots',roots),('back tips',tips),('back mid',mids),('all tips',hem)]:
    guide.vertex_groups.new(name='MEASURE | '+key).add(ids,1.,'REPLACE')
c=guide.modifiers.new('01 | directional ribbons','CLOTH')
cs=c.settings;cs.vertex_group_mass=pin.name;cs.quality=4;cs.mass=.012
cs.tension_stiffness=55;cs.compression_stiffness=55;cs.shear_stiffness=24;cs.bending_stiffness=.47
cs.time_scale=1.9;cs.tension_damping=8;cs.compression_damping=8;cs.shear_damping=6
cs.bending_damping=.7;cs.air_damping=1.1
if not a.inherited:
    cs.quality=5;cs.bending_stiffness=2.;cs.air_damping=.94
    cs.tension_stiffness=95;cs.compression_stiffness=95;cs.shear_stiffness=41.8
    cs.bending_damping=.6;cs.effector_weights.wind=.38
s['material_pass']='Inherited R62' if a.inherited else 'Local 06'
cc=c.collision_settings;cc.use_collision=True;cc.use_self_collision=False;cc.distance_min=.010;cc.collision_quality=3
cache=c.point_cache;cache.frame_start=1;cache.frame_end=96;cache.use_disk_cache=False
b.ops.object.effector_add(type='WIND',location=(-1.3,0,1.9))
wind=move(b.context.object,drive);wind.name='WIND | gain + signed signal'
wind.rotation_euler=(0,pi/2,0);wind.empty_display_size=.24
wind.field.shape='PLANE';wind.field.falloff_power=0.;wind.field.noise=0.;wind.field.seed=71
wind['gain']=float(a.gain);wind['signal']=0.
wind.id_properties_ui('gain').update(min=0.,max=1.,description='Release the Cloth bake first. Exercise 0.035. Reference 1.0.')
b.ops.rigidbody.world_add();s.rigidbody_world.enabled=False
for f,value in [(1,0),(9,0),(15,850),(38,850),(44,850),(47,0),(50,-2380),(76,-2380),(90,-2380),(96,-2380)]:
    wind['signal']=float(value)
    wind.keyframe_insert(data_path='["signal"]',frame=f)
for layer in wind.animation_data.action.layers:
    for strip in layer.strips:
        for bag in strip.channelbags:
            for curve in bag.fcurves:
                for key in curve.keyframe_points: key.interpolation='LINEAR'
def variable(drv,name,ob,prop):
    v=drv.variables.new();v.type='SINGLE_PROP';v.name=name
    v.targets[0].id=ob;v.targets[0].data_path=prop
d=wind.driver_add('field.strength').driver;d.type='SCRIPTED'
variable(d,'signal',wind,'["signal"]');variable(d,'gain',wind,'["gain"]')
d.expression='signal * gain'
for f,title in [(1,'Reset'),(9,'Ramp'),(33,'Window A'),(47,'Input zero'),(48,'Countergust'),(76,'Window B')]:
    s.timeline_markers.new(title,frame=f)
def solve():
    s.frame_set(1)
    b.context.view_layer.objects.active=guide
    b.context.view_layer.update()
    with b.context.temp_override(active_object=guide,object=guide,point_cache=cache):
        r=b.ops.ptcache.bake(bake=True)
    if 'FINISHED' not in r or not cache.is_baked: raise RuntimeError('Could not bake the native Cloth cache')
    s.frame_set(1)
    print('CLOTH',cache.info,flush=True)
solve()


# A live branch preserves the original finishing stages without changing the
# solver topology sampled by the probes and Curve bindings.
def tree(o,name):
    g=b.data.node_groups.new(name,'GeometryNodeTree')
    g.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    g.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    o.modifiers.new(name,'NODES').node_group=g
    return g
def node(g,kind,x,y,label=''):
    n=g.nodes.new(kind);n.label=label;n.location=(x,y);n.width=165
    return n
def solved(g,x,y):
    n=node(g,'GeometryNodeObjectInfo',x,y,'Post-Cloth | 3135 vertices')
    n.transform_space='RELATIVE';n.inputs['Object'].default_value=guide
    return n.outputs['Geometry']
liner=mesh('LIVE | satin lining',[],[],hair,copper)
g=tree(liner,'01 | live Cloth surface')
g.links.new(solved(g,-270,200),node(g,'NodeGroupOutput',60,200).inputs[0])
sm=sub(liner,1);sm.name='02 | silken silhouette'
sol=liner.modifiers.new('03 | lock thickness','SOLIDIFY');sol.thickness=.004;sol.offset=0
def bind(o):
    g=tree(o,'04 | interpolate live ribbon lanes')
    link=g.links.new
    def read(name,kind,x,y):
        attr=node(g,'GeometryNodeInputNamedAttribute',x,y,name)
        attr.data_type=kind;attr.inputs['Name'].default_value=name
        return attr.outputs[0]
    source=solved(g,-1160,610)
    point=node(g,'GeometryNodeInputPosition',-1160,302)
    interp=node(g,'ShaderNodeMix',-462,310,'Across ribbon')
    interp.data_type='VECTOR';interp.clamp_factor=True
    link(read('lane_mix','FLOAT',-728,690),interp.inputs[0])
    for k in (0,1):
        fetch=node(g,'GeometryNodeSampleIndex',-740,400-k*321,'Lane '+('A' if k==0 else 'B'))
        fetch.data_type='FLOAT_VECTOR';fetch.domain='POINT';fetch.clamp=False
        link(source,fetch.inputs['Geometry'])
        link(point.outputs[0],fetch.inputs['Value'])
        link(read('lane_'+str(k),'INT',-1160,188-k*201),fetch.inputs['Index'])
        link(fetch.outputs[0],interp.inputs[4+k])
    change=node(g,'ShaderNodeVectorMath',-189,380,'Solved minus rest')
    change.operation='SUBTRACT'
    link(interp.outputs[1],change.inputs[0])
    link(read('rest_lane','FLOAT_VECTOR',-454,-34),change.inputs[1])
    start=node(g,'NodeGroupInput',-174,604,'Editable groom')
    apply=node(g,'GeometryNodeSetPosition',117,561,'Transfer displacement')
    link(start.outputs[0],apply.inputs['Geometry'])
    # A soft along-fibre deformation filter spreads the hinge over adjacent
    # rows. Roots, tips and one exact measuring fibre per lock bypass it.
    smooth=node(g,'GeometryNodeBlurAttribute',61,217,'Relax neighbouring rows')
    smooth.data_type='FLOAT_VECTOR';smooth.inputs['Iterations'].default_value=2
    link(change.outputs[0],smooth.inputs['Value'])
    relax=node(g,'ShaderNodeMix',358,274,'Protect root and tip probes')
    relax.data_type='VECTOR';relax.clamp_factor=True
    link(read('soften','FLOAT',65,-57),relax.inputs[0])
    link(change.outputs[0],relax.inputs[4]);link(smooth.outputs[0],relax.inputs[5])
    apply.location=(627,528)
    link(relax.outputs[1],apply.inputs['Offset'])
    link(apply.outputs[0],node(g,'NodeGroupOutput',903,560).inputs[0])
def attr(d,name,kind,data):
    a=d.attributes.get(name) or d.attributes.new(name,kind,'POINT')
    a.data.foreach_set('vector' if kind=='FLOAT_VECTOR' else 'value',data)
def groom(name,points,radii,rows,m):
    d=b.data.hair_curves.new(name)
    d.add_curves([rows]*(len(radii)//rows))
    attr(d,'position','FLOAT_VECTOR',points);attr(d,'radius','FLOAT',radii)
    d.materials.append(m)
    return obj(name,d,hair)
def ramp(t,a,b_,loc):
    n=t.nodes.new('ShaderNodeValToRGB');n.location=loc
    n.color_ramp.elements[0].color=(*a,1)
    n.color_ramp.elements[1].color=(*b_,1)
    return n
def hairmat(name,lo,hi):
    m=shade(name,hi,.45,.05,.145)
    t=m.node_tree;p=t.nodes['Principled BSDF']
    p.inputs['Specular IOR Level'].default_value=.24
    if p.inputs.get('Anisotropic'): p.inputs['Anisotropic'].default_value=.31
    h=t.nodes.new('ShaderNodeHairInfo');h.location=(-1190,271)
    silk=ramp(t,lo,hi,(-940,360))
    silk.color_ramp.elements.new(.57).color=(.292,.051,.009,1)
    light=ramp(t,(.655,.482,.435),(1.207,1.22,1.32),(-940,9))
    light.color_ramp.elements[1].position=.93
    mix=t.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.location=(-529,237)
    mix.inputs[0].default_value=1
    t.links.new(h.outputs['Random'],silk.inputs[0])
    t.links.new(h.outputs['Intercept'],light.inputs[0])
    t.links.new(silk.outputs[0],mix.inputs[1]);t.links.new(light.outputs[0],mix.inputs[2])
    t.links.new(mix.outputs[0],p.inputs['Base Color'])
    return m
silk=hairmat('Fibre | burnished copper',(.062,.008,.003),(.753,.226,.049))
PER=450
vs=array('f');rad=array('f');rest=array('f')
lane0=array('i');lane1=array('i');fac=array('f')
for h in range(N):
    q=qmin+(h+.5)*sp
    tangent=V((cos(q),sin(q),0));outward=V((sin(q),-cos(q),0))
    for k in range(PER):
        # The first visible hair of every lock follows the exact centre lane.
        width=U(.00036,.00081)
        seed=U(.016,3.984);phase=U(0,TAU);amp=U(.0005,.0025)
        R.random()  # keep flyaway seed stream stable across revisions
        height=U(-.035,.055);lift=U(.002,.015)
        curl=U(-.022,.022);wobble=U(5.,11.)
        if k%19==0:
            width*=.55;amp*=2.2;lift*=2.15;curl*=1.61;height-=.033
        for j in range(ROWS):
            t=j/18
            v=max(.001,min(3.999,seed+.064*sin(phase+t*4.5)+.04*t*sin(phase*2.8-t*5.2)))
            if k==0: v=2.
            lane=int(v);u=v-lane
            left=ix(h,j,lane);right=left+1
            if k%5 in (1,2,3) and 0<h<N-1:
                # Interleave intermediate fibres across adjoining solved axes,
                # including the tip region where individual lanes converge.
                left=ix(h-1 if seed<2. else h,j,2);right=left+95
                u=.5+seed*.25 if seed<2. else (seed-2)*.25
            a0=V(verts[left]).lerp(V(verts[right]),u)
            normal=outward*sin(min(pi/2,.61+2.2*t))+Z*cos(min(pi/2,.61+2.2*t))
            along=amp*sin(t*wobble+phase)
            off=normal*(lift*(.92+.14*sin(t*4.7+phase))+along)
            off+=tangent*(along+.0022*(seed-2)*t+curl*t**3)
            off+=Z*(height*t**5+amp*cos(phase*1.3+t*6.8))
            if k==0: off=V((0,0,0))
            vs.extend(a0+off);rad.append(width*(1-.912*t**3.3))
            lane0.append(left);lane1.append(right);fac.append(u);rest.extend(a0)
bob=groom('LIVE | 14850 copper fibres',vs,rad,ROWS,silk)
attr(bob.data,'lane_0','INT',lane0);attr(bob.data,'lane_1','INT',lane1)
smooth=array('f',((0. if k%PER==0 or j<3 or j>=17 else .75) for k in range(PER*N) for j in range(19)))
attr(bob.data,'soften','FLOAT',smooth)
attr(bob.data,'lane_mix','FLOAT',fac);attr(bob.data,'rest_lane','FLOAT_VECTOR',rest)
bob['strands_per_lock']=PER;bob['rows']=ROWS
bind(bob)
# Fitted cap and short, combed fibres. The crown is stationary like the top rows.
def scalp(ph,q,lift):
    return V(((.487+lift)*sin(ph)*sin(q),.012-(.458+lift)*sin(ph)*cos(q),2.097+(.555+lift)*cos(ph)))
def endq(q): return radians(63+17.5*(1-cos(q))+4*sin(q+.25)+3*cos(4*q-.55))
S=88;K=20;points=[];quads=[]
for j in range(K+1):
    for i in range(S):
        q=TAU*i/S
        points.append(scalp(.002+j/K*endq(q),q,0.))
        if j:
            x=(j-1)*S+i;y=(j-1)*S+(i+1)%S
            quads.append((x,x+S,y+S,y))
quads.append(tuple(range(S)))
cap=mesh('Crown | part and hairline',points,quads,hair,copper)
sub(cap,1)
pts=array('f');radii=array('f')
for n in range(9800):
    q=U(-pi,pi)
    end=endq(q)*U(.872,1.033);curl=U(.031,.059)
    root=U(.002,.124);w=U(.00045,.00103);phs=U(0,TAU)
    lifts=U(.008,.028)
    for j in range(16):
        t=j/15
        qj=q-(1-t)*(.656*sin(q+.39)+.25)+curl*sin(pi*t)+.002*sin(phs+7*t)
        ph=root+(end-root)*t
        lift=.004+lifts*(.45+.57*sin(pi*t))+.0013*sin(t*8.6+phs)+.005*t
        point=scalp(ph,qj,lift)
        point.x-=.054*(1-t)**2
        pts.extend(point);radii.append(w*(1-.81*t**3))
capfib=groom('Crown | 9800 swept filaments',pts,radii,16,silk)
print('FIBRE',len(bob.data.curves),len(capfib.data.curves),flush=True)


# Finish the clay study without changing the three collision shapes.
def grain(m,scale,depth):
    t=m.node_tree;p=t.nodes['Principled BSDF']
    uv=t.nodes.new('ShaderNodeTexCoord');uv.location=(-1150,-53)
    noise=t.nodes.new('ShaderNodeTexNoise');noise.location=(-917,-55)
    noise.inputs['Scale'].default_value=scale;noise.inputs['Detail'].default_value=3.
    bump=t.nodes.new('ShaderNodeBump');bump.location=(-526,-55)
    bump.inputs['Distance'].default_value=depth;bump.inputs['Strength'].default_value=.32
    t.links.new(uv.outputs['Object'],noise.inputs['Vector'])
    t.links.new(noise.outputs[0],bump.inputs['Height']);t.links.new(bump.outputs[0],p.inputs['Normal'])
grain(bisque,123,.0028);grain(jade,56,.0019);grain(brass,105,.0015)
rouge=shade('Vermilion | mouth',(.302,.061,.036),.435,0,.11)
umber=shade('Lid | burnt sienna',(.156,.035,.015),.415)
stone=shade('Base | basalt',(.0082,.021,.025),.412,.07)
grain(stone,95,.0036)
rings('Porcelain | nose bridge',[(1.884,.022,.013,-.383),(1.896,.047,.041,-.398),
      (1.918,.055,.059,-.401),(1.96,.042,.047,-.395),(2.066,.034,.021,-.382),(2.142,.021,.013,-.367)],bisque,count=40)
for sign in (-1,1):
    def at(x,y,z): return (sign*x,y,z)
    ball('Nose | ala',at(.044,-.387,1.908),(.031,.029,.020),bisque)
    ball('Nose | recess',at(.039,-.411,1.898),(.012,.005,.0041),umber)
    ball('Ear | shell',at(.421,.012,1.92),(.056,.085,.133),bisque)
    path('Lid | velvet', [at(.082,-.388,2.022),at(.127,-.381,2.003),at(.193,-.359,1.997),
         at(.264,-.322,2.011),at(.306,-.302,2.038)],.009,ink,radii=[.32,.8,1.,.82,.04],bezier=True)
    path('Brow | ink', [at(.098,-.388,2.111),at(.182,-.368,2.14),at(.23,-.344,2.139),
         at(.305,-.293,2.107)],.014,umber,radii=[.51,1.,.82,.05],bezier=True)
    ball('Jewellery | stud',at(.458,-.043,1.844),(.029,.024,.029),brass)
    ball('Jewellery | drop',at(.463,-.048,1.741),(.027,.026,.046),jade)
    path('Jewellery | chain',[at(.458,-.043,1.836),at(.462,-.048,1.775)],.004,brass)
    path('Lip | arch',[at(0,-.365,1.770),at(.032,-.369,1.775),at(.081,-.357,1.77),
          at(.113,-.348,1.777)],.011,rouge,radii=[.78,1.,.59,.03],bezier=True)
path('Lip | lower',[(-.099,-.351,1.767),(0,-.365,1.751),(.099,-.351,1.767)],.012,
     rouge,radii=[.013,1.,.013],bezier=True)
path('Lip | seam',[(-.108,-.349,1.773),(0,-.376,1.763),(.108,-.349,1.773)],.0037,
     ink,radii=[.03,1.,.03],bezier=True)
rings('Base | oval foot',[(.14,.337,.253,.051),(.16,.395,.289,.05),(.2,.409,.294,.05),
      (.313,.408,.289,.05),(.366,.355,.252,.05),(.368,.292,.218,.05)],stone)
rings('Base | collar',[(.322,.254,.214,.05),(.358,.326,.251,.05),
      (.38,.334,.259,.05),(.414,.318,.245,.05),(.453,.394,.301,.05)],brass)
rings('Base | gilt reveal',[(.195,.416,.298,.05),(.203,.416,.298,.05),
      (.219,.416,.298,.05),(.224,.416,.298,.05)],brass)
rings('Base | rim of light',[(.26,.41,.298,.05),(.264,.41,.298,.05),(.27,.41,.298,.05)],brass)
rings('Jade | high collar',[(1.08,.307,.261,.03),(1.137,.334,.247,.035),
      (1.213,.265,.223,.034),(1.291,.216,.2,.034),(1.31,.18,.168,.034)],jade)
rings('Brass | neck wire',[(1.257,.247,.221,.035),(1.265,.246,.22,.035),
      (1.28,.227,.212,.035),(1.286,.222,.21,.035)],brass)

# Thin inlaid arcs follow the actual subdivided shoulder surface.
b.context.view_layer.update()
casting=shoulders.evaluated_get(b.context.evaluated_depsgraph_get())
def stud(x,z,side):
    hit,pt,normal,tri=casting.ray_cast(V((x,side*2,z)),V((0,-side,0)))
    if not hit: raise RuntimeError('Ornament missed the porcelain')
    return pt+normal*.00165
for side in (-1,1):
    for h in (-1,1):
        for k in range(4):
            vs=[]
            for j in range(33):
                t=j/32
                xx=h*(.021+(.585-.088*k)*t)
                zz=.567+.041*k+(.361-.049*k)*(1-(1-t)**1.75)
                vs.append(stud(xx,zz,side))
            path('Inlay | curved flight',vs,.0026 if k else .00415,brass,bevel=2)
        for j in range(5):
            x0=h*(.09+.078*j);z0=.923+.037*sin(j*.66)
            p0=stud(x0,z0,side)
            ball('Inlay | pin light',p0,(.007,.008,.007),brass,seg=16)
    path('Inlay | ridge',[stud(0,.553+.451*i/38,side) for i in range(39)],.0037,brass)
    p0=stud(0,.89,side)
    ball('Inlay | compass',p0,(.052,.016,.064),brass,seg=36)
    ball('Inlay | amber',p0+Y*.014*side,(.034,.012,.044),jade,seg=36)


def camer(name,loc,target,scale,shift):
    data=b.data.cameras.new(name);objcam=obj(name,data,studio)
    objcam.location=loc
    objcam.rotation_euler=(V(target)-V(loc)).to_track_quat('-Z','Y').to_euler()
    data.type='ORTHO';data.ortho_scale=scale;data.shift_x=shift
    return objcam
WIDTH=5.147;SHIFT=-.148
cam=camer('A | measured rear',(2.60,5.80,2.77),(0,0,1.397),WIDTH,SHIFT)
portrait=camer('B | porcelain',(3.69,-5.81,2.74),(0,0,1.395),3.847,0.)
close=camer('C | detail',(-2.05,5.76,2.70),(0,0,1.98),2.53,0.)
s.camera=cam
def area(name,loc,target,col,power,size,thin=0):
    d=b.data.lights.new(name,'AREA');d.color=col;d.energy=power;d.shape='DISK';d.size=size
    if thin: d.shape='RECTANGLE';d.size_y=thin
    o=obj(name,d,studio);o.location=loc
    o.rotation_euler=(V(target)-V(loc)).to_track_quat('-Z','Y').to_euler()
area('01 | linen key',(-3.22,2.82,4.86),(0,0,1.53),(1.,.78,.625),424,3.7)
area('02 | ear strip',(2.53,-2.71,4.22),(0,0,1.74),(.94,.814,.684),335,3.19)
area('03 | glacial rim',(2.71,1.27,3.86),(0,0,1.96),(.52,.784,1),275,2.37,.76)
area('04 | copper separation',(-2.16,-2.21,2.93),(0,0,1.91),(1.,.458,.222),346,2.3,1.17)
area('05 | frontal bounce',(-.39,-3.65,2.31),(0,0,1.89),(1,.927,.821),77,1.86)
area('06 | pedestal gleam',(-1.56,1.88,.95),(0,0,.74),(.49,.877,.814),29,1.26)
def glowing(name,col,power=1):
    m=b.data.materials.new(name);m.diffuse_color=(*col,1)
    t=m.node_tree;t.nodes.remove(t.nodes['Principled BSDF'])
    em=t.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value=(*col,1);em.inputs['Strength'].default_value=power
    t.links.new(em.outputs[0],t.nodes['Material Output'].inputs['Surface'])
    return m
def ground():
    # A camera-facing radial backdrop is continuous through the floor.
    floor=shade('Atelier | petrol velvet',(.004,.011,.012),.67,0,.0)
    rings('Stage | dark slate',[(-.24,31,31,0),(.132,31,31,0)],floor,studio,level=0)
    t=s.world.node_tree
    bg=t.nodes['Background']
    ray=t.nodes.new('ShaderNodeLightPath');ray.location=(-971,-193)
    uv=t.nodes.new('ShaderNodeTexCoord');uv.location=(-1201,336)
    dist=t.nodes.new('ShaderNodeVectorMath');dist.operation='DISTANCE';dist.location=(-961,369)
    dist.inputs[1].default_value=(.653,.546,0)
    t.links.new(uv.outputs['Window'],dist.inputs[0])
    grad=ramp(t,(.139,.306,.269),(.0025,.0072,.012),(-754,318))
    grad.color_ramp.elements[1].position=.658
    grad.color_ramp.elements.new(.42).color=(.013,.044,.047,1.)
    t.links.new(dist.outputs['Value'],grad.inputs[0])
    em=t.nodes.new('ShaderNodeBackground');em.location=(-335,281)
    t.links.new(grad.outputs[0],em.inputs[0])
    bg.location=(-367,47)
    out=t.nodes['World Output'];out.location=(191,173)
    mix=t.nodes.new('ShaderNodeMixShader');mix.location=(-46,130)
    t.links.new(ray.outputs['Is Camera Ray'],mix.inputs[0]);t.links.new(bg.outputs[0],mix.inputs[1])
    t.links.new(em.outputs[0],mix.inputs[2]);t.links.new(mix.outputs[0],out.inputs['Surface'])
ground()

# Soft graded background on the ground surface, retaining its contact shadow.
floor=b.data.materials['Atelier | petrol velvet']
t=floor.node_tree
t.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.125
uv=t.nodes.new('ShaderNodeTexCoord');uv.location=(-1244,490)
scale=t.nodes.new('ShaderNodeVectorMath');scale.operation='MULTIPLY';scale.location=(-1022,484)
scale.inputs[1].default_value=(1.,.62,0)
t.links.new(uv.outputs['Window'],scale.inputs[0])
dst=t.nodes.new('ShaderNodeVectorMath');dst.operation='DISTANCE';dst.location=(-777,476)
dst.inputs[1].default_value=(.648,.381,0)
t.links.new(scale.outputs[0],dst.inputs[0])
halo=ramp(t,(.066,.235,.204),(.002,.009,.013),(-558,431))
halo.color_ramp.elements.new(.307).color=(.009,.043,.046,1)
halo.color_ramp.elements[1].position=.513
t.links.new(dst.outputs['Value'],halo.inputs[0])
em=t.nodes.new('ShaderNodeEmission');em.location=(-253,536)
ray=t.nodes.new('ShaderNodeLightPath');ray.location=(-1193,34)
t.links.new(halo.outputs[0],em.inputs['Color']);t.links.new(ray.outputs[0],em.inputs['Strength'])
mix=t.nodes.new('ShaderNodeAddShader');mix.location=(144,366)
t.nodes['Material Output'].location=(399,359)
t.links.new(t.nodes['Principled BSDF'].outputs[0],mix.inputs[0]);t.links.new(em.outputs[0],mix.inputs[1])
t.links.new(mix.outputs[0],t.nodes['Material Output'].inputs['Surface'])


# A board on the fixed rear camera. Positive world X is screen left in that view.
paper=glowing('Plate | ivory',(.837,.865,.789),1.32)
subtle=glowing('Plate | muted aqua',(.432,.687,.604),1.16)
rule=glowing('Plate | hairline',(.195,.379,.329),1.)
amber=glowing('Plate | wind',(.986,.336,.085),1.44)
mint=glowing('Plate | response',(.186,.836,.704),1.3)
origin=-2.95
def screen(o,x,y,depth=-.71):
    o.parent=cam;o.location=(origin+x,y,depth)
    o.visible_shadow=False;o.visible_diffuse=False;o.visible_glossy=False
    o.visible_transmission=False;o.visible_volume_scatter=False
    return o
def text(name,letters,x,y,height,mat=paper,align='LEFT',space=1.):
    cv=b.data.curves.new(name,'FONT');cv.body=letters;cv.align_x=align
    cv.space_character=space;cv.size=height;cv.resolution_u=12
    cv.materials.append(mat)
    return screen(obj(name,cv,plate),x,y)
def rect(name,x,y,width,height,m):
    a0=width/2;d0=height/2
    obj0=mesh(name,[(-a0,-d0,0),(a0,-d0,0),(a0,d0,0),(-a0,d0,0)],[(0,1,2,3)],plate,m,False)
    return screen(obj0,x,y,-.73)
def dot(name,x,y,m):
    n=40;r=.032
    pts=[(r*cos(i*TAU/n),r*sin(i*TAU/n),0) for i in range(n)]
    return screen(mesh(name,pts,[tuple(range(n))],plate,m,False),x,y,-.675)
text('Folio','FIBRE STUDY    /    07',0,1.023,.0706,subtle,space=1.175)
rect('Folio | rule',.095,.929,.19,.012,amber)
text('Title','Crosscurrent',-.011,.636,.257,paper)
text('Description','Copper bob   /   Wind reversal',.001,.467,.090,subtle)
def axis(y,name,m,unit,left,right):
    text(name+' | label',name,0,y+.138,.0895,paper)
    text(name+' | units',unit,1.372,y+.141,.0606,subtle,'RIGHT',1.05)
    rect(name+' | scale',.686,y,1.312,.0058,rule)
    for j in range(-4,5):
        rect(name+' | graduation',.686+j*.164,y,.0046,.067 if j==0 else .029,
            paper if j==0 else rule)
    for label,x0,align in [(left,.001,'LEFT'),('0',.686,'CENTER'),(right,1.373,'RIGHT')]:
        text(name+' | '+label,label,x0,y-.117,.067,subtle,align)
    return dot(name+' | marker',.686,y,m)
pointer=axis(.059,'Wind field',amber,'WORLD X','+2500','-2500')
d=pointer.driver_add('location',0).driver;d.type='SCRIPTED'
variable(d,'field',wind,'field.strength')
d.expression=f'{origin+.686} - 0.656 * max(-1, min(1, field / 2500))'
tipmark=axis(-.465,'Nape tips',mint,'MEAN X   /   BU','+0.60','-0.60')
g=tree(tipmark,'Probe | mean X of 15 solved tips')
source=node(g,'GeometryNodeObjectInfo',-1100,328,'Solved in world axes')
source.transform_space='ORIGINAL';source.inputs['Object'].default_value=guide
named=node(g,'GeometryNodeInputNamedAttribute',-1100,4,'15 nape tips')
named.data_type='FLOAT';named.inputs['Name'].default_value='MEASURE | back tips'
position=node(g,'GeometryNodeInputPosition',-1090,-177)
av=node(g,'GeometryNodeAttributeStatistic',-783,229,'Nape mean')
av.data_type='FLOAT_VECTOR';av.domain='POINT'
link=g.links.new
link(source.outputs['Geometry'],av.inputs['Geometry'])
link(named.outputs[0],av.inputs['Selection']);link(position.outputs[0],av.inputs['Attribute'])
sep=node(g,'ShaderNodeSeparateXYZ',-532,222)
link(av.outputs['Mean'],sep.inputs[0])
conv=node(g,'ShaderNodeMath',-312,214,'Rear camera | +X on left')
conv.operation='MULTIPLY';conv.inputs[1].default_value=-.656/.6
link(sep.outputs['X'],conv.inputs[0])
com=node(g,'ShaderNodeCombineXYZ',-63,209)
link(conv.outputs[0],com.inputs[0])
offset=node(g,'GeometryNodeSetPosition',202,369)
link(node(g,'NodeGroupInput',-46,420).outputs[0],offset.inputs['Geometry'])
link(com.outputs[0],offset.inputs['Offset'])
link(offset.outputs[0],node(g,'NodeGroupOutput',437,363).inputs[0])
rect('Colophon | rule',.686,-.837,1.372,.004,rule)
text('Axis key','REAR VIEW     /     +X TO LEFT',0,-.994,.065,subtle,space=1.094)


s.frame_set(51)
b.ops.object.select_all(action='DESELECT');wind.select_set(True)
b.context.view_layer.objects.active=wind
for screen in b.data.screens:
    for ar in screen.areas:
        for sp in ar.spaces:
            if sp.type=='FILE_BROWSER' and sp.params:
                sp.params.directory=b' '*750;sp.params.directory=b'//'
        if ar.type=='VIEW_3D':
            sp=ar.spaces.active
            sp.region_3d.view_perspective='CAMERA';sp.region_3d.view_camera_zoom=5
            sp.overlay.show_overlays=False;sp.shading.color_type='MATERIAL';sp.shading.light='STUDIO'
        if ar.type=='PROPERTIES': ar.spaces.active.context='OBJECT'
s['study']='Crosscurrent 07 | 33 ribbons | 96 frames | 24 fps | world X'
s['note']='Free Cloth cache, set WIND gain at frame 1, rebake. Exercise 0.035, reference 1.0.'
assert cache.is_baked
b.ops.wm.save_as_mainfile(filepath=str(a.out),compress=True,relative_remap=False)
print('SAVED',a.out.name,a.out.stat().st_size,flush=True)

