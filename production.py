"""Production candidate, not an enabled publishing service.
Run on an authorized production host with persistent state and an Ollama endpoint.
V3's fixed test fixture is never used by this entry point.
"""
import argparse, contextlib, hashlib, json, math, os, re, time, unicodedata, uuid
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import engine as e
import engine_v2 as v2
import engine_v3 as v3

CAST=tuple(e.CAST)
PLACES=('home','school','park')
PROPS=('none','notebook','bag','tiffin','ball','box','umbrella')
ACTIONS=('talk','walk','run','think','point','surprise','laugh','angry','sit')
CAMERAS=('wide','medium','close')
VOICES={'nilu':('hm_psi',1.08),'mira':('hf_alpha',1.04),'papa':('hm_omega',.94),'maa':('hf_beta',.98),'teju':('hm_psi',1.13)}
MIN_DURATION=600
MAX_DURATION=900
def normalized(s):
    return ' '.join(re.findall(r'\w+',unicodedata.normalize('NFKC',s).casefold()))
def digest(s):
    return hashlib.sha256(normalized(s).encode()).hexdigest()
def words(s):
    return set(normalized(s).split())
def similarity(a,b):
    a,b=words(a),words(b)
    return len(a&b)/max(1,len(a|b))
def validate(s):
    if not isinstance(s.get('title'),str) or not normalized(s['title']): raise ValueError('Title required')
    if not isinstance(s.get('description'),str) or not isinstance(s.get('premise'),str): raise ValueError('Description and premise required')
    lines=s.get('lines',[])
    if not 120<=len(lines)<=250: raise ValueError('Need 120–250 original dialogue turns')
    seen=set(); scenes=set(); scene_places={}
    for l in lines:
        if l.get('speaker') not in CAST or l.get('listener') not in CAST or l['speaker']==l['listener']: raise ValueError('Cast')
        for k,options in [('place',PLACES),('action',ACTIONS),('camera',CAMERAS),('prop',PROPS)]:
            if l.get(k) not in options: raise ValueError(k)
        scene=l.get('scene')
        if not isinstance(scene,int) or not 1<=scene<=16: raise ValueError('Scene')
        scenes.add(scene)
        if scene_places.setdefault(scene,l['place'])!=l['place']: raise ValueError('Location changes inside scene')
        txt=l.get('text')
        if not isinstance(txt,str) or not 25<=len(txt)<=200 or not re.search(r'[\u0900-\u097f]',txt): raise ValueError('Hindi dialogue required')
        key=digest(txt)
        if key in seen: raise ValueError('Repeated dialogue')
        seen.add(key)
    if len(scenes)<10 or len(set(scene_places.values()))<2: raise ValueError('Need 10 scenes and 2 locations')
    if [l['scene'] for l in lines]!=sorted(l['scene'] for l in lines): raise ValueError('Scenes must be ordered')
    if sum(len(l['text'].split()) for l in lines)<1350: raise ValueError('Story too short; expand the plot, not silence')
    return s
class Ledger:
    def __init__(self,path):
        self.path=path
        self.rows=json.loads(path.read_text(encoding='utf-8')) if path.exists() else []
        if not isinstance(self.rows,list): raise ValueError('Invalid history')
    def check(self,s):
        script=digest(' '.join(l['text'] for l in s['lines']))
        for row in self.rows:
            if digest(s['title'])==row['title_hash'] or script==row['script_hash'] or similarity(s['premise'],row['premise'])>.65:
                raise ValueError('Previously reserved or overly similar story')
        return script
    def reserve(self,s):
        script=self.check(s)
        row={'title':s['title'],'title_hash':digest(s['title']),'premise':s['premise'],'script_hash':script,'status':'reserved','episode_id':uuid.uuid4().hex}
        self.rows.append(row); self.save()
        return row
    def save(self):
        tmp=self.path.with_suffix('.tmp')
        tmp.write_text(json.dumps(self.rows,ensure_ascii=False,indent=2),encoding='utf-8')
        tmp.replace(self.path)
@contextlib.contextmanager
def lock(state):
    # Exclusive persistent lock; recover stale locks manually after a host crash.
    p=state/'production.lock'
    fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    os.close(fd)
    try: yield
    finally: p.unlink(missing_ok=True)
def gemini_ask(prompt):
    import urllib.request, urllib.error
    key=os.environ.get('GEMINI_API_KEY')
    if not key: raise RuntimeError('Set GEMINI_API_KEY in Colab Secrets')
    model=os.environ.get('GEMINI_MODEL','gemini-3.5-flash')
    if not re.fullmatch(r'gemini-[a-zA-Z0-9.\-]+',model): raise ValueError('Invalid Gemini model')
    payload={'contents':[{'parts':[{'text':prompt}]}],'generationConfig':{'responseMimeType':'application/json','maxOutputTokens':16384,'temperature':0.8}}
    req=urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models/'+model+':generateContent',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json','x-goog-api-key':key})
    try:
        with urllib.request.urlopen(req,timeout=240) as r: result=json.load(r)
    except urllib.error.HTTPError as ex:
        # Never log headers, URL credentials, or API key. Stop on quota or billing errors.
        raise RuntimeError(f'Gemini HTTP {ex.code}: check AI Studio model availability, free-tier quota and key permissions. No automatic paid fallback.') from None
    candidates=result.get('candidates',[])
    if not candidates or candidates[0].get('finishReason')!='STOP': raise RuntimeError('Gemini did not return a complete script response')
    raw=''.join(p.get('text','') for p in candidates[0].get('content',{}).get('parts',[]) if not p.get('thought'))
    return json.loads(raw)

def gemini_story(c,history,attempt=0):
    prior=[{'title':r['title'],'premise':r['premise']} for r in history[-30:]]
    print('[Script 1/5] Writing a fresh plot outline with Gemini',flush=True)
    outline=gemini_ask(f"""Original Hindi family comedy, 10–15 minutes, no existing franchise or homework-machine plot.
Cast: Nilu mischievous kid, Mira clever friend, Teju inventor, Maa practical mother, Papa funny father.
Avoid earlier plots: {json.dumps(prior,ensure_ascii=False)}. Fresh seed {uuid.uuid4()}.
Return JSON title, description, premise, beats: exactly 12 chronological objects, each with place from {PLACES}, prop from {PROPS}, summary of a distinct plot event. At least two locations. Funny escalation, visual jokes, and satisfying ending.""")
    beats=outline.get('beats',[])
    if len(beats)!=12 or any(b.get('place') not in PLACES or b.get('prop') not in PROPS for b in beats): raise ValueError('Invalid Gemini outline')
    lines=[]
    for batch in range(4):
        first=batch*3+1
        print(f'[Script {batch+2}/5] Writing scenes {first}–{first+2}',flush=True)
        result=gemini_ask(f"""Write original Hindi dialogue for scenes {first}, {first+1}, {first+2} ONLY.
Entire outline, in order: {json.dumps(beats,ensure_ascii=False)}.
Previous ending: {json.dumps(lines[-3:],ensure_ascii=False)}.
Return JSON with scenes: exactly three objects, each with scene (integer) and lines (13–16 dialogue objects). Each line has speaker and listener from {CAST}, different from each other; action from {ACTIONS}; camera from {CAMERAS}; text in Hindi, 12–16 words, 25–200 characters. Natural comedy dialogue, no repeated lines, no directions inside dialogue. Keep plot moving. Use consistent locations and props as in outline. No filler.""")
        part=result.get('scenes',[])
        if [b.get('scene') for b in part]!=list(range(first,first+3)): raise ValueError('Wrong scene numbers')
        for b in part:
            i=b['scene']; group=b.get('lines',[])
            if not 13<=len(group)<=16: raise ValueError(f'Incomplete scene {i}')
            for l in group: l.update(scene=i,place=beats[i-1]['place'],prop=beats[i-1]['prop'])
            lines.extend(group)
    return validate(dict(title=outline['title'],description=outline['description'],premise=outline['premise'],lines=lines))

def new_story(c,history,attempt=0):
    if os.environ.get('STORY_BACKEND')=='gemini': return gemini_story(c,history,attempt)
    prior=[{'title':r['title'],'premise':r['premise']} for r in history[-30:]]
    prompt=f'''Write an ORIGINAL Hindi family comedy, NOT an existing cartoon or a homework-machine story.
Characters: Nilu mischievous kid; Mira clever friend; Teju inventor; Maa practical mother; Papa funny father.
Avoid these earlier stories: {json.dumps(prior,ensure_ascii=False)}.
Fresh creative seed {uuid.uuid4()} attempt {attempt}.
Return JSON title, description, premise (one specific plot summary), beats (exactly 12 chronological objects, each with place home/school/park, prop one of {PROPS}, summary of a distinct plot event).
Use at least two locations, escalating conflict, a visual joke and a satisfying ending.'''
    o=v2.ask(c,prompt)
    if len(o.get('beats',[]))!=12: raise ValueError('Need twelve distinct beats')
    lines=[]
    for i,b in enumerate(o['beats']):
        if b.get('place') not in PLACES or b.get('prop') not in PROPS: raise ValueError('Invalid beat')
        q=f'''Write scene {i+1} of this original Hindi comedy. Entire plot: {json.dumps(o['beats'],ensure_ascii=False)}. Previous ending: {json.dumps(lines[-3:],ensure_ascii=False)}.
Current beat: {json.dumps(b,ensure_ascii=False)}.
Return JSON object lines with 13–17 different dialogue turns, each roughly 12–18 Hindi words. Keep banter natural. Each line: speaker and listener from {CAST}, different from each other; action from {ACTIONS}; camera from {CAMERAS}; text in Hindi. No stage directions in text. Advance story, no repeated catchphrases or time padding.'''
        part=v2.ask(c,q)['lines']
        if not 13<=len(part)<=17: raise ValueError('Incomplete scene')
        for l in part: l.update(scene=i+1,place=b['place'],prop=b['prop'])
        lines.extend(part)
    return validate(dict(title=o['title'],description=o['description'],premise=o['premise'],lines=lines))
def rig(key,x,y,t,speaking,level,action,face):
    # Retain original V3 Nilu/Mira designs; additional cast are provisional variants.
    action={'run':'walk','sit':'think'}.get(action,action)
    if key in ('nilu','mira'): return v3.character(key,x,y,t,speaking,level,action,face)
    girl=key=='maa'
    s=v3.character('mira' if girl else 'nilu',0,0,t,speaking,level,action,face)
    if key=='papa':
        s=s.replace('#e4a344','#648c96').replace('#f8cc79','#9fbbc0').replace('#ca8336','#476973')
        s+=v3.group(v3.path('M-28 1Q-14 -12 0 -2Q14 -12 28 1Q15 9 0 3Q-15 9 -28 1Z','#46364c'),0,-212,math.sin(t*3)*(3 if speaking else 1))
    elif key=='teju':
        s=s.replace('#e4a344','#7296c9').replace('#ca8336','#5677a5').replace('#f8cc79','#d7e6fb')
        s+=v3.group(v3.ell(-25,-37,22,22,'none','#54445a',3)+v3.ell(25,-37,22,22,'none','#54445a',3)+v3.path('M-3 -37H3','none','#54445a',3),0,-212,math.sin(t*3)*(3 if speaking else 1))
    else:
        s=s.replace('#d7799d','#8b79ae').replace('#b97074','#71608f')
    return v3.group(s,x,y,0,1.12 if key in ('maa','papa') else .96)
def prop_svg(prop):
    p=v3.path
    return {
        'none':'',
        'notebook':p('M429 383L480 368L526 382L527 422L480 412L430 426Z','#fff2d6')+p('M480 368V412','none','#8a746b'),
        'bag':p('M439 392Q439 375 454 372H505Q521 375 521 392L529 436H432Z','#c58169')+p('M456 375Q480 343 505 375','none','#634855',5),
        'tiffin':p('M435 390H525V430H435Z','#7eacaa')+p('M430 385H530V395H430Z','#b7d6c6'),
        'ball':v3.ell(480,408,31,31,'#e4ad55',v3.INK)+p('M480 377Q447 408 480 439M449 408H511','none','#b37355'),
        'box':p('M429 386L520 386L531 435H438Z','#c99a65')+p('M429 386L463 365L544 367L520 386Z','#e7c090'),
        'umbrella':p('M428 392Q480 319 532 392Z','#d6838a')+p('M480 392V435Q480 448 491 443','none','#634855',4)
    }[prop]
def frame(l,other,t,level,f):
    im=(v3.room().copy() if l['place']=='home' else v2.backdrop(l['place']).convert('RGBA'))
    pair=sorted((l['speaker'],l['listener']),key=CAST.index)
    s=prop_svg(l['prop']); active=300
    for i,key in enumerate(pair):
        x=[300,660][i]; talk=key==l['speaker']; action=l['action'] if talk else 'idle'
        if talk and action in ('walk','run'):
            speed=1 if action=='walk' else 1.8
            x+=int((min(1,t*speed/2)-.5)*90)
        if talk: active=x
        s+=rig(key,x,430,t,talk,level if talk else 0,action,1 if i==0 else -1)
    im.alpha_composite(v3.raster(s))
    if l['camera']!='wide':
        cw=790 if l['camera']=='medium' else 580; ch=round(cw*540/960)
        x0=85 if l['camera']=='medium' else max(0,min(960-cw,active-cw//2))
        y0=18 if l['camera']=='medium' else 45
        im=im.crop((x0,y0,x0+cw,y0+ch)).resize((960,540),Image.Resampling.LANCZOS)
    im=im.convert('RGB');d=ImageDraw.Draw(im)
    d.text((25,20),'NILU & FRIENDS',font=v2.latin(17),fill='#fff5e0',stroke_width=2,stroke_fill='#403546')
    sub=e.wrap(d,l['text'],f,870)
    if len(sub)>3: raise ValueError('Subtitle overflow')
    for i,txt in enumerate(sub):
        d.text((480,516-(len(sub)-1-i)*29),txt,font=f,anchor='ms',fill='white',stroke_width=3,stroke_fill='#3b3045')
    return im
def voice(text,speaker,out,c):
    import soundfile as sf
    selected,speed=VOICES[speaker]
    chunks=[a.detach().cpu().numpy() if hasattr(a,'detach') else np.asarray(a) for _,_,a in v3.pipeline()(text,voice=selected,speed=speed) if a is not None]
    if not chunks: raise RuntimeError('No neural speech; no robotic fallback')
    audio=np.concatenate(chunks)
    if not np.isfinite(audio).all() or np.max(np.abs(audio))<.003: raise ValueError('Invalid or silent speech')
    sf.write(str(out),audio,24000,subtype='PCM_16')
    return v2.amplitude(out)
def quality(video,c):
    import subprocess
    data=json.loads(subprocess.check_output([os.getenv('FFPROBE','ffprobe'),'-v','error','-show_streams','-show_format','-of','json',str(video)]))
    seconds=float(data['format']['duration'])
    video_ok=any(s['codec_type']=='video' and s['width']==1920 and s['height']==1080 and s['r_frame_rate']=='24/1' for s in data['streams'])
    audio_ok=any(s['codec_type']=='audio' for s in data['streams'])
    report={'duration_seconds':seconds,'technical_pass':MIN_DURATION<=seconds<=MAX_DURATION and video_ok and audio_ok,'voice':'Kokoro-82M','art_review':'required','voice_review':'required','uploaded':False}
    return report
def main():
    p=argparse.ArgumentParser();p.add_argument('--state',required=True,help='Persistent cloud directory, not CI runner storage');p.add_argument('--script',help='Optional original JSON script')
    a=p.parse_args()
    state=Path(a.state).resolve();state.mkdir(parents=True,exist_ok=True)
    with lock(state):
        ledger=Ledger(state/'episodes.json');c=e.config()
        if a.script: s=validate(json.loads(Path(a.script).read_text(encoding='utf-8')))
        else:
            attempts=1 if os.environ.get('STORY_BACKEND')=='gemini' else 3
            for i in range(attempts):
                try:
                    s=new_story(c,ledger.rows,i);ledger.check(s);break
                except ValueError:
                    if i==attempts-1: raise
        row=ledger.reserve(s)
        folder=state/'episodes'/row['episode_id']
        scripts=state/'scripts';scripts.mkdir(exist_ok=True)
        (scripts/(row['episode_id']+'.json')).write_text(json.dumps(s,ensure_ascii=False,indent=2),encoding='utf-8')
        print(f'[Render] Script saved; {len(s["lines"])} dialogue turns',flush=True)
        count=0
        def tracked_voice(text,speaker,out,c):
            nonlocal count
            count+=1
            print(f'[Voice + animation] Dialogue {count}/{len(s["lines"])}',flush=True)
            return voice(text,speaker,out,c)
        e.validate=validate;e.frame=frame;e.voice=tracked_voice
        try:
            video=e.render(s,c,folder);report=quality(video,c)
            (folder/'quality.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
            row['status']='awaiting_quality_review' if report['technical_pass'] else 'technical_reject'
            if not report['technical_pass']: raise ValueError('Rendered episode does not meet 10–15 minute/audio/video requirements')
            print(json.dumps(report,ensure_ascii=False))
        except BaseException:
            if row['status']=='reserved':row['status']='failed'
            raise
        finally:ledger.save()
if __name__=='__main__':main()
