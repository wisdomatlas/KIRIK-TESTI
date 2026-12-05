import sqlite3, pathlib, re, json, statistics, unicodedata, hashlib
import fitz
ROOT=pathlib.Path(__file__).resolve().parents[1]
def clean(page, volume):
    lines=[]
    for b in page.get_text('dict')['blocks']:
        for l in b.get('lines',[]):
            t=unicodedata.normalize('NFC',''.join(s['text'] for s in l['spans'])).strip()
            if t: lines.append((l['bbox'],t,max(s['size'] for s in l['spans'])))
    lines.sort(key=lambda a:(round(a[0][1]/3),a[0][0]))
    merged=[]
    for box,t,size in lines:
        if merged and abs(box[1]-merged[-1][0][1])<2 and box[0]>=merged[-1][0][2]-2:
            a,u,z=merged.pop(); merged.append(((a[0],min(a[1],box[1]),box[2],max(a[3],box[3])),u+' '+t,max(z,size)))
        else: merged.append((box,t,size))
    lines=[]; removed=0
    for box,t,size in merged:
        if (box[1]<page.rect.height*.075 or box[3]>page.rect.height*.93) and (re.fullmatch(r'\d{1,4}',t) or (volume==22 and re.search(r'_{4,}',t))):
            removed+=1; continue
        lines.append((box,t,size))
    if not lines:return '',removed,0
    base=statistics.median(x[0][0] for x in lines); gaps=[b[0][1]-a[0][1] for a,b in zip(lines,lines[1:]) if b[0][1]-a[0][1]>3]; step=statistics.median(gaps) if gaps else 15
    out=''; prev=None; joins=0
    for box,t,size in lines:
        if prev:
            a,u,z=prev; new=box[1]-a[1]>step*1.45 or box[0]>base+max(8,size*.7) or abs(size-z)>2
            if not new and out.endswith('\u00ad'):
                out=out[:-1]+t; joins+=1
            elif not new and re.search(r'[a-zçğıöşüâîû]-$',out) and re.match(r'[a-zçğıöşüâîû]',t):
                # Ordinary hyphens may be lexical: retain for review.
                out+=t; joins+=1
            else: out+= ('\n\n' if new else ' ')+t
        else:out=t
        prev=(box,t,size)
    return out,removed,joins

def main():
    with sqlite3.connect(ROOT/'database/archive.sqlite') as c:
        c.execute('PRAGMA foreign_keys=ON'); c.execute('CREATE TABLE IF NOT EXISTS normalized_pages(book_id INTEGER,pdf_page INTEGER,clean_text TEXT NOT NULL,removed_headers INTEGER,joined_lines INTEGER,PRIMARY KEY(book_id,pdf_page),FOREIGN KEY(book_id,pdf_page) REFERENCES pages(book_id,pdf_page) ON DELETE CASCADE)'); c.execute('DELETE FROM normalized_pages'); report=[]
        for n,filename,sha in c.execute('SELECT id,filename,sha256 FROM books ORDER BY id').fetchall():
            p=ROOT/'sources/pdf'/filename
            if hashlib.sha256(p.read_bytes()).hexdigest()!=sha: raise ValueError(f'Source changed: {filename}; rerun import')
            with fitz.open(p) as d:
                rows=[(n,i+1,*clean(page,n)) for i,page in enumerate(d)]
            c.executemany('INSERT INTO normalized_pages VALUES(?,?,?,?,?)',rows)
            report.append(dict(volume=n,pages=len(rows),empty=sum(not r[2] for r in rows),headers=sum(r[3] for r in rows),joins=sum(r[4] for r in rows),replacement_chars=sum(r[2].count('\ufffd') for r in rows)))
        result={'books':report,'integrity':c.execute('PRAGMA integrity_check').fetchone()[0],'foreign_key_errors':c.execute('PRAGMA foreign_key_check').fetchall()}; assert result['integrity']=='ok' and not result['foreign_key_errors']; assert c.execute('SELECT count(*) FROM pages').fetchone()==c.execute('SELECT count(*) FROM normalized_pages').fetchone()
    (ROOT/'reports/normalize.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8'); print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
