from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import json, re, xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'dist'; BASE='https://wisdomatlas.github.io/KIRIK-TESTI/'
class Links(HTMLParser):
 def __init__(self): super().__init__(); self.links=[]
 def handle_starttag(self,tag,attrs):
  self.links.extend(v for k,v in attrs if k in ('href','src') and v)
def prepare():
 urls=[]
 for p in sorted(OUT.rglob('*.html')):
  rel=p.relative_to(OUT).as_posix(); url=BASE+('' if rel=='index.html' else rel)
  s=p.read_text(encoding='utf-8'); noindex=rel in ('search.html','library.html') or (rel.startswith('read/') and not re.search(r'<div class="reading">\s*[^<\s]',s))
  meta=f'<link rel="canonical" href="{url}"><meta name="robots" content="'+('noindex,follow' if noindex else 'index,follow')+'">'
  s=s.replace('</head>',meta+'</head>',1); p.write_text(s,encoding='utf-8')
  if not noindex: urls.append(url)
 ns='http://www.sitemaps.org/schemas/sitemap/0.9'; ET.register_namespace('',ns); root=ET.Element('{'+ns+'}urlset')
 for u in urls: ET.SubElement(ET.SubElement(root,'{'+ns+'}url'),'{'+ns+'}loc').text=u
 ET.ElementTree(root).write(OUT/'sitemap.xml',encoding='utf-8',xml_declaration=True)
 (OUT/'.nojekyll').touch(); (OUT/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: '+BASE+'sitemap.xml\n',encoding='utf-8')
def check():
 errors=[]; pages=list(OUT.rglob('*.html'))
 for p in pages:
  parser=Links(); parser.feed(p.read_text(encoding='utf-8'))
  for link in parser.links:
   u=urlsplit(link)
   if u.scheme or u.netloc or not u.path: continue
   target=(p.parent/unquote(u.path)).resolve()
   if not target.exists(): errors.append([str(p.relative_to(OUT)),link])
 report={'html':len(pages),'bytes':sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file()),'broken_links':errors}
 (ROOT/'reports').mkdir(exist_ok=True); (ROOT/'reports/release.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8'); print(json.dumps(report,ensure_ascii=False)); return bool(errors) or not pages
if __name__=='__main__':
 import sys
 if '--prepare' in sys.argv: prepare()
 else: raise SystemExit(check())
