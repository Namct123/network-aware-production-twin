import unittest
from cylinder_endpoint import CylinderMonitor, HOME, END
from signals import SignalFrame

class CylinderEndpointTests(unittest.TestCase):
    def test_observed_end_and_missing_history(self):
        def frame(i, home, end):
            t=i/10
            return SignalFrame(i,t,t,{HOME:home,END:end},{HOME:"good",END:"good"})
        for endpoint, gap, alert in [(True,False,False),(False,False,True),(False,True,False)]:
            m=CylinderMonitor(.1,.04,.1,[-.05,.05],{"max_age_s":.1,"max_sample_gap_s":.11})
            found=False
            for i in range(10):
                found |= m.observe(None if gap and i==3 else frame(i,i<=1,endpoint and i>=5),i/10)["alert"]
            self.assertEqual(found,alert)

    def test_initial_high_without_retracted_anchor(self):
        m=CylinderMonitor(0.,.04,.1,[-.05,.05],{"max_age_s":.1,"max_sample_gap_s":.11})
        for i in range(8):
            t=i/10
            self.assertFalse(m.observe(SignalFrame(i,t,t,{HOME:False,END:i==0},{HOME:"good",END:"good"}),t)["alert"])
