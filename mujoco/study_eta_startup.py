"""Disjoint prospective train/calibrate/evaluate study for a frozen response hypothesis."""
import argparse
from copy import deepcopy
from dataclasses import replace
import itertools
import json
from pathlib import Path
from calibrate_residual import save,digest,simulate
from config import load_config
from eta_startup import example,fit,calibrate,estimates,ResponseEtaMonitor
from signals import SignalFrame
from study_pulse import rows
HERE=Path(__file__).resolve().parent


def replay(obs,commands,config,model,settings,method,case,anchor):
    if not obs or len(obs)!=len(commands) or any(o['source_time_s']!=c['time_s'] for o,c in zip(obs,commands)):raise ValueError('aligned nonempty recordings required')
    if case not in ('immediate','delay80ms','delay120ms','gap','target_unavailable'):raise ValueError('fixed replay case required')
    period=config['timing']['physics_step_s']*config['timing']['sample_steps'];delay={'delay80ms':4,'delay120ms':6}.get(case,0)
    monitor=ResponseEtaMonitor(config,model,settings,method);logs=[];eligible=rejected=0;last_source=None
    for i in range(len(obs)+delay):
        now=commands[i]['time_s'] if i<len(commands) else commands[-1]['time_s']+(i-len(commands)+1)*period
        j=i-delay;frame=None
        if 0<=j<len(obs):
            frame=replace(SignalFrame(**obs[j]),received_time_s=now);t=frame.source_time_s
            if case=='gap' and anchor+.1-1e-9<=t<=anchor+.14+1e-9:frame=None
            if frame is not None and case=='target_unavailable' and t>=anchor+.1-1e-9:frame=replace(frame,values={**frame.values,'ps2':None},quality={**frame.quality,'ps2':'unavailable'})
        record=monitor.observe(frame,now);logs.append(record)
        if record['basis'] is not None:eligible+=1;last_source=frame.source_time_s
        elif monitor.pulse.fit is not None:rejected+=1
        monitor.issued(now,commands[min(i,len(commands)-1)]['command']['long'])
    return {'first_alert':monitor.first_alert,'eligible_ticks':eligible,'rejected_after_fit_ticks':rejected,'never_fit':monitor.pulse.fit is None,
            'prediction_s':monitor.point,'eta_interval_s':list(monitor.window.interval) if monitor.window else None,'last_eligible_source_s':last_source},logs


def study(plan_path,out):
    plan=json.loads(plan_path.read_text());assert plan['kind']=='startup_eta_study_v1' and plan['methods']==['pulse','constant','response']
    config=load_config(HERE/'configs/reconfigurable_cell_20261030.json');segment=json.loads((HERE/'experiments/interval_calibration_20261105.json').read_text())
    assert config['timing']['physics_step_s']*config['timing']['sample_steps']==.02
    fixtures={n:list(itertools.product(p['speeds_m_s'],p['gains'],p['start_y_m'])) for n,p in plan['splits'].items()}
    old=json.loads((HERE/'experiments/eta_ml_20261106.json').read_text())['splits'];old_pairs={(v,g) for s in old.values() for v,g in itertools.product(s['speeds'],s['gains'])}
    clock=json.loads((HERE/'experiments/network_clock_ablation_20261106.json').read_text());old_pairs|=set(itertools.product(clock['speeds_m_s'],clock['gains']))
    if [len(fixtures[n]) for n in ['train','calibration','test','initial_high']]!=[12,12,8,4]:raise ValueError('bounded fixed split sizes required')
    seen=set()
    for split in ['train','calibration','test']:
        pairs={(v,g) for v,g,y in fixtures[split]}
        if pairs & (old_pairs|seen):raise ValueError('prospective command/gain pair overlaps seen studies or another split')
        seen|=pairs
    if list(fixtures)!=['train','calibration','test','initial_high']:raise ValueError('ordered splits required')
    out.mkdir(parents=True,exist_ok=False);save(out/'protocol.json',plan)
    manifest={'plan_sha256':digest(plan_path),'sources':{p.name:digest(p) for p in HERE.glob('*.py')},'inputs':{}}
    examples={};trials=[];prediction_rows=[];model=None;settings=None;model_seal=settings_seal=None;recordings=0
    for split,conditions in fixtures.items():
        examples[split]=[]
        for i,(v,g,y) in enumerate(conditions):
            for fault in (['none','target_missing','drive_stall'] if split=='test' else ['none']):
                if split in ('test','initial_high') and (digest(out/'sealed_model.json')!=model_seal or digest(out/'sealed_envelope.json')!=settings_seal):raise ValueError('sealed predictor modified before evaluation')
                name=f'{split}_{i:02}_{fault}';folder=out/name;print(name,flush=True)
                cfg=deepcopy(config);cfg['reconfiguration']['degraded_long_speed_m_s']=min(cfg['reconfiguration']['degraded_long_speed_m_s'],v)
                summary=simulate(folder,cfg,{'speed':v,'gain':g,'friction':1.,'fault':fault},{**segment,'start_y_m':y});recordings+=1
                obs,commands=(rows(folder/n) for n in ['observations.jsonl','issued_commands.jsonl'])
                for n in ['observations.jsonl','issued_commands.jsonl']:manifest['inputs'][name+'/'+n]=digest(folder/n)
                if split in ('train','calibration') or split=='test' and fault=='none':
                    e=example(obs,commands,config);examples[split].append({'id':name,**e})
                    if split=='test':
                        for method,value in estimates(e,model).items():prediction_rows.append({'id':name,'method':method,'error_s':value-e['target_at_s'],'covered':abs(value-e['target_at_s'])<=settings['radii_s'][method]+1e-9})
                if split in ('test','initial_high'):
                    if summary['anchor_s'] is None:raise ValueError('fixture has no falling edge; retain failed run')
                    for method,case in itertools.product(plan['methods'],plan['network_cases']):
                        result,logs=replay(obs,commands,config,model,settings,method,case,summary['anchor_s'])
                        trials.append({'id':name,'split':split,'fault':fault,'method':method,'case':case,'onset_s':summary['onset_s'],**result})
                        with (out/(name+'_'+method+'_'+case+'.jsonl')).open('w',encoding='utf-8',newline='\n') as stream:
                            for row in logs:stream.write(json.dumps(row,allow_nan=False)+'\n')
        save(out/(split+'_examples.json'),examples[split])
        if split=='train':
            model=fit(examples[split],config,plan['tau_grid_s']);save(out/'sealed_model.json',model);model_seal=digest(out/'sealed_model.json')
        if split=='calibration':
            settings=calibrate(examples[split],model,plan['speed_range_m_s']);settings['model_sha256']=model_seal;save(out/'sealed_envelope.json',settings);settings_seal=digest(out/'sealed_envelope.json')
    groups={}
    for method,case,split,fault in itertools.product(plan['methods'],plan['network_cases'],['test','initial_high'],['none','target_missing','drive_stall']):
        rs=[v for v in trials if (v['method'],v['case'],v['split'],v['fault'])==(method,case,split,fault)]
        if rs:groups['/'.join([method,case,split,fault])]={'runs':len(rs),'findings':sum(v['first_alert'] is not None for v in rs),'eligible_runs':sum(v['eligible_ticks']>0 for v in rs),'never_fit':sum(v['never_fit'] for v in rs),'rejected_runs':sum(v['rejected_after_fit_ticks']>0 for v in rs)}
    metrics={}
    for method in plan['methods']:
        rs=[v for v in prediction_rows if v['method']==method];metrics[method]={'n':len(rs),'mae_ms':sum(abs(v['error_s']) for v in rs)*1000/len(rs),'max_error_ms':max(abs(v['error_s']) for v in rs)*1000,'covered':sum(v['covered'] for v in rs),'radius_ms':settings['radii_s'][method]*1000}
    pairs=sum(all(manifest['inputs'][f'test_{i:02}_target_missing/'+n]==manifest['inputs'][f'test_{i:02}_drive_stall/'+n] for n in ['observations.jsonl','issued_commands.jsonl']) for i in range(len(fixtures['test'])))
    unique={}
    for split in fixtures:
        unique[split]=len({(h,manifest['inputs'][name.replace('observations.jsonl','issued_commands.jsonl')]) for name,h in manifest['inputs'].items() if name.startswith(split+'_') and name.endswith('observations.jsonl')})
    report={'kind':plan['kind'],'recordings':recordings,'replays':len(trials),'selected_tau_s':model['tau_s'],'constant_bias_s':model['bias_s'],
            'metrics':metrics,'groups':groups,'runs':trials,'prediction_rows':prediction_rows,'identical_fault_pairs':pairs,'unique_input_pairs_by_split':unique,
            'physical_validation':False,'post_evaluation_tuning':False,'scope':plan['scope']}
    manifest.update(model_sha256=model_seal,envelope_sha256=settings_seal);save(out/'manifest.json',manifest);save(out/'results.json',report)
    print(json.dumps({k:v for k,v in report.items() if k not in ('runs','prediction_rows')}),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--plan',type=Path,default=HERE/'experiments/startup_eta_20261107.json');p.add_argument('--output',type=Path,required=True);a=p.parse_args();study(a.plan,a.output)
