"""V3 original vector-rig proof of concept; not a full episode producer."""
import io, math, json, functools, time, uuid
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import cairosvg
import engine as e
import engine_v2 as v2

W,H=960,540
e.FPS=24
INK='#403546'
def path(d,fill='none',stroke=INK,sw=3):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>'
def ell(x,y,rx,ry,fill,stroke='none',sw=2):
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
def group(s,x=0,y=0,angle=0,scale=1):
    return f'<g transform="translate({x:.3f} {y:.3f}) rotate({angle:.3f}) scale({scale:.3f})">{s}</g>'
def raster(s):
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{s}</svg>'.encode()))).convert('RGBA')
@functools.lru_cache(maxsize=1)
def room():
    return raster('''
    <defs><linearGradient id="wall" x2="0" y2="1"><stop stop-color="#fff3db"/><stop offset="1" stop-color="#ecd0b1"/></linearGradient><linearGradient id="floor" x2="0" y2="1"><stop stop-color="#d8bb99"/><stop offset="1" stop-color="#f2d9b8"/></linearGradient></defs>
    <rect width="960" height="540" fill="url(#wall)"/>
    <path d="M0 347H960V540H0Z" fill="url(#floor)"/><path d="M0 344H960V358H0Z" fill="#aa806b"/>
    <g stroke="#c09c7f" stroke-width="2" opacity=".6"><path d="M0 390H960M0 444H960M0 512H960M60 358L-160 540M240 358L130 540M420 358L400 540M600 358L680 540M780 358L970 540"/></g>
    <g stroke="#674b4b" stroke-width="3" stroke-linejoin="round">
    <rect x="54" y="46" width="270" height="208" rx="8" fill="#f3d9b0"/>
    <rect x="65" y="58" width="248" height="185" fill="#91d0e3"/>
    <path d="M66 183 Q110 132 154 177T244 171T311 180V241H66Z" fill="#8bb68b" stroke="none"/>
    <path d="M66 207Q145 166 225 204T313 205V241H66Z" fill="#b0cc93" stroke="none"/>
    <path d="M73 80Q102 65 124 86Q147 67 174 89" fill="none" stroke="#fdf9e8" stroke-width="11"/>
    <path d="M190 60V243M66 145H313" stroke="#fae8c9" stroke-width="9"/>
    <path d="M46 39Q75 53 89 44L79 217Q53 235 36 221Z" fill="#df8776"/>
    <path d="M327 39Q303 53 291 44L299 217Q325 235 345 221Z" fill="#df8776"/>
    <rect x="410" y="48" width="137" height="104" rx="4" fill="#a97e61"/>
    <rect x="419" y="57" width="119" height="86" fill="#fff3da"/>
    <path d="M423 132L458 88L483 115L503 94L534 132Z" fill="#78a9a0" stroke="none"/>
    <circle cx="505" cy="79" r="13" fill="#f3c46b" stroke="none"/>
    <path d="M674 229Q674 204 705 204H868Q897 204 897 235V346H674Z" fill="#c17d75"/>
    <path d="M684 246Q685 220 714 220H853Q880 220 880 246V290H684Z" fill="#e2a295"/>
    <rect x="695" y="274" width="177" height="54" rx="13" fill="#f0b5a2"/>
    <rect x="655" y="264" width="39" height="75" rx="12" fill="#d58d81"/><rect x="872" y="264" width="41" height="75" rx="12" fill="#d58d81"/>
    <path d="M675 339V356M890 339V356" stroke-width="10"/>
    <path d="M778 242L815 229L838 260L799 273Z" fill="#f4d18a"/>
    <ellipse cx="474" cy="410" rx="310" ry="78" fill="#b7c8a9" stroke="#95ac90"/>
    <ellipse cx="474" cy="410" rx="278" ry="58" fill="none" stroke="#e8e1b8" stroke-width="4"/>
    <path d="M100 344L93 278H147L140 344Z" fill="#c38c6d"/>
    <path d="M120 279Q65 243 83 218Q114 224 120 265Q132 212 159 207Q177 234 126 279Z" fill="#689c77"/>
    <path d="M120 280Q96 218 124 195Q150 225 120 280Z" fill="#86b382"/>
    </g>''')
def leg(side,t,moving):
    a=math.sin(t*9+side*math.pi)*30 if moving else side*3
    knee=abs(a)*.65 if moving else 4
    shin=path('M-13 34 Q0 29 13 34 L12 79 Q0 88 -12 79Z','#59799c')+path('M-12 75Q1 72 13 78L23 87Q26 96 14 98H-18Q-26 94 -20 85Z','#55485e')+path('M-19 91H20','none','#f8e6d6',3)
    thigh=path('M-15 0Q0 -6 15 0L13 40Q0 47 -13 40Z','#6989ae')+group(shin,0,40,knee)
    return group(thigh,side*23,-85,a)
def arm(side,t,action,speak,shirt,skin):
    a=side*(15+ (12*math.sin(t*4) if speak else 3*math.sin(t*2)))
    b=side*(-20 if speak else -8)
    if action=='point' and speak: a=-side*65;b=-side*22
    if action=='surprise' and speak: a=side*100;b=-side*40
    if action=='walk': a=side*math.sin(t*9)*30;b=-side*12
    if action=='think' and speak and side==1: a=65;b=-145
    hand=path('M-9 24Q-17 35 -11 43Q-6 49 1 43Q7 48 13 40L14 30Q11 20 7 22L5 29Q0 20 -9 24Z',skin,INK,2)
    fore=path('M-11 0Q0 -5 11 0L10 28Q0 33 -10 28Z',skin,INK,2)+hand
    upper=path('M-14 -7Q0 -13 15 -5L13 31Q0 39 -13 31Z',shirt)+group(fore,0,33,b)
    return group(upper,side*43,-156,a)
def head(girl,t,speak,level,emotion):
    skin='#f8c7a6' if girl else '#f4bd97'
    hair='#473040' if girl else '#34304a'
    if girl:
        hairback=path('M-66 -20Q-76 -82 -35 -111Q18 -139 60 -95Q80 -67 69 -8L82 39Q62 63 43 39L-44 39Q-66 59 -83 33Z',hair)
        fringe=path('M-65 -43Q-81 -90 -30 -112Q23 -131 59 -92Q74 -70 67 -34L42 -51L32 -83Q14 -50 -17 -55Q-11 -73 -3 -88Q-29 -59 -65 -43Z',hair)
    else:
        hairback=''
        fringe=path('M-66 -46Q-80 -77 -55 -101L-64 -113L-32 -111L-17 -132L-1 -114L27 -127L30 -108Q64 -105 71 -76L66 -42L48 -59L32 -83Q12 -58 -16 -64L-10 -87Q-34 -58 -66 -46Z',hair)
    s=hairback+ell(-65,-25,12,17,skin,INK)+ell(65,-25,12,17,skin,INK)
    s+=path('M-62 -72Q-45 -112 3 -108Q53 -108 65 -67L61 -16Q55 21 24 31Q-1 43 -28 30Q-57 21 -63 -14Z',skin)
    s+=path('M-55 -4Q-38 25 -15 30Q-44 34 -55 14Z','#e7a783','none')
    s+=fringe
    s+=path('M-46 -92Q-15 -115 15 -103M27 -99L48 -87','none','#69516a',4)
    if girl: s+=ell(55,-80,10,10,'#edb75d',INK)+ell(67,-86,10,9,'#e88c91',INK)
    blink=(t+(0.8 if girl else 0))%4.5<.12 or (emotion=='laugh' and speak)
    for side in (-1,1):
        x=side*25; ey=-37
        raiseb=9 if emotion=='surprise' else 0
        tilt=side*7 if emotion=='angry' else 0
        s+=path(f'M{x-16} {ey-24-raiseb+tilt} Q{x} {ey-30-raiseb} {x+16} {ey-24-raiseb-tilt}','none',hair,4)
        if blink: s+=path(f'M{x-15} {ey} Q{x} {ey-9} {x+15} {ey}','none',INK,4)
        else:
            s+=ell(x,ey,17,22 if emotion=='surprise' else 17,'#fff9ed',INK)
            s+=ell(x+4,ey+1,8,11,'#514260')+ell(x+6,ey-4,2.5,3,'white')
        s+=ell(x,-9,12,5,'#e9a1a0')
    s+=path('M-3 -26Q9 -19 2 -16L-4 -16','none','#a67267',2)
    if speak and level>.07:
        m=5+level*14
        s+=path(f'M-18 7Q0 {1-m/3} 18 7Q15 {11+m} 0 {12+m}Q-15 {11+m} -18 7Z','#793f50',INK,2)
        s+=path('M-12 7Q0 4 12 7L10 10H-10Z','#fff2dd','none')
    elif emotion=='surprise': s+=ell(0,9,7,10,'#793f50',INK)
    else: s+=path('M-16 7Q0 22 17 6','none',INK,3)
    return s
def character(key,x,y,t,speak,level,action,face):
    girl=key=='mira'; shirt='#d7799d' if girl else '#e4a344'; skin='#f8c7a6' if girl else '#f4bd97'
    moving=action=='walk'
    bob=abs(math.sin(t*9))*7 if moving else math.sin(t*3)*1.5
    s=ell(0,10,65,13,'#82927c')
    body=leg(-1,t,moving)+leg(1,t,moving)
    body+=arm(-1,t,action,speak,shirt,skin)
    body+=path('M-43 -166Q0 -182 43 -166L52 -98Q50 -83 29 -81H-27Q-49 -83 -52 -98Z',shirt)
    body+=path('M-43 -155L-37 -98Q-25 -88 0 -89L-27 -82Q-50 -83 -52 -98Z','#b97074' if girl else '#ca8336','none')
    body+=path('M-20 -170Q0 -151 20 -170L14 -183H-14Z','#fff0d6')
    if girl: body+=path('M-8 -157L0 -149L8 -157L0 -164Z','#f3d16f')
    else: body+=path('M18 -134H36V-117Q27 -110 18 -117Z','#f8cc79',INK,2)
    body+=arm(1,t,action,speak,shirt,skin)
    body+=path('M-13 -198H13V-171Q0 -163 -13 -171Z',skin)
    body+=group(head(girl,t,speak,level,action),0,-212,math.sin(t*3)*(3 if speak else 1))
    s+=group(body,0,-bob)
    return group(s,x,y,0,1.04)
def frame(l,other,t,level,f):
    im=room().copy(); speaker=l['speaker']
    nx=306; mx=648
    if l['action']=='walk' and speaker=='nilu': nx=230+min(t/2,1)*90
    if l['action']=='walk' and speaker=='mira': mx=720-min(t/2,1)*90
    rig=character('nilu',nx,432,t,speaker=='nilu',level,l['action'] if speaker=='nilu' else 'idle',1)
    rig+=character('mira',mx,432,t,speaker=='mira',level,l['action'] if speaker=='mira' else 'idle',-1)
    # Story prop: a cardboard invention box with a visible sock after the reveal.
    prop=path('M425 376L527 376L540 441L435 448Z','#c99a65')+path('M425 376L462 351L553 355L527 376Z','#e7c090')+path('M462 351L468 369L527 376L553 355','none','#866247',2)
    if l['action']=='surprise' or l['action']=='laugh':
        prop+=path('M474 354L477 319Q490 310 501 320L498 342L516 342Q528 350 517 358L488 359Z','#7594aa')+path('M477 321L500 324','none','#f1e8d8',5)
    im.alpha_composite(raster(prop+rig))
    if l['camera']=='close':
        cx=nx if speaker=='nilu' else mx
        cw=560;ch=315; x0=max(0,min(W-cw,int(cx-cw/2)))
        im=im.crop((x0,75,x0+cw,75+ch)).resize((W,H),Image.Resampling.LANCZOS)
    elif l['camera']=='medium':
        im=im.crop((85,35,875,479)).resize((W,H),Image.Resampling.LANCZOS)
    im=im.convert('RGB');d=ImageDraw.Draw(im)
    d.text((25,20),'NILU & FRIENDS',font=v2.latin(17),fill='#fff5e0',stroke_width=2,stroke_fill='#403546')
    sub=e.wrap(d,l['text'],f,870)
    for i,txt in enumerate(sub):
        d.text((480,516-(len(sub)-1-i)*29),txt,font=f,anchor='ms',fill='white',stroke_width=3,stroke_fill='#3b3045')
    return im
@functools.lru_cache(maxsize=1)
def pipeline():
    import torch
    torch.set_num_threads(4)
    from kokoro import KPipeline
    return KPipeline(lang_code='h',repo_id='hexgrad/Kokoro-82M',device='cpu')
def voice(text,speaker,out,c):
    import soundfile as sf
    selected={'nilu':'hm_psi','mira':'hf_alpha'}[speaker]
    chunks=[audio.detach().cpu().numpy() if hasattr(audio,'detach') else np.asarray(audio) for _,_,audio in pipeline()(text,voice=selected,speed=1.05) if audio is not None]
    if not chunks: raise RuntimeError('Neural TTS returned no speech')
    sf.write(str(out),np.concatenate(chunks),24000,subtype='PCM_16')
    return v2.amplitude(out)
def sample():
    turns=[
    ('nilu','walk','wide','मीरा! मैंने एक ऐसी मशीन बनाई है जो मेरा सारा होमवर्क करेगी।'),
    ('mira','think','medium','अच्छा? मगर तुम्हारी मशीन दिखने में तो एक खाली डिब्बे जैसी है।'),
    ('nilu','point','close','यही तो इसकी खासियत है! बस कॉपी अंदर डालो और इंतजार करो।'),
    ('mira','surprise','close','अरे नीलू, इसमें से तो तुम्हारे पापा की पुरानी जुराब निकल रही है!'),
    ('nilu','surprise','medium','ओह! लगता है मैंने होमवर्क मशीन की जगह कपड़े धोने वाला डिब्बा उठा लिया।'),
    ('mira','laugh','wide','वाह वैज्ञानिक साहब! अब अपना होमवर्क भी कर लो और जुराब भी धो देना।'),
    ('nilu','think','close','ठीक है, लेकिन क्या तुम मेरी अगली मशीन की पहली ग्राहक बनोगी?'),
    ('mira','laugh','medium','बिल्कुल नहीं! पहले अपनी कॉपी निकालो, वरना मशीन तुम्हें स्कूल से निकाल देगी।')]
    return {'title':'नीलू की होमवर्क मशीन','description':'मशीन बनाने की कोशिश में नीलू की मजेदार गलती।','lines':[{'speaker':s,'listener':'mira' if s=='nilu' else 'nilu','place':'home','action':a,'camera':cam,'scene':1,'text':txt} for s,a,cam,txt in turns]}
def validate(s):
    assert s['lines'] and all(l['speaker'] in ('nilu','mira') for l in s['lines'])
    return s
if __name__=='__main__':
    c=e.config(); e.frame=frame;e.validate=validate;e.voice=voice
    folder=e.ROOT/'output'/('v3-'+time.strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:6])
    video=e.render(sample(),c,folder)
    duration=v2.probe(video,c)
    report={'version':3,'sample_only':True,'duration_seconds':duration,'voice':'Kokoro-82M Hindi','uploaded':False,'canvas':'960x540 upscaled to 1080p','fps':24}
    (folder/'quality.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report))
