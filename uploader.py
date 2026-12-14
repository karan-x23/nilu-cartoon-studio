import json, argparse, os
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SCOPES=['https://www.googleapis.com/auth/youtube.upload']
def credentials(interactive=False):
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from google_auth_oauthlib.flow import InstalledAppFlow
    token=ROOT/'token.json'
    secret=os.environ.get('YOUTUBE_TOKEN_JSON')
    c=Credentials.from_authorized_user_info(json.loads(secret),SCOPES) if secret else Credentials.from_authorized_user_file(str(token),SCOPES) if token.exists() else None
    if c and c.expired and c.refresh_token: c.refresh(Request())
    if not c or not c.valid:
        if not interactive: raise RuntimeError('YouTube OAuth authorization required')
        c=InstalledAppFlow.from_client_secrets_file(str(ROOT/'client_secrets.json'),SCOPES).run_local_server(port=0)
    if not secret: token.write_text(c.to_json(),encoding='utf-8')
    return c
def upload_episode(folder,c):
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    receipt=folder/'upload.json'; pending=folder/'upload.pending'
    if receipt.exists(): return json.loads(receipt.read_text(encoding='utf-8'))
    if pending.exists(): raise RuntimeError('Previous upload outcome unknown; check YouTube Studio before retrying.')
    s=json.loads((folder/'story.json').read_text(encoding='utf-8'))
    privacy=c['privacy']
    if privacy not in ('private','unlisted','public') or not isinstance(c['made_for_kids'],bool): raise ValueError('Review privacy and audience settings')
    yt=build('youtube','v3',credentials=credentials())
    body={'snippet':{'title':s['title'][:95],'description':s['description'][:4500]+'\nOriginal animated story | Nilu & Friends','categoryId':'1','defaultLanguage':'hi','tags':['Hindi cartoon','Nilu and Friends']},'status':{'privacyStatus':privacy,'selfDeclaredMadeForKids':c['made_for_kids']}}
    pending.write_text('Check YouTube Studio if upload interrupted.',encoding='utf-8')
    req=yt.videos().insert(part='snippet,status',body=body,media_body=MediaFileUpload(str(folder/'episode.mp4'),chunksize=4*1024*1024,resumable=True,mimetype='video/mp4'))
    response=None
    while response is None: _,response=req.next_chunk(num_retries=3)
    vid=response['id']; result={'uploaded':True,'video_id':vid,'url':'https://youtu.be/'+vid,'requested_privacy':privacy}
    receipt.write_text(json.dumps(result,indent=2),encoding='utf-8'); pending.unlink()
    try: yt.thumbnails().set(videoId=vid,media_body=MediaFileUpload(str(folder/'thumbnail.jpg'),mimetype='image/jpeg')).execute()
    except Exception as e:
        result['thumbnail_warning']=str(e); receipt.write_text(json.dumps(result,indent=2),encoding='utf-8')
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--login',action='store_true'); p.add_argument('--episode'); a=p.parse_args()
    if a.login: credentials(True)
    elif a.episode:
        from engine import config
        print(upload_episode(Path(a.episode).resolve(),config()))
    else: p.error('Choose --login or --episode')
