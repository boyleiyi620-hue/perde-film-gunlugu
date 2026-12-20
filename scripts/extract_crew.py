#!/usr/bin/env python3
# title.crew.tsv.gz -> /tmp/crew_targets.tsv (sadece hedef filmler)
import gzip

def targets(path='/tmp/targets.txt'):
    with open(path) as f:
        for line in f:
            t=line.strip()
            if t: yield t

def main():
    tgen=targets(); cur=next(tgen,None)
    out=open('/tmp/crew_targets.tsv','w')
    raw=open('/tmp/needed_nconsts_raw.txt','w')
    n=0
    with gzip.open('/tmp/title.crew.tsv.gz','rt',encoding='utf-8',errors='replace') as f:
        next(f)
        for line in f:
            p=line.rstrip('\n').split('\t')
            if len(p)<3: continue
            tid,dirs,wris=p[0],p[1],p[2]
            while cur is not None and cur < tid: cur=next(tgen,None)
            if cur == tid:
                out.write(f'{tid}\t{dirs}\t{wris}\n')
                for part in (dirs,wris):
                    if part!='\\N':
                        for x in part.split(','):
                            if x and x!='\\N': raw.write(x+'\n')
                n+=1
    out.close(); raw.close()
    print('crew rows',n,flush=True)

if __name__=='__main__': main()
