import argparse, json, math, os, random, shutil, subprocess, tempfile, time, urllib.request, uuid, wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parent
W,H,FPS=960,540,15
CAST={'nilu':('Nilu','#f2a638','#423257',0),'mira':('Mira','#e65d85','#402e44',1),'papa':('Papa','#4e9e9a','#343b52',2),'maa':('Maa','#9069bf','#4c3048',3),'teju':('Teju','#5b9cdd','#3a3650',4)}
DEMO={'title':'नीलू का होमवर्क','description':'नीलू और मीरा की होमवर्क वाली मजेदार कहानी।','lines':[{'speaker':'nilu','place':'home','text':'मेरा होमवर्क तो हवा में उड़ गया!'},{'speaker':'mira','place':'home','text':'लेकिन तुम्हारी कॉपी तो मेज पर है।'},{'speaker':'nilu','place':'home','text':'अरे! हवा भी वापस रख गई!'},{'speaker':'mira','place':'home','text':'चलो, अब सच में होमवर्क करो।'}]}
def config(): return json.loads((ROOT/'config.json').read_text(encoding='utf-8'))
def run(cmd): subprocess.run([str(x) for x in cmd],check=True)
def font(size):
    for p in [os.getenv('CARTOON_FONT',''),'C:/Windows/Fonts/Nirmala.ttf','/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf']:
        if p and Path(p).exists(): return ImageFont.truetype(p,size)
    raise RuntimeError('Set CARTOON_FONT to a Devanagari font path')
def validate(s):
    if not isinstance(s.get('title'),str) or not isinstance(s.get('description'),str) or not 1<=len(s.get('lines',[]))<=25: raise ValueError('Invalid story')
    for l in s['lines']:
        if l.get('speaker') not in CAST or l.get('place') not in ['home','school','park'] or not isinstance(l.get('text'),str) or not 1<=len(l['text'])<=180: raise ValueError('Invalid dialogue')
    return s
def story(c):
    seed=random.choice(['खोया हुआ टिफिन','गलत स्कूल बैग','पापा का चश्मा','बारिश में छाता','जादुई रबर','नकली अलार्म','घर का छोटा रोबोट','गुम हुई चाबी','पार्क की दौड़'])
    prompt=f'Write an original funny Hindi family cartoon script on {seed}, suitable for children, no existing franchise. Return JSON with title, description, lines (12-20 objects; speaker one of nilu,mira,papa,maa,teju; place one of home,school,park; text short Hindi dialogue). Include a setup, comic twist and ending. Nilu is a curious boy, Mira a clever friend, Teju an inventive friend, Maa and Papa parents. Variation {uuid.uuid4()}.'
    req=urllib.request.Request(os.getenv('OLLAMA_URL',c['ollama_url']).rstrip('/')+'/api/generate',data=json.dumps({'model':c['ollama_model'],'prompt':prompt,'format':'json','stream':False,'options':{'temperature':0.9}}).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=600) as r: return validate(json.loads(json.load(r)['response']))
def voice(text,speaker,out,c):
    exe=c.get('espeak','espeak-ng'); exe=shutil.which(exe) or shutil.which('espeak') or exe
    pitch={'nilu':75,'mira':85,'papa':38,'maa':65,'teju':60}[speaker]
    run([exe,'-v','hi','-p',pitch,'-s',145,'-w',out,text])
    with wave.open(str(out),'rb') as f:
        import array
        rate=f.getframerate(); channels=f.getnchannels(); width=f.getsampwidth(); raw=f.readframes(f.getnframes()); dur=f.getnframes()/rate
    if width!=2: return dur,[.4]*math.ceil(dur*FPS)
    a=array.array('h',raw); step=max(1,int(rate*channels/FPS))
    return dur,[min(1,math.sqrt(sum(v*v for v in a[i:i+step])/max(1,len(a[i:i+step])))/4000) for i in range(0,len(a),step)]
def background(d,place):
    d.rectangle((0,0,W,H),fill={'home':'#f9e6c8','school':'#d8edf8','park':'#b9e8f2'}[place])
    d.rectangle((0,370,W,H),fill={'home':'#d5b997','school':'#b0bfc9','park':'#8ac779'}[place])
    if place=='home':
        d.rounded_rectangle((70,58,310,230),18,fill='#fff5d8',outline='#695765',width=5)
        d.rectangle((88,76,292,212),fill='#a8dcec')
        d.line((190,76,190,212),fill='#fff5d8',width=9); d.line((88,144,292,144),fill='#fff5d8',width=9)
        d.rounded_rectangle((610,185,900,365),25,fill='#e8a56e',outline='#73556a',width=5)
        d.rounded_rectangle((624,252,886,345),14,fill='#ffd2a1')
        d.ellipse((310,385,650,466),fill='#f3cb8b')
    elif place=='school':
        d.rounded_rectangle((220,35,740,220),10,fill='#476b62',outline='#986a4a',width=10)
        for x in [80,760]:
            d.rectangle((x,275,x+140,295),fill='#b78760')
            d.line((x+15,295,x+15,370),fill='#775c52',width=8)
            d.line((x+125,295,x+125,370),fill='#775c52',width=8)
    else:
        d.ellipse((680,30,770,120),fill='#ffe3a2')
        for x in [90,830]:
            d.rectangle((x-15,190,x+15,390),fill='#97694e')
            d.ellipse((x-100,75,x+100,245),fill='#58a877')
            d.ellipse((x-70,35,x+70,195),fill='#6fb980')
        d.ellipse((280,392,690,465),fill='#b5d69c')
def person(d,key,x,y,t,talk,level,flip):
    name,shirt,hair,kind=CAST[key]; ink='#44384b'; skin=['#f7c596','#eeb58e','#e7ad83','#f2c09b','#db9f77'][kind]; scale=1.15 if key in ('maa','papa') else 1
    y+=int(math.sin(t*5)*(4 if talk else 1.5))
    def p(a,b): return (int(x+a*scale),int(y+b*scale))
    def rect(a,b,c,e): return (*p(a,b),*p(c,e))
    def ell(a,b,c,e,fill,outline=ink,width=3): d.ellipse(rect(a,b,c,e),fill=fill,outline=outline,width=width)
    def line(points,fill=ink,width=5): d.line([p(a,b) for a,b in points],fill=fill,width=width,joint='curve')
    ell(-76,-4,76,12,'#8e8585',None)
    for side in (-1,1):
        swing=math.sin(t*6)*4 if talk else 0
        line([(side*22,-80),(side*27+swing,-32),(side*28,-11)],'#50475e',19)
        ell(side*29-19,-20,side*29+19,0,'#55455a')
    d.rounded_rectangle(rect(-51,-151,51,-70),18,fill=shirt,outline=ink,width=4)
    for side in (-1,1):
        lift=math.sin(t*5+side)*15 if talk else 0
        line([(side*46,-137),(side*68,-105-lift),(side*75,-82-lift)],ink,19)
        line([(side*46,-137),(side*68,-105-lift),(side*75,-82-lift)],shirt,13)
        ell(side*75-10,-93-lift,side*75+10,-73-lift,skin)
    ell(-22,-169,22,-136,skin); ell(-69,-248,69,-132,skin)
    ell(-78,-210,-56,-180,skin); ell(56,-210,78,-180,skin)
    d.pieslice(rect(-71,-265,71,-144),180,360,fill=hair,outline=ink,width=3)
    if kind in (1,3):
        ell(-78,-239,-47,-155,hair); ell(47,-239,78,-155,hair); ell(47,-265,79,-234,'#eeb24c')
    else:
        d.polygon([p(-48,-236),p(-34,-268),p(-13,-243),p(8,-273),p(26,-239),p(45,-257),p(59,-231)],fill=hair)
    blink=(t+kind*.27)%4.7<.14
    for side in (-1,1):
        ex=side*25; line([(ex-13,-225),(ex+12,-227)],hair,4)
        if blink: line([(ex-12,-205),(ex+12,-205)],ink,3)
        else:
            ell(ex-14,-219,ex+14,-190,'#fff9ef'); ell(ex-5+flip*3,-214,ex+6+flip*3,-195,ink,None)
        ell(ex-16,-184,ex+13,-175,'#eaa38d',None)
    ell(-6,-199,6,-186,skin,ink,2)
    if talk and level>.10:
        m=5+level*14; ell(-17,-170-m/2,17,-170+m/2,'#763b48')
        if level>.45: ell(-10,-169,10,-163,'#e98e91',None)
    else: d.arc(rect(-17,-184,17,-158),10,170,fill=ink,width=3)
def wrap(d,txt,f,maxw):
    out=[]; cur=''
    for word in txt.split():
        candidate=(cur+' '+word).strip()
        if cur and d.textlength(candidate,font=f)>maxw: out.append(cur); cur=word
        else: cur=candidate
    if cur:out.append(cur)
    return out
def frame(l,other,t,level,f):
    im=Image.new('RGB',(W,H)); d=ImageDraw.Draw(im); background(d,l['place'])
    person(d,other,680,416,t,False,0,-1); person(d,l['speaker'],300,416,t,True,level,1)
    d.rounded_rectangle((25,18,190,58),12,fill='#44384b'); d.text((40,27),'NILU & FRIENDS',font=font(18),fill='white')
    d.rounded_rectangle((30,448,930,526),16,fill='#342c43')
    for i,txt in enumerate(wrap(d,l['text'],f,850)[:2]): d.text((480,466+i*29),txt,font=f,fill='white',anchor='mt')
    return im
def render(s,c,folder):
    validate(s); folder.mkdir(parents=True,exist_ok=False); ff=c.get('ffmpeg','ffmpeg'); f=font(27); clips=[]; first=None
    for i,l in enumerate(s['lines']):
        other=next((x['speaker'] for x in s['lines'][i+1:] if x['place']==l['place'] and x['speaker']!=l['speaker']),None) or next((x['speaker'] for x in reversed(s['lines'][:i]) if x['place']==l['place'] and x['speaker']!=l['speaker']),'mira' if l['speaker']!='mira' else 'nilu')
        wav=folder/f'{i:03}.wav'; dur,levels=voice(l['text'],l['speaker'],wav,c)
        n=math.ceil((dur+.35)*FPS); clip=folder/f'{i:03}.mp4'; clips.append(clip)
        cmd=[ff,'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',str(wav),'-af','apad','-t',str(n/FPS),'-vf','scale=1920:1080:flags=bicubic','-c:v','libx264','-preset','ultrafast','-crf','22','-pix_fmt','yuv420p','-c:a','aac','-ar','44100','-ac','1',str(clip)]
        with tempfile.TemporaryFile() as err:
            p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=err)
            try:
                for j in range(n):
                    im=frame(l,other,j/FPS,levels[j] if j<len(levels) else 0,f)
                    if first is None: first=im.copy()
                    p.stdin.write(im.tobytes())
                p.stdin.close(); rc=p.wait()
                if rc: err.seek(0); raise RuntimeError(err.read().decode(errors='replace'))
            except BaseException:
                if p.poll() is None: p.kill()
                p.wait(); raise
    listing=folder/'concat.txt'; listing.write_text('\n'.join(f"file '{p.name}'" for p in clips),encoding='utf-8')
    video=folder/'episode.mp4'; run([ff,'-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',listing,'-c','copy','-movflags','+faststart',video])
    thumb=first.resize((1280,720)); d=ImageDraw.Draw(thumb); d.rectangle((0,490,1280,720),fill='#44384b'); tf=font(52)
    for j,line in enumerate(wrap(d,s['title'],tf,1180)[:3]): d.text((640,515+j*62),line,font=tf,fill='#fff0b0',anchor='mt')
    thumb.save(folder/'thumbnail.jpg',quality=90); (folder/'story.json').write_text(json.dumps(s,ensure_ascii=False,indent=2),encoding='utf-8')
    for p in clips+list(folder.glob('*.wav'))+[listing]: p.unlink()
    return video
def produce(demo=False,upload=False):
    if demo and upload: raise ValueError('Demo uploads disabled')
    c=config(); s=DEMO if demo else story(c); folder=ROOT/'output'/(time.strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:6])
    video=render(s,c,folder); result={'video':str(video),'thumbnail':str(folder/'thumbnail.jpg'),'title':s['title'],'uploaded':False}
    if upload:
        from uploader import upload_episode
        result.update(upload_episode(folder,c))
    return result
if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--demo',action='store_true'); ap.add_argument('--upload',action='store_true'); a=ap.parse_args()
    print(json.dumps(produce(a.demo,a.upload),ensure_ascii=False))
