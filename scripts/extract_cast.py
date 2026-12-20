#!/usr/bin/env python3
# title.principals.tsv.gz -> /tmp/cast_targets.tsv (film başına ilk 3 oyuncu)
import gzip

def targets(path='/tmp/targets.txt'):
    with open(path) as f:
        for line in f:
            t=line.strip()
            if t: yield t

def main():
    tgen=targets(); cur=next(tgen,None)
    out=open('/tmp/cast_targets.tsv','w')
    raw=open('/tmp/needed_nconsts_raw.txt','a')
    current=None; picks=[]; n=0
    def flush():
        nonlocal current,picks,n
        if current and picks:
            out.write(f'{current}\t{",".join(picks)}\n')
            for x in picks: raw.write(x+'\n')
            n+=1
        current=None; picks=[]
    with gzip.open('/tmp/title.principals.tsv.gz','rt',encoding='utf-8',errors='replace') as f:
        next(f)
        for line in f:
            p=line.rstrip('\n').split('\t')
            if len(p)<6: continue
            tid,ordering,nconst,category=p[0],p[1],p[2],p[3]
            while cur is not None and cur < tid: cur=next(tgen,None)
            if cur != tid: continue
            if category not in ('actor','actress'): continue
            if tid != current:
                flush(); current=tid
            if len(picks)<3 and nconst not in picks:
                picks.append(nconst)
    flush()
    out.close(); raw.close()
    print('cast rows',n,flush=True)

if __name__=='__main__': main()
