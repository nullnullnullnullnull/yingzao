"""Native FreeCAD straight/lap/pin/inclined calibration fixtures, gap ladder."""
import json
from pathlib import Path
from build_models import App,Part,ROOT,profile,render
from build_doukou import export_step
from build_production import prop,apply_compensation
from register_production import scan_contacts,dump,assert_research_unchanged
from validate_complex import close_all
import AssemblyApp,MeshPart

def cuboid(doc,name,L,W,H,x,y,z):
 o=doc.addObject('Part::Box',name)
 for k,v in [('Length',L),('Width',W),('Height',H),('Placement.Base.x',x),('Placement.Base.y',y),('Placement.Base.z',z)]:o.setExpression(k,f'({v})*PrintProfile.OutputScaleFactor')
 doc.recompute();return o

def cut(doc,name,base,tool):
 o=doc.addObject('Part::Cut',name);o.Base=base;o.Tool=tool;o.Refine=True;doc.recompute();return o

def incline(doc,name,pts):
 s=profile(doc,name+'Profile',[(str(x),str(z)) for x,z in pts],vertical=True);o=doc.addObject('Part::Extrusion',name);o.Base=s;o.DirMode='Normal';o.Solid=True;o.setExpression('LengthFwd','8*PrintProfile.OutputScaleFactor');doc.recompute();return o

def build(kind):
 folder=ROOT/'production/calibration';folder.mkdir(parents=True,exist_ok=True);doc=App.newDocument('CAL_'+kind);doc.Label='配合试样 '+kind;p=doc.addObject('App::FeaturePython','PrintProfile')
 for key,value in [('FitClearanceMm',0),('BlindDepthAllowanceMm',0),('OutputScaleFactor',1),('ExplodeStepMm',0),('EdgeReliefFactor',.5),('ToolOutwardMm',.01)]:prop(p,key,value)
 p.setEditorMode('ToolOutwardMm',1)
 params=doc.addObject('App::FeaturePython','Params');prop(params,'MmPerFen',1);params.setExpression('MmPerFen','PrintProfile.OutputScaleFactor');prop(params,'ThicknessFen',8);doc.recompute()
 depth=None
 if kind=='SLOT':
  blank=cuboid(doc,'FemaleBlank',24,20,10,-12,-10,0);slot=cuboid(doc,'NominalSlot',26,10,10,-13,-5,2);female=cut(doc,'FemaleNominal',blank,slot);male=cuboid(doc,'MaleNominal',20,10,8,-10,-5,2)
 elif kind=='LAP':
  blank=cuboid(doc,'FemaleBlank',8,24,10,-4,-12,0);slot=cuboid(doc,'NominalSlot',10,8,6,-5,-4,5);female=cut(doc,'FemaleNominal',blank,slot);male=cuboid(doc,'MaleNominal',20,8,5,-10,-4,5)
 elif kind=='PIN':
  blank=cuboid(doc,'FemaleBlank',20,20,12,-10,-10,0);slot=cuboid(doc,'NominalHole',4,6,14,-2,-3,2);female=cut(doc,'FemaleNominal',blank,slot);male=cuboid(doc,'MaleNominal',4,6,14,-2,-3,2)
  tool=cuboid(doc,'BlindDepthTool',4,6,'14+PrintProfile.BlindDepthAllowanceMm/PrintProfile.OutputScaleFactor',-2,-3,'2-PrintProfile.BlindDepthAllowanceMm/PrintProfile.OutputScaleFactor');depth=cut(doc,'FemaleDepth',female,tool)
 else:
  blank=cuboid(doc,'FemaleBlank',24,20,20,-12,-10,0)
  slot=incline(doc,'InclinedSlot',[(-11,1.5),(11,12.5),(11,22),(-11,22)]);female=cut(doc,'FemaleNominal',blank,slot)
  male=incline(doc,'MaleNominal',[(-10,2),(10,12),(10,16),(-10,6)])
  # Cut slot width is 8; male side planes are y=+/-4.
 parts={'CAL-M':dict(kind='gong'),'PIN-CAL':dict(kind='accessory'),'CAL-F':dict(kind='dou')};items={'Male':dict(id='Male',part='PIN-CAL' if kind=='PIN' else 'CAL-M',rotation_z=0),'Female':dict(id='Female',part='CAL-F',rotation_z=0)}
 refs={'Male':male,'Female':female};contacts=scan_contacts(items,{k:o.Shape for k,o in refs.items()},parts);finals={'Male':male,'Female':depth or female}
 group=doc.addObject('App::DocumentObjectGroup','Compensation');ops=apply_compensation(doc,group,refs,finals,contacts)
 assembly=doc.addObject('Assembly::AssemblyObject','Assembly');assembly.Type='Assembly'
 for k in refs:
  link=doc.addObject('App::Link',k);link.setLink(finals[k]);link.LinkTransform=True;assembly.addObject(link)
 doc.recompute()
 for o in doc.Objects:
  if 'Visibility' in o.PropertiesList:o.Visibility=False
 assembly.Visibility=True;doc.Male.Visibility=True;doc.Female.Visibility=True
 fixtures=[]
 for gap in [0,.1,.2,.3]:
  p.FitClearanceMm=gap;doc.recompute();label=f'CAL-{kind}-gap{round(gap*1000):03}';target=folder/label;target.mkdir(exist_ok=True);doc.saveAs(str(target/f'{label}.FCStd'))
  shapes={k:doc.getObject(k).Shape for k in refs}
  for k,s in shapes.items():
   assert s.isValid() and s.isClosed() and len(s.Solids)==1,(kind,gap,k)
   m=MeshPart.meshFromShape(Shape=s,LinearDeflection=.025,AngularDeflection=.15,Relative=False);assert m.isSolid() and not m.hasNonManifolds(),(kind,gap,k);m.write(str(target/f'{k}.stl'))
  export_step(Part.makeCompound(list(shapes.values())),target/f'{label}.step')
  if gap==.2:render(Part.makeCompound(list(shapes.values())),target/'views.png',label+' | total gap mm; UNCALIBRATED')
  fixtures.append(dict(id=label,kind=kind,gap_mm=gap,source=str((target/f'{label}.FCStd').relative_to(ROOT)),parts=['Male','Female'],blind_depth_supported=kind=='PIN'))
 dump(folder/f'CAL-{kind}-interfaces.json',dict(contacts=contacts,operations=ops));close_all();print('COUPONS',kind,len(fixtures),flush=True);return fixtures

def main():
 assert_research_unchanged();rows=[]
 for kind in ['SLOT','LAP','PIN','SLOPE']:rows+=build(kind)
 dump(ROOT/'production/calibration/index.json',dict(fixtures=rows,units='mm',calibrated=False,printed=False,labeling='Print each named pair separately; label the physical parts by filename before mixing.',definition='total gap; paired walls half each; blind allowance independently set in PIN PrintProfile'))
 (ROOT/'production/calibration/README.md').write_text('''# 配合间隙阶梯试样

四类：直槽SLOT、交叉口LAP、矩形栓与盲孔PIN、斜面支承SLOPE。每类0/0.1/0.2/0.3毫米总间隙，共16对；每对含独立FreeCAD、Male/Female STL与STEP。分批打印并按文件名标记实物，避免混淆。

修改FreeCAD的PrintProfile.FitClearanceMm后必须重新导出。PIN另支持BlindDepthAllowanceMm，默认0；深度余量按最终毫米增加孔深，不移动榫头。SLOPE保留斜承面，只补侧壁。

所有试样均用与生产装配相同的面绑定/配合区切除机制生成。原始接触区外另有随间隙变化的局部边缘让位，防止零厚度细边；不是整件缩放。

尚未指定设备、材料、层高和打印方向，也未经实测；间隙数值是试样梯度，不是生产推荐值。试印时记录设备、材料、切片版本、方向、测量尺寸、插入力与拆装次数，再建立命名工艺配置。
''');assert_research_unchanged()
if __name__=='__main__':main()
