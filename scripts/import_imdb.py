#!/usr/bin/env python3
# IMDb title.basics + title.ratings -> Supabase public.titles
# Sadece 1981 ve sonrasi movie/tvMovie kayitlari aktarilir.
# Kullanim:
#   SUPABASE_URL=https://<ref>.supabase.co \
#   SUPABASE_SERVICE_KEY=<service_role_key> \
#   python3 scripts/import_imdb.py title.basics.tsv.gz title.ratings.tsv.gz
import gzip, json, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

TOKEN = os.environ.get('SUPABASE_SERVICE_KEY', '')
BASE = os.environ.get('SUPABASE_URL', '').rstrip('/') + '/rest/v1/titles'
if not TOKEN or not BASE.startswith('https://'):
    raise SystemExit('SUPABASE_URL ve SUPABASE_SERVICE_KEY gerekli')

GENRE = {
    'Action': 'Aksiyon', 'Adventure': 'Macera', 'Animation': 'Animasyon',
    'Biography': 'Biyografi', 'Comedy': 'Komedi', 'Crime': 'Suç',
    'Documentary': 'Belgesel', 'Drama': 'Dram', 'Family': 'Aile',
    'Fantasy': 'Fantastik', 'History': 'Tarih', 'Horror': 'Korku',
    'Music': 'Müzik', 'Musical': 'Müzikal', 'Mystery': 'Gizem',
    'Romance': 'Romantik', 'Sci-Fi': 'Bilim Kurgu', 'Sport': 'Spor',
    'Thriller': 'Gerilim', 'War': 'Savaş', 'Western': 'Western',
}


def genres(raw):
    out = []
    for g in raw.split(','):
        g = GENRE.get(g)
        if g and g not in out:
            out.append(g)
    return out


def ratings(path):
    d = {}
    with gzip.open(path, 'rt', encoding='utf-8', errors='replace') as f:
        next(f)
        for line in f:
            p = line.rstrip('\n').split('\t')
            if len(p) == 3:
                d[p[0]] = (p[1], p[2])
    return d


def post(batch):
    body = json.dumps(batch, ensure_ascii=False).encode()
    for attempt in range(6):
        try:
            req = urllib.request.Request(
                BASE + '?on_conflict=source,external_id', data=body, method='POST',
                headers={
                    'apikey': TOKEN,
                    'Authorization': 'Bearer ' + TOKEN,
                    'Content-Type': 'application/json',
                    'Prefer': 'resolution=merge-duplicates,return=minimal',
                })
            with urllib.request.urlopen(req, timeout=90) as r:
                r.read()
            return True
        except Exception as e:
            print('retry', attempt, e, file=sys.stderr)
            time.sleep(2 + attempt * 3)
    return False


def main():
    basics, ratings_path = sys.argv[1], sys.argv[2]
    rat = ratings(ratings_path)
    print('ratings', len(rat), flush=True)
    batch, total, t0 = [], 0, time.time()
    pool = ThreadPoolExecutor(max_workers=4)
    futures = []
    with gzip.open(basics, 'rt', encoding='utf-8', errors='replace') as f:
        next(f)
        for line in f:
            p = line.rstrip('\n').split('\t')
            if len(p) < 9:
                continue
            tconst, ttype, primary, original, isadult, start, end, runtime, gs = p[:9]
            if ttype not in ('movie', 'tvMovie') or start == '\\N':
                continue
            year = int(start)
            if year < 1981 or year > 2028:
                continue
            avg, votes = rat.get(tconst, ('\\N', '0'))
            row = {
                'external_id': tconst,
                'source': 'imdb',
                'media_type': 'movie',
                'title': primary if primary != '\\N' else original,
                'year': year,
                'overview': None,
                'genres': genres(gs),
                'runtime_min': int(runtime) if runtime != '\\N' else None,
                'vote': float(avg) if avg != '\\N' else None,
                'num_votes': int(votes) if votes != '\\N' else 0,
            }
            batch.append(row)
            if len(batch) >= 500:
                futures.append(pool.submit(post, batch))
                total += len(batch)
                batch = []
                if total % 5000 == 0:
                    print('queued', total, 'elapsed', round(time.time() - t0), flush=True)
    if batch:
        futures.append(pool.submit(post, batch))
        total += len(batch)
    for i, fut in enumerate(as_completed(futures), 1):
        if not fut.result():
            raise SystemExit('FAILED batch')
        if i % 20 == 0:
            print('confirmed', i * 500, '/', total, round(time.time() - t0), flush=True)
    print('DONE', total, round(time.time() - t0), flush=True)


if __name__ == '__main__':
    main()
