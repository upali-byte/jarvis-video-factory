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
