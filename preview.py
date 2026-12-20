"""Owner-requested review video. No YouTube credentials or upload API."""
import json
import os
from pathlib import Path
from secrets import token_hex
from urllib.request import Request, urlopen

def send_preview(folder=Path('out')):
    owner=os.environ['TELEGRAM_CHAT_ID'].strip()
    token=os.environ['TELEGRAM_BOT_TOKEN'].strip()
    episode=json.loads((folder/'episode.json').read_text())
    report=json.loads((folder/'quality.json').read_text())
    path=folder/'short.mp4'
    if episode.get('mode')!='draft' or report['black_intervals'] or not 18<=report['seconds']<=24:
        raise ValueError('Draft quality gate')
    if not owner.isdigit() or not 0<path.stat().st_size<47000000:
        raise ValueError('Delivery gate')
    boundary=token_hex(22)
    body=bytearray()
    def field(name,data,extra=''):
        body.extend(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"{extra}\r\n\r\n'.encode())
        body.extend(data)
        body.extend(b'\r\n')
    field('chat_id',owner.encode())
    field('protect_content',b'true')
    caption=f"Private review · {episode['title']}\n{report['seconds']} seconds · Unpublished\nVerify the narration and sources before release.\n"
    caption+='\n'.join(s['source'] for s in episode['shots'])
    field('caption',caption[:950].encode())
    field('video',path.read_bytes(),'; filename="short.mp4"\r\nContent-Type: video/mp4')
    body.extend(f'--{boundary}--\r\n'.encode())
    request=Request('https://api.telegram.org/bot'+token+'/sendVideo',bytes(body),
                    {'Content-Type':'multipart/form-data; boundary='+boundary})
    with urlopen(request,timeout=120) as response:
        result=json.load(response)
    message=result.get('result',{})
    if not result.get('ok') or str(message['chat']['id'])!=owner or not message.get('video'):
        raise RuntimeError('Unconfirmed Telegram delivery')
    return True

if __name__=='__main__':
    try:
        send_preview()
        print("Preview delivery verified")
    except Exception as e:
        print('Preview delivery unconfirmed',type(e).__name__,getattr(e,'code',''))
        raise SystemExit(1)
