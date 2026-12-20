#!/usr/bin/env python3
# Mevcut movie/tvMovie kataloğuna ek olarak 1981+ video filmleri ve
# en az 100 oy alan kısa filmleri ekler. Ayrıca tüm hedef IMDb ID'lerini
# /tmp/targets.txt dosyasına yazar (detay zenginleştirme için).
import gzip, json, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

TOKEN = os.environ.get('SUPABASE_SERVICE_KEY', '')
BASE = 'https://jxyjfiksslahwsjmspmj.supabase.co/rest/v1/titles'
GENRE = {
 'Action':'Aksiyon','Adventure':'Macera','Animation':'Animasyon','Biography':'Biyografi',
 'Comedy':'Komedi','Crime':'Suç','Documentary':'Belgesel','Drama':'Dram','Family':'Aile',
 'Fantasy':'Fantastik','History':'Tarih','Horror':'Korku','Music':'Müzik','Musical':'Müzikal',
 'Mystery':'Gizem','Romance':'Romantik','Sci-Fi':'Bilim Kurgu','Sport':'Spor',
 'Thriller':'Gerilim','War':'Savaş','Western':'Western'
}
SHORT_MIN_VOTES = 100

def genres(raw):
    out=[]
    for g in raw.split(','):
        g=GENRE.get(g)
        if g and g not in out: out.append(g)
    return out

def post(batch):
    body=json.dumps(batch,ensure_ascii=False).encode()
    for attempt in range(8):
        try:
            req=urllib.request.Request(BASE+'?on_conflict=source,external_id',data=body,method='POST',headers={
              'apikey':TOKEN,'Authorization':'Bearer '+TOKEN,'Content-Type':'application/json',
              'Prefer':'resolution=merge-duplicates,return=minimal'})
            with urllib.request.urlopen(req,timeout=120) as r: r.read()
            return True
        except Exception as e:
            print('retry',attempt,e,file=sys.stderr,flush=True)
            time.sleep(2+attempt*3)
    return False

def main():
    targets=open('/tmp/targets.txt','w')
    pool=ThreadPoolExecutor(max_workers=3); futures=[]
    batch=[]; total=0; added=0; t0=time.time()
    with gzip.open('/tmp/title.basics.tsv.gz','rt',encoding='utf-8',errors='replace') as fb, \
         gzip.open('/tmp/title.ratings.tsv.gz','rt',encoding='utf-8',errors='replace') as fr:
        next(fb); next(fr)
        r=fr.readline()
        rp=r.rstrip('\n').split('\t') if r else None
        for line in fb:
            p=line.rstrip('\n').split('\t')
            if len(p)<9: continue
            tconst,ttype,primary,original,isadult,start,end,runtime,gs=p[:9]
            while rp is not None and rp[0] < tconst:
                r=fr.readline(); rp=r.rstrip('\n').split('\t') if r else None
            avg,votes=('\\N','0')
            if rp is not None and rp[0]==tconst:
                if len(rp)==3: avg,votes=rp[1],rp[2]
            if start=='\\N': continue
            year=int(start)
            if year<1981 or year>2028: continue
            if ttype not in ('movie','tvMovie','video','short'): continue
            nv=int(votes) if votes.isdigit() else 0
            if ttype=='short' and nv<SHORT_MIN_VOTES: continue
            targets.write(tconst+'\n'); total+=1
            if ttype in ('video','short'):
                row={
                  'external_id':tconst,'source':'imdb','media_type':'movie',
                  'title':primary if primary!='\\N' else original,
                  'year':year,'overview':None,'genres':genres(gs),
                  'runtime_min':int(runtime) if runtime!='\\N' else None,
                  'vote':float(avg) if avg!='\\N' else None,
                  'num_votes':nv,
                }
                batch.append(row); added+=1
                if len(batch)>=500:
                    futures.append(pool.submit(post,batch)); batch=[]
                    if added%10000==0: print('queued',added,'targets',total,round(time.time()-t0),flush=True)
    if batch: futures.append(pool.submit(post,batch))
    targets.close()
    print('targets written',total,'new rows',added,flush=True)
    for i,f in enumerate(as_completed(futures),1):
        if not f.result(): raise SystemExit('FAILED batch')
        if i%20==0: print('confirmed batches',i,'/',len(futures),round(time.time()-t0),flush=True)
    print('DONE_EXTRA',added,total,round(time.time()-t0),flush=True)

if __name__=='__main__': main()
