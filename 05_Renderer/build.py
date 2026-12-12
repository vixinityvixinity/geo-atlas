# Deprecated for release. Use 08_Tools/build_site.py from the repository root.
from pathlib import Path
import json,sys
p=Path(__file__).parent
root=Path(sys.argv[1]) if len(sys.argv)>1 else p/'data'
manifest=json.loads((root/'manifest.json').read_text())
d={k:json.loads((root/v).read_text()) for k,v in manifest['files'].items()}
(p/'index.html').write_text((p/'index.template.html').read_text().replace('__DATA__',json.dumps(d,ensure_ascii=False).replace('<','\\u003c')).replace('__ENGINE__',(p/'renderer.js').read_text()),encoding='utf-8',newline='\n')
