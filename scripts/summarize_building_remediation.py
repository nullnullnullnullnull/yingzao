"""Summarize existing native checks without replacing them with aggregate claims."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 baseline=read('reports/buildings/ZG-DL-baseline.json')
 assert all(sha(ROOT/p)==h for p,h in baseline['locked_assets'].items())
 frozen=read('archives/buildings/v0.1/manifest.json')
 assert all(sha(ROOT/'archives/buildings/v0.1'/p)==h for p,h in frozen['files'].items())
 variants=[]
 for case in ['ZG','DL']:
  cfg=read(f'data/buildings/{case}.json')
  for v in cfg['variants']:
   i=v['id'];reg=read(f'assemblies/buildings/{i}/members.json');report=read(f'reports/buildings/{i}-validation.json')
   assert sha(ROOT/f'assemblies/buildings/{i}/{i}.FCStd')==report['source_sha256']
   assert not report['primary_floating_candidates']
   assert report['seat_status_counts']['gap']==report['seat_status_counts']['side_contact_only']==report['seat_status_counts']['overlap_requires_joint_review']==0
   byid={m['id']:m for m in reg['members']};coregroups={}
   for bracket,g in report['bracket_groups'].items():
    # Fubi end blocks belong to the continuous wall frame, so these naturally
    # connect via the explicitly audited global fangs, rather than a local arm.
    clusters=[[k for k in group if not byid[k].get('componentRole','').startswith('扶壁散斗')] for group in g['internal_contact_groups']]
    coregroups[bracket]=sum(bool(c) for c in clusters)
   assert all(n==1 for n in coregroups.values()),coregroups
   assert all(s['opposed_horizontal_area_at_output_scale_mm2']>0 for s in report['primary_support_candidates'])
   assert not report['rafter_end_zone_gaps']
   variants.append(dict(id=i,revision=v['revision'],source_sha256=report['source_sha256'],members=report['member_count'],bracket_bodies=len(reg['brackets']),core_body_contact_group_counts=coregroups,continuous_fang_runs=len(report['continuous_fang_checks']),continuous_fang_dous='单独通过连续枋形成支承路径；不是凭空悬浮，也不强行并入单朵图',bracket_seat_status_counts=report['seat_status_counts'],column_horizontal_seats=len(report['column_head_seats']),beam_heel_horizontal_seats=len(report['primary_support_candidates']),height_datum=report['source_height_datum'],rafter_end_zone_checks=len(report['rafter_end_zone_seats']),rafter_end_zone_gaps=0,unmachined_pair_count=len(report['positive_volume_primary_intersections']),historical_joinery_verified=False,structural_analysis=False))
 out=dict(revision='0.2.0',baseline_assets_unchanged=len(baseline['locked_assets']),frozen_v01_hashes_unchanged=True,variants=variants,scope='整改已知模型错误并补足逐件木构候选；不能宣称全套测绘已取得或历史构造认证',remaining=['镇国寺2013与独乐寺完整测绘原书未取得','逐朵轴位、补间精确层位、隐刻、昂尾与角部汇交仍为D级候选','独乐寺上段承椽材的独立实物存在性未核，仅是当前截椽布局候选','梁端平座和椽料搭接是研究加工/备料解释，非施工尺寸','大量未加工交口保留；几何水平接触面不等于承压安全'])
 (ROOT/'reports/buildings/ZG-DL-remediation-validation.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
