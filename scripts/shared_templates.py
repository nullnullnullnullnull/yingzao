"""Native configurable shape families and independent FreeCAD Tracking variants.

Geometry is a native Part tree. Configurable inputs live on its final feature;
Params reads those INPUTS through href to avoid object-level dependency cycles.
No Python geometry proxy or uniform resizing of a shape is used.
"""
import json,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
from build_models import App,ROOT

FAMILIES={
 'STD-TIMBER':dict(prototype='CHEN-101',fields={'LengthMm':'LengthFen','ThicknessMm':'ThicknessFen','HeightMm':'HeightFen'}),
 'STD-DOU-CROSS':dict(prototype='DOU-004',fields={'LengthMm':'LengthFen','WidthMm':'WidthFen','HeightMm':'HeightFen','BottomInsetMm':'InsetFen','ShoulderHeightMm':'SlopeHeightFen','SlotWidthMm':'SlotWidthFen','SlotDepthMm':'SlotDepthFen'})}
CASE_IDS={f'{c}-{p}':'STD-TIMBER' for c in ['ZG','DL','BG','FG'] for p in ['FANG','TI']}
CASE_IDS.update({i:'STD-DOU-CROSS' for i in ['ZG-ROOT','ZG-SMALL','FG-ROOT','FG-SMALL']})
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
 cfg=FAMILIES[family];p=doc.Params;shape=shape or result(doc);unit=p.MmPerFen
 for name,key in cfg['fields'].items():
  shape.addProperty('App::PropertyFloat',name,'Configuration','物理毫米；几何族输入，不表示历史尺寸证据')
  setattr(shape,name,getattr(p,key)*unit);shape.setPropertyStatus(name,'CopyOnChange')
 shape.addProperty('App::PropertyFloat','OutputScale','Configuration','独立输出缩尺');shape.OutputScale=1;shape.setPropertyStatus('OutputScale','CopyOnChange')
 for name,key in cfg['fields'].items():p.setExpression(key,f'href({shape.Name}.{name})/{unit}')
 p.setExpression('MmPerFen',f'{unit}*href({shape.Name}.OutputScale)')
 shape.addProperty('App::PropertyString','FamilyID','Evidence');shape.FamilyID=family
 doc.Label=family+' · 可复用参数形制';doc.recompute()
 return shape

def make_link(doc,ident,original_params,final_name):
 family=VARIANTS[ident];path=template_path(family);source=next((d for d in App.listDocuments().values() if d.FileName==str(path)),None) or App.openDocument(str(path))
 target=next(o for o in source.Objects if 'FamilyID' in o.PropertiesList and o.FamilyID==family)
 p=doc.copyObject(original_params,False);assert p.Name=='Params'
 p.addProperty('App::PropertyString','SharedTemplate','Reuse');p.SharedTemplate=family
 p.addProperty('App::PropertyString','FinalObject','Reuse');p.FinalObject=final_name
 p.addProperty('App::PropertyString','TemplateSource','Reuse');p.TemplateSource=path.relative_to(ROOT).as_posix()
 p.ModelVersion='0.2.0'
 if ident in CASE_IDS:
  p.AssetClass='标准构件 · 建筑尺寸规格'
  if family=='STD-DOU-CROSS':
   p.setExpression('BottomWidth','Width-Length+BottomLength');p.setEditorMode('BottomWidth',1)
 link=doc.addObject('App::Link',final_name);link.setLink(target);link.LinkTransform=True;link.LinkCopyOnChange='Tracking'
 # Materialize the native variant before binding expressions, including defaults.
 link.LengthMm=target.LengthMm+1;doc.recompute();doc.recompute()
 if ident not in CASE_IDS:
  expressions={name:f'Params.{key}*2' for name,key in FAMILIES[family]['fields'].items()};expressions['OutputScale']='Params.MmPerFen/2'
 elif family=='STD-TIMBER':expressions={'LengthMm':'Params.Length','ThicknessMm':'Params.Thickness','HeightMm':'Params.Height','OutputScale':'Params.OutputScale'}
 else:expressions={'LengthMm':'Params.Length','WidthMm':'Params.Width','HeightMm':'Params.Height','BottomInsetMm':'(Params.Length-Params.BottomLength)/2','ShoulderHeightMm':'Params.Shoulder','SlotWidthMm':'Params.Slot','SlotDepthMm':'Params.Ear','OutputScale':'Params.OutputScale'}
 for key,expression in expressions.items():link.setExpression(key,expression)
 doc.recompute();doc.recompute();doc.recompute();link.Label=ident+' · '+family+' 参数规格';p.Visibility=False;link.Visibility=True
 assert link.Shape.isValid() and len(link.Shape.Solids)==1,(ident,'invalid shared variant')
 return link

def build_families():
 from build_models import make_dou,box
 for family,cfg in FAMILIES.items():
  filename='components.json' if cfg['prototype']=='DOU-004' else 'complex-components.json'
  spec=next(s for s in json.loads((ROOT/'data'/filename).read_text()) if s['id']==cfg['prototype'])
  doc=App.newDocument(family.replace('-','_'));p=doc.addObject('App::FeaturePython','Params')
  for key,meta in spec['parameters'].items():p.addProperty('App::PropertyFloat',key,'Implementation',meta['description']);setattr(p,key,meta['value'])
  if family=='STD-DOU-CROSS':final=make_dou(doc,spec)
  else:final=box(doc,'Stock','P.LengthFen','P.ThicknessFen','P.HeightFen','-P.LengthFen/2','-P.ThicknessFen/2','0')
  configure_family(doc,family,final)
  for o in doc.Objects:
   if 'Visibility' in o.PropertiesList:o.Visibility=False
  final.Visibility=True
  path=template_path(family);path.parent.mkdir(parents=True,exist_ok=True);doc.recompute();doc.saveAs(str(path));App.closeDocument(doc.Name)

def rebuild_variant(ident):
 """Regenerate one linked specification from authoritative JSON, no snapshots."""
 from build_models import render
 from build_doukou import export_step
 from validate_complex import close_all
 import MeshPart
 family=VARIANTS[ident]
 if not template_path(family).exists():build_families()
 sources=[]
 for file in ['components.json','complex-components.json','historic-components.json']:sources+=json.loads((ROOT/'data'/file).read_text())
 spec=next(s for s in sources if s['id']==ident)
 # A metadata-only temporary document provides the same Params schema as legacy sources.
 meta=App.newDocument('Specification_'+ident.replace('-','_'));p=meta.addObject('App::FeaturePython','Params')
 for key,entry in spec['parameters'].items():p.addProperty('App::PropertyFloat',key,'Dimensions',entry['description']);setattr(p,key,entry['value'])
 for key,value in [('ModelVersion','0.2.0'),('CoordinateUnit','mm' if ident in CASE_IDS else 'fen'),('ComponentID',ident),('Status',spec.get('status','研究草模')),('AssetClass',spec['asset_class']),('Evidence',spec.get('evidence','')),('Assumptions','\n'.join(spec['assumptions']))]:p.addProperty('App::PropertyString',key,'Evidence');setattr(p,key,value)
 if ident in CASE_IDS:
  for key,exp in [('MmPerFen','OutputScale'),('ThicknessFen','Thickness' if 'Thickness' in p.PropertiesList else 'Slot')]:p.addProperty('App::PropertyFloat',key,'Compatibility');p.setExpression(key,exp);p.setEditorMode(key,2)
 folder=ROOT/'models'/ident;folder.mkdir(parents=True,exist_ok=True);doc=App.newDocument(ident.replace('-','_'));doc.Label=spec['name']+' · 共享参数规格';stage=folder/('.'+ident+'-staging.FCStd');doc.saveAs(str(stage))
 final_name='CutY' if ident in CASE_IDS and family=='STD-DOU-CROSS' else 'CutSlotY' if ident=='DOU-004' else 'Stock'
 link=make_link(doc,ident,p,final_name);cases=[]
 key='OutputScale' if ident in CASE_IDS else 'MmPerFen';original=getattr(doc.Params,key)
 for scale in ([.05,.1] if ident in CASE_IDS else [1,2]):
  setattr(doc.Params,key,scale);doc.recompute();assert link.Shape.isValid() and len(link.Shape.Solids)==1
  assert all(o.FullyConstrained for o in doc.Objects if o.TypeId=='Sketcher::SketchObject')
  b=link.Shape.optimalBoundingBox(False);cases.append(dict(output_scale=scale,bbox_mm=[b.XLength,b.YLength,b.ZLength],volume_mm3=link.Shape.Volume))
 setattr(doc.Params,key,original);doc.recompute();doc.saveAs(str(folder/(ident+'.FCStd')))
 out=ROOT/'exports'/ident;out.mkdir(parents=True,exist_ok=True);export_step(link.Shape,out/(ident+'.step'));mesh=MeshPart.meshFromShape(Shape=link.Shape,LinearDeflection=.06,AngularDeflection=.2,Relative=False);assert mesh.isSolid();mesh.write(str(out/(ident+'.stl')))
 preview=ROOT/'previews'/ident;preview.mkdir(parents=True,exist_ok=True);render(link.Shape,preview/'views.png',ident+' | SHARED PARAMETRIC VARIANT | v0.2');close_all();stage.unlink(missing_ok=True)
 return dict(id=ident,shared_template=family,cases=cases,fully_constrained=True,valid=True,printed=False)
