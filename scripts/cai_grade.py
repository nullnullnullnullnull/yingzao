"""Explicit historical-unit conversion, independent from final print scale."""
import argparse,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def convert(grade,chi_mm,output_scale=1):
 if not math.isfinite(chi_mm) or chi_mm<=0 or not math.isfinite(output_scale) or output_scale<=0:raise ValueError('positive finite chi_mm and output_scale required')
 g=next((r for r in json.loads((ROOT/'data/cai-grades.json').read_text())['grades'] if r['grade']==grade),None)
 if g is None:raise ValueError('grade must be integer 1..8')
 fen_mm=g['cai_height_cun']*chi_mm/10/15
 return dict(grade=grade,assumed_chi_mm=chi_mm,historical_mm_per_cai_fen=fen_mm,output_scale=output_scale,freecad_MmPerFen=fen_mm*output_scale,cai_height_mm=15*fen_mm,cai_thickness_mm=10*fen_mm,source=g,shape_detail_verified=False)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--grade',type=int,required=True);p.add_argument('--chi-mm',type=float,required=True);p.add_argument('--output-scale',type=float,default=1);a=p.parse_args();print(json.dumps(convert(a.grade,a.chi_mm,a.output_scale),ensure_ascii=False,indent=2))
