"""One-time migration of v0.1 pilot and original viewer. Standard library only."""
import argparse, json, re, zipfile
from pathlib import Path

def load_inputs(pilot_zip, viewer):
    with zipfile.ZipFile(pilot_zip) as z:
        pilot=json.loads(z.read('atlas_data_v01/pilot.json'))
        vocabulary=json.loads(z.read('atlas_data_v01/vocabulary.json'))
    text=Path(viewer).read_text(encoding='utf-8')
    # Original v0.1 uses JS string literals with single quotes and no escaped apostrophes.
    def array_rows(s):
        return [json.loads(row.replace("'",'"')) for row in re.findall(r"\[(?:'[^']*'|null|\d+)(?:,(?:'[^']*'|null|\d+))+\]",s)]
    rows=array_rows(text.split('const data=[',1)[1].split('const groupOf=',1)[0]); assert len(rows)==47
    edges=array_rows(text.split('const links=nodes',1)[1].split('.forEach(([a,b,kind])',1)[0]); assert len(edges)==21
    return pilot,vocabulary,rows,edges

def build(pilot,vocab,rows,edges):
    nodes=[]; aliases=[]; relationships=[]; navigation=[]; categories=[]; members=[]; layout=[]
    idmap={'geomorph':'G000001','dunes':'G000015'}
    n=27
    for key,*_ in rows:
        if key not in idmap:
            idmap[key]=f'G{n:06d}';n+=1
    by={}
    for p in pilot['nodes']:
        c={k:v for k,v in p.items() if k not in ('primary_parent','cluster_id')}
        c['record_origin']='pilot_source' if p['origin']=='source' else 'pilot_context'
        nodes.append(c);by[c['id']]=c
        if p['primary_parent']:
            navigation.append({'parent':p['primary_parent'],'child':p['id'],'origin':'pilot_navigation'})
    typemap={'Discipline':'discipline','Morphology':'landform','Phenomenon':'phenomenon','Process':'process','Concept':'concept','Technique':'technique','Index':'index','Region':'region'}
    for key,label,t,x,y,parent,desc in rows:
        id=idmap[key];aliases.append({'namespace':'viewer-v01','legacy_id':key,'concept_id':id})
        if id not in by:
            c={'id':id,'label':{'en':label,'th':None},'label_status':'editorial_normalization','aliases':[],'type':typemap[t], 'origin':'context','record_origin':'viewer_demo','evidence':[],'review':{'transcription':'not_applicable','scientific':'pending'},'summary':desc}
            nodes.append(c);by[id]=c
        else:
            c=by[id];c['aliases']=list(dict.fromkeys(c['aliases']+[label])) if all(isinstance(a,str) for a in c['aliases']) else c['aliases']
            if not c.get('summary'):c['summary']=desc
        if parent:
            pair=(idmap[parent],id)
            if not any((r['parent'],r['child'])==pair for r in navigation): navigation.append({'parent':pair[0],'child':pair[1],'origin':'viewer_navigation'})
        layout.append({'concept_id':id,'x':x,'y':y,'origin':'legacy_viewer','pinned':False})
    roots={'physical','human','integrated','technical','regional','core'}
    top={key for key,label,t,x,y,parent,desc in rows if key in roots or (parent in roots and t=='Discipline')}
    # Include important technique groupings as categories, independent of type or tree geometry.
    top.update(['carto','gis','rs','gnss','stats','field'])
    for key,label,t,x,y,parent,desc in rows:
        if key in top:
            categories.append({'id':'cat-'+key,'label':label,'parents':['cat-'+parent] if parent in top else [],'anchor':idmap[key]})
    categories.append({'id':'cat-aeolian','label':'Aeolian geomorphology','parents':['cat-geomorph'],'anchor':'G000002'})
    parentmap={r[0]:r[5] for r in rows}
    for key,*_ in rows:
        ancestor=key
        while ancestor not in top: ancestor=parentmap[ancestor]
        members.append({'concept_id':idmap[key],'category_id':'cat-'+ancestor,'role':'primary','origin':'viewer_navigation'})
    # Preserve pilot concepts but use reviewed editorial placement only for navigation; do not create scientific assertions.
    existing={m['concept_id'] for m in members}
    for p in pilot['nodes']:
        id=p['id']
        if id in existing: continue
        cat='cat-aeolian' if p['primary_parent'] is not None else 'cat-geomorph'
        if id in ['G000003','G000020']: cat='cat-meteo'
        if id=='G000013':cat='cat-bio'
        members.append({'concept_id':id,'category_id':cat,'role':'primary','origin':'provisional_editorial'})
    for id,cat in [('G000015','cat-aeolian'),('G000003','cat-aeolian'),('G000013','cat-aeolian'),('G000020','cat-aeolian')]:members.append({'concept_id':id,'category_id':cat,'role':'secondary','origin':'provisional_editorial'})
    # Categories classify fields for navigation, not formal is-a relations.
    for p in pilot['relationships']:
        r=dict(p);r['legacy_active']=r.pop('active');r['visibility']='provisional';relationships.append(r)
    mapping={'influences formation':'contributes_to','modifies':'modulates','provides land for':'contributes_to','may increase exposure to':'contributes_to','influences':'modulates','occurs in':'occurs_in','drives':'drives','observed using':'observed_using','supports observation of':'associated_with','studied by':'studied_by','supports':'associated_with','exemplified by':'exemplified_by','partly overlaps':'overlaps','occur in':'occurs_in','analyzed using':'observed_using','foundational to':'associated_with','represents':'maps'}
    for i,(a,b,k) in enumerate(edges,17):relationships.append({'id':f'R{i:06d}','from':idmap[a],'to':idmap[b],'type':mapping[k],'legacy_label':k,'evidence':[],'origin':'context','scientific_status':'pending','visibility':'provisional','strength':0.5})
    # Do not copy the simulation file path from the screenshot. Reserve an unresolved asset linked by its canonical ID.
    assets=list(pilot['assets'])+[{'id':'V000006','kind':'simulation','caption_en':'Dune Wind Lab','nodes':['G000015'],'file':None,'display':'launch_on_focus','status':'external_pending','legacy_target':{'namespace':'viewer-v01','legacy_id':'dunes'},'note':'Existence reported by user screenshot; actual bundle and manifest not present.'}]
    sources=list(pilot['sources']);coverage=pilot['coverage'];claims=pilot['claims']
    catalog=[('PHY-V01','ภูมิศาสตร์กายภาพ 1(1).pdf','Physical Geography',1,52),('PHY-V02','ภูมิศาสตร์กายภาพ 2(1).pdf','Physical Geography',2,98),('PHY-V03','ภูมิศาสตร์กายภาพ 3(1).pdf','Physical Geography',3,116),('HUM-V01','ภูมิศาสตร์มนุษย์ 1.pdf','Human Geography',1,90),('HUM-V02','ภูมิศาสตร์มนุษย์ 2.pdf','Human Geography',2,106),('HUM-V03','ภูมิศาสตร์มนุษย์ 3.pdf','Human Geography',3,80),('HUM-V04','ภูมิศาสตร์มนุษย์4.pdf','Human Geography',4,74),('TEC-V01','ภูมิศาสตร์เทคนิค 1.pdf','Geographical Techniques',1,104),('TEC-V02','ภูมิศาสตร์เทคนิค 2.pdf','Geographical Techniques',2,106)]
    sources=[{'id':i,'filename':f,'book':b,'volume':v,'pdf_page_count':p,'ocr_import_state':'awaiting_files'} for i,f,b,v,p in catalog]
    cluster_defs=[{'id':'cluster-'+a['id'][4:],'anchor':a['anchor'],'label':a['label'],'parent_cluster':'cluster-'+a['parents'][0][4:] if a['parents'] else None,'placement':'provisional','category_hint':a['id']} for a in categories]
    # Spatial clusters are separate from categories, and are free to overlap or move.
    spatial_members=[{'concept_id':m['concept_id'],'cluster_id':'cluster-'+m['category_id'][4:],'placement':'primary'} for m in members if m['role']=='primary']
    for m in spatial_members:
        if m['concept_id']=='G000015':m['cluster_id']='cluster-aeolian'
    # Preserve the source pilot cluster membership as provenance, not a second mandatory placement.
    for a in cluster_defs:
        if a['id']=='cluster-aeolian': a['legacy_cluster_id']='aeolian-pilot' 
    vocab['relationship_types'].update({'observed_using':'phenomenon to observation technique','studied_by':'phenomenon to discipline','exemplified_by':'concept to example','overlaps':'symmetric overlap'})
    vocab['asset_types']=['diagram','mixed','photographs','map','graph','animation','simulation','challenge','photograph','table']
    vocab['version']='0.2.0'
    return {'concepts':nodes,'id_aliases':aliases,'categories':categories,'memberships':members,'navigation':navigation,'relationships':relationships,'sources':sources,'coverage':coverage,'claims':claims,'assets':assets,'layout':layout,'clusters':cluster_defs,'spatial_memberships':spatial_members,'vocabulary':vocab}

def main():
    p=argparse.ArgumentParser();p.add_argument('pilot_zip');p.add_argument('viewer');p.add_argument('output');args=p.parse_args()
    out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
    data=build(*load_inputs(args.pilot_zip,args.viewer))
    for k,v in data.items(): (out/f'{k}.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    manifest={'schema_version':'0.2.0','dataset_id':'tgeo-core','files':{k:f'{k}.json' for k in data},'coverage_note':'Pilot sample only; legacy viewer data is demonstration context, not extracted textbook coverage.','default_relationship_visibility':['verified'],'explore_mode_relationship_visibility':['verified','provisional']}
    (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
