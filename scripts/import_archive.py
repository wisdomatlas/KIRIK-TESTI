import pymupdf as fitz, sqlite3, pathlib, re, hashlib, json
ROOT=pathlib.Path(__file__).resolve().parents[1]
TITLES=['Kırık Testi','Sohbet-i Canan','Gurbet Ufukları','Ümit Burcu','İkindi Yağmurları','Diriliş Çağrısı','Ölümsüzlük İksiri','Vuslat Muştusu','Kalb İbresi','Cemre Beklentisi','Yaşatma İdeali','Yenilenme Cehdi','Mefkûre Yolculuğu','Buhranlı Günler ve Ümit Atlasımız','Yolun Kaderi']
(ROOT/'database').mkdir(exist_ok=True); (ROOT/'covers').mkdir(exist_ok=True); (ROOT/'reports').mkdir(exist_ok=True)
c=sqlite3.connect(ROOT/'database/archive.sqlite'); c.execute('PRAGMA foreign_keys=ON'); c.executescript('''CREATE TABLE IF NOT EXISTS books(id INTEGER PRIMARY KEY,title TEXT,filename TEXT,pages INTEGER,sha256 TEXT); CREATE TABLE IF NOT EXISTS pages(book_id INTEGER REFERENCES books(id),pdf_page INTEGER,raw_text TEXT,PRIMARY KEY(book_id,pdf_page)); CREATE TABLE IF NOT EXISTS bookmarks(book_id INTEGER REFERENCES books(id),ordinal INTEGER,level INTEGER,title TEXT,pdf_page INTEGER,x REAL,y REAL,PRIMARY KEY(book_id,ordinal));''')
for p in sorted((ROOT/'sources/pdf').glob('*.pdf')):
 n=int(p.stem.split('-')[0]); h=hashlib.sha256(p.read_bytes()).hexdigest()
 with fitz.open(p) as d, c:
  title=TITLES[n-1] if n<=15 else 'Kaos, İmtihan ve Ümit' if n==22 else p.stem.split('-',1)[1]
  c.execute('INSERT INTO books VALUES(?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET title=excluded.title,filename=excluded.filename,pages=excluded.pages,sha256=excluded.sha256',(n,title,p.name,len(d),h)); c.execute('DELETE FROM pages WHERE book_id=?',(n,)); c.execute('DELETE FROM bookmarks WHERE book_id=?',(n,))
  c.executemany('INSERT INTO pages VALUES(?,?,?)',((n,i+1,page.get_text()) for i,page in enumerate(d)))
  for i,(level,t,page,detail) in enumerate(d.get_toc(False),1):
   pos=detail.get('to'); c.execute('INSERT INTO bookmarks VALUES(?,?,?,?,?,?,?)',(n,i,level,t,page,getattr(pos,'x',None),getattr(pos,'y',None)))
  d[0].get_pixmap(matrix=fitz.Matrix(.8,.8),alpha=False).save(ROOT/'covers'/f'{n:02}.png')
rows=[dict(zip(['volume','title','pages','bookmarks','empty_pages'],r)) for r in c.execute('SELECT id,title,pages,(SELECT count(*) FROM bookmarks WHERE book_id=id),(SELECT count(*) FROM pages WHERE book_id=id AND trim(raw_text)=\'\') FROM books ORDER BY id')]
report={'books':rows,'missing':[n for n in range(1,23) if n not in {r['volume'] for r in rows}],'integrity':c.execute('PRAGMA integrity_check').fetchone()[0],'foreign_key_errors':c.execute('PRAGMA foreign_key_check').fetchall()}; (ROOT/'reports/import.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8'); print(json.dumps(report,ensure_ascii=False,indent=2)); c.close()
