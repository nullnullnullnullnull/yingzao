"""Stress-test formerly disabled walls in an isolated native production project."""
import argparse,copy,hashlib,json,shutil,tempfile
from pathlib import Path
from build_models import ROOT
from validate_complex import close_all

def main():
 import build_production as build,register_production as register,validate_production as verify
 parser=argparse.ArgumentParser();parser.add_argument('--method',default='affine',choices=['affine']);parser.add_argument('--male',nargs='+');parser.add_argument('--only',nargs='+');parser.add_argument('--skip',nargs='+',default=[]);parser.add_argument('--seed-recovered',action='store_true');args=parser.parse_args();results=[];accepted=[]
 with tempfile.TemporaryDirectory(prefix='yingzao-fit-recovery-') as td:
  base=Path(td).resolve();shutil.copytree(ROOT/'data',base/'data');(base/'reports/production').mkdir(parents=True)
  for relative in json.loads((ROOT/'data/production/research-lock.json').read_text()):
   dst=base/relative;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,dst)
  build.ROOT=base;register.ROOT=base;register.OUT=base/'data/production';verify.ROOT=base
  for ident in args.only or ['ASM-006','ASM-008','ASM-009']:
   seed=ROOT/'tmp/recovered-production'/ident/'registry.json'
   original=json.loads((seed if args.seed_recovered and seed.exists() else ROOT/'data/production/interfaces'/f'{ident}.json').read_text());trial=copy.deepcopy(original);pending=[r for r in trial['contacts'] if r['status']=='pending_native_boolean_limit' and r['id'] not in args.skip and (not args.male or r['candidate_male'] in args.male)]
   for r in pending:r['male']=r['candidate_male'];r['female']=r['candidate_female'];r['status']='supported_planar_transverse_wall';r.pop('reason',None)
   from collections import Counter
   trial['summary']=dict(Counter(r['status'] for r in trial['contacts']));(base/'data/production/interfaces'/f'{ident}.json').write_text(json.dumps(trial,ensure_ascii=False,indent=2)+'\n')
   for relief in [.5,1,2]:
    try:
     build.build(ident,relief);verify.validate(ident)
    except Exception as error:
     diagnostics=[]
     from build_models import App
     for doc in App.listDocuments().values():
      if hasattr(doc,'PrintProfile'):
       for item in trial['instances']:
        obj=doc.getObject(item['id'])
        if obj and hasattr(obj,'Shape'):
         shape=obj.Shape
         if shape.isNull() or not shape.isValid() or len(shape.Solids)!=1:diagnostics.append(dict(instance=item['id'],gap=doc.PrintProfile.FitClearanceMm,scale=doc.PrintProfile.OutputScaleFactor,valid=shape.isValid(),solids=[dict(volume=s.Volume,bounds=str(s.BoundBox)) for s in shape.Solids]))
     close_all();results.append(dict(diagnostics=diagnostics,assembly=ident,edge_relief=relief,method=args.method,restored_males=sorted({r['candidate_male'] for r in pending}),regions=len(pending),accepted=False,error=str(error)));print('RECOVERY FAIL',ident,relief,str(error)[:240],flush=True)
    else:
     results.append(dict(assembly=ident,edge_relief=relief,method=args.method,restored_males=sorted({r['candidate_male'] for r in pending}),regions=len(pending),accepted=True));accepted.append(dict(assembly=ident,edge_relief=relief,method=args.method,restored_males=sorted({r['candidate_male'] for r in pending}),regions=len(pending)));print('RECOVERY PASS',ident,relief,flush=True)
     target=ROOT/'tmp/recovered-production'/ident
     if target.exists():shutil.rmtree(target)
     shutil.copytree(base/'production'/ident,target);shutil.copyfile(base/'reports/production'/f'{ident}.json',target/'validation.json');(target/'registry.json').write_text(json.dumps(trial,ensure_ascii=False,indent=2)+'\n');break
  build.ROOT=ROOT;register.ROOT=ROOT;register.OUT=ROOT/'data/production';verify.ROOT=ROOT
 (ROOT/'reports/issues'/('06-recovery-'+args.method+('-'+'-'.join(args.male) if args.male else '')+'.json')).write_text(json.dumps(dict(attempts=results,accepted=accepted,nominal_research_modified=False,promoted=False),ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
