#!/usr/bin/env python3
# IMDb title.akas -> Supabase titles.title (Türkçe başlıklar)
# region=TR veya language=tr kayıtlarından en uygun başlığı seçer.
# Özgün (İngilizce) ad original_title alanına yazılır.
# Kullanim:
#   SUPABASE_TOKEN=<management_token> PROJECT_REF=<ref> \
#   python3 scripts/apply_tr_titles.py title.basics.tsv.gz title.akas.tsv.gz
import gzip, json, os, sys, time, urllib.request

TOKEN = os.environ.get('SUPABASE_TOKEN', '')
REF = os.environ.get('PROJECT_REF', '')
API = f'https://api.supabase.com/v1/projects/{REF}/database/query'
if not TOKEN or not REF:
    raise SystemExit('SUPABASE_TOKEN ve PROJECT_REF gerekli')


def targets(path):
    ids = set()
    with gzip.open(path, 'rt', encoding='utf-8', errors='replace') as f:
        next(f)
        for line in f:
            p = line.rstrip('\n').split('\t')
            if len(p) >= 9 and p[1] in ('movie', 'tvMovie') and p[5] != '\\N':
                year = int(p[5])
                if 1981 <= year <= 2028:
                    ids.add(p[0])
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
    basics, akas = sys.argv[1], sys.argv[2]
    ids = targets(basics)
    print('hedef film', len(ids), flush=True)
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
