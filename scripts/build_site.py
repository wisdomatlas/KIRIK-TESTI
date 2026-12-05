from pathlib import Path
import sqlite3, html, shutil, json
from classify_archive import classify, TOPICS
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'dist'
e=lambda s:html.escape(str(s or ''),quote=True)
def page(title,body,depth=0):
 p='../'*depth
 return f'''<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{e(title)} | Kırık Testi</title><link rel="stylesheet" href="{p}style.css"><script src="{p}theme.js" defer></script><script src="{p}reader.js" defer></script></head><body><header><nav><a class="brand" href="{p}index.html">Kırık Testi <small>· Dijital Kütüphane</small></a><a href="{p}index.html">Kitaplar</a><a href="{p}topics.html">Konular</a><a href="{p}search.html">Arama</a><a href="{p}library.html">Okuma listem</a><a href="https://wisdomatlas.github.io/">Wisdom Atlas</a><button id="theme" aria-label="Temayı değiştir">◐</button></nav></header><main>{body}</main><footer>Wisdom Atlas · Kırık Testi · v0.9</footer></body></html>'''
def write(path,title,body,depth=0):
 f=OUT/path; f.parent.mkdir(parents=True,exist_ok=True); f.write_text(page(title,body,depth),encoding='utf-8')
def main():
 shutil.rmtree(OUT,ignore_errors=True); OUT.mkdir(exist_ok=True); shutil.copytree(ROOT/'covers',OUT/'covers',dirs_exist_ok=True)
 for f in ['style.css','theme.js','search.js','reader.js']: shutil.copy2(ROOT/'web'/f,OUT/f)
 with sqlite3.connect(ROOT/'database/archive.sqlite') as c:
  c.row_factory=sqlite3.Row; books={r['id']:dict(r) for r in c.execute('select * from books')}; sections=[dict(r) for r in c.execute('select * from sections order by book_id,id')]
 keywords,topics,related=classify(sections)
 byid={r["id"]:r for r in sections}
 cards=[]
 for n in sorted(set(range(1,23))|set(books)):
  b=books.get(n)
  if not b: cards.append(f'<div class="book missing"><div class="placeholder">{n:02}</div><h2>Cilt {n}</h2><p>Henüz arşive eklenmedi</p></div>');continue
  rows=[r for r in sections if r['book_id']==n]; cover=f'covers/{n:02}.png'; cards.append(f'<a class="book" href="books/{n:02}.html"><img src="{cover}" alt="{e(b["title"])} kapağı" loading="lazy"><small>Cilt {n:02}</small><h2>{e(b["title"])}</h2><p>{b["pages"]} PDF sayfası</p></a>')
  toc=''.join(f'<li class="level{r["level"]}"><a href="../read/{r["id"]}.html">{e(r["title"])}</a><small>PDF {r["start_page"]}</small></li>' for r in rows)
  write(f'books/{n:02}.html',b['title'],f'<a href="../index.html">← Kitaplar</a><div class="intro"><img src="../{cover}" alt="Kitap kapağı"><div><small>Cilt {n}</small><h1>{e(b["title"])}</h1><p>M. Fethullah Gülen · {b["pages"]} PDF sayfası</p></div></div><h2>İçindekiler</h2><ol class="toc">{toc}</ol>',1)
  for i,r in enumerate(rows):
   links=' '.join(f'<a href="{rows[j]["id"]}.html">{label}</a>' for j,label in [(i-1,'← Önceki'),(i+1,'Sonraki →')] if 0<=j<len(rows))
   children=''.join(f'<li><a href="{x["id"]}.html">{e(x["title"])}</a></li>' for x in rows if x['parent_id']==r['id'])
   extra='<aside class="discovery" data-pagefind-ignore><h2>Keşfet</h2><p>Otomatik anahtar kelimeler: '+e(", ".join(keywords[r["id"]]))+'</p><p>Konular: '+" · ".join(f'<a href="../topics.html#topic-{list(TOPICS).index(t)}">{e(t)}</a>' for t in topics[r["id"]])+'</p><h3>Diğer kitaplardan benzer yazılar</h3><ul>'+"".join(f'<li><a href="{j}.html">{e(byid[j]["title"])}</a> — {e(books[byid[j]["book_id"]]["title"])}</li>' for j in related[r["id"]])+'</ul></aside>'
   body=e(r['body']); write(f'read/{r["id"]}.html',r['title'],f'<a href="../books/{n:02}.html">← {e(b["title"])} / İçindekiler</a><article data-pagefind-body data-pagefind-filter="Kitap:{e(b["title"])}"><small data-pagefind-ignore>Cilt {n} · PDF sayfa {r["start_page"]}–{r["end_page"]}</small><h1 data-pagefind-meta="title">{e(r["title"])}</h1>{("<ul data-pagefind-ignore>"+children+"</ul>") if children else ""}<div class="reading">{body}</div></article>{extra}<div class="next">{links}</div>',1)
 write('index.html','Dijital Kütüphane',f'<section class="hero"><small>WISDOM ATLAS / PIRLANTA</small><h1>Kırık Testi</h1><p>M. Fethullah Gülen · Sohbetler ve düşünceler</p><p>{len(books)} kitap arşivde · {len(sections)} başlık</p></section><h2>Kitap koleksiyonu</h2><div class="grid">{"".join(cards)}</div>')
 write('library.html','Okuma listem','<h1>Okuma listem</h1><div id=personal-library></div>')
 write('search.html','Arama', '<h1>Kütüphanede ara</h1><p>Kitapların metinlerinde ve başlıklarında arayın.</p><link rel="stylesheet" href="pagefind/pagefind-ui.css"><div id="search-status" role="status">Arama yükleniyor…</div><div id="search"></div><script src="pagefind/pagefind-ui.js" defer></script><script src="search.js" defer></script>')
 blocks=[]
 for k,t in enumerate(TOPICS):
  hits=[r for r in sections if t in topics[r['id']]]
  blocks.append(f'<section id="topic-{k}"><h2>{e(t)} ({len(hits)})</h2><ul>'+''.join(f'<li><a href="read/{r["id"]}.html">{e(r["title"])}</a> — {e(books[r["book_id"]]["title"])}</li>' for r in hits)+'</ul></section>')
 write('topics.html','Konular','<h1>Konular</h1><p>Otomatik oluşturulan konu önerileri; editoryal sınıflandırma değildir.</p>'+''.join(blocks))
 report={'sections':len(sections),'keywords':sum(map(len,keywords.values())),'topic_assignments':sum(map(len,topics.values())),'related_links':sum(map(len,related.values())),'tagged':sum(bool(v) for v in topics.values())}
 (ROOT/'reports').mkdir(exist_ok=True); (ROOT/'reports/classification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8'); print(report)
 print(f'Built {len(books)} books, {len(sections)} reading pages')
if __name__=='__main__':main()
