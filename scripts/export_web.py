"""Export saved FreeCAD assets for the read-only local web catalogue.

All geometry and assembly transforms come from FCStd files. This does not
rebuild or modify any CAD model. The generated directory is self-contained.
"""

import hashlib
from html import escape
import json
from pathlib import Path
import re
import shutil
import zipfile

from build_models import App, Part, ROOT
from shared_templates import dependency_closure, VARIANTS
import AssemblyApp

DEST=ROOT/"web/generated"
LABELS={"LengthFen":"长度","WidthFen":"宽度","ThicknessFen":"厚度","HeightFen":"高度",
        "MmPerFen":"展示尺度","SlotWidthFen":"槽口宽","SlotDepthFen":"槽口深",
        "SlopeHeightFen":"欹段高度","InsetFen":"底面收杀","RollCount":"卷杀瓣数",
        "RollStepFen":"每瓣长","RollDropFen":"卷杀落差","EyeDepthFen":"栱眼深",
        "NotchWidthFen":"交口宽","NotchDepthFen":"交口深","EndSeatFen":"端部坐枓处",
        "CentreSeatFen":"中心坐枓处","InnerReachFen":"内端留长","SideReliefWidthFen":"子荫宽",
        "SideReliefDepthFen":"子荫深","QiWidthFen":"栔厚","QiHeightFen":"栔高"}


def dump(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n")


def copy_asset(path):
    rel=path.relative_to(ROOT);target=DEST/"files"/rel
    target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,target)
    if path.suffix.lower()=='.step':
        target.write_text('\n'.join(line.rstrip() for line in target.read_text().splitlines())+'\n')
    return "generated/files/"+rel.as_posix()


def zip_entry(archive,name,data):
    # Stable metadata avoids changing the bundle merely because a checkout has new mtimes.
    info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
    info.external_attr=0o644<<16
    archive.writestr(info,data)


def mesh(shape,path):
    vertices,triangles=shape.tessellate(.12)
    data={"positions":[round(c,6) for p in vertices for c in (p.x,p.y,p.z)],
          "indices":[i for t in triangles for i in t]}
    dump(DEST/path,data)
    return "generated/"+path.as_posix()


def thumbnail(shape,path,title):
    # Planar-face projection of the actual FreeCAD geometry, not a replacement model.
    direction=App.Vector(1,-1,.85);direction.normalize()
    u=App.Vector(0,0,1).cross(direction);u.normalize();v=direction.cross(u)
    bb=shape.optimalBoundingBox(False);centre=bb.Center
    def project(p):
        q=p-centre;return q.dot(u),-q.dot(v)
    corners=[App.Vector(x,y,z) for x in (bb.XMin,bb.XMax) for y in (bb.YMin,bb.YMax) for z in (bb.ZMin,bb.ZMax)]
    xy=[project(p) for p in corners];xs,ys=zip(*xy)
    scale=min(270/max(max(xs)-min(xs),1),175/max(max(ys)-min(ys),1))
    cx=(max(xs)+min(xs))/2;cy=(max(ys)+min(ys))/2
    def points(vertices):return " ".join(f"{160+(x-cx)*scale:.3f},{108+(y-cy)*scale:.3f}" for x,y in map(project,vertices))
    faces=[]
    for face in shape.Faces:
        a,b,c,d=face.ParameterRange;n=face.normalAt((a+b)/2,(c+d)/2)
        if n.dot(direction)>1e-8:faces.append((face.CenterOfMass.dot(direction),face,n))
    fragments=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 220" role="img"><title>{escape(title)}</title>']
    for _,face,n in sorted(faces,key=lambda t:t[0]):
        shade=.72+.25*max(0,n.dot(App.Vector(-.3,-.4,.85)))
        rgb=[round(c*shade) for c in (190,145,96)];color="#%02x%02x%02x"%tuple(rgb)
        verts,tris=face.tessellate(.12)
        for tri in tris:fragments.append(f'<polygon points="{points([verts[i] for i in tri])}" fill="{color}" stroke="{color}" stroke-width=".3"/>')
        for edge in face.Edges:fragments.append(f'<polyline points="{points(edge.discretize(Deflection=.15))}" fill="none" stroke="#684a30" stroke-width=".65" stroke-linejoin="round"/>')
    fragments.append('</svg>');path.parent.mkdir(parents=True,exist_ok=True);path.write_text("".join(fragments))


def final(doc):
    if hasattr(doc,"Params") and hasattr(doc.Params,"FinalObject"):
        return doc.getObject(doc.Params.FinalObject)
    items=[o for o in doc.Objects if "Shape" in o.PropertiesList and "Visibility" in o.PropertiesList and o.Visibility]
    if len(items)!=1:raise ValueError(f"{doc.Name}: expected one final result")
    return items[0]


def main():
    DEST.mkdir(parents=True,exist_ok=True)
    common=json.loads((ROOT/"data/components.json").read_text())
    common+=json.loads((ROOT/"data/advanced-components.json").read_text())
    complex_parts=json.loads((ROOT/"data/complex-components.json").read_text())
    common+=complex_parts
    historic_parts=json.loads((ROOT/'data/historic-components.json').read_text())
    common+=historic_parts
    historic_ids={s["id"] for s in historic_parts}
    template_ids={s["id"] for s in complex_parts+historic_parts}
    common_by_id={s["id"]:s for s in common}
    assembly_configs=[json.loads(p.read_text()) for p in sorted((ROOT/"data/assemblies").glob('*.json'))]
    special={k:v for a in assembly_configs for k,v in a['special_components'].items()}
    ids=sorted(set(common_by_id)|set(special))
    parts=[];documents={}
    for ident in ids:
        path=ROOT/"models"/ident/f"{ident}.FCStd";doc=App.openDocument(str(path));documents[ident]=doc
        shape=final(doc).Shape;p=doc.Params;bb=shape.optimalBoundingBox(False)
        if not shape.isValid():raise ValueError(f"{ident}: invalid geometry")
        source=common_by_id.get(ident,special.get(ident));is_special=ident in special
        kind="special" if is_special else source["kind"]
        params=[]
        for key in p.PropertiesList:
            if (key in source.get("parameters",{}) or key in source.get("shape_controls",{}) if ident in historic_ids else key=="MmPerFen" or key.endswith("Fen") or key=="RollCount" or key in source.get("parameters",{})):
                meta=source.get("parameters",{}).get(key,source.get("shape_controls",{}).get(key,{}))
                if not isinstance(meta,dict):meta={}
                params.append({"key":key,"label":meta.get("label",LABELS.get(key,key)),"value":getattr(p,key),
                               "unit":meta.get("unit","mm/材分" if key=="MmPerFen" else "瓣" if key=="RollCount" else "材分"),
                               "description":meta.get("description","专用变体参数，详见构件说明")})
        thumb=Path('thumbs')/f'{ident}.svg';thumbnail(shape,DEST/thumb,source['name'])
        parts.append({"id":ident,"name":source["name"],"kind":kind,
                      "objectRole":source.get("object_role","component_research"),"geometryFamily":source.get("geometry_family",source.get("geometry","legacy")),"evidenceScope":source.get("evidence_scope","构件研究；详见各件依据"),"manufacturingRole":source.get("manufacturing_role","component_trial"),
                      "template":ident in template_ids,"assetClass":("研究辅助对象" if source.get("asset_class")=="研究辅助对象" else "专用模型" if source.get("asset_class")=="专用模型" or is_special or kind=="reference" else "标准构件"),
                      "status":source["status"] if "geometry" in source else "比例示意" if kind=="reference" else "研究草模",
                      "tradition":source.get("tradition","宋式条文研究 / 营造法式"),
                      "geometryScope":source.get("geometry_scope","比例示意" if kind=="reference" else "构件研究草模"),
                      "scaleNote":source.get("scale_note","展示尺度1、2 mm/材分，不表示历史材等。"),
                      "sourceReferences":source.get("source_references",[{"title":"《营造法式》卷十七" if is_special else "《营造法式》卷四","url":"https://zh.wikisource.org/wiki/營造法式_(四庫全書本)/卷17" if is_special else "https://zh.wikisource.org/wiki/營造法式/第四卷"}]),
                      "version":getattr(p,"ModelVersion","0.1.0"),"scale":getattr(p,"MmPerFen",getattr(p,"OutputScale",None)),
                      "bounds":[round(bb.XLength,4),round(bb.YLength,4),round(bb.ZLength,4)],
                      "parameters":params,"assumptions":source["assumptions"],
                      "evidence":source.get("evidence","EV-009 / EV-011"),
                      "sourcePages":source.get("source_pages","卷十七·斗口跳；卷四·栱、材"),
                      "mesh":mesh(shape,Path('meshes')/f'{ident}.json'),"thumbnail":"generated/"+thumb.as_posix(),
                      "preview":copy_asset(ROOT/"previews"/ident/"views.png"),
                      "downloads":{ext:copy_asset(ROOT/"models"/ident/f"{ident}.FCStd" if ext=="FCStd" else ROOT/"exports"/ident/f"{ident}.{ext}") for ext in ("FCStd","step","stl")},
                      "notes":copy_asset(ROOT/"models"/ident/"README.md"),
                      "sourceSha256":hashlib.sha256(path.read_bytes()).hexdigest()})
    for part in parts:
        spec=common_by_id.get(part['id'],{})
        shared=spec.get('shared_template')
        if not shared:continue
        part['sharedTemplate']=shared
        source=ROOT/'models'/part['id']/(part['id']+'.FCStd')
        bundle=DEST/'files'/(part['id']+'-FreeCAD-spec.zip')
        with zipfile.ZipFile(bundle,'w',zipfile.ZIP_DEFLATED) as z:
            for dep in dependency_closure([source]):
                zip_entry(z,dep.relative_to(ROOT).as_posix(),dep.read_bytes())
                note=dep.parent/'README.md'
                if note.exists():zip_entry(z,note.relative_to(ROOT).as_posix(),note.read_bytes())
                params=dep.parent/'parameters.json'
                if params.exists():zip_entry(z,params.relative_to(ROOT).as_posix(),params.read_bytes())
            for dep in [ROOT/'data/shared-templates.json',ROOT/'docs/shared-templates.md',ROOT/'docs/shared-templates-round-two.md']:
                zip_entry(z,dep.relative_to(ROOT).as_posix(),dep.read_bytes())
            zip_entry(z,'打开说明.txt','保留目录，打开models/'+part['id']+'/'+part['id']+'.FCStd。共享形制源位于models/templates。Params为独立规格，修改后重算并重新导出。无生产补偿，未实物验证。\n')
        part['downloads']['bundle']='generated/files/'+bundle.name
    parts_by_id={p["id"]:p for p in parts}
    assemblies=[]
    for cfg in assembly_configs:
        ident=cfg['id'];folder=ROOT/"assemblies"/ident
        doc=App.openDocument(str(folder/f"{ident}.FCStd"));doc.recompute()
        instances=[];shapes=[]
        for item in cfg['instances']:
            link=doc.getObject(item['id']);shape=link.Shape.copy();shapes.append(shape)
            instances.append({"id":item['id'],"part":item['part'],"name":item['name'],"layer":item['layer'],"assetClass":parts_by_id[item['part']]["assetClass"],"machined":item.get("machined",False),"objectRole":parts_by_id[item["part"]]["objectRole"],
                              "mesh":mesh(shape,Path('meshes')/ident/f"{item['id']}.json")})
        # Read actual exploded positions from FreeCAD rather than reconstructing the assembly in JS.
        before={i['id']:doc.getObject(i['id']).Shape.BoundBox.Center for i in cfg['instances']}
        doc.Layout.ExplodeFen=cfg['exploded_step_fen'];doc.recompute()
        for inst in instances:
            delta=doc.getObject(inst['id']).Shape.BoundBox.Center-before[inst['id']]
            inst['explodeOffset']=[round(delta.x,6),round(delta.y,6),round(delta.z,6)]
        doc.Layout.ExplodeFen=0;doc.recompute()
        thumb=Path('thumbs')/f'{ident}.svg';thumbnail(Part.makeCompound(shapes),DEST/thumb,cfg['name'])
        bundle=DEST/'files'/f'{ident}-FreeCAD.zip';bundle.parent.mkdir(parents=True,exist_ok=True)
        bom=json.loads((folder/'bom.json').read_text())
        with zipfile.ZipFile(bundle,'w',zipfile.ZIP_DEFLATED) as archive:
            for filename in [f'{ident}.FCStd',f'{ident}-exploded.FCStd','README.md','bom.json']:
                zip_entry(archive,(Path('assemblies')/ident/filename).as_posix(),(folder/filename).read_bytes())
            for entry in bom:
                zip_entry(archive,entry['source'],(ROOT/entry['source']).read_bytes())
                note=ROOT/"models"/entry['part']/"README.md";zip_entry(archive,note.relative_to(ROOT).as_posix(),note.read_bytes())
            direct={ROOT/entry['source'] for entry in bom}
            for dep in dependency_closure(direct):
                if dep in direct:continue
                zip_entry(archive,dep.relative_to(ROOT).as_posix(),dep.read_bytes())
                note=dep.parent/'README.md'
                if note.exists():zip_entry(archive,note.relative_to(ROOT).as_posix(),note.read_bytes())
                params=dep.parent/'parameters.json'
                if params.exists():zip_entry(archive,params.relative_to(ROOT).as_posix(),params.read_bytes())
            if any(entry['part'] in VARIANTS for entry in bom):
                for dep in [ROOT/'data/shared-templates.json',ROOT/'docs/shared-templates.md',ROOT/'docs/shared-templates-round-two.md']:zip_entry(archive,dep.relative_to(ROOT).as_posix(),dep.read_bytes())
            if cfg.get('coordinate_unit')=='mm' and cfg.get('research_doc'):
                note=ROOT/'docs'/cfg['research_doc'];zip_entry(archive,note.relative_to(ROOT).as_posix(),note.read_bytes())
                zip_entry(archive,'data/cases/sources.json',(ROOT/'data/cases/sources.json').read_bytes())
                case=next(c for c in json.loads((ROOT/'data/cases/index.json').read_text()) if c['id']==ident)
                for relative in ['data/cases/'+case['key']+'.json','docs/cases/round-one.md','docs/cases/review.md','docs/envelopes-and-proxies.md','docs/open-issues.md']:
                    zip_entry(archive,relative,(ROOT/relative).read_bytes())
            zip_entry(archive,'打开说明.txt','解压整个压缩包，保留目录结构。在 FreeCAD 中打开 assemblies/'+ident+'/'+ident+'.FCStd。\n本包为研究模型，未打印验证。\n')
        extra_downloads={}
        if (folder/'machining.json').exists():
            extra_downloads['machining']=copy_asset(folder/'machining.json')
            printing=DEST/'files'/f'{ident}-machined-STL.zip'
            with zipfile.ZipFile(printing,'w',zipfile.ZIP_DEFLATED) as archive:
                for stl in sorted((folder/'parts').glob('*.stl')):zip_entry(archive,f'{ident}/parts/'+stl.name,stl.read_bytes())
                for name in ['bom.json','machining.json','README.md']:zip_entry(archive,f'{ident}/'+name,(folder/name).read_bytes())
                zip_entry(archive,f'{ident}/打印说明.txt','STL为加工后各实例，单位毫米、总装坐标；切片时各件移至平台。尚未加入打印公差，未实物配合验证。独立构件库下载的是未加工模板。\n')
            extra_downloads['stlBundle']='generated/files/'+printing.name
        report=json.loads((ROOT/'reports'/f'{ident}-independent-validation.json').read_text())
        copy_asset(ROOT/'reports'/f'{ident}-independent-validation.json')
        evidence=cfg.get('evidence','EV-009 / EV-010 / EV-011')
        if isinstance(evidence,list):evidence=' / '.join(evidence)
        case_data=next((c for c in json.loads((ROOT/'data/cases/index.json').read_text()) if c['id']==ident),None)
        assemblies.append({"id":ident,"name":cfg['name'],"version":cfg['version'],"status":cfg.get("display_status","局部研究装配" if ident=="ASM-002" else "研究装配"), "scale":cfg['mm_per_fen'],"physicalUnit":cfg.get("coordinate_unit","材分"),"caseEvidence":case_data["evidence"] if case_data else None,"researchDoc":copy_asset(ROOT/"docs"/cfg["research_doc"]) if cfg.get("coordinate_unit")=="mm" and cfg.get("research_doc") else None,
                           "layers":cfg.get("layers",["底部栌枓","交叠栱身","暗栔样段","上层枓","上承方材"]),
                           "sourceReferences":cfg.get("source_references",[{"title":"《营造法式》卷十七","url":"https://zh.wikisource.org/wiki/營造法式_(四庫全書本)/卷17"}]),
                           "bounds":report.get('bbox_mm_at_default_scale',report.get('bbox_mm_at_2_mm_per_fen')),"instances":instances,"bom":bom,
                           "thumbnail":"generated/"+thumb.as_posix(),"preview":copy_asset(ROOT/'previews'/ident/'assembled.png'),
                           "explodedPreview":copy_asset(ROOT/'previews'/ident/'exploded.png'),
                           "evidence":evidence,"sourcePages":cfg.get("source_pages","卷十七·十八，斗口跳构件清单；卷四·栱与枓"),
                           "assumptions":cfg.get("assumptions",["基于条文建立数字研究装配，非现存建筑测绘复原。","华栱内端、出跳斗心以及暗栔、上承方材样段尺寸包含展示假设。","继承枓的欹凹、隔口包耳和卷杀待考证内容；尚未打印及承载验证。"]),
                           "downloads":{"bundle":'generated/files/'+bundle.name,"step":copy_asset(folder/f'{ident}.step'),"bom":copy_asset(folder/'bom.json'),**extra_downloads},
                           "inventoryMatched":report.get("source_inventory_matches"),"coreInstanceCount":sum(cfg.get("source_inventory",{}).values()),
                           "validation":{"interferenceFree":all(not c['positive_volume_interferences'] for c in report['reopened_cases']),
                                         "portable":report['relative_links_portable'],"printed":False},
                           "notes":copy_asset(folder/'README.md')})
    docs=[]
    for filename,title in [('envelopes-and-proxies.md','耍头候选与关系辅助对象'),('shared-templates-round-two.md','第二轮斗栱昂共享形制'),('shared-templates.md','共享形制与建筑尺寸规格'),('references.md','资料出处表'),('scan-review.md','卷四扫描核验'),('assemblies/doukou-tiao-research.md','斗口跳选型与依据'),('advanced-components.md','昂、耍头与附属构件研究'),('assemblies/upper-ang-node.md','上昂—靴楔具体节点'),('assemblies/complex-dougong.md','五六七铺作清单与加工研究'),('cases/round-one.md','四处实物古建第一轮'),('cases/review.md','四案例集中核实清单'),('cases/ZG.md','镇国寺尺寸与待核项'),('cases/DL.md','独乐寺尺寸与待核项'),('cases/BG.md','保国寺尺寸与待核项'),('cases/FG.md','佛光寺尺寸与待核项')]:
        docs.append({'title':title,'url':copy_asset(ROOT/'docs'/filename)})
    sources=[{"title":"《营造法式》卷四","url":"https://zh.wikisource.org/wiki/營造法式/第四卷"},
             {"title":"《营造法式》卷十七","url":"https://zh.wikisource.org/wiki/營造法式_(四庫全書本)/卷17"}]
    sources+=json.loads((ROOT/"data/advanced-sources.json").read_text())
    sources+=json.loads((ROOT/"data/cases/sources.json").read_text())
    copy_asset(ROOT/"reports/advanced-independent-validation.json")
    copy_asset(ROOT/"reports/complex-templates-validation.json")
    copy_asset(ROOT/"reports/historic-templates-validation.json")
    scans=[{'name':path.stem,'url':copy_asset(path)} for path in sorted((ROOT/'references/scan-pages').glob('*.png'))]
    from export_envelopes import export_candidates
    export_candidates(parts,assemblies)
    from export_envelopes import sync_documents
    sync_documents({'docs':docs,'assemblies':assemblies})
    from export_printing import export_printing
    printing=export_printing(assemblies,parts)
    from export_buildings import export_all_buildings
    buildings=export_all_buildings()
    dump(DEST/'catalog.json',{'buildings':buildings,'printing':printing,'schemaVersion':1,'parts':parts,'assemblies':assemblies,'docs':docs,'sources':sources,'scans':scans,'geometrySource':'FreeCAD '+'.'.join(App.Version()[:3])})
    for name in list(App.listDocuments()):App.closeDocument(name)
    from refresh_web_documentation import synchronize
    synchronize()
    print(f'Exported {len(parts)} parts, {len(assemblies)} assemblies, {sum(len(a["instances"]) for a in assemblies)} instances.')


def buildings_only(cases):
    from export_buildings import export_buildings,export_registry
    for case in cases:export_buildings(case)
    entries=export_registry()
    path=DEST/'catalog.json';catalog=json.loads(path.read_text())
    catalog['buildings']=entries
    dump(path,catalog)
    print('Updated building topics only; parts, dougong assemblies and production bundles were not regenerated.')


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--buildings-only',nargs='+',choices=['ZG','DL','FG'],help='Export only selected whole-building topics, preserving all other generated assets.')
    args=parser.parse_args()
    if args.buildings_only:buildings_only(args.buildings_only)
    else:main()
