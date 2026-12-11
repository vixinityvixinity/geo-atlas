"""Validate core references and graph policy without third-party dependencies."""
import json,sys
from pathlib import Path

def validate(d):
    def require(ok,msg):
        if not ok: raise ValueError(msg)
    def optional_score(value):
        return value is None or type(value) in (int,float) and 0<=value<=1
    def index(key):
        vals=d[key];ids={x['id'] for x in vals};require(len(ids)==len(vals),'duplicate '+key);return ids
    c=index('concepts');cats=index('categories');s=index('sources');index('relationships');index('claims');index('assets')
    vocab=d['vocabulary'];types=set(vocab['node_types']);rel=set(vocab['relationship_types']);asset_types=set(vocab['asset_types'])
    def evidence(records):
        for e in records or []:
            require(e['source_id'] in s,'unknown source '+e['source_id']);require(isinstance(e['pdf_page'],int) and e['pdf_page']>0,'invalid page')
    for n in d['concepts']:
        require(optional_score(n.get('exam_relevance')),'invalid exam relevance')
        require(n['type'] in types,'invalid concept type');require(bool(n['label']['en']),'empty English label');evidence(n['evidence'])
    aliaskeys=set()
    for a in d['id_aliases']:
        key=(a['namespace'],a['legacy_id']);require(key not in aliaskeys,'duplicate alias');aliaskeys.add(key);require(a['concept_id'] in c,'unresolved alias')
    def acyclic(graph):
        visited=set();active=set()
        def visit(n):
            require(n not in active,'hierarchy cycle: '+n)
            if n in visited:return
            active.add(n)
            for x in graph.get(n,[]):visit(x)
            active.remove(n);visited.add(n)
        for n in graph:visit(n)
    for a in d['categories']:
        require(a['anchor'] in c,'invalid category anchor');require(set(a['parents'])<=cats,'invalid category parent')
    acyclic({a['id']:a['parents'] for a in d['categories']})
    primary={};pairs=set()
    for m in d['memberships']:
        require(m['concept_id'] in c and m['category_id'] in cats,'invalid membership');require(m['role'] in ('primary','secondary'),'invalid role');pair=(m['concept_id'],m['category_id']);require(pair not in pairs,'duplicate membership');pairs.add(pair)
        if m['role']=='primary':primary[m['concept_id']]=primary.get(m['concept_id'],0)+1
    require(set(primary)==c and all(n==1 for n in primary.values()),'each concept needs exactly one primary navigation category')
    nav={}
    for n in d['navigation']:
        require(n['parent'] in c and n['child'] in c,'invalid navigation');nav.setdefault(n['child'],[]).append(n['parent'])
    acyclic(nav)
    # Headings are editorial containers, not concepts: they only regroup the children of one navigation parent.
    headings={h['id']:h for h in d.get('headings',[])};require(len(headings)==len(d.get('headings',[])),'duplicate headings')
    labels={n['label']['en'].casefold() for n in d['concepts']};grouped=set()
    for h in headings.values():
        require(h['id'].startswith('NAV-'),'invalid heading id');require(bool(h['label']['en']) and bool(h['label'].get('th')),'heading needs both labels')
        require(h['label']['en'].casefold() not in labels,'heading duplicates a concept label')
        require(h['parent'] in c or h['parent'] in headings,'invalid heading parent')
        require(len(h['members'])+sum(x['parent']==h['id'] for x in headings.values())>=2,'heading needs two children')
    def home(i):
        seen=set()
        while i in headings:
            require(i not in seen,'heading cycle');seen.add(i);i=headings[i]['parent']
        return i
    for h in headings.values():
        for m in h['members']:
            require(m not in grouped,'concept under two headings');grouped.add(m)
            require(home(h['id']) in nav.get(m,[]),'heading member is not a child of the heading parent')
    for r in d['relationships']:
        require(r['from'] in c and r['to'] in c,'dangling relation');require(r['type'] in rel,'invalid relation');require(optional_score(r.get('strength')),'invalid weight');require(r['visibility'] in ('verified','provisional','hidden'),'invalid visibility');require(r['visibility']!='verified' or r['scientific_status']=='verified','unverified edge shown as verified');evidence(r['evidence'])
    for x in d['claims']:
        require(x['subject'] in c and (x.get('related') is None or x['related'] in c),'dangling claim');evidence(x['evidence'])
        if x.get('graph_policy')=='exclude_until_review':
            require(not any(r['visibility']=='verified' and {r['from'],r['to']}=={x['subject'],x.get('related')} for r in d['relationships']),'flagged claim exposed as verified')
    for a in d['assets']:
        require(set(a['nodes'])<=c,'invalid asset attachment');require(a['kind'] in asset_types,'invalid asset type')
        if a.get('evidence'): evidence([a['evidence']])
        require(a['status']!='external_pending' or a['file'] is None,'unresolved external file cannot be launched')
    for x in d['coverage']:require(x['source_id'] in s,'unknown coverage source')
    for x in d['layout']:require(x['concept_id'] in c,'invalid layout concept')
    cl=index('clusters');cluster_graph={}
    for x in d['clusters']:
        require(x['anchor'] in c,'invalid cluster anchor');parent=x['parent_cluster'];require(parent is None or parent in cl,'invalid cluster parent');cluster_graph[x['id']]=[parent] if parent else []
    acyclic(cluster_graph)
    spatial=set()
    for x in d['spatial_memberships']:
        require(x['concept_id'] in c and x['cluster_id'] in cl,'invalid spatial membership');require(x['concept_id'] not in spatial,'duplicate primary spatial placement');spatial.add(x['concept_id'])
    require(spatial==c,'missing spatial membership')
    require(sum(s['pdf_page_count'] for s in d['sources'])==826,'unexpected source catalog total')
    return {'concepts':len(c),'aliases':len(aliaskeys),'categories':len(cats),'relationships':len(d['relationships']),'navigation_edges':len(d['navigation']),'claims':len(d['claims']),'assets':len(d['assets'])}

def load(p):
    manifest=json.loads((p/'manifest.json').read_text());return {k:json.loads((p/v).read_text()) for k,v in manifest['files'].items()}
if __name__=='__main__':
    p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'data'
    print(json.dumps(validate(load(p)),indent=2));print('PASS')
