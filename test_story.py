import unittest
from factory import story_order
from render import pace, background
from PIL import Image


class StoryTests(unittest.TestCase):
    def test_order(self):
        lines=['Why does this tiny mark matter today?']+['Here is another detail in the record.']*5
        self.assertEqual(story_order([2,3,1,4,6,5],lines),[1,2,0,3,5,4])
        for order in ([1]*6,[0,1,2,3,4,5],[True,2,3,4,5,6]):
            with self.assertRaises(ValueError):
                story_order(order,lines)
        with self.assertRaises(ValueError):
            story_order(list(range(1,7)),['Too short?']*6)

    def test_preserve_pacing(self):
        self.assertEqual(pace([2,4,3,5,3,3]),1)
        self.assertAlmostEqual(pace([4]*6),24/23)
        self.assertAlmostEqual(pace([15.62/6]*6),15.62/15.9)
        for duration in (2,5):
            with self.assertRaises(ValueError):
                pace([duration]*6)

    def test_landscape_edges(self):
        art=Image.new('RGB',(1600,800),'white')
        art.paste('red',(0,0,100,800))
        art.paste('blue',(1500,0,1600,800))
        frame=background(art)
        self.assertEqual(frame.size,(1080,1920))
        self.assertEqual(frame.getpixel((70,645)),(255,0,0))
        self.assertEqual(frame.getpixel((1000,645)),(0,0,255))

    def test_draft_shots_match_reordered_script(self):
        from unittest.mock import patch
        from factory import build
        records=[('img',dict(title=str(i),date='1900',source='source'+str(i),
                            notes='record'+str(i))) for i in range(6)]
        lines=['Why did the artist use this mark?',
               'The first clue lies along the edge.',
               'Another line runs across the center.',
               'Together they outline a small flying bird.',
               'Its wings form two large capital letters.',
               'Those letters spell the artist’s initials.']
        draft=dict(title='Test',cover='Small mark',description='Test only',
                   tags=['art','mark','bird'],lines=lines,order=[6,3,1,2,5,4])
        review=dict(checks=[dict(record_id=i,supported=True,reason='fixture') for i in draft['order']],payoff=True)
        with patch('factory.research',return_value={'art':[('IN',1)]}), \
             patch('factory.collection',return_value=(records,'sample',list(range(6)))), \
             patch('factory.gemini',side_effect=[[dict(trend='art',query='India')],draft,review]), \
             patch('factory.render') as render:
            build()
        data,images=render.call_args.args
        self.assertEqual(images,[5,2,0,1,4,3])
        self.assertEqual([s['artwork'] for s in data['shots']],list(map(str,images)))
        self.assertEqual([s['line'] for s in data['shots']],lines)
        self.assertEqual(data['editorial_review'],review)
        from copy import deepcopy
        rejected=deepcopy(review)
        rejected['checks'][0]['supported']=False
        with patch('factory.research',return_value={'art':[('IN',1)]}), \
             patch('factory.collection',return_value=(records,'sample',list(range(6)))), \
             patch('factory.gemini',side_effect=[[dict(trend='art',query='India')],draft,rejected,draft,rejected]), \
             patch('factory.render') as blocked_render:
            with self.assertRaisesRegex(ValueError,'Editorial evidence check failed'):
                build()
            blocked_render.assert_not_called()

    def test_transient_model_retry_only(self):
        from unittest.mock import patch
        from urllib.error import HTTPError
        from factory import gemini
        def error(n):
            return HTTPError('https://example.invalid',n,'test',{},None)
        with patch.dict('os.environ',GEMINI_FREE_ONLY='verified',GEMINI_API_KEY='test'), \
             patch('factory.time.sleep') as sleep, patch('factory.fetch') as fetch:
            fetch.side_effect=[error(503),b'{"candidates":[{"content":{"parts":[{"text":"[]"}]}}]}']
            self.assertEqual(gemini('test',[]),[])
            sleep.assert_called_once_with(5)
            for code in (400,401,403,429,503):
                fetch.reset_mock()
                fetch.side_effect=error(code)
                with self.assertRaises(HTTPError):
                    gemini('test',[])
                self.assertEqual(fetch.call_count,3 if code==503 else 1)
