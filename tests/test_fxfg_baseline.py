import importlib.util
from pathlib import Path
import unittest
spec=importlib.util.spec_from_file_location('baseline',Path(__file__).resolve().parents[1]/'scripts/fxfg_baseline.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class BaselineTests(unittest.TestCase):
    def sample(self,g,t,**kw):
        args=dict(now=t,stream=1,game_bound=True,visible=True,foreground=True,requested=False,render_fps=60,presented_fps=60)
        args.update(kw);return g.observe(**args)
    def test_stable_and_reset(self):
        g=m.BaselineGate()
        for t in range(10):self.assertFalse(self.sample(g,t))
        self.assertTrue(self.sample(g,10))
        self.assertFalse(self.sample(g,11,render_fps=0))
        self.assertFalse(self.sample(g,12))
    def test_unqualified_inputs(self):
        for kw in [dict(game_bound=False),dict(visible=False),dict(foreground=False),dict(requested=True),dict(render_fps=None),dict(presented_fps=float('nan')),dict(presented_fps=0)]:
            g=m.BaselineGate()
            for t in range(12):self.assertFalse(self.sample(g,t,**kw))
    def test_stream_and_sampling_gaps(self):
        g=m.BaselineGate(seconds=2)
        self.sample(g,0);self.sample(g,1)
        self.assertFalse(self.sample(g,2,stream=2))
        self.assertFalse(self.sample(g,5,stream=2))
        self.assertFalse(self.sample(g,6,stream=2))
        self.assertTrue(self.sample(g,7,stream=2))
