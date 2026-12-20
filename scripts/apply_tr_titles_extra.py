#!/usr/bin/env python3
# Ek katalog (1981+ video + 100+ oylu kısa film) için IMDb akas -> Türkçe başlık.
# Kullanim:
#   SUPABASE_TOKEN=<management_token> PROJECT_REF=<ref> \
#   python3 scripts/apply_tr_titles_extra.py title.basics.tsv.gz title.ratings.tsv.gz title.akas.tsv.gz
import gzip, json, os, sys, time, urllib.request

TOKEN = os.environ.get('SUPABASE_TOKEN', '')
REF = os.environ.get('PROJECT_REF', '')
API = f'https://api.supabase.com/v1/projects/{REF}/database/query'
if not TOKEN or not REF:
    raise SystemExit('SUPABASE_TOKEN ve PROJECT_REF gerekli')

SHORT_MIN_VOTES = 100

def targets(basics, ratings):
    ids = set()
    with gzip.open(basics, 'rt', encoding='utf-8', errors='replace') as fb, \
         gzip.open(ratings, 'rt', encoding='utf-8', errors='replace') as fr:
        next(fb); next(fr)
        r = fr.readline()
        rp = r.rstrip('\n').split('\t') if r else None
        for line in fb:
            p = line.rstrip('\n').split('\t')
            if len(p) < 9 or p[5] == '\\N':
                continue
            tconst, ttype = p[0], p[1]
            year = int(p[5])
            if year < 1981 or year > 2028 or ttype not in ('video', 'short'):
                continue
            while rp is not None and rp[0] < tconst:
                r = fr.readline()
                rp = r.rstrip('\n').split('\t') if r else None
            votes = 0
            if rp is not None and rp[0] == tconst and len(rp) == 3 and rp[2].isdigit():
                votes = int(rp[2])
            if ttype == 'short' and votes < SHORT_MIN_VOTES:
                continue
            ids.add(tconst)
    return ids

def build_map(ids, path):
    best = {}
    with gzip.open(path, 'rt', encoding='utf-8', errors='replace') as f:
        next(f)
        for line in f:
            p = line.rstrip('\n').split('\t')
            if len(p) < 8:
                continue
            tid, ordering, title, region, language, types = p[:6]
            if tid not in ids or (region != 'TR' and language != 'tr'):
                continue
            title = title.strip()
            if not title or title == '\\N':
                continue
            try:
                order = int(ordering)
            except ValueError:
                order = 99
            score = (0 if region == 'TR' else 1, 0 if 'imdbDisplay' in types else 1, order)
            old = best.get(tid)
            if old is None or score < old[0]:
                best[tid] = (score, title)
    return {k: v[1] for k, v in best.items()}

def sql(query):
    req = urllib.request.Request(
        API, data=json.dumps({'query': query}).encode(),
        headers={'Authorization': 'Bearer ' + TOKEN, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read().decode()

def esc(s):
    return s.replace('\\', '\\\\').replace("'", "''")

def main():
    basics, ratings, akas = sys.argv[1], sys.argv[2], sys.argv[3]
    ids = targets(basics, ratings)
    print('ek hedef', len(ids), flush=True)
    mp = build_map(ids, akas)
    print('Türkçe başlık', len(mp), flush=True)
    items = list(mp.items())
    done, t0 = 0, time.time()
    for i in range(0, len(items), 400):
        part = items[i:i+400]
        vals = ','.join("('%s','%s')" % (esc(k), esc(v)) for k, v in part)
        query = """update public.titles t
set original_title = coalesce(t.original_title, t.title), title = v.tr
from (values %s) as v(ext,tr)
where t.source='imdb' and t.external_id=v.ext and t.title is distinct from v.tr;""" % vals
        out = sql(query)
        if 'error' in out.lower():
            raise SystemExit(out[:500])
        done += len(part)
        if done % 10000 == 0:
            print('güncellendi', done, '/', len(items), round(time.time()-t0), flush=True)
    print('DONE', done, round(time.time()-t0), flush=True)

if __name__ == '__main__':
    main()
