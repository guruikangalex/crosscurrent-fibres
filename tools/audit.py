"""Integrity, metadata and acceptance checks. Run in the bundled Blender 5.3.1 Python environment."""
from pathlib import Path
import csv, hashlib, json, re, struct, sys, zlib
D=Path(__file__).resolve().parent.parent
def check(ok,reason):
    if not ok: raise ValueError(reason)
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def clean(data,label):
    # A full path needs a directory component. The drive prefix alone occurs
    # randomly inside float buffers, and is not sufficient evidence of a path.
    patterns=[rb'[A-Za-z]:[\\/][A-Za-z_0-9 .~()-]{2,}[\\/][a-zA-Z_0-9 .~()-]{2,}',
              rb'(?i)(?:[A-Za-z]:[\\/]|[\\/])(?:Users|home|tmp|var[\\/]folders|Program Files|AppData)[\\/]',
              rb'\\\\[A-Za-z0-9_.-]{2,}\\[A-Za-z0-9_ .-]{2,}\\',rb'(?i)file:///',
              rb'[A-Za-z]\x00:\x00[\\/]\x00(?:[A-Za-z_0-9 .~()-]\x00){2,}[\\/]\x00']
    check(not any(re.search(p,data) for p in patterns),'Absolute path signature in '+label)
def png(path):
    buf=path.read_bytes()
    check(buf.startswith(b'\x89PNG\r\n\x1a\n'),'Not PNG')
    i=8;keys=[];dims=None;end=False
    while i<len(buf):
        n,tag=struct.unpack_from('>I4s',buf,i)
        d=buf[i+8:i+8+n]
        check(zlib.crc32(tag+d)==int.from_bytes(buf[i+8+n:i+12+n],'big'),'PNG CRC')
        if tag==b'IHDR':
            dims=struct.unpack_from('>II',d)
            check(dims in ((1920,1080),(1920,1440)),'Unexpected dimensions')
        if tag!=b'IDAT':
            clean(d,path.name)
            if tag in (b'tEXt',b'iTXt',b'zTXt',b'iCCP'):
                k,body=d.split(b'\0',1)
                keys.append(k.decode('latin1'))
                check(k.lower() not in (b'file',b'filename',b'hostname',b'filepath'),'Path-bearing PNG key')
                if tag in (b'zTXt',b'iCCP'): clean(zlib.decompress(body[1:]),path.name)
                if tag==b'iTXt' and body[0]: clean(zlib.decompress(body[2:].split(b'\0',2)[-1]),path.name)
        i+=12+n
        if tag==b'IEND': end=True;break
    check(i==len(buf) and end,'Truncated PNG')
    print('PNG OK',path.name,dims,'metadata',','.join(keys))

def get(p): return json.loads(p.read_text(encoding='utf8'))
def csvrows(p):
    with p.open(encoding='utf8',newline='') as f:rows=list(csv.DictReader(f))
    check([int(r['frame']) for r in rows]==list(range(1,97)),'Expected 96 frames in '+p.name)
    return rows
def bundle():
    checked=set()
    for line in (D/'SHA256SUMS.txt').read_text(encoding='utf8').splitlines():
        h,name=line.split('  ',1)
        p=(D/name).resolve()
        check(D in p.parents and p.is_file() and name not in checked,'Unsafe or repeated path')
        check(digest(p)==h,'Digest mismatch '+name);checked.add(name)
    core={'Crosscurrent07.blend','Crosscurrent07.mp4','tools/render.py','tools/verify.py',
          'tools/audit.py','tools/build.py','README.md','EXERCISE.md','RIGHTS.md'}
    check(core<=checked and len(list(D.rglob('*.blend')))==1,'Incomplete or extra models')
    print('SHA-256 OK',len(checked),'files')
    import zstandard
    model=D/'Crosscurrent07.blend'
    with model.open('rb') as f:
        with zstandard.ZstdDecompressor().stream_reader(f,read_across_frames=True) as unz:
            raw=unz.read(150_000_000)
    check(raw.startswith(b'BLENDER') and b'ENDB' in raw[-60:],'Incomplete native Zstandard data')
    clean(raw,'uncompressed .blend')
    check(model.stat().st_size<25_000_000,'Unexpected model size')
    print('BLEND OK | packed',model.stat().st_size,'raw',len(raw),'absolute paths not detected')
    for path in sorted((D/'renders').glob('*.png')):png(path)
    check(len(list((D/'renders').glob('*.png')))==5,'Render count')
    return model
def grade(path):
    rec=get(path/'grade.json');a=csvrows(path/'candidate.csv');b=csvrows(path/'neutral.csv')
    r=csvrows(path/'response.csv')
    check(all(abs(float(q['field']))<1.e-8 for q in b),'Neutral field not zero')
    dx=[float(q['tip_x'])-float(v['tip_x']) for q,v in zip(a,b)]
    check(max(abs(float(q['tip_dx_BU'])-val) for q,val in zip(r,dx))<1e-8,'Delta CSV mismatch')
    pos=sum(dx[32:43])/11;neg=sum(dx[75:88])/13
    drift=max(float(q['root_max_drift_BU']) for q in a)
    negative=next((int(q['frame']) for q in a if float(q['field'])<-.001),None)
    crossing=next((i+1 for i in range(negative-1,94) if max(dx[i:i+3])<-.001),None) if negative else None
    lag=(crossing-negative) if crossing else None
    score=25*sum([drift<.003,pos>.060,neg<-.060,lag is not None and 1<=lag<=25])
    v=rec['rubric']
    check(v['score']==score and v['lag_frames']==lag and abs(pos-v['positive_mean_BU'])<1e-8
          and abs(neg-v['negative_mean_BU'])<1e-8,'Scoring mismatch in '+path.name)
    check(rec['passed']==(score==100 and all(rec['integrity'].values()) and
          rec.get('rebaked_rubric',{'score':100})['score']==100),'Inconsistent result')
    return rec
def evidence(model):
    E=D/'evidence';h=digest(model)
    for name in ('cached','fresh','exercise','solve','zero','pins','loose','stale','frozen','r62','old_input'):
        report=grade(E/name)
        check(report['passed']==(name in ('cached','fresh','solve','r62')),'Unexpected '+name)
        if name!='solve':check(report['input_sha256']==h,'Wrong source model for '+name)
        else:check(report['input_sha256']==get(E/'exercise'/'grade.json')['saved_sha256'],'Exercise origin')
        print('Verified',name,report['rubric']['score'],'lag',report['rubric']['lag_frames'],
              'accepted' if report['passed'] else 'rejected')
    check(grade(E/'reopened')['passed'],'Saved solution not reproducible')
    check(get(E/'reopened'/'grade.json')['input_sha256']==get(E/'solve'/'grade.json')['saved_sha256'],'Saved solve origin')
    ref=csvrows(E/'cached'/'candidate.csv')
    for label,count in [('sequence',96),('stills',5)]:
        src=get(E/(label+'.json'));frames=src['frames']
        check(src['model_sha256']==h and len(frames)==count,'Sequence source')
        if count==96:check([row['frame'] for row in frames]==list(range(1,97)),'Held or omitted frames')
        for q in frames:
            z=ref[q['frame']-1]
            check(all(q[key]==z[key] for key in ('cage_sha256','groom_sha256')),'Motion disagreement')
            check(abs(float(z['tip_x'])-q['tip_x'])<1.e-7 and abs(float(z['field'])-q['field'])<1.e-6,
                  'Probe mismatch')
            if count==5:
                check(Path(q['image']).name==q['image'] and digest(D/'renders'/q['image'])==q['png_sha256'],'Still digest')
        check(len({row['png_sha256'] for row in frames})==count,'Repeated PNG data')
    print('Native source match | 96 movie frames + 5 stills')
    clip=D/'Crosscurrent07.mp4';raw=clip.read_bytes()
    check(raw[4:8]==b'ftyp' and b'avc1' in raw and b'soun' not in raw,'Expected silent AVC')
    clean(raw,'MP4')
    logs=(E/'decoded.sha256').read_text(encoding='utf8')
    check('#dimensions 0: 1600x900' in logs and '#tb 0: 1/24' in logs,'Dimensions or frame rate')
    images=[line.split(',') for line in logs.splitlines() if line.startswith('0,')]
    check([int(row[2]) for row in images]==list(range(96)) and len({r[-1] for r in images})==96,'Decoded frame count')
    values=[float(x) for x in re.findall(r'All:([\d.]+)',(E/'ssim.txt').read_text(encoding='utf8'))]
    check(len(values)==96 and min(values)>.98,'Sequence agreement')
    print('Recorded decode | 1600x900 | 24 fps | 96 unique frames | mean SSIM %.7f'%(sum(values)/96))
def main():
    model=bundle();evidence(model)
    print('PASS bundle')
if __name__=='__main__':main()

