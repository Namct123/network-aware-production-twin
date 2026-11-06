import json
import math
from pathlib import Path
import unittest
from eta_startup import response_eta,fit,calibrate,ResponseEtaMonitor
from study_eta_startup import replay
from config import load_config
from signals import SignalFrame
HERE=Path(__file__).parent

class ResponseEtaTests(unittest.TestCase):
 def setUp(self):
  self.c=load_config(HERE/'configs/reconfigurable_cell_20261030.json')
  self.examples=[{'command_start_s':0.,'rise_s':.1,'available_at_s':f,'pulse_eta_s':f+.2*(f-.1)/.06,'features':[f-.1,.16,(f-.1)*.16],
                  'target_at_s':f+.2*(f-.1)/.06,'residual_s':0.} for f in [.3,.4,.5,.6]]
  self.model=fit(self.examples,self.c,[0.,.1,.2]);self.settings=calibrate(self.examples,self.model,[.12,.23])
 def records(self,target=None,initial=False):
  obs=[];cmd=[]
  for i in range(150):
   t=i*.02;values={'ps1':(initial or i>=1) and i<20,'ps2':target is not None and i>=target}
   obs.append(SignalFrame(i,t,t,values,{k:'good' for k in values}).as_dict());cmd.append({'time_s':t,'command':{'long':.16}})
  return obs,cmd
 def test_constant_limit_and_positive_response_displacement(self):
  self.assertAlmostEqual(response_eta(0.,.1,.5,.06,.2,0.),.5+.2*.4/.06)
  eta=response_eta(0.,.1,.5,.06,.2,.2)
  speed=.06/((.5-.1)+.2*(math.exp(-.5/.2)-math.exp(-.1/.2)))
  self.assertAlmostEqual(speed*((eta-.5)+.2*(math.exp(-eta/.2)-math.exp(-.5/.2))),.2)
  self.assertLess(eta,response_eta(0.,.1,.5,.06,.2,0.))
  for tau in [-1.,float('nan')]:
   with self.assertRaises(ValueError):response_eta(0.,.1,.5,.06,.2,tau)
 def test_fit_and_model_pairing(self):
  self.assertEqual(self.model['tau_s'],0.);self.assertEqual(self.settings['radii_s'],{'pulse':0.,'constant':0.,'response':0.})
  with self.assertRaises(ValueError):ResponseEtaMonitor(self.c,{**self.model,'tau_s':.2},self.settings)
 def test_prediction_is_causal_and_delay_changes_only_receipt_time(self):
  a,c=self.records();b,d=self.records(80)
  for method in ['pulse','constant','response']:
   immediate,logs=replay(a,c,self.c,self.model,self.settings,method,'immediate',.4)
   delayed,_=replay(a,c,self.c,self.model,self.settings,method,'delay80ms',.4)
   healthy,h=replay(b,d,self.c,self.model,self.settings,method,'immediate',.4)
   self.assertEqual(next(r['eta_interval_s'] for r in logs if r['basis']),next(r['eta_interval_s'] for r in h if r['basis']))
   self.assertEqual(immediate['first_alert']['source_time_s'],delayed['first_alert']['source_time_s'])
   self.assertAlmostEqual(delayed['first_alert']['time_s']-immediate['first_alert']['time_s'],.08)
 def test_missing_history_quality_initial_high_and_profile_do_not_become_findings(self):
  o,c=self.records()
  for case in ['delay120ms','gap','target_unavailable']:
   r,logs=replay(o,c,self.c,self.model,self.settings,'response',case,.4)
   self.assertIsNone(r['first_alert']);self.assertTrue(any(v['data_issue'] for v in logs))
  o,c=self.records(initial=True);r,_=replay(o,c,self.c,self.model,self.settings,'response','immediate',.4)
  self.assertTrue(r['never_fit']);self.assertIsNone(r['first_alert'])
  o,c=self.records();self.c['geometry']['ps_y_m']['ps2']+=.01
  r,logs=replay(o,c,self.c,self.model,self.settings,'response','immediate',.4)
  self.assertEqual(r['eligible_ticks'],0);self.assertTrue(all(v['data_issue']=='profile_outside_calibration' for v in logs))
 def test_changed_command_latches_unavailable_without_a_resume(self):
  o,c=self.records();m=ResponseEtaMonitor(self.c,self.model,self.settings)
  for i in range(60):
   t=o[i]['source_time_s'];record=m.observe(SignalFrame(**o[i]),t);m.issued(t,.18 if i==30 else .16)
  self.assertEqual(record['data_issue'],'command_changed');self.assertIsNone(record['basis']);self.assertIsNone(m.first_alert)

if __name__=='__main__':unittest.main()
