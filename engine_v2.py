"""V2: directed 2D rig prototype. V1 remains unchanged."""
import argparse, array, functools, json, math, os, random, subprocess, sys, time, urllib.request, uuid, wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import engine as e

FPS=24
e.FPS=FPS
W,H=e.W,e.H
PLACES=('home','school','park')
ACTIONS=('talk','walk','run','sit','surprise','laugh','angry','think')
CAMERAS=('wide','medium','close')
MIN_SECONDS=600
ORIGINAL_VOICE=e.voice
ORIGINAL_PERSON=e.person
e.font=functools.lru_cache(maxsize=24)(e.font)
@functools.lru_cache(maxsize=8)
def latin(size):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf','C:/Windows/Fonts/arialbd.ttf'):
        if Path(p).exists(): return ImageFont.truetype(p,size)
    return ImageFont.load_default()
def ask(c,prompt):
    url=os.getenv('OLLAMA_URL',c['ollama_url']).rstrip('/')+'/api/generate'
    req=urllib.request.Request(url,data=json.dumps({'model':c['ollama_model'],'prompt':prompt,'format':'json','stream':False,'options':{'temperature':.8,'num_predict':3000}}).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=600) as r: return json.loads(json.load(r)['response'])
def validate(s):
    if not isinstance(s.get('title'),str) or not isinstance(s.get('description'),str): raise ValueError('Title and description required')
    if not 1<=len(s.get('lines',[]))<=300: raise ValueError('Invalid number of dialogue lines')
    for l in s['lines']:
        if l.get('speaker') not in e.CAST or l.get('place') not in PLACES or l.get('listener') not in e.CAST or l['speaker']==l['listener']: raise ValueError('Invalid cast or location')
        if l.get('action') not in ACTIONS or l.get('camera') not in CAMERAS: raise ValueError('Invalid direction')
        if not isinstance(l.get('scene'),int) or not isinstance(l.get('text'),str) or not 1<=len(l['text'])<=240: raise ValueError('Invalid dialogue')
    return s
def story(c):
    topic=random.choice(['स्कूल का विज्ञान मेला','पापा की नई रेसिपी','गलत टिफिन का राज','पार्क का खजाना','नीलू का अनोखा अलार्म','घर की सफाई का रोबोट'])
    outline=ask(c,f'Original Hindi family comedy about {topic}. Nilu is mischievous, Mira clever, Teju inventive, Maa and Papa parents. No existing franchises. Return JSON title, description, beats: exactly 12 short sequential plot beats, each with a distinct development, comic twist and satisfying ending. Seed {uuid.uuid4()}.')
    beats=outline['beats']
    if not isinstance(beats,list) or len(beats)!=12: raise ValueError('Need 12 plot beats')
    lines=[]; seen=set()
    for i,beat in enumerate(beats):
        prompt=f'Original Hindi cartoon script. Full plot: {json.dumps(beats,ensure_ascii=False)}. Write scene {i+1} only: {beat}. Previous scene ending: {json.dumps(lines[-3:],ensure_ascii=False)}. Return JSON object with lines, 12 to 16 unique dialogue lines. Each dialogue 12 to 22 Hindi words, natural banter, no filler. Each object: speaker and listener from nilu,mira,teju,maa,papa, different from each other; place home,school,park; action talk,walk,run,sit,surprise,laugh,angry,think; camera wide,medium,close; text Hindi dialogue. Keep same location within scene. No narration directions inside dialogue.'
        part=ask(c,prompt)['lines']
        if not 12<=len(part)<=16: raise ValueError(f'Scene {i+1}: need 12-16 lines')
        for l in part:
            l['scene']=i+1
            if l['text'].strip() in seen: raise ValueError('Repeated dialogue')
            seen.add(l['text'].strip())
        lines.extend(part)
    return validate({'title':outline['title'],'description':outline['description'],'lines':lines})
def amplitude(out):
    with wave.open(str(out),'rb') as f:
        rate=f.getframerate(); channels=f.getnchannels(); width=f.getsampwidth(); n=f.getnframes(); raw=f.readframes(n)
    if width!=2: raise ValueError('Voice must be PCM16 WAV')
    a=array.array('h',raw)
    if sys.byteorder!='little': a.byteswap()
    step=max(1,int(rate*channels/FPS))
    return n/rate,[min(1,math.sqrt(sum(v*v for v in a[i:i+step])/max(1,len(a[i:i+step])))/4500) for i in range(0,len(a),step)]
def voice(text,speaker,out,c):
    if c.get('tts')=='espeak-test': return ORIGINAL_VOICE(text,speaker,out,c)
    # Mithi is a separately provisioned CPU neural TTS model; never silently fall back.
    root=os.getenv('MITHI_DIR')
    if not root or not (Path(root)/'run.py').is_file(): raise RuntimeError('Provision Mithi neural TTS on cloud host; set MITHI_DIR')
    model=Path(root).resolve()
    selected={'nilu':'satvik','teju':'satvik','papa':'satvik','mira':'charvi','maa':'charvi'}[speaker]
    raw=Path(str(out)+'.raw.wav')
    subprocess.run([sys.executable,str(model/'run.py'),'--device','cpu','--threads','4','--lang','hi','--voice',selected,'--text',text,'--out',str(raw.resolve())],cwd=model,check=True)
    # Pitch separation is a stylistic effect, not real child voice acting.
    pitch={'nilu':1.10,'teju':1.04,'papa':.94,'mira':1.08,'maa':1.0}[speaker]
    subprocess.run([c.get('ffmpeg','ffmpeg'),'-v','error','-y','-i',str(raw),'-af',f'aresample=24000,asetrate={int(24000*pitch)},aresample=24000,atempo={1/pitch:.5f}','-ac','1','-c:a','pcm_s16le',str(out)],check=True)
    raw.unlink()
    return amplitude(out)
@functools.lru_cache(maxsize=3)
def backdrop(place):
    im=Image.new('RGB',(W,H)); d=ImageDraw.Draw(im); e.background(d,place)
    if place=='home':
        d.rectangle((0,353,W,366),fill='#b59780')
        for x in range(-400,1400,130): d.line((480+(x-480)*.35,370,x,540),fill='#be9e82',width=2)
        d.rounded_rectangle((380,55,520,154),8,fill='#886b59',outline='#584c4b',width=3)
        d.rectangle((391,66,509,143),fill='#f7f0d7')
        d.ellipse((432,83,466,117),fill='#f6b85d')
        d.polygon([(393,142),(430,97),(477,142)],fill='#70b2a1')
        d.polygon([(448,142),(484,102),(508,142)],fill='#8ab19a')
        d.rounded_rectangle((75,295,205,356),10,fill='#a98163')
        d.rounded_rectangle((95,269,184,309),7,fill='#fff0c8',outline='#7a6556',width=2)
        d.line((105,280,174,280),fill='#deb16e',width=3)
        d.ellipse((828,131,890,173),fill='#ebd9c0');d.rectangle((857,173,863,221),fill='#877664')
    elif place=='school':
        d.rectangle((224,219,739,232),fill='#977450')
        for x in [255,305,355]: d.line((x,80,x+25,80),fill='#e8f4dc',width=3)
        for x in [100,790]:
            d.rectangle((x,50,x+65,125),fill='#f4dd8a',outline='#9d9166',width=3)
            d.line((x+10,68,x+55,68),fill='#927d5a',width=2)
            d.line((x+10,81,x+55,81),fill='#927d5a',width=2)
    else:
        for x,y in [(205,63),(475,110),(640,48)]:
            for z in range(3): d.ellipse((x+z*28,y-z*5,x+62+z*28,y+30),fill='#edf9fa')
        for x in range(20,950,83):
            y=400+(x%5)*7
            d.line((x,y,x+5,y-12),fill='#558b55',width=3)
            d.ellipse((x-3,y-17,x+11,y-8),fill='#f4df77')
        d.rounded_rectangle((650,300,800,325),5,fill='#a17458')
        d.line((665,325,665,365),fill='#765946',width=6);d.line((785,325,785,365),fill='#765946',width=6)
    return im
def frame(l,other,t,level,f):
    im=backdrop(l['place']).copy(); d=ImageDraw.Draw(im)
    # Fixed screen direction: same pair keeps its positions across dialogue cuts.
    pair=sorted((l['speaker'],l['listener']),key=list(e.CAST).index)
    active_x=300 if pair[0]==l['speaker'] else 660
    for i,k in enumerate(pair):
        x=[300,660][i]; y=416; speaking=k==l['speaker']; action=l['action'] if speaking else 'talk'
        if action in ('walk','run'):
            speed=1.6 if action=='run' else .7
            x+=int((min(1,t*speed)-.5)*110); y-=int(abs(math.sin(t*14*speed))*13)
        elif action=='sit': y+=18
        elif action=='surprise': y-=int(max(0,1-t*3)*25)
        elif action=='laugh': y+=int(math.sin(t*18)*5)
        ORIGINAL_PERSON(d,k,x,y,t*(1.7 if action=='laugh' else 1),speaking,level if speaking else 0,1 if i==0 else -1)
        if speaking and action=='surprise':
            for dx in [-35,0,35]: d.line((x+dx,y-303,x+dx*1.25,y-320),fill='#dd8a3c',width=4)
        if speaking and action=='angry':
            for dx in [-15,15]: d.line((x+dx-7,y-231,x+dx+7,y-224 if dx<0 else y-238),fill='#58404a',width=4)
        if speaking and action=='think':
            d.ellipse((x+70,y-265,x+84,y-251),fill='#fffaf1',outline='#65586c',width=2)
            d.ellipse((x+88,y-285,x+109,y-264),fill='#fffaf1',outline='#65586c',width=2)
    # Crop the painted scene before compositing captions for consistent readability.
    if l['camera']!='wide':
        cw=800 if l['camera']=='medium' else 580; ch=round(cw*H/W)
        cx=480 if l['camera']=='medium' else active_x
        x0=max(0,min(W-cw,cx-cw//2)); y0=40 if l['camera']=='medium' else 90
        im=im.crop((x0,y0,x0+cw,y0+ch)).resize((W,H),Image.Resampling.BICUBIC)
        d=ImageDraw.Draw(im)
    d.rounded_rectangle((22,15,212,51),10,fill='#392c46')
    d.text((34,23),'NILU & FRIENDS',font=latin(17),fill='#fff5ce')
    d.rounded_rectangle((30,444,930,530),14,fill='#342c43')
    wrapped=e.wrap(d,l['text'],f,850)
    if len(wrapped)>3: raise ValueError('Subtitle too long')
    for i,txt in enumerate(wrapped): d.text((480,454+i*24),txt,font=f,fill='white',anchor='mt')
    return im
def probe(video,c):
    ffprobe=os.getenv('FFPROBE','ffprobe')
    return float(json.loads(subprocess.check_output([ffprobe,'-v','error','-show_format','-of','json',str(video)]))['format']['duration'])
def require_duration(seconds):
    if seconds<MIN_SECONDS: raise ValueError(f'Episode is {seconds:.1f}s; minimum is 600s. Do not publish.')
def demo_story():
    lines=[]
    for i,l in enumerate(e.DEMO['lines']):
        lines.append(dict(l,scene=1,listener='mira' if l['speaker']=='nilu' else 'nilu',action=['walk','think','surprise','laugh'][i],camera=['wide','medium','close','wide'][i]))
    return dict(e.DEMO,lines=lines)
def produce(demo=False,script=None,upload=False):
    if demo and upload: raise ValueError('Demo uploads disabled')
    c=e.config(); c['tts']='espeak-test' if demo else 'neural'
    if upload and (not c.get('auto_upload') or c.get('privacy')!='private'): raise ValueError('V2 upload is opt-in and private only')
    s=validate(json.loads(Path(script).read_text(encoding='utf-8'))) if script else demo_story() if demo else story(c)
    folder=e.ROOT/'output'/('v2-'+time.strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:6])
    e.validate=validate;e.frame=frame;e.voice=voice
    video=e.render(s,c,folder); seconds=probe(video,c)
    report={'version':2,'duration_seconds':seconds,'minimum_600s_passed':seconds>=MIN_SECONDS,'demo':demo,'uploaded':False,'voice_backend':c['tts']}
    (folder/'quality.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    if not demo: require_duration(seconds)
    if upload:
        from uploader import upload_episode
        report.update(upload_episode(folder,c))
        (folder/'quality.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--demo',action='store_true');p.add_argument('--script');p.add_argument('--upload',action='store_true');a=p.parse_args()
    if a.demo and a.script: p.error('Choose demo or script')
    print(json.dumps(produce(a.demo,a.script,a.upload),ensure_ascii=False))
