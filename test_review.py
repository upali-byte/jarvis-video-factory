import json, os, tempfile, unittest
from unittest.mock import patch, MagicMock
from pathlib import Path
from render import phrases
from controls import guard_upload, CHANNEL
from preview import send_preview

class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.draft=dict(title='A Roman coin?',mode='draft',shots=[dict(source='source'+str(i)) for i in range(6)])
        self.quality=dict(seconds=19,black_intervals=0)

    def test_caption_limit(self):
        for size in range(3,11):
            words=' '.join(str(i) for i in range(size))
            result=phrases(words)
            self.assertEqual(' '.join(result),words)
            self.assertTrue(all(len(x.split())<=5 for x in result))

    def test_calibration_rejected(self):
        with patch('controls.call') as api:
            with self.assertRaises(ValueError):
                guard_upload({},dict(mode='calibration'))
            api.assert_not_called()

    def prior(self,title,description):
        channels={'items':[dict(id=CHANNEL,contentDetails=dict(relatedPlaylists=dict(uploads='list')))]}
        history={'items':[dict(snippet=dict(title=title,description=description))]}
        with patch('controls.call',side_effect=[channels,history]),patch.object(Path,'read_text',return_value=json.dumps(self.quality)):
            guard_upload({},self.draft)

    def test_repeated_title(self):
        with self.assertRaisesRegex(ValueError,'Duplicate'):
            self.prior('a roman COIN','')

    def test_repeated_art(self):
        with self.assertRaisesRegex(ValueError,'Repeated'):
            self.prior('Another title','\n'.join('source'+str(i) for i in range(4)))

    def test_fresh(self):
        self.prior('Unrelated','')

    def test_private_delivery(self):
        with tempfile.TemporaryDirectory() as folder,patch.dict(os.environ,TELEGRAM_CHAT_ID='12',TELEGRAM_BOT_TOKEN='test'),patch('preview.urlopen') as transport:
            folder=Path(folder)
            (folder/'episode.json').write_text(json.dumps(self.draft))
            (folder/'quality.json').write_text(json.dumps(self.quality))
            (folder/'short.mp4').write_bytes(b'example-video')
            response=transport.return_value.__enter__.return_value
            response.read.return_value=json.dumps(dict(ok=True,result=dict(chat=dict(id=12),video=dict(duration=19))))
            send_preview(folder)
            body=transport.call_args.args[0].data
            self.assertIn(b'example-video',body)
            self.assertIn(b'protect_content',body)
            response.read.return_value=json.dumps(dict(ok=True,result=dict(chat=dict(id=13),video=dict(duration=19))))
            with self.assertRaises(RuntimeError): send_preview(folder)
            (folder/'quality.json').write_text(json.dumps(dict(self.quality,black_intervals=1)))
            with self.assertRaises(ValueError): send_preview(folder)
            self.assertEqual(transport.call_count,2)
