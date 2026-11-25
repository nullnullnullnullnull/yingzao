"""Compare explicit projection and slant interpretations without changing CAD."""
import json,math,hashlib
from build_models import App,ROOT
from validate_complex import close_all

def main():
 rows=[];files={};specs=json.loads((ROOT/'data/complex-components.json').read_text())
 for s in specs:
  p=s['parameters']
  if 'BodyProjectionFen' not in p:continue
  path=ROOT/'models'/s['id']/(s['id']+'.FCStd');d=App.openDocument(str(path));d.recompute();x=p['BodyProjectionFen']['value'];m=p['SlopeRatio']['value']
  assert abs(d.Params.BodyProjectionFen-x)<1e-8 and abs(d.Params.SlopeRatio-m)<1e-8
  rows.append(dict(part=s['id'],current_x_projection_fen=x,slope=m,current_straight_body_slant_fen=x*math.sqrt(1+m*m),alternative_projection_if_text_length_is_slant_fen=x/math.sqrt(1+m*m),alternative_adopted=False,head_projection_separate_fen=p['HeadFen']['value'],source_pages=s['source_pages'],interpretation_verified=False))
  files[path.relative_to(ROOT).as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest();close_all()
 out=dict(issue='14',status='partial',source_sha256=files,length_comparisons=rows,upper_ang_scope='ASM-002 only five-instance local chain; system height 99fen is not local bounding height',upper_slope_historical=False,hidden_joints_historical=False,geometry_changed=False,remaining=['卷十七身长的斜长/投影口径','上昂后尾柱心连接和完整五铺作','连续枋中央交口、穿栓位置与真实锁定'])
 (ROOT/'reports/issues/14.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('PASS native projection parameters',len(rows),'parts; no interpretation silently adopted')
if __name__=='__main__':main()
