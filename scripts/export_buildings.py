"""Export the saved building sources; called by the project's export_web.py."""
import hashlib
import json
import math
import zipfile
import tempfile
from pathlib import Path
from html import escape
from build_models import App, Part, ROOT
import AssemblyApp
import MeshPart
from build_buildings import dump
from validate_buildings import bbox


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def export_buildings(case="FG"):
    from export_web import copy_asset, zip_entry, dump as webdump
    cfg=json.loads((ROOT/'data/buildings'/(case+'.json')).read_text())
    base=ROOT/'web/generated/buildings';base.mkdir(parents=True,exist_ok=True)
    result={**cfg,'variants':[],'geometrySource':'FreeCAD '+'.'.join(App.Version()[:3])}
    differences=json.loads((ROOT/'reports/buildings'/(case+'-differences.json')).read_text())
    result['differences']=differences
    for variant in cfg['variants']:
        ident=variant['id'];folder=ROOT/'assemblies/buildings'/ident
        source=folder/(ident+'.FCStd')
        reportpath=ROOT/'reports/buildings'/(ident+'-validation.json')
        report=json.loads(reportpath.read_text());assert report['source_sha256']==sha(source),'stale validation'
        reg=json.loads((folder/'members.json').read_text())
        doc=App.openDocument(str(source));doc.recompute();assert doc.Params.Explode==0
        shapes={m['id']:doc.getObject(m['object']).Shape.copy() for m in reg['members']}
        instances=[];meshes={}
        for m in reg['members']:
            shape=shapes[m['id']];vertices,triangles=shape.tessellate(.18)
            meshes[m['id']]={'positions':[round(c,6) for p in vertices for c in (p.x,p.y,p.z)],'indices':[i for t in triangles for i in t]}
            instances.append({**m,'part':m['id'],'assetClass':'专用模型','mesh':f'generated/buildings/{ident}-meshes.json#{m["id"]}',
                              'bounds':bbox(shape),'volume':shape.Volume,'explodeOffset':None})
        doc.Params.Explode=1;doc.recompute()
        for item in instances:
            original=shapes[item['id']].optimalBoundingBox(False).Center;exploded=doc.getObject(item['object']).Shape.optimalBoundingBox(False).Center
            delta=exploded-original;item['explodeOffset']=[delta.x,delta.y,delta.z]
        doc.Params.Explode=0;doc.recompute()
        webdump(base/(ident+'-meshes.json'),meshes)
        compound=Part.makeCompound(list(shapes.values()))
        step=folder/(ident+'-unmachined.step');compound.exportStep(str(step))
        step.write_text('\n'.join(line.rstrip() for line in step.read_text().splitlines())+'\n')
        imported=Part.read(str(step));assert len(imported.Solids)==len(compound.Solids)
        assert abs(imported.Volume/compound.Volume-1)<1e-6
        stl=folder/(ident+'-unmachined.stl')
        m=MeshPart.meshFromShape(Shape=compound,LinearDeflection=.18,AngularDeflection=.3,Relative=False);m.write(str(stl))
        preview=base/(ident+'-overview.svg')
        thumbnail(shapes,reg,preview,variant['name'])
        bundle=ROOT/'web/generated/files'/f'{ident}-FreeCAD.zip';bundle.parent.mkdir(parents=True,exist_ok=True)
        files=[source,folder/'members.json',folder/'README.md',ROOT/'data/buildings'/(case+'.json'),ROOT/'docs/buildings'/(case+'.md'),ROOT/'docs/buildings/README.md',reportpath,ROOT/'reports/buildings'/(case+'-differences.json'),ROOT/'scripts/build_buildings.py',ROOT/'scripts/build_models.py']
        if case!='FG':
            files=[p for p in files if p.name!='build_buildings.py']+[ROOT/'scripts/build_buildings.py',ROOT/'scripts/building_study_core.py',ROOT/'scripts'/('build_'+case.lower()+'_building.py'),ROOT/'scripts/validate_building_studies.py',ROOT/'scripts/validate_buildings.py',ROOT/'scripts/building_brackets.py',ROOT/'scripts/check_building_brackets.py',ROOT/'scripts/check_building_connections.py',ROOT/'docs/buildings/ZG-DL-remediation.md',ROOT/'docs/buildings/ZG-DL-remediation-delivery.md',ROOT/'reports/buildings/ZG-DL-remediation-validation.json']
        builder='build_buildings.py' if case=='FG' else 'build_'+case.lower()+'_building.py'
        with zipfile.ZipFile(bundle,'w') as z:
            for path in files:zip_entry(z,path.relative_to(ROOT).as_posix(),path.read_bytes())
            zip_entry(z,'打开说明.txt',f'打开assemblies/buildings/{ident}/{ident}.FCStd；全部几何依赖已内置，无外部CAD链接。Params修改实物mm参数，OutputScale控制缩尺。示意屋面轮廓、椽列数量变化须在项目环境重运行{builder}。只用已核的默认研究规格，不作承载或加工依据；所有交叠未加工。\n')
        # Verify the actual delivered ZIP, not merely a pre-zip directory copy.
        with tempfile.TemporaryDirectory(prefix='yingzao-building-bundle-') as tmp:
            with zipfile.ZipFile(bundle) as z:
                assert z.testzip() is None
                assert all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in z.namelist())
                z.extractall(tmp)
            moved=App.openDocument(str(Path(tmp)/source.relative_to(ROOT)));moved.recompute()
            for item in instances:
                assert moved.getObject(item['object']).Shape.isValid()
                assert abs(moved.getObject(item['object']).Shape.Volume/item['volume']-1)<1e-7
            App.closeDocument(moved.Name)
        output_report=dict(variant=ident,source_sha256=sha(source),step_solids=len(imported.Solids),step_volume_matches=True,
                           mesh_member_count=len(meshes),actual_zip_reopened=True,self_contained=True,
                           bundle_sha256=sha(bundle),stl_scope='整殿未加工研究几何，含交叠；不是直接可装配的打印生产包',printed=False)
        exportreport=ROOT/'reports/buildings'/(ident+'-export.json');dump(exportreport,output_report)
        downloads={'bundle':f'generated/files/{bundle.name}','step':copy_asset(step),'stl':copy_asset(stl),'members':copy_asset(folder/'members.json'),
                   'report':copy_asset(reportpath),'exportReport':copy_asset(exportreport),'evidence':copy_asset(ROOT/'data/buildings'/(case+'.json')),'notes':copy_asset(ROOT/'docs/buildings'/(case+'.md'))}
        result['variants'].append({**variant,'instances':instances,'layers':reg['layers'],'bounds':[compound.BoundBox.XLength,compound.BoundBox.YLength,compound.BoundBox.ZLength],
                                   'bracketRecipe':reg.get('bracket_recipe'),'connectionSummary':{k:report.get(k) for k in ['seat_status_counts','continuous_fang_checks','source_height_datum','rafter_end_zone_gaps','bracket_children_checked']},'sourceSha256':sha(source),'preview':f'generated/buildings/{preview.name}','downloads':downloads,
                                   'validation':{k:report[k] for k in ['all_saved_members_valid_closed','half_scale_coordinates_and_volumes','native_explosion_preserves_shapes','moved_directory_reopen']},
                                   'intersectionCount':len(report['positive_volume_primary_intersections']),'exportValidation':output_report})
        App.closeDocument(doc.Name)
        print('EXPORTED BUILDING',ident,len(instances),'members',flush=True)
    for name in [case+'.md','README.md']:copy_asset(ROOT/'docs/buildings'/name)
    webdump(base/('index.json' if case=='FG' else case+'-index.json'),result)
    return dict(id=cfg['id'],name=cfg['name'],url='buildings.html',data='generated/buildings/'+('index.json' if case=='FG' else case+'-index.json'),variantCount=len(result['variants']))


def thumbnail(shapes,reg,path,title):
    # Small evidence preview of saved structural shapes, no substitute geometry.
    d=App.Vector(1,-1,.85);d.normalize();u=App.Vector(0,0,1).cross(d);u.normalize();v=d.cross(u)
    pieces=[];points=[]
    for item in reg['members']:
        if item['layer']>4:continue
        shape=shapes[item['id']];vertices,triangles=shape.tessellate(.8)
        for tri in triangles:
            a,b,c=[vertices[i] for i in tri];normal=(b-a).cross(c-a)
            if normal.dot(d)<=0:continue
            p=[(q.dot(u),-q.dot(v)) for q in [a,b,c]];points+=p
            pieces.append(((a+b+c).dot(d)/3,p,item['layer']))
    xs,ys=zip(*points);scale=min(920/(max(xs)-min(xs)),580/(max(ys)-min(ys)))
    cx,cy=(max(xs)+min(xs))/2,(max(ys)+min(ys))/2
    colors=['#9c7250','#b59061','#a67b52','#8f6746','#b09c73']
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 660"><title>{escape(title)} · FreeCAD木构投影</title><rect width="1000" height="660" fill="#edf1e9"/>']
    for _,p,layer in sorted(pieces,key=lambda item:item[0]):
        xy=' '.join(f'{500+(x-cx)*scale:.2f},{315+(y-cy)*scale:.2f}' for x,y in p)
        out.append(f'<polygon points="{xy}" fill="{colors[layer]}" stroke="{colors[layer]}" stroke-width=".2"/>')
    out.append('<text x="30" y="630" fill="#53634b" font-size="18">FreeCAD · 木构研究复原 · 含推断 / 未加工接头</text></svg>')
    path.write_text(''.join(out))


def export_registry():
    from export_web import dump as webdump
    registry=json.loads((ROOT/'data/buildings/index.json').read_text())
    entries=[]
    for item in registry['buildings']:
        path=ROOT/'web'/item['data']
        if not path.is_file():raise FileNotFoundError(f"Missing exported building: {path}; export this case first")
        data=json.loads(path.read_text())
        entries.append(dict(**item,variantCount=len(data['variants'])))
    webdump(ROOT/'web/generated/buildings/registry.json',dict(schemaVersion=1,defaultBuilding='BLD-FG',buildings=entries))
    return [dict(id=i['id'],name=i['name'],url='buildings.html?building='+i['id'],data=i['data'],variantCount=i['variantCount']) for i in entries]


def export_all_buildings():
    registry=json.loads((ROOT/'data/buildings/index.json').read_text())
    for item in registry['buildings']:export_buildings(item['code'])
    return export_registry()


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('case',nargs='?',default='FG',choices=['FG','ZG','DL'])
    export_buildings(parser.parse_args().case)
