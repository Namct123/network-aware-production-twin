"""Build only focused monitoring tables and bind current manuscript claims to evidence."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent

MANIFEST = HERE / 'evidence/source_manifest.json'
HISTORICAL = HERE / 'evidence/source_manifest_20261119.json'
BYTE_CONVENTION = 'utf8_text_crlf_to_lf_preserve_all_other_bytes_v1'


def source_record(path):
    name = path.relative_to(ROOT).as_posix()
    data = path.read_bytes().replace(b'\r\n', b'\n')
    data.decode('utf-8')
    if b'\r' in data:
        raise ValueError(f'Ký tự CR đơn lẻ trong {name}')
    return {'path': name, 'sha256': hashlib.sha256(data).hexdigest()}


def verify_manifest():
    manifest = json.loads(MANIFEST.read_bytes())
    if manifest.get('byte_convention') != BYTE_CONVENTION:
        raise ValueError('Quy ước byte của manifest không hợp lệ')
    if manifest['historical_manifest'] != source_record(HISTORICAL):
        raise ValueError('Hash không khớp: hồ sơ lịch sử')
    records = [*manifest['literature_records'], *(row for group in manifest['sources'].values() for row in group)]
    for row in records:
        if source_record(ROOT / row['path']) != row:
            raise ValueError(f"Hash không khớp: {row['path']}")


def prepare(*, refresh_manifest=False):
    if not refresh_manifest:
        verify_manifest()
    output=HERE/'generated';output.mkdir(exist_ok=True)
    (HERE/'evidence').mkdir(exist_ok=True)
    ml_path=ROOT/'docker/evidence/candidate-20261106-eta-ml-v2.json'
    ml_evidence=json.loads(ml_path.read_text(encoding='utf-8'))
    ml=ml_evidence['study']
    assert ml['ml_trained'] and not ml['physical_validation']
    assert [ml['splits'][n]['n'] for n in ['train','validation','calibration','test','shift']]==[32,8,8,9,4]
    recordings=ml['input_sha256']; distinct={}; seen=set()
    for split in ['train','validation','calibration','test','shift']:
        pairs={(h,recordings[name.replace('observations.jsonl','issued_commands.jsonl')]) for name,h in recordings.items() if name.startswith(split+'_') and name.endswith('observations.jsonl')}
        assert not seen.intersection(pairs), 'recording overlap across ML splits'
        seen.update(pairs); distinct[split]=len(pairs)
    assert list(distinct.values())==[16,4,4,9,4]
    recording_audit=HERE/'evidence/eta_ml_recording_audit_20261106.json'
    recording_audit.write_text(json.dumps({'unique_recording_pairs':distinct,'cross_split_recording_overlap':False,'basis':'SHA256 pairs of admitted observations and issued commands from training receipt; duplicates are not independent repetitions'},indent=2)+'\n',encoding='utf-8',newline='\n')
    lines=[r'\begin{table}[t]',r'\caption{Sampled optical-edge arrival-time prediction: held-out normal test ($n=9$) and shifted conditions ($n=4$). MAE in ms; not physical timing accuracy.}',r'\label{tab:eta-ml}',r'\centering\small',r'\begin{tabular}{lrr}',r'\toprule',r'Method & Test MAE & Shift MAE\\',r'\midrule']
    for key,label in [('nominal','Nominal command kinematics'),('pulse','Upstream pulse kinematics'),('constant_bias','Pulse plus train-mean bias'),('ml','Pulse plus Ridge residual')]:
        lines.append(f"{label} & {ml['splits']['test']['mae_ms'][key]:.1f} & {ml['splits']['shift']['mae_ms'][key]:.1f}"+r'\\')
    lines += [r'\bottomrule',r'\end{tabular}',r'\par\smallskip\footnotesize Constant-bias reference added after the initial pilot; its value uses training rows only.',r'\end{table}']
    (output/'eta_ml_table.tex').write_text('\n'.join(lines)+'\n',encoding='utf-8',newline='\n')
    (HERE/'evidence/eta_ml_20261106.json').write_bytes(ml_path.read_bytes())
    monitor_path=ROOT/'docker/evidence/candidate-20261106-eta-monitor-v2.json'
    monitor_evidence=json.loads(monitor_path.read_text(encoding='utf-8'))
    mon=monitor_evidence['study']; assert mon['replays']==465 and mon['recordings']==31
    assert not mon['physical_validation'] and not mon['parameter_tuning'] and mon['identical_missing_stall_pairs']==9
    assert monitor_evidence['paired_immediate_comparison']['ml_earlier']==0
    bs=chr(92)
    lines=[bs+'begin{table}[t]',bs+'caption{Advisory ETA findings in fixed replay conditions; fault denominator combines nine missing-target and nine stalled-drive segments, which form nine identical input pairs.}',bs+'label{tab:eta-monitor}',bs+'centering'+bs+'small',bs+'begin{tabular}{lrrrr}',bs+'toprule','Method & Radius & Normal alerts & Fault alerts & Fault alerts'+bs*2,' & (ms) & no delay (/9) & no delay (/18) & 40 ms (/18)'+bs*2,bs+'midrule']
    for key,label in [('pulse','Pulse'),('constant','Constant bias'),('ml','Ridge')]:
        immediate=mon['groups']['immediate'][key]; delayed=mon['groups']['delay40ms'][key]
        fa=sum(immediate[n]['alerts'] for n in ['test_target_missing','test_drive_stall'])
        da=sum(delayed[n]['alerts'] for n in ['test_target_missing','test_drive_stall'])
        lines.append(f"{label} & {monitor_evidence['monitor_settings']['radii_s'][key]*1000:.1f} & {immediate['test_none']['alerts']} & {fa} & {da}"+bs*2)
    lines += [bs+'bottomrule',bs+'end{tabular}',bs+'par'+bs+'smallskip'+bs+'footnotesize Two delayed pulse replays end before a late-edge confirmation window. Data rejection and engineering fallback are not credited as learned-model detections.',bs+'end{table}']
    (output/'eta_monitor_table.tex').write_text(chr(10).join(lines)+chr(10),encoding='utf-8',newline='\n')
    (HERE/'evidence/eta_monitor_20261106.json').write_bytes(monitor_path.read_bytes())

    bs=chr(92)
    clock_path=ROOT/'docker/evidence/candidate-20261106-network-clock.json'
    clock_evidence=json.loads(clock_path.read_text(encoding='utf-8'));clock=clock_evidence['study']
    assert clock['recordings']==36 and clock['replays']==720 and not clock['parameter_tuning']
    initial_audit=HERE/'evidence/network_clock_initial_audit_20261106.json'
    assert json.loads(initial_audit.read_text())['initially_active_count']==6
    lines=[bs+'begin{table}[t]',bs+'caption{Fresh-condition clock ablation: normal finding counts and eligibility among 12 planned normal recordings. All rows use the same frozen constant correction.}',bs+'label{tab:clock}',bs+'centering'+bs+'small',bs+'begin{tabular}{rlrrr}',bs+'toprule','Delay & Age gate & Source findings & Receiver findings & Eligible'+bs*2,'(ms) & & (/12) & (/12) & (/12)'+bs*2,bs+'midrule']
    for case,gate,delay in [('immediate',True,0),('delay40ms',True,40),('delay80ms',True,80),('delay120ms',True,120),('delay120ms',False,120)]:
        suffix='age' if gate else 'no_age';left=clock['groups'][case]['source_'+suffix]['none'];right=clock['groups'][case]['receiver_'+suffix]['none']
        assert left['eligible_prediction_runs']==right['eligible_prediction_runs']
        lines.append(f"{delay} & {'On' if gate else 'Off'} & {left['findings']} & {right['findings']} & {left['eligible_prediction_runs']}"+bs*2)
    lines += [bs+'bottomrule',bs+'end{tabular}',bs+'par'+bs+'smallskip'+bs+'footnotesize Six recordings lack complete upstream pulses. The zero-finding target already fails without delay; zero eligible records under stale rejection is not healthy-process evidence.',bs+'end{table}']
    (output/'network_clock_table.tex').write_text(chr(10).join(lines)+chr(10),encoding='utf-8',newline='\n')
    pulse_audit_path=ROOT/'docker/evidence/candidate-20261106-pulse-model-audit.json'
    pulse_audit=json.loads(pulse_audit_path.read_text(encoding='utf-8'))
    assert pulse_audit['checks']['old61_model_results_unchanged'] and pulse_audit['audit']['resolved_pulses']==6
    contact_path=ROOT/'docker/evidence/candidate-20261106-contact-startup-v2.json'
    contact=json.loads(contact_path.read_text(encoding='utf-8'))
    assert contact['checks']['baseline12_recordings_exact'] and contact['study']['recordings']==48
    assert [v['resolved'] for v in contact['study']['groups'].values()]==[6,6,6,6]
    assert [v['sampling_only_covered'] for v in contact['study']['groups'].values()]==[2,2,6,6]
    assert [v['frozen_constant_covered'] for v in contact['study']['groups'].values()]==[4,5,0,0]
    startup_path=ROOT/'docker/evidence/candidate-20261107-startup-eta.json'
    startup=json.loads(startup_path.read_text(encoding='utf-8'))
    st=startup['study']
    assert (st['recordings'],st['replays'])==(52,420)
    assert startup['paired_immediate_comparison']=={'earlier':0,'equal':2,'later':14}
    lines=[bs+'begin{table}[t]',bs+'caption{Response-model comparison on eight normal virtual test segments. Radius is the maximum absolute residual on a separate calibration set.}',bs+'centering'+bs+'small',bs+'begin{tabular}{lrrr}',bs+'toprule','Method & MAE (ms) & Radius (ms) & Covered'+bs*2,bs+'midrule']
    for n,label in [('pulse','Pulse'),('constant','Constant correction'),('response','First-order response')]:
        m=st['metrics'][n]
        lines.append(f"{label} & {m['mae_ms']:.1f} & {m['radius_ms']:.1f} & {m['covered']}/{m['n']}"+bs*2)
    lines += [bs+'bottomrule',bs+'end{tabular}',bs+'end{table}']
    (output/'startup_eta_table.tex').write_text(chr(10).join(lines)+chr(10),encoding='utf-8',newline='\n')
    a1_path=ROOT/'docker/evidence/candidate-20261116-a1-endpoint.json'
    a1=json.loads(a1_path.read_text(encoding='utf-8'))
    assert (a1['study']['recordings'],a1['study']['replays'])==(18,120)
    deltas=a1['scaled_earlier_ms_by_fault_segment']
    assert sorted(deltas.values())==[60,60,60,60,240,240,260,260]
    # Pair both fault types by the cylinder condition; lengths are proportional to ms.
    lines = [
        r'\begin{figure}[tb]',
        r'\centering\small',
        r'\begin{tabular}{@{}cll@{}}',
        r'\toprule',
        r'Condition & Reduced rate & Suppressed endpoint\\',
        r'\midrule',
    ]
    for condition in range(4):
        bars = []
        for fault in ('slow_motion', 'missing_endpoint'):
            value = deltas[f'test_{condition}_{fault}']
            bars.append(rf'\rule{{{value / 8:.1f}mm}}{{1.5mm}}\enspace {value}')
        lines.append(f'{condition + 1} & ' + ' & '.join(bars) + r'\\')
    lines.extend([
        r'\bottomrule',
        r'\end{tabular}',
        r'\caption{A1 warning lead time (ms) of the rate-based window over the fixed',
        r'window, paired by virtual test condition, with immediate delivery.',
        r'Each bar is one fault segment. Positive values mean earlier warnings.}',
        r'\label{fig:a1-paired}',
        r'\end{figure}',
    ])
    (output/'a1_paired_figure.tex').write_text('\n'.join(lines) + '\n', encoding='utf-8',newline='\n')
    abstract=(HERE/'title_abstract.tex').read_text(encoding='utf-8');body=(HERE/'body.tex').read_text(encoding='utf-8')
    words=re.search(re.escape(bs+'begin{abstract}')+'(.*?)'+re.escape(bs+'keywords'),abstract,re.S)[1].split()
    assert 150<=len(words)<=250,len(words)
    assert bs+'section{Physical Validation}' not in body
    assert bs+'subsection{Threats to Validity and Physical Deployment}' in body
    jitter_path=HERE/'evidence/network_jitter_replay.json'
    jitter=json.loads(jitter_path.read_text(encoding='utf-8'))
    assert (jitter['recordings'],jitter['replays']) == (36,432)
    groups=jitter['groups']
    assert [(g['fifo'],g['age_gate']) for g in groups] == [(True,True),(True,False),(False,True),(False,False)]
    keys_to_check=('samples','late_samples','out_of_order_samples','normal_usable','fault_usable','normal_findings','fault_findings')
    assert [tuple(g[k] for k in keys_to_check) for g in groups] == [
        (12204,2964,0,0,0,0,0), (12204,2964,0,18,36,6,36),
        (12204,2232,3204,0,0,0,0), (12204,2232,3204,0,0,0,0)]
    assert bs+'author{'+bs+'mbox{}}' in abstract and bs+'institute{'+bs+'mbox{}}' in abstract
    keys={key for group in re.findall(re.escape(bs+'cite{')+'([^}]+)'+re.escape('}'),abstract+body) for key in group.split(',')}
    refs=set(re.findall(re.escape(bs+'bibitem{')+'([^}]+)'+re.escape('}'),(HERE/'references_list.tex').read_text(encoding='utf-8')))
    assert keys==refs and len(refs)==15,(keys,refs)
    assert not {'SoftwareArtifact','MuJoCoRollout'}.intersection(refs)
    literature_files=[HERE/'evidence'/n for n in ['literature_sources_20261103.json','literature_metadata_20261103.json','literature_scope_20261106.json','notes.md']]
    literature=json.loads(literature_files[0].read_text(encoding='utf-8'))['sources']
    literature.update(json.loads(literature_files[2].read_text(encoding='utf-8'))['sources'])
    assert all(source['key'] in refs for source in literature.values())
    focus_path=ROOT/'docker/evidence/candidate-20261106-monitoring-focus.json'
    focus=json.loads(focus_path.read_text(encoding='utf-8'))
    assert focus['checks']['465_full_decision_logs_identical'] and focus['source_allowlist_count']==32
    sources={'E003':[ROOT/'mujoco/configs/reconfigurable_cell_20261030.json'],
             'E009':[ml_path,ROOT/'docker/evidence/candidate-20261106-eta-ml.json',recording_audit,ROOT/'mujoco/eta_ml.py',ROOT/'mujoco/models/eta_residual_v1.json'],
             'E012':[monitor_path,ROOT/'mujoco/models/eta_monitor_v1.json',ROOT/'mujoco/experiments/eta_monitor_20261106.json'],
             'E013':[focus_path,ROOT/'mujoco/event_window.py',ROOT/'mujoco/eta_monitor.py',ROOT/'mujoco/test_eta_event_window.py'],
             'E014':[clock_path,initial_audit,ROOT/'mujoco/study_network_clock.py',ROOT/'mujoco/experiments/network_clock_ablation_20261106.json'],
             'E015':[pulse_audit_path,ROOT/'mujoco/audit_pulse_model.py',ROOT/'mujoco/test_eta_pulse_model.py',ROOT/'mujoco/eta_ml.py',ROOT/'research_scope.json'],
             'E016':[ROOT/'docker/evidence/candidate-20261106-contact-startup-v2.json',ROOT/'mujoco/study_contact_startup.py',ROOT/'mujoco/test_eta_contact_startup.py',ROOT/'mujoco/experiments/contact_startup_audit_20261106.json'],
             'E017':[startup_path,ROOT/'mujoco/eta_startup.py',ROOT/'mujoco/experiments/startup_eta_20261107.json'],
             'E018':[a1_path,ROOT/'mujoco/cylinder_endpoint.py',ROOT/'mujoco/study_cylinder_endpoint.py',ROOT/'mujoco/experiments/a1_endpoint_20261116.json'],
             'E019':[clock_path,jitter_path,ROOT/'mujoco/study_network_jitter.py',ROOT/'mujoco/models/eta_monitor_v1.json']}
    manifest={'byte_convention':BYTE_CONVENTION,'scope':'event_monitoring_focus_v1',
              'status':'checkout_source_audit_human_verification_pending','physical_evidence':None,'author_approval':False,
              'historical_source_commit':'df58a9f657dd1ae30fbf193a2f8018b865fc8e65',
              'historical_manifest':source_record(HISTORICAL),
              'literature_sources':literature,'literature_records':[source_record(p) for p in literature_files],
              'sources':{key:[source_record(p) for p in paths] for key,paths in sources.items()}}
    if refresh_manifest:
        MANIFEST.write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8',newline='\n')
    elif manifest != json.loads(MANIFEST.read_bytes()):
        raise ValueError('Nội dung manifest khác hồ sơ đã lưu')
    claims=[]
    pattern=re.escape('% [claim:')+'(C[0-9]+)'+re.escape('] [evidence:')+'([^]]+)'+re.escape(']')
    for name in ['title_abstract.tex','body.tex']:
        content=(HERE/name).read_text(encoding='utf-8');markers=list(re.finditer(pattern,content))
        for index,marker in enumerate(markers):
            block=content[marker.end():markers[index+1].start() if index+1<len(markers) else len(content)]
            claims.append({'claim_id':marker[1],'file':name,'evidence_ids':marker[2],'block_sha256':hashlib.sha256(' '.join(block.split()).encode()).hexdigest(),'human_verification':'pending'})
    assert len(claims)==22
    assert len({claim['claim_id'] for claim in claims}) == len(claims)
    available_evidence = sources.keys() | literature.keys()
    for claim in claims:
        assert set(claim['evidence_ids'].split(',')) <= available_evidence, claim
    with (HERE/'evidence/claims.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(claims[0]),lineterminator='\n');w.writeheader();w.writerows(claims)
    audit={'scope':'event_monitoring_focus_v1','abstract_words':len(words),'reference_count':len(refs),'citations':sorted(keys),'claims':len(claims),'physical_result_values':0,'authors_unfilled':True,
           'ml_segments':61,'monitoring_recordings':31,'monitoring_replays':465,'distinct_physical_case_studies':0,'distinct_virtual_case_studies':1,'operations_in_virtual_cell':2,'a1_endpoint_recordings':18,'a1_endpoint_replays':120,'cross_machine_validation':False,
           'kernel_contract_tests_are_not_device_experiments':True,'runtime_source_allowlist_files':len(json.loads((ROOT/'research_scope.json').read_text())['runtime_files']),'network_ablation_recordings':36,'network_ablation_replays':720,'jitter_replays':432,'fresh_normal_finding_budget_met':False,'posthoc_sampling_audit':True,'posthoc_contact_recordings':48,'posthoc_contact_independent_validation':False,'sampling_bound_physical_guarantee':False,'human_verification':'pending','submission_ready':False}
    (HERE/'evidence/audit.json').write_text(json.dumps(audit,indent=2)+chr(10),encoding='utf-8',newline='\n')
    print(json.dumps(audit),flush=True);return audit

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--verify-manifest',action='store_true')
    mode.add_argument('--refresh-manifest',action='store_true')
    args=parser.parse_args()
    if args.verify_manifest:
        verify_manifest()
        print('Đã đối chiếu SHA-256 của manifest hiện hành và tệp lịch sử.')
    else:
        prepare(refresh_manifest=args.refresh_manifest)
