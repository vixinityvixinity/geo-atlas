import copy,unittest
from pathlib import Path
from validate import load,validate

class CoreTests(unittest.TestCase):
    def setUp(self):self.d=load(Path(__file__).parent/'data')
    def test_valid(self):self.assertEqual(validate(self.d)["concepts"],len(self.d["concepts"]))
    def test_koppen(self):
        rows = [x for x in self.d['concepts'] if 'koppen_code' in x]
        by_code = {x['koppen_code']: x for x in rows}
        self.assertEqual(len(rows), len(by_code))
        families = {
            'A': 'Af Am As Aw', 'B': 'BW BS', 'BW': 'BWh BWk', 'BS': 'BSh BSk',
            'C': 'Cs Cfa Cfb Cfc Cwa Cwb Cwc', 'Cs': 'Csa Csb Csc',
            'D': 'Ds Dw Df', 'Ds': 'Dsa Dsb Dsc Dsd', 'Dw': 'Dwa Dwb Dwc Dwd',
            'Df': 'Dfa Dfb Dfc Dfd', 'E': 'ET EF',
        }
        parents = {code: 'G000566' for code in 'ABCDE'}
        for family, children in families.items():
            parents.update({code: by_code[family]['id'] for code in children.split()})
        self.assertEqual(set(by_code), set(parents))
        for code, x in by_code.items():
            self.assertEqual([e['parent'] for e in self.d['navigation'] if e['child'] == x['id']], [parents[code]])
            self.assertIn(code, x['aliases'])
            self.assertTrue(x['label']['en'].endswith('(' + code + ')'))
            if x['record_origin'] == 'koppen_2006':
                self.assertTrue(x['label']['th'])
                self.assertEqual(x['label_th_status'], 'unverified')
                self.assertTrue(x['description']['en'])
                self.assertTrue(x['description']['sources']['KG06']['url'])
                self.assertFalse(x['claims'])
        for code, number, old in [('C', 591, 'Warm temperate climate'), ('D', 721, 'Cold climate'),
                                  ('E', 594, 'Ice climate'), ('Aw', 735, 'Tropical savanna climate')]:
            self.assertEqual(by_code[code]['id'], f'G{number:06}')
            self.assertIn(old, by_code[code]['aliases'])

    def test_aliases(self):
        a={r['legacy_id']:r['concept_id'] for r in self.d['id_aliases']};self.assertEqual(a['dunes'],'G000015');self.assertEqual(a['geomorph'],'G000001');self.assertEqual(len(a),47)
    def test_dangling_relation(self):
        self.d['relationships'][0]['to']='missing';self.assertRaises(ValueError,validate,self.d)
    def test_duplicate_id(self):
        self.d['concepts'].append(copy.deepcopy(self.d['concepts'][0]));self.assertRaises(ValueError,validate,self.d)
    def test_cycle(self):
        c=self.d['categories'][0];c['parents']=[c['id']];self.assertRaises(ValueError,validate,self.d)
    def test_pending_not_verified(self):
        self.d['relationships'][0]['visibility']='verified';self.assertRaises(ValueError,validate,self.d)
    def test_missing_asset(self):
        self.d['assets'][-1]['file']='guessed.html';self.assertRaises(ValueError,validate,self.d)
    def test_layout_independence(self):
        self.d['layout'][0]['x']=12000;validate(self.d)
    def test_original_pilot_preserved(self):
        self.assertTrue({f'G{i:06d}' for i in range(1,27)}<={n['id'] for n in self.d['concepts']})
    def test_headings(self):
        under={m for h in self.d['headings'] for m in h['members']}
        count={}
        for e in self.d['navigation']:
            if e['child'] not in under:count[e['parent']]=count.get(e['parent'],0)+1
        for h in self.d['headings']:count[h['parent']]=count.get(h['parent'],0)+1
        for h in self.d['headings']:self.assertLessEqual(len(h['members'])+sum(x['parent']==h['id'] for x in self.d['headings']),10,h['label']['en'])
        self.assertLessEqual(count['G000048'],10);self.assertLessEqual(count['G000034'],10)
        self.d['headings'][0]['members']=['G000001'];self.assertRaises(ValueError,validate,self.d)
    def test_coverage(self):self.assertEqual(len(self.d['sources']),9);self.assertEqual(len(self.d['coverage']),9)
if __name__=='__main__':unittest.main()
