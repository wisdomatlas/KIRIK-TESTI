import re, math
from collections import Counter, defaultdict
TOPICS={'İman':['iman','tevhid','inanç','marifet'], 'İbadet':['ibadet','namaz','oruç','zekât'], 'Ahlak':['ahlak','ahlâk','ihlas','ihlâs','tevazu','dürüstlük'], 'Eğitim':['eğitim','terbiye','öğretmen','talebe'], 'Hizmet':['hizmet','fedakârlık','adanmışlık'], 'Sabır':['sabır','sabret','sebat'], 'Ümit':['ümit','umut','recâ'], 'Dua':['dua','niyaz','münacat'], 'Tasavvuf':['tasavvuf','mürşid','seyr','sülûk'], 'Toplumsal hayat':['toplum','cemiyet','adalet','dayanışma','diyalog']}
STOP=set('bir bu ve ile de da ki için olan olarak kadar daha çok gibi ise her ne o şu en ben biz siz onlar değil ancak sonra önce böyle öyle bütün kendi şey vardır yoktur zaman insan insanlar etmek olmak ettiği olduğu üzere karşı başka hem veya yani bile bunu onun bunlar aynı'.split())
def tokens(s):
 return [w for w in re.findall(r'[^\W\d_]+',s.replace('İ','i').replace('I','ı').lower()) if len(w)>3 and w not in STOP]
def classify(rows):
 counts={r['id']:Counter(tokens(r['title']+' '+(r['body'] or ''))) for r in rows}; df=Counter(w for c in counts.values() for w in c); n=len(rows); keywords={}; topics={}; postings=defaultdict(set)
 for r in rows:
  i=r['id']; c=counts[i]; title=set(tokens(r['title'])); scores={w:(1+math.log(v))*math.log(1+n/df[w])*(2 if w in title else 1) for w,v in c.items() if df[w]>=2}; keywords[i]=sorted(scores,key=lambda w:(-scores[w],w))[:8]
  for w in keywords[i]: postings[w].add(i)
  topics[i]=[t for t,terms in TOPICS.items() if sum(c.get(w,0) for w in terms)>=2 or title.intersection(terms)]
 byid={r['id']:r for r in rows}; related={}
 for i,words in keywords.items():
  scores=Counter(j for w in words for j in postings[w] if j!=i and byid[j]['book_id']!=byid[i]['book_id']); related[i]=[j for j,v in sorted(scores.items(),key=lambda x:(-x[1],x[0])) if v>=2][:5]
 return keywords,topics,related
