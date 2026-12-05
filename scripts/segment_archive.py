import sqlite3, pathlib, json, re, unicodedata, pymupdf as fitz
ROOT=pathlib.Path(__file__).resolve().parents[1]
def key(t): return ''.join(x for x in unicodedata.normalize('NFKC',t).casefold() if x.isalnum())
def main():
 with sqlite3.connect(ROOT/'database/archive.sqlite') as c:
  c.execute('PRAGMA foreign_keys=ON')
  c.executescript('CREATE TABLE IF NOT EXISTS sections(id TEXT PRIMARY KEY,book_id INTEGER REFERENCES books(id),level INTEGER,title TEXT,start_page INTEGER,end_page INTEGER,parent_id TEXT REFERENCES sections(id),kind TEXT,body TEXT); DELETE FROM sections;')
  review=[]; stats=[]
  for n,title,filename,np in c.execute('select id,title,filename,pages from books order by id').fetchall():
   pages=[]; offsets=[]; pos=0
   with fitz.open(ROOT/'sources/pdf'/filename) as d:
    for p in d:
     offsets.append(pos); lines=[]
     for b in p.get_text('dict')['blocks']:
      for l in b.get('lines',[]):
       t=''.join(s['text'] for s in l['spans']).strip()
       if t: lines.append((t,l['bbox'][1],max(s['size'] for s in l['spans'])))
     pages.append(lines);pos+=len(lines)
   flat=[t for lines in pages for t,y,s in lines]; entries=[]; last=-1
   for ordinal,level,t,p,x,y in c.execute('select ordinal,level,title,pdf_page,x,y from bookmarks where book_id=? order by ordinal',(n,)):
    if not 1<=p<=np: review.append([n,ordinal,t,'invalid page']);continue
    k=key(t); candidates=[]
    for i,(line,yy,size) in enumerate(pages[p-1]):
     for span in range(1,4):
      if key(' '.join(a[0] for a in pages[p-1][i:i+span]))==k: candidates.append((i,yy,size));break
    valid=[a for a in candidates if offsets[p-1]+a[0]>=last]
    match=min(valid,key=lambda a:abs(a[1]-y)) if valid and y is not None and y>0 else valid[0] if valid else None
    start=offsets[p-1]+match[0] if match else max(last,offsets[p-1]);last=start
    if not match: review.append([n,ordinal,t,'heading not matched; page boundary estimate'])
    if n==13 and ordinal>2 and match: level=1 if match[2]>=19 else 2
    kind='front' if ordinal==1 and (p<=3 and ('jenerik' in k or key(title) in k)) or re.match(r'^(takdim|önsöz|sunuş)',t,re.I) else 'section'
    entries.append(dict(id=f'kt-{n:02}-{ordinal:04}',level=level,title=t,page=p,start=start,kind=kind))
   stack=[]; counts={}
   for i,e in enumerate(entries):
    while stack and stack[-1]['level']>=e['level']:stack.pop()
    parent=stack[-1]['id'] if stack else None
    end=next((z for z in entries[i+1:] if z['level']<=e['level']),None)
    stop=end['start'] if end else len(flat)
    # Keep original extracted lines; avoid inventing paragraph boundaries.
    body='\n'.join(flat[e['start']:stop]).strip()
    if not body:review.append([n,e['id'],e['title'],'empty range'])
    c.execute('insert into sections values(?,?,?,?,?,?,?,?,?)',(e['id'],n,e['level'],e['title'],e['page'],end['page'] if end else np,parent,e['kind'],body));stack.append(e);counts[e['level']]=counts.get(e['level'],0)+1
   stats.append({'volume':n,'levels':counts,'sections':len(entries)})
  result={'books':stats,'review':review,'integrity':c.execute('pragma integrity_check').fetchone()[0],'foreign_keys':c.execute('pragma foreign_key_check').fetchall()};assert result['integrity']=='ok' and not result['foreign_keys']
 (ROOT/'reports/sections.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print('Sections:',sum(x['sections'] for x in stats),'Review:',len(review));print(stats)
if __name__=='__main__':main()
