#!/usr/bin/env python3
# IMDb crew + principals + names -> titles.director/writers/cast_list
import json, os, sqlite3, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

TOKEN=os.environ.get('SUPABASE_SERVICE_KEY','')
MGMT_TOKEN=os.environ.get('SUPABASE_MGMT_TOKEN','')
REST='https://jxyjfiksslahwsjmspmj.supabase.co/rest/v1/title_details_stage?on_conflict=external_id'
MGMT='https://api.supabase.com/v1/projects/jxyjfiksslahwsjmspmj/database/query'
CHUNK=40000
PROGRESS='/tmp/details_progress.txt'

def sql(q, timeout=300):
    req=urllib.request.Request(MGMT, data=json.dumps({'query':q}).encode(), headers={
        'Authorization':'Bearer '+MGMT_TOKEN,'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode()

def post_batch(batch):
    body=json.dumps(batch, ensure_ascii=False).encode()
    for attempt in range(8):
        try:
            req=urllib.request.Request(REST, data=body, method='POST', headers={
                'apikey':TOKEN,'Authorization':'Bearer '+TOKEN,'Content-Type':'application/json',
                'Prefer':'resolution=merge-duplicates,return=minimal'})
            with urllib.request.urlopen(req, timeout=180) as r:
                r.read()
            return True
        except Exception as e:
            print('retry post', attempt, e, file=sys.stderr, flush=True)
            time.sleep(2+attempt*3)
    return False

def iter_tsv(path, ncols):
    with open(path) as f:
        for line in f:
            line=line.rstrip('\n')
            if not line: continue
            p=line.split('\t')
            while len(p)<ncols: p.append('')
            yield p

def build_name_db():
    con=sqlite3.connect('/tmp/names.sqlite')
    cur=con.cursor()
    cur.execute('pragma journal_mode=off')
    cur.execute('pragma synchronous=off')
    cur.execute('drop table if exists names')
    cur.execute('create table names(id text primary key, name text)')
    n=0; buf=[]
    with open('/tmp/needed_names.tsv') as f:
        for line in f:
            p=line.rstrip('\n').split('\t',1)
            if len(p)<2: continue
            buf.append((p[0],p[1])); n+=1
            if len(buf)>=5000:
                cur.executemany('insert or replace into names(id,name) values(?,?)',buf); buf=[]
    if buf: cur.executemany('insert or replace into names(id,name) values(?,?)',buf)
    con.commit()
    print('name db rows',n,flush=True)
    return con

def resolve(cur, raw, limit):
    if not raw or raw=='\\N': return ''
    out=[]
    for nid in raw.split(','):
        nid=nid.strip()
        if not nid or nid=='\\N': continue
        row=cur.execute('select name from names where id=?',(nid,)).fetchone()
        if row and row[0] and row[0] not in out:
            out.append(row[0])
            if len(out)>=limit: break
    return ', '.join(out)

def merged_rows(cur, last=''):
    cr=iter_tsv('/tmp/crew_targets.tsv',3)
    cc=iter_tsv('/tmp/cast_targets.tsv',2)
    a=next(cr,None); b=next(cc,None)
    while a or b:
        if b is None or (a is not None and a[0] < b[0]):
            tid=a[0]; dirs_raw=a[1]; wris_raw=a[2]; cast_raw=''
            a=next(cr,None)
        elif a is None or b[0] < a[0]:
            tid=b[0]; dirs_raw=''; wris_raw=''; cast_raw=b[1]
            b=next(cc,None)
        else:
            tid=a[0]; dirs_raw=a[1]; wris_raw=a[2]; cast_raw=b[1]
            a=next(cr,None); b=next(cc,None)
        if last and tid <= last:
            continue
        yield {
            'external_id':tid,
            'director':resolve(cur, dirs_raw, 3),
            'writers':resolve(cur, wris_raw, 3),
            'cast_list':resolve(cur, cast_raw, 3),
        }

def flush_chunk(pool, rows, idx):
    t0=time.time()
    batches=[rows[i:i+1000] for i in range(0,len(rows),1000)]
    fs=[pool.submit(post_batch,b) for b in batches]
    for f in as_completed(fs):
        if not f.result(): raise SystemExit('staging upload failed')
    sql("update public.titles t set director=coalesce(nullif(s.director,''),t.director), writers=nullif(s.writers,''), cast_list=nullif(s.cast_list,'') from public.title_details_stage s where t.source='imdb' and t.external_id=s.external_id; truncate public.title_details_stage;")
    with open(PROGRESS,'w') as f: f.write(rows[-1]['external_id'])
    if idx % 4 == 0:
        try:
            sql('vacuum (analyze) public.titles;', timeout=600)
        except Exception as e:
            print('vacuum skip',e,file=sys.stderr,flush=True)
    print('chunk',idx,'rows',len(rows),'sec',round(time.time()-t0,1),flush=True)

def main():
    con=build_name_db(); cur=con.cursor()
    last=''
    if os.path.exists(PROGRESS):
        last=open(PROGRESS).read().strip()
    print('resume after',last or '(start)',flush=True)
    print('preparing stage table',flush=True)
    sql("drop table if exists public.title_details_stage; create table public.title_details_stage(external_id text primary key, director text, writers text, cast_list text);")
    pool=ThreadPoolExecutor(max_workers=4)
    chunk=[]; idx=0; total=0; t0=time.time()
    for row in merged_rows(cur,last):
        chunk.append(row); total+=1
        if len(chunk)>=CHUNK:
            idx+=1; flush_chunk(pool,chunk,idx); chunk=[]
            print('progress',total,round(time.time()-t0,1),flush=True)
    if chunk:
        idx+=1; flush_chunk(pool,chunk,idx)
    pool.shutdown(wait=True)
    sql('drop table if exists public.title_details_stage;')
    try:
        sql('vacuum (analyze) public.titles;', timeout=900)
    except Exception as e:
        print('final vacuum skip',e,file=sys.stderr,flush=True)
    print('DONE_DETAILS',total,'sec',round(time.time()-t0,1),flush=True)

if __name__=='__main__': main()
