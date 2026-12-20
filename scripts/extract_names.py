#!/usr/bin/env python3
# name.basics.tsv.gz + /tmp/needed_nconsts.txt -> /tmp/needed_names.tsv
import gzip

def wanted(path='/tmp/needed_nconsts.txt'):
    with open(path) as f:
        for line in f:
            t=line.strip()
            if t: yield t

def main():
    wgen=wanted(); cur=next(wgen,None)
    out=open('/tmp/needed_names.tsv','w')
    n=0
    with gzip.open('/tmp/name.basics.tsv.gz','rt',encoding='utf-8',errors='replace') as f:
        next(f)
        for line in f:
            p=line.rstrip('\n').split('\t')
            if len(p)<6: continue
            nid,name=p[0],p[1]
            while cur is not None and cur < nid: cur=next(wgen,None)
            if cur == nid:
                out.write(f'{nid}\t{name}\n'); n+=1
    out.close()
    print('names',n,flush=True)

if __name__=='__main__': main()
