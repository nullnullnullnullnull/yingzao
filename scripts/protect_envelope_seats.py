"""Native, conservative stock lands derived from the saved research contacts.

These are machining protection zones for one research context, not historical
joinery. Full-height lands avoid thin lips. Each land is clipped to the nominal
parameter envelope before union with the D-grade side profile.
"""
import hashlib,json
from build_models import App,ROOT,box
from shared_templates import dependency_closure
from envelope_contacts import patches

def protect(doc,blank,spec,asm):
 cfg=json.loads((ROOT/'data/assemblies'/f'{asm}.json').read_text());item=next(i for i in cfg['instances'] if i['part']==spec['id']);assert item['rotation_z']==0
 path=ROOT/'assemblies'/asm/f'{asm}.FCStd';source=App.openDocument(str(path));source.recompute();scale=cfg['mm_per_fen'];origin=[float(item[k]) for k in 'xyz'];width=doc.Params.Thickness;zones=[];solids=[blank]
 group=doc.addObject('App::DocumentObjectGroup','ProtectedSeats');group.Label='原接触足迹保护区 · 非历史榫卯'
 nominal=box(doc,'NominalEnvelope','P.Length','P.Thickness','P.Height','-P.Length/2','-P.Thickness/2','0');group.addObject(nominal)
 for peer in cfg['instances']:
  if peer['id']==item['id'] or peer['part'].endswith('-SUPPORT'):continue
  for face,n in patches(source.getObject(item['id']).Shape,source.getObject(peer['id']).Shape):
   bounds=face.optimalBoundingBox(False);x0=bounds.XMin/scale-origin[0];x1=bounds.XMax/scale-origin[0];y0=bounds.YMin/scale-origin[1];y1=bounds.YMax/scale-origin[1]
   if x1-x0<1e-4:
    if n.x>0:x0-=width
    else:x1+=width
   if y1-y0<1e-4:
    if n.y>0:y0-=width
    else:y1+=width
   key=f'Seat{len(zones)+1:02}';values=dict(XMin=x0,XMax=x1,YMin=y0,YMax=y1)
   for name,value in values.items():
    prop=key+name;doc.Params.addProperty('App::PropertyFloat',prop,'Registered seat zones','当前研究装配固定保护坐标，实物毫米；重定规格须重新登记');setattr(doc.Params,prop,value);doc.Params.setEditorMode(prop,1)
   stock=box(doc,key+'Blank',f'P.{key}XMax-P.{key}XMin+2*P.SeatMargin',f'P.{key}YMax-P.{key}YMin+2*P.SeatMargin','P.Height',f'P.{key}XMin-P.SeatMargin',f'P.{key}YMin-P.SeatMargin','0');group.addObject(stock)
   clipped=doc.addObject('Part::Common',key);clipped.Base=stock;clipped.Tool=nominal;clipped.Refine=True;group.addObject(clipped);doc.recompute();assert clipped.Shape.Volume>1e-6
   solids.append(clipped);zones.append(dict(id=key,peer=peer['id'],normal=list(n),original_contact_area_mm2=face.Area,physical_xy_mm=values))
 result=doc.addObject('Part::MultiFuse','Stock');result.Shapes=solids;result.Refine=True;doc.recompute()
 fingerprints={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in dependency_closure([path])}
 doc.Params.addProperty('App::PropertyString','SeatContextFingerprint','Evidence');doc.Params.SeatContextFingerprint=json.dumps(fingerprints,sort_keys=True)
 doc.Params.addProperty('App::PropertyString','SeatContext','Evidence');doc.Params.SeatContext=asm+'; 保护原研究接触，不构成历史或承载认证；改变尺寸需重新验证'
 return result,zones
