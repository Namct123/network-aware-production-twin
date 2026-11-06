"""Causal first-order speed-response ETA hypothesis; no pose or target input online."""
from copy import deepcopy
import math
import hashlib
import json
from eta_ml import optical_example
from eta_monitor import calibration_context
from pulse_observer import PulseObserver
from event_window import EventWindow


def fingerprint(model):
    return hashlib.sha256(json.dumps(model,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def progress(elapsed,tau):
    if any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in (elapsed,tau)):raise ValueError('finite nonnegative elapsed time and response parameter required')
    return elapsed if tau==0 else elapsed+tau*math.expm1(-elapsed/tau)


def response_eta(start,rise,fall,length,distance,tau):
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in (start,rise,fall,length,distance,tau)) or not 0<=start<=rise<fall or min(length,distance)<=0 or tau<0:
        raise ValueError('finite ordered causal pulse, positive geometry and nonnegative tau required')
    if tau==0:return fall+distance*(fall-rise)/length
    a,b=rise-start,fall-start;travel=progress(b,tau)-progress(a,tau)
    if travel<=1e-12:raise ValueError('unresolved response-model displacement')
    terminal=length/travel;goal=progress(b,tau)+distance/terminal
    lo,hi=b,b+distance/terminal+tau
    if not all(math.isfinite(v) for v in (terminal,goal,hi)):raise ValueError('finite response forecast required')
    for _ in range(60):
        mid=(lo+hi)/2
        if progress(mid,tau)<goal:lo=mid
        else:hi=mid
    return start+(lo+hi)/2


def example(observations,commands,config):
    e=optical_example(observations,commands,config)
    return {**e,'command_start_s':commands[0]['time_s'],'rise_s':e['available_at_s']-e['features'][0]}


def estimates(e,model):
    start,rise,fall=e['command_start_s'],e['rise_s'],e['available_at_s']
    return {'pulse':e['pulse_eta_s'],'constant':max(fall,e['pulse_eta_s']+model['bias_s']),
            'response':response_eta(start,rise,fall,model['length_m'],model['remaining_distance_m'],model['tau_s'])}


def fit(examples,config,tau_grid):
    if len(examples)<4 or not tau_grid or len(set(tau_grid))!=len(tau_grid):raise ValueError('separate training rows and distinct response candidates required')
    context=calibration_context(config);L=context['product_length_m'];d=context['sensor_gap_m']-L
    scores=[]
    for tau in tau_grid:
        errors=[abs(response_eta(e['command_start_s'],e['rise_s'],e['available_at_s'],L,d,tau)-e['target_at_s']) for e in examples]
        scores.append({'tau_s':tau,'training_mae_ms':sum(errors)*1000/len(errors)})
    best=min(scores,key=lambda r:(r['training_mae_ms'],r['tau_s']))
    return {'kind':'first_order_eta_v1','tau_s':best['tau_s'],'bias_s':sum(e['residual_s'] for e in examples)/len(examples),
            'length_m':L,'remaining_distance_m':d,'context':context,'selection':scores,'training_rows':len(examples),
            'interpretation':'effective first-order hypothesis selected on normal training edges; not a measured motor time constant','authority':'advisory_only'}


def calibrate(examples,model,speed_range):
    if not examples:raise ValueError('separate normal calibration rows required')
    errors={n:[] for n in ('pulse','constant','response')}
    for e in examples:
        for n,v in estimates(e,model).items():errors[n].append(abs(v-e['target_at_s']))
    return {'kind':'first_order_eta_envelope_v1','context':deepcopy(model['context']),'speed_range_m_s':list(speed_range),
            'radii_s':{n:max(v) for n,v in errors.items()},'calibration_rows':len(examples),'confirm_samples':2,'model_fingerprint':fingerprint(model),
            'pulse_settings':{'gain_bounds':[.8,1.2],'drift_m_s':.005,'confirm_samples':2},'length_guard_m':.004,
            'scope':'Calibration maximum residuals, not probability guarantees. Single forward constant issued command from observed command origin, shared clock, unchanged geometry and sample period.'}


class ResponseEtaMonitor:
    def __init__(self,config,model,settings,method='response'):
        if model.get('kind')!='first_order_eta_v1' or settings.get('kind')!='first_order_eta_envelope_v1' or method not in ('pulse','constant','response'):raise ValueError('supported model, envelope and method required')
        if settings.get('model_fingerprint')!=fingerprint(model):raise ValueError('model and calibrated envelope are not paired')
        values=[model['tau_s'],*settings['radii_s'].values()]
        if set(settings['radii_s'])!={'pulse','constant','response'} or any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in values):raise ValueError('finite nonnegative model/radii required')
        if type(model['bias_s']) not in (int,float) or not math.isfinite(model['bias_s']):raise ValueError('finite correction required')
        actual=calibration_context(config)
        for c in [model['context'],settings['context']]:
            if set(c)!=set(actual) or any(type(v) not in (int,float) or not math.isfinite(v) or v<=0 for v in c.values()):raise ValueError('explicit positive context required')
        if model['length_m']!=model['context']['product_length_m'] or not math.isclose(model['remaining_distance_m'],model['context']['sensor_gap_m']-model['length_m'],abs_tol=1e-12):raise ValueError('model geometry/context mismatch')
        bounds=settings['speed_range_m_s']
        if len(bounds)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) or v<=0 for v in bounds) or bounds[1]<bounds[0]:raise ValueError('ordered positive command range required')
        # EventWindow validates confirmation count even before a prediction is available.
        EventWindow([0.,0.],0.,settings['confirm_samples'])
        self.context_ok=all(all(math.isclose(actual[k],v,rel_tol=0,abs_tol=1e-12) for k,v in c.items()) for c in [model['context'],settings['context']])
        self.pulse=PulseObserver(config,settings['pulse_settings'],settings['length_guard_m'])
        self.model=deepcopy(model);self.settings=deepcopy(settings);self.method=method
        self.start=None;self.speed=None;self.changed=False;self.window=None;self.first_alert=None;self.point=None

    def issued(self,now,speed):
        self.pulse.issued(now,speed)
        if self.start is None and speed>0:self.start=now;self.speed=speed
        elif self.start is not None and speed!=self.speed:self.changed=True

    def observe(self,frame,now):
        p=self.pulse.observe(frame,now)
        result={'time_s':now,'source_time_s':frame.source_time_s if frame else None,'authority':'advisory_only','method':self.method,
                'basis':None,'eta_s':self.point,'eta_interval_s':None,'alert':False,'finding':None,'status':'evidence_unavailable','data_issue':None}
        lo,hi=self.settings['speed_range_m_s']
        issue='profile_outside_calibration' if not self.context_ok else 'command_changed' if self.changed else 'command_origin_unavailable' if self.start is None else 'command_outside_range' if not lo<=self.speed<=hi else None
        if issue is None and not p['usable_for_monitoring']:
            issue='no_packet' if frame is None else 'stale_packet' if now-frame.source_time_s>self.pulse.core.config['timing']['max_age_s']+1e-9 else 'quality_or_history_unavailable' if self.pulse.fit else 'upstream_pulse_not_ready'
        if issue:
            if self.window:self.window.observe(None,None,eligible=False)
            return {**result,'data_issue':issue}
        pulse=self.pulse.fit
        if self.start>pulse['pulse_start_s']:
            return {**result,'data_issue':'command_origin_after_pulse'}
        if self.window is None:
            L,d=self.model['length_m'],self.model['remaining_distance_m'];fall=pulse['at_s'];rise=pulse['pulse_start_s']
            e={'command_start_s':self.start,'rise_s':rise,'available_at_s':fall,'pulse_eta_s':fall+d*(fall-rise)/L}
            self.point=estimates(e,self.model)[self.method];radius=self.settings['radii_s'][self.method]
            self.window=EventWindow([max(fall,self.point-radius),self.point+radius],fall,self.settings['confirm_samples'])
        result.update(self.window.observe(frame.source_time_s,frame.values['ps2']))
        if self.window.valid:result.update(basis=self.method,eta_s=self.point,eta_interval_s=list(self.window.interval))
        else:result['data_issue']='latched_incomplete_history'
        if result['alert'] and self.first_alert is None:self.first_alert={'time_s':now,'source_time_s':frame.source_time_s,'finding':result['finding']}
        return result
