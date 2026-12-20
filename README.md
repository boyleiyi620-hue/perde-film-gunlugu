# perde — film günlüğü

Supabase bağlı, tek sayfa (HTML/CSS/JS) film günlüğü uygulaması.

## Özellikler
- Gerçek film kataloğu: IMDb resmi veri seti (`title.basics` + `title.ratings`) Supabase `titles` tablosuna aktarılır. **Sadece 1981 ve sonrası filmler** tutulur; 1980 ve öncesi silinir. Türkçe başlıklar IMDb `title.akas` (region=TR / language=tr) kayıtlarından uygulanır; özgün ad ayrı saklanır. Afişler IMDb ID'den üretilir. sampleapis.com yalnızca Supabase boşsa yedek kaynaktır. Arama ve "Tüm Filmler" doğrudan Supabase'i sorgular (sayfalama + tür filtresi). Arayüz tamamen Türkçedir.
- E-posta/şifre ile Supabase Auth (kayıt + giriş). Oturum `localStorage`'da kalıcıdır; bir kez giriş yapıldıktan sonra sayfa yenilense veya uygulama kapatılıp açılsa da giriş korunur. Çıkış yalnızca "Çıkış yap" ile yapılır.
- Film/dizi arama, puanlama, yorum, izleme tarihi ile günlüğe kaydetme
- Arkadaş ekleme/çıkarma, arkadaş hareketleri
- Ortak listeler, listeye film ekleme ve oy verme
- Kütüphane, raflar, rozetler, profil, bildirimler
- Yıl özeti, öneriler
- PWA: ana ekrana yükleme, standalone görünüm, çevrimdışı kabuk ve uygulama ikonları (`manifest.webmanifest`, `sw.js`, `icons/`)

## Kurulum
1. `index.html` dosyasını bir statik sunucuda yayınla (veya doğrudan aç).
2. Supabase projesi: `https://jxyjfiksslahwsjmspmj.supabase.co`
3. `schema.sql`, ardından `rls.sql` dosyalarını Supabase SQL Editor'de çalıştır.
4. Auth > Providers > Email açık. URL Configuration'da Site URL ve Redirect URLs ayarla.
5. Kullanıcılar kayıt olduktan sonra film ekleyebilir/arkadaş ekleyebilir.

## Dosyalar
- `index.html` — tüm uygulama (HTML + CSS + JS + kurulum yorumları)
- `schema.sql` — veritabanı tabloları
- `rls.sql` — Row Level Security politikaları
- `scripts/import_imdb.py` — IMDb basics/ratings -> `titles` aktarımı (1981+, movie/tvMovie)
- `scripts/import_extra.py` — 1981+ video filmleri ve en az 100 oy alan kısa filmleri ekler; detay zenginleştirme için `/tmp/targets.txt` üretir
- `scripts/apply_tr_titles.py` — IMDb akas -> Türkçe film başlıkları
- `scripts/extract_crew.py`, `scripts/extract_cast.py`, `scripts/extract_names.py` — IMDb crew/principals/name verilerinden hedef filmler için yönetmen, senarist ve ilk 3 oyuncuyu çıkarır
- `scripts/enrich_details.py` — çıkarılan kişileri `titles.director`, `titles.writers`, `titles.cast_list` alanlarına parça parça yazar

## Katalog kurulumu
1. IMDb dosyalarını indir: `title.basics.tsv.gz`, `title.ratings.tsv.gz`, `title.akas.tsv.gz` (https://datasets.imdbws.com).
2. `schema.sql` ve `rls.sql` çalıştır.
3. `SUPABASE_URL` ve `SUPABASE_SERVICE_KEY` ile `scripts/import_imdb.py` çalıştır.
4. `SUPABASE_SERVICE_KEY` ile `scripts/import_extra.py` çalıştır (1981+ video + 100+ oylu kısa filmler; `/tmp/targets.txt` üretir).
5. Detaylar için `title.crew.tsv.gz`, `title.principals.tsv.gz`, `name.basics.tsv.gz` dosyalarını indir; `extract_crew.py`, `extract_cast.py`, `sort -u needed_nconsts_raw.txt > needed_nconsts.txt`, `extract_names.py` ve son olarak `SUPABASE_SERVICE_KEY` + `SUPABASE_MGMT_TOKEN` ile `enrich_details.py` çalıştır.
6. `SUPABASE_TOKEN` ve `PROJECT_REF` ile `scripts/apply_tr_titles.py` çalıştır. Bu adım Türkçe başlıkları uygular, özgün adı saklar.
7. Service role/management token'ları asla `index.html` içine koyma.

## Veri boyutu
IMDb `title.basics.tsv.gz` yaklaşık 232 MB (açılmış ~1.1 GB), `title.ratings.tsv.gz` yaklaşık 9 MB (açılmış ~29 MB) indirilir. Bu dosyalar Supabase'e yüklenmez; akış okunarak sadece `movie`/`tvMovie` satırları ve gerekli alanlar aktarılır. Afiş URL'si satırda tutulmaz, IMDb ID'den üretilir. Yaklaşık 750–900 bin film için veritabanı büyümesi ~200–350 MB beklenir. Supabase Free planı 500 MB veritabanı sınırı koyar; Pro planı 8 GB sağlar. Aktarım sırasında `pg_database_size()` izlenir; sınırdaya yaklaşılırsa gereksiz index/TV filmleri sadeleştirilir.

## Not
Anon/publishable key frontend'de güvenle kullanılabilir (RLS korur). Service role key asla frontend'e konmaz.
