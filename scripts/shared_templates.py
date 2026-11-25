"""Native configurable shape families and independent FreeCAD Tracking variants.

Geometry is a native Part tree. Configurable inputs live on its final feature;
Params reads those INPUTS through href to avoid object-level dependency cycles.
No Python geometry proxy or uniform resizing of a shape is used.
"""
import json,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
from build_models import App,ROOT

FAMILIES={
 'STD-TIMBER':dict(prototype='CHEN-101',version='0.2.0',fields={'LengthMm':'LengthFen','ThicknessMm':'ThicknessFen','HeightMm':'HeightFen'}),
 'STD-DOU-CROSS':dict(prototype='DOU-004',version='0.3.0',kind='dou',fields={'LengthMm':'Length','WidthMm':'Width','BottomLengthMm':'BottomLength','BottomWidthMm':'BottomWidth','HeightMm':'Height','ShoulderHeightMm':'Shoulder','SlotWidthXMm':'SlotX','SlotWidthYMm':'SlotY','SlotDepthMm':'Ear'}),
 'STD-DOU-LOBED':dict(prototype='BG-ROOT',version='0.3.0',kind='lobed',fields={'LengthMm':'Length','WidthMm':'Width','BottomLengthMm':'BottomLength','BottomWidthMm':'BottomWidth','HeightMm':'Height','ShoulderHeightMm':'Shoulder','SlotWidthXMm':'SlotX','SlotWidthYMm':'SlotY','SlotDepthMm':'Ear','LobeInsetRatio':'LobeInsetRatio'}),
 'STD-GONG-RAISED':dict(prototype='ZG-HUA1',version='0.3.0',kind='gong',fields={k+'Mm':k for k in ['Length','Thickness','Height','TipHeight','Roll','Drop']}),
 'STD-GONG-FLAT':dict(prototype='ZG-MUD',version='0.3.0',kind='gong',fields={k+'Mm':k for k in ['Length','Thickness','Height','Roll','Drop']}),
 'STD-HUAHEAD-FRONT':dict(prototype='ZG-HUAHEAD',version='0.3.0',kind='gong',fields={k+'Mm':k for k in ['Rear','Front','Thickness','Height','Roll','Drop']}),
 'STD-ANG-LONG':dict(prototype='ZG-ANG1',version='0.3.0',kind='ang',fields={**{k+'Mm':k for k in ['Rear','Front','Seat','Thickness','Height','Tip']},'SlopeRatio':'Slope'})}
CASE_IDS={f'{c}-{p}':'STD-TIMBER' for c in ['ZG','DL','BG','FG'] for p in ['FANG','TI']}
CASE_IDS.update({i:'STD-DOU-CROSS' for i in ['ZG-ROOT','ZG-SMALL','FG-ROOT','FG-SMALL','DL-ROOT','DL-SMALL','BG-SMALL']})
CASE_IDS['BG-ROOT']='STD-DOU-LOBED'
CASE_IDS.update({f'{c}-{k}':'STD-GONG-RAISED' for c in ['ZG','DL','BG','FG'] for k in ['HUA1','HUA2']})
CASE_IDS.update({f'{c}-{k}':'STD-GONG-FLAT' for c in ['ZG','DL','BG','FG'] for k in ['MUD','SLOW','LING']})
CASE_IDS.update({f'{c}-HUAHEAD':'STD-HUAHEAD-FRONT' for c in ['ZG','BG','FG']})
CASE_IDS.update({f'{c}-ANG{i}':'STD-ANG-LONG' for c in ['ZG','BG','FG'] for i in [1,2]})
VARIANTS={**CASE_IDS,'DOU-004':'STD-DOU-CROSS','CHEN-101':'STD-TIMBER'}

def template_path(family):return ROOT/'models/templates'/family/(family+'.FCStd')
def result(doc):
 if hasattr(doc,'Params') and hasattr(doc.Params,'FinalObject'):return doc.getObject(doc.Params.FinalObject)
 return next(o for o in doc.Objects if 'Shape' in o.PropertiesList and 'Visibility' in o.PropertiesList and o.Visibility)

def dependency_closure(paths,base=ROOT):
 """Follow all native external FCStd links, including Tracking variant sources."""
 base=Path(base).resolve();pending=[Path(p).resolve() for p in paths];found=set()
 while pending:
  p=pending.pop()
  if p in found:continue
  assert p.is_relative_to(base),('dependency escapes project/package',p)
  assert p.is_file(),('missing CAD dependency',p)
  found.add(p)
  with zipfile.ZipFile(p) as z:xml=ET.fromstring(z.read('Document.xml'))
  for e in xml.iter():
   name=e.get('file','')
   if name.endswith('.FCStd'):pending.append((p.parent/name).resolve())
 return sorted(found)

def configure_family(doc,family,shape=None):
 cfg=FAMILIES[family];p=doc.Params;shape=shape or result(doc);unit=1 if cfg.get('kind') else p.MmPerFen
 for name,key in cfg['fields'].items():
  shape.addProperty('App::PropertyFloat',name,'Configuration','物理毫米；几何族输入，不表示历史尺寸证据')
  setattr(shape,name,getattr(p,key)*unit);shape.setPropertyStatus(name,'CopyOnChange')
 shape.addProperty('App::PropertyFloat','OutputScale','Configuration','独立输出缩尺');shape.OutputScale=1;shape.setPropertyStatus('OutputScale','CopyOnChange')
 for name,key in cfg['fields'].items():p.setExpression(key,f'href({shape.Name}.{name})/{unit}')
 p.setExpression('OutputScale' if cfg.get('kind') else 'MmPerFen',f'{unit}*href({shape.Name}.OutputScale)')
 shape.addProperty('App::PropertyString','FamilyID','Evidence');shape.FamilyID=family
 doc.Label=family+' · 可复用参数形制';doc.recompute()
 return shape

def make_link(doc,ident,original_params,final_name):
 family=VARIANTS[ident];path=template_path(family);source=next((d for d in App.listDocuments().values() if d.FileName==str(path)),None) or App.openDocument(str(path))
 source.recompute();original_params.Document.recompute()
 target=next(o for o in source.Objects if 'FamilyID' in o.PropertiesList and o.FamilyID==family)
 p=doc.copyObject(original_params,False);assert p.Name=='Params'
 p.addProperty('App::PropertyString','SharedTemplate','Reuse');p.SharedTemplate=family
 p.addProperty('App::PropertyString','FinalObject','Reuse');p.FinalObject=final_name
 p.addProperty('App::PropertyString','TemplateSource','Reuse');p.TemplateSource=path.relative_to(ROOT).as_posix()
 p.ModelVersion=FAMILIES[family]['version']
 if ident in CASE_IDS:
  p.AssetClass='标准构件 · 建筑尺寸规格'
  if family=='STD-DOU-CROSS':
   # The v2 family allows independent bottom dimensions; remove v1 equal-inset alias.
   p.setExpression('BottomWidth',None);p.setEditorMode('BottomWidth',0)
  if family=='STD-DOU-LOBED' and 'LobeInsetRatio' not in p.PropertiesList:
   p.addProperty('App::PropertyFloat','LobeInsetRatio','ShapeAssumptions','D · 当前研究近似凹入比例，不是实测');p.LobeInsetRatio=.07
 link=doc.addObject('App::Link',final_name);link.setLink(target);link.LinkTransform=True;link.LinkCopyOnChange='Tracking'
 # Materialize the native variant before binding expressions, including defaults.
 seed=next(iter(FAMILIES[family]['fields']));setattr(link,seed,getattr(target,seed)+1);doc.recompute();doc.recompute()
 if ident=='DOU-004':
  expressions={'LengthMm':'Params.LengthFen*2','WidthMm':'Params.WidthFen*2','BottomLengthMm':'(Params.LengthFen-2*Params.InsetFen)*2','BottomWidthMm':'(Params.WidthFen-2*Params.InsetFen)*2','HeightMm':'Params.HeightFen*2','ShoulderHeightMm':'Params.SlopeHeightFen*2','SlotWidthXMm':'Params.SlotWidthFen*2','SlotWidthYMm':'Params.SlotWidthFen*2','SlotDepthMm':'Params.SlotDepthFen*2','OutputScale':'Params.MmPerFen/2'}
 elif ident not in CASE_IDS:
  expressions={name:f'Params.{key}*2' for name,key in FAMILIES[family]['fields'].items()};expressions['OutputScale']='Params.MmPerFen/2'
 elif family=='STD-TIMBER':
  # Historic timber uses physical-mm Params; the public prototype uses fen.
  expressions={name:'Params.'+key.removesuffix('Fen') for name,key in FAMILIES[family]['fields'].items()};expressions['OutputScale']='Params.OutputScale'
 elif family in ['STD-DOU-CROSS','STD-DOU-LOBED']:
  expressions={name:'Params.'+('Slot' if key in ['SlotX','SlotY'] else key) for name,key in FAMILIES[family]['fields'].items()};expressions['OutputScale']='Params.OutputScale'
 else:expressions={name:'Params.'+key for name,key in FAMILIES[family]['fields'].items()};expressions['OutputScale']='Params.OutputScale'
 for key,expression in expressions.items():link.setExpression(key,expression)
 doc.recompute();doc.recompute();doc.recompute();link.Label=ident+' · '+family+' 参数规格';p.Visibility=False;link.Visibility=True
 assert link.Shape.isValid() and len(link.Shape.Solids)==1,(ident,'invalid shared variant')
 actual=dict(link.ExpressionEngine)
 for key,expression in expressions.items():assert actual.get(key,'').replace(' ','')==expression.replace(' ',''),(ident,key,'configuration binding overwritten')
 return link

def build_families(only=None):
 from build_models import box,profile,subtract
 from build_historic import geometry
 import math
 records=[]
 for filename in ['components.json','complex-components.json','historic-components.json']:records+=json.loads((ROOT/'data'/filename).read_text())
 for family,cfg in FAMILIES.items():
  if only and family not in only:continue
  spec=next(s for s in records if s['id']==cfg['prototype'])
  doc=App.newDocument(family.replace('-','_'));p=doc.addObject('App::FeaturePython','Params')
  if family=='STD-DOU-CROSS':
   defaults=dict(Length=64,Width=64,BottomLength=48,BottomWidth=48,Height=40,Shoulder=16,Ear=16,SlotX=20,SlotY=20,OutputScale=1)
  else:defaults={k:v['value'] for k,v in spec['parameters'].items()}
  if cfg.get('kind'):
   defaults['OutputScale']=1
   if cfg['kind'] in ['dou','lobed']:
    defaults['SlotX']=defaults.get('Slot',defaults.get('SlotX'));defaults['SlotY']=defaults.get('Slot',defaults.get('SlotY'))
   if cfg['kind']=='lobed':defaults['LobeInsetRatio']=.07
  for key,val in defaults.items():p.addProperty('App::PropertyFloat',key,'Implementation');setattr(p,key,val)
  if cfg.get('kind'):
   p.addProperty('App::PropertyFloat','MmPerFen','Compatibility');p.setExpression('MmPerFen','OutputScale')
   p.addProperty('App::PropertyFloat','ThicknessFen','Compatibility');p.setExpression('ThicknessFen','Thickness' if 'Thickness' in defaults else 'SlotX')
  doc.recompute()
  if family=='STD-TIMBER':final=box(doc,'Stock','P.LengthFen','P.ThicknessFen','P.HeightFen','-P.LengthFen/2','-P.ThicknessFen/2','0')
  elif cfg['kind'] in ['dou','lobed']:
   sections=[]
   for name,L,W,z in [('Bottom','P.BottomLength','P.BottomWidth','0'),('Shoulder','P.Length','P.Width','P.Shoulder'),('Top','P.Length','P.Width','P.Height')]:
    if cfg['kind']=='lobed':
     points=[]
     for i in range(64):
      angle=2*math.pi*(i+.125)/64;r=f'(1-P.LobeInsetRatio*{(1-math.cos(8*angle))/2:.17g})'
      points.append((f'({L})*{math.cos(angle)/2:.17g}*{r}',f'({W})*{math.sin(angle)/2:.17g}*{r}'))
    else:points=[(f'-({L})/2',f'-({W})/2'),(f'({L})/2',f'-({W})/2'),(f'({L})/2',f'({W})/2'),(f'-({L})/2',f'({W})/2')]
    sections.append(profile(doc,name,points,z=z))
   final=doc.addObject('Part::Loft','DouBlank');final.Sections=sections;final.Solid=True;final.Ruled=True;doc.recompute()
   for axis in ['X','Y']:
    slot='P.SlotX' if axis=='X' else 'P.SlotY'
    tool=box(doc,'Slot'+axis,'P.Length+2' if axis=='X' else slot,slot if axis=='X' else 'P.Width+2','P.Ear+1','-P.Length/2-1' if axis=='X' else f'-{slot}/2',f'-{slot}/2' if axis=='X' else '-P.Width/2-1','P.Height-P.Ear')
    final=subtract(doc,final,tool,'CutSlot'+axis)
   if cfg['kind']=='lobed':
    for name,val in [('LobeCount',8),('SampleCount',64)]:final.addProperty('App::PropertyInteger',name,'Topology');setattr(final,name,val);final.setEditorMode(name,1)
  else:
   if family in ['STD-GONG-FLAT','STD-HUAHEAD-FRONT']:p.setExpression('TipHeight','Height')
   if family=='STD-HUAHEAD-FRONT':p.setExpression('Length','Rear+Front')
   final=geometry(doc,dict(geometry=cfg['kind']))
  configure_family(doc,family,final)
  for o in doc.Objects:
   if 'Visibility' in o.PropertiesList:o.Visibility=False
  final.Visibility=True
  path=template_path(family);path.parent.mkdir(parents=True,exist_ok=True);doc.recompute();assert not [(o.Name,o.State) for o in doc.Objects if 'Invalid' in o.State or 'Error' in o.State];assert final.Shape.isValid() and len(final.Shape.Solids)==1;doc.saveAs(str(path));App.closeDocument(doc.Name)

def rebuild_variant(ident):
 """Regenerate one linked specification from authoritative JSON, no snapshots."""
 from build_models import render
 from build_doukou import export_step
 from validate_complex import close_all
 import MeshPart
 family=VARIANTS[ident]
 sources=[]
 for file in ['components.json','complex-components.json','historic-components.json']:sources+=json.loads((ROOT/'data'/file).read_text())
 spec=next(s for s in sources if s['id']==ident)
 from workflow_metadata import validate_spec
 from component_cards import plan_card
 validate_spec(spec,ROOT);card_text=plan_card(spec,ROOT)
 if spec['shared_template']['id']!=family:raise ValueError('Registry and native factory family disagree: '+ident)
 if not template_path(family).exists():raise FileNotFoundError('Missing canonical family; restore/version it explicitly before rebuilding specifications: '+family)
 # A metadata-only temporary document provides the same Params schema as legacy sources.
 meta=App.newDocument('Specification_'+ident.replace('-','_'));p=meta.addObject('App::FeaturePython','Params')
 for key,entry in spec['parameters'].items():p.addProperty('App::PropertyFloat',key,'Dimensions',entry['description']);setattr(p,key,entry['value'])
 for key,entry in spec.get('shape_controls',{}).items():p.addProperty('App::PropertyFloat',key,'ShapeAssumptions',entry['description']);setattr(p,key,entry['value'])
 for key,value in [('ModelVersion',FAMILIES[family]['version']),('CoordinateUnit','mm' if ident in CASE_IDS else 'fen'),('ComponentID',ident),('Status',spec.get('status','研究草模')),('AssetClass',spec['asset_class']),('ObjectRole',spec.get('object_role','component_research')),('GeometryFamily',family),('EvidenceScope',spec.get('evidence_scope',spec.get('geometry_scope','共享研究规格'))),('ManufacturingRole',spec.get('manufacturing_role','component_trial')),('Evidence',spec.get('evidence','')),('Assumptions','\n'.join(spec['assumptions']))]:p.addProperty('App::PropertyString',key,'Evidence');setattr(p,key,value)
 if ident in CASE_IDS:
  for key,exp in [('MmPerFen','OutputScale'),('ThicknessFen','Thickness' if 'Thickness' in p.PropertiesList else 'Slot')]:p.addProperty('App::PropertyFloat',key,'Compatibility');p.setExpression(key,exp);p.setEditorMode(key,2)
 if family in ['STD-GONG-FLAT','STD-HUAHEAD-FRONT']:p.setExpression('TipHeight','Height');p.setEditorMode('TipHeight',1)
 if family=='STD-HUAHEAD-FRONT':p.setExpression('Length','Rear+Front');p.setEditorMode('Length',1)
 folder=ROOT/'models'/ident;folder.mkdir(parents=True,exist_ok=True);doc=App.newDocument(ident.replace('-','_'));doc.Label=spec['name']+' · 共享参数规格';stage=folder/('.'+ident+'-staging.FCStd');doc.saveAs(str(stage))
 final_name='CutY' if ident in CASE_IDS and family in ['STD-DOU-CROSS','STD-DOU-LOBED'] else 'CutSlotY' if ident=='DOU-004' else 'Stock'
 link=make_link(doc,ident,p,final_name);cases=[]
 key='OutputScale' if ident in CASE_IDS else 'MmPerFen';original=getattr(doc.Params,key)
 for scale in ([.05,.1] if ident in CASE_IDS else [1,2]):
  setattr(doc.Params,key,scale);doc.recompute();assert link.Shape.isValid() and len(link.Shape.Solids)==1
  assert all(o.FullyConstrained for o in doc.Objects if o.TypeId=='Sketcher::SketchObject')
  b=link.Shape.optimalBoundingBox(False);cases.append(dict(output_scale=scale,bbox_mm=[b.XLength,b.YLength,b.ZLength],volume_mm3=link.Shape.Volume))
 for current,initial in zip(cases[1]['bbox_mm'],cases[0]['bbox_mm']):assert abs(current-2*initial)<1e-4,(ident,'output scale not driving geometry')
 assert abs(cases[1]['volume_mm3']/cases[0]['volume_mm3']-8)<1e-5,(ident,'volume scale mismatch')
 setattr(doc.Params,key,original);doc.recompute();doc.saveAs(str(folder/(ident+'.FCStd')))
 out=ROOT/'exports'/ident;out.mkdir(parents=True,exist_ok=True);export_step(link.Shape,out/(ident+'.step'));mesh=MeshPart.meshFromShape(Shape=link.Shape,LinearDeflection=.06,AngularDeflection=.2,Relative=False);assert mesh.isSolid();mesh.write(str(out/(ident+'.stl')))
 preview=ROOT/'previews'/ident;preview.mkdir(parents=True,exist_ok=True);render(link.Shape,preview/'views.png',ident+' | SHARED PARAMETRIC VARIANT | '+FAMILIES[family]['version']);close_all();stage.unlink(missing_ok=True)
 (folder/'README.md').write_text(card_text)
 return dict(id=ident,shared_template=family,cases=cases,fully_constrained=True,valid=True,printed=False)
