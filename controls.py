"""Channel-bound private uploads and Telegram approval. No private data to CI logs."""
import hashlib, json, os, re, sys, time
from pathlib import Path
from datetime import datetime, timezone, timedelta
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.parse import urlsplit

CHANNEL='UC_Ux2TqFyebU3U1BmGPkW2w'
BASE='https://www.googleapis.com/youtube/v3/'
MARK='JarvisReview3000'
env=os.environ
from release_qc import TAG_PREFIX, package_digest, require_release

def call(url,body=None,headers=None,method=None):
    headers=dict(headers or {})
    if isinstance(body,dict):
        headers['Content-Type']='application/json'
        body=json.dumps(body).encode()
    try:
        with urlopen(Request(url,data=body,headers=headers,method=method),timeout=120) as r:
            return json.load(r)
    except HTTPError as exc:
        host=urlsplit(url).hostname
        stage={'oauth2.googleapis.com':'Google OAuth token exchange','www.googleapis.com':'YouTube Data API','youtubeanalytics.googleapis.com':'YouTube Analytics API','api.telegram.org':'Telegram API'}.get(host,'External API')
        print(f'Authentication/API diagnostic: {stage}, HTTP {exc.code}',flush=True)
        raise

def connect():
    params={k:env['YT_'+k.upper()] for k in ['client_id','client_secret','refresh_token']}
    result=call('https://oauth2.googleapis.com/token',urlencode(dict(params,grant_type='refresh_token')).encode())
    headers={'Authorization':'Bearer '+result['access_token']}
    channels=call(BASE+'channels?mine=true&part=id',headers=headers)['items']
    if [c['id'] for c in channels]!=[CHANNEL]: raise ValueError('Channel mismatch')
    return headers

def insights(rows):
    eligible=[r for r in rows if r[1]>=100]
    if not eligible: return 'Insufficient data for a retention adjustment.',''
    weighted=sum(r[1]*r[2] for r in eligible)/sum(r[1] for r in eligible)
    hint='Lead with the consequence. Keep the opening to six words.' if weighted<65 else 'Preserve the current pacing. End on a visual detail.'
    return f'View-weighted average viewed {weighted:.1f}% across {len(eligible)} eligible videos. '+hint,hint

def analytics(headers):
    end=datetime.now(timezone.utc).date()-timedelta(days=1)
    query=urlencode(dict(ids='channel==MINE',startDate=end-timedelta(days=27),endDate=end,
                         dimensions='video',metrics='views,averageViewPercentage',sort='-views',maxResults=20))
    rows=call('https://youtubeanalytics.googleapis.com/v2/reports?'+query,headers=headers).get('rows',[])
    note,feedback=insights(rows)
    report=f'The 3000 Year Mind · 28 days ending {end}\n'+note
    for video,views,pct in rows[:5]:
        report+=f'\n{video} · {views} views · {pct:.1f}% viewed'
    return report,feedback

def guard_upload(headers,d):
    if d.get('mode')!='draft' or len({shot['source'] for shot in d['shots']})!=6:
        raise ValueError('Only sourced drafts can be uploaded')
    quality=json.loads(Path('out/quality.json').read_text())
    if quality['black_intervals'] or not 18<=quality['seconds']<=24:
        raise ValueError('Media checks required')
    channels=call(BASE+'channels?part=contentDetails&mine=true',headers=headers)['items']
    if [item['id'] for item in channels]!=[CHANNEL]:
        raise ValueError('Wrong upload channel')
    playlist=channels[0]['contentDetails']['relatedPlaylists']['uploads']
    query=urlencode(dict(part='snippet',playlistId=playlist,maxResults=50))
    recent=call(BASE+'playlistItems?'+query,headers=headers)['items']
    def normalize(title):
        return ' '.join(re.findall(r'\w+',title.casefold()))
    sources={s['source'] for s in d['shots']}
    for item in recent:
        snippet=item['snippet']
        if normalize(snippet['title'])==normalize(d['title']):
            raise ValueError('Duplicate title')
        if sum(source in snippet.get('description','').splitlines() for source in sources)>=4:
            raise ValueError('Repeated archive set')

def upload(headers):
    d=json.loads(Path('out/episode.json').read_text())
    guard_upload(headers,d)
    data=Path('out/short.mp4').read_bytes()
    artifact=hashlib.sha256(data).hexdigest()
    body=dict(snippet=dict(title=d['title'],description=d['description'],tags=d['tags']+[MARK,TAG_PREFIX+artifact],categoryId='27',defaultLanguage='en'),
              status=dict(privacyStatus='private'))
    package=package_digest('out',body['snippet'])
    url='https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status&notifySubscribers=false'
    req=Request(url,json.dumps(body).encode(),dict(headers,**{'Content-Type':'application/json','X-Upload-Content-Type':'video/mp4'}))
    with urlopen(req,timeout=45) as r: target=r.headers['Location']
    if not target.startswith('https://www.googleapis.com/'): raise ValueError('Unexpected upload host')
    video=call(target,data,dict(headers,**{'Content-Type':'video/mp4'}),'PUT')
    if video['snippet']['channelId']!=CHANNEL or video['status']['privacyStatus']!='private':
        raise RuntimeError('Upload verification failed')
    if TAG_PREFIX+artifact not in video['snippet'].get('tags',[]) or package_digest('out',video['snippet'])!=package:
        raise RuntimeError('Private upload receipt could not be bound')
    Path('out/upload_receipt.json').write_text(json.dumps(dict(video_id=video['id'],artifact_sha256=artifact,package_sha256=package)))
    return video['id']

def schedule(headers,vid,when):
    if not re.fullmatch(r'[A-Za-z0-9_-]{11}',vid): raise ValueError('Video id')
    moment=datetime.strptime(when,'%Y-%m-%dT%H:%MZ').replace(tzinfo=timezone.utc)
    if moment<datetime.now(timezone.utc)+timedelta(minutes=30): raise ValueError('Too soon')
    def read():
        return call(BASE+'videos?part=snippet,status&id='+vid,headers=headers)['items'][0]
    v=read()
    s=v['status']
    if (v['snippet']['channelId']!=CHANNEL or MARK not in v['snippet'].get('tags',[])
        or s['privacyStatus']!='private' or s.get('publishAt') or s['uploadStatus']!='processed'):
        raise ValueError('Ineligible draft')
    require_release('out',vid,v['snippet'],s)
    status={k:s[k] for k in ['privacyStatus','license','embeddable','publicStatsViewable','selfDeclaredMadeForKids','containsSyntheticMedia'] if k in s}
    status['publishAt']=moment.isoformat()
    call(BASE+'videos?part=status',dict(id=vid,status=status),headers,'PUT')
    confirmed=read()
    if (confirmed['snippet']['channelId']!=CHANNEL or confirmed['status']['privacyStatus']!='private'
        or datetime.fromisoformat(confirmed['status']['publishAt'].replace('Z','+00:00'))!=moment):
        raise RuntimeError('Schedule verification failed')

def telegram(method,**body):
    result=call('https://api.telegram.org/bot'+env['TELEGRAM_BOT_TOKEN']+'/'+method,body)
    if not result['ok']: raise RuntimeError('Telegram failed')
    return result['result']

def send(text):
    telegram('sendMessage',chat_id=env['TELEGRAM_CHAT_ID'],text=text)

def authorized(m):
    owner=env['TELEGRAM_CHAT_ID']
    return (m.get('chat',{}).get('type')=='private' and str(m['chat']['id'])==owner
            and str(m['from']['id'])==owner and 0<=time.time()-m['date']<21600 and 'forward_origin' not in m)

def poll():
    updates=telegram('getUpdates',timeout=0,allowed_updates=['message'])
    for item in updates:
        m=item.get('message',{})
        # Acknowledge before writes. Losing a command is safer than repeating a publish.
        telegram('getUpdates',offset=item['update_id']+1,limit=1,timeout=0)
        if not authorized(m): continue
        parts=m.get('text','').split()
        if parts==['/status']:
            drafts='on' if env.get('DRAFTS')=='yes' else 'off'
            schedule_state='on' if env.get('ALLOW_SCHEDULE')=='yes' else 'off'
            send(f'Jarvis online · The 3000 Year Mind · Private drafts {drafts} · Scheduling {schedule_state}')
        elif parts==['/analytics']: send(analytics(connect())[0])
        elif len(parts)==3 and parts[0]=='/schedule' and env.get('ALLOW_SCHEDULE')=='yes':
            try:
                schedule(connect(),*parts[1:])
                send('Schedule verified '+' '.join(parts[1:]))
            except Exception:
                send('Schedule unconfirmed. Check YouTube Studio before retrying.')
                raise
        else: send('/status · /analytics · /schedule VIDEO_ID YYYY-MM-DDTHH:MMZ (UTC)')

def daily():
    h=connect()
    report,hint=analytics(h)
    send(report)
    if env.get('DRAFTS')=='yes' and env.get('GITHUB_RUN_ATTEMPT','1')=='1':
        from factory import build
        duration=build(feedback=hint)
        if not 18<=duration<=24: raise ValueError('Review pacing')
        vid=upload(h)
        send('Private review https://youtu.be/'+vid+'\nCheck facts, rights, framing, captions and audience settings before scheduling.')

if __name__=='__main__':
    try:
        {'daily':daily,'poll':poll}[sys.argv[1]]()
    except Exception as exc:
        print('Stopped safely',type(exc).__name__,getattr(exc,'code',''))
        sys.exit(1)
