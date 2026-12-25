import unittest, time, os
from unittest.mock import patch
import factory, controls as c
from render import stamp

class Tests(unittest.TestCase):
    def test_time(self):
        self.assertEqual(stamp(2.033333),'00:00:02,033')
    def test_free_guard(self):
        with patch.dict(os.environ,{},clear=True),patch.object(factory,'fetch') as f:
            with self.assertRaises(ValueError): factory.gemini('',{})
            f.assert_not_called()
    def test_metadata(self):
        data=dict(title='test',description='description',cover='test',tags=['a','b','c'],
                  lines=[f'Here is line {i}' for i in range(6)])
        factory.validate(data)
        data['lines'].pop()
        with self.assertRaises(ValueError): factory.validate(data)
    def test_owner(self):
        with patch.dict(os.environ,TELEGRAM_CHAT_ID='1'):
            m={'chat':{'type':'private','id':1},'from':{'id':1},'date':time.time()}
            self.assertTrue(c.authorized(m))
            self.assertFalse(c.authorized(dict(m,date=0)))
            self.assertFalse(c.authorized(dict(m,forward_origin={})))
            m['from']['id']=2
            self.assertFalse(c.authorized(m))
    def test_analytics(self):
        self.assertFalse(c.insights([['id',99,21]])[1])
        self.assertIn('six words',c.insights([['id',120,21]])[1])
    def test_channel(self):
        with patch.dict(os.environ,YT_CLIENT_ID='t',YT_CLIENT_SECRET='t',YT_REFRESH_TOKEN='t'),patch.object(c,'call',side_effect=[dict(access_token='t'),dict(items=[dict(id='wrong')])]):
            with self.assertRaises(ValueError): c.connect()
    def test_schedule(self):
        status=dict(privacyStatus='private',uploadStatus='processed')
        v=dict(snippet=dict(channelId=c.CHANNEL,tags=[c.MARK]),status=status)
        after=dict(v,status=dict(status,publishAt='2099-01-01T10:00:00Z'))
        with patch.object(c,'require_release') as qc, patch.object(c,'call',side_effect=[dict(items=[v]),{},dict(items=[after])]) as api:
            c.schedule({},'abcdefghijk','2099-01-01T10:00Z')
            self.assertEqual(api.call_args_list[1].args[-1],'PUT')
            qc.assert_called_once_with('out','abcdefghijk',v['snippet'],status)
        with patch.object(c,'require_release',side_effect=ValueError('missing evidence')), patch.object(c,'call',return_value=dict(items=[v])) as api:
            with self.assertRaises(ValueError): c.schedule({},'abcdefghijk','2099-01-01T10:00Z')
            self.assertEqual(api.call_count,1)
        for item in (after,dict(v,snippet=dict(channelId='wrong')),dict(v,status=dict(status,privacyStatus='public'))):
            with patch.object(c,'call',return_value=dict(items=[item])) as api:
                with self.assertRaises(ValueError): c.schedule({},'abcdefghijk','2099-01-01T10:00Z')
                self.assertEqual(api.call_count,1)
