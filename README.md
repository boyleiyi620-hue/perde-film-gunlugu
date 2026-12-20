# perde — film günlüğü

Supabase bağlı, tek sayfa (HTML/CSS/JS) film günlüğü uygulaması.

## Özellikler
- Gerçek film kataloğu: IMDb resmi veri seti (`title.basics` + `title.ratings`) Supabase `titles` tablosuna aktarılır. **Sadece 1981 ve sonrası filmler** tutulur; 1980 ve öncesi silinir. Türkçe başlıklar IMDb `title.akas` (region=TR / language=tr) kayıtlarından uygulanır; özgün ad ayrı saklanır. Afişler IMDb ID'den üretilir. sampleapis.com yalnızca Supabase boşsa yedek kaynaktır. Arama ve "Tüm Filmler" doğrudan Supabase'i sorgular (sayfalama + tür filtresi). Arayüz tamamen Türkçedir.
- E-posta/şifre ile Supabase Auth (kayıt + giriş)
- Film/dizi arama, puanlama, yorum, izleme tarihi ile günlüğe kaydetme
- Arkadaş ekleme/çıkarma, arkadaş hareketleri
- Ortak listeler, listeye film ekleme ve oy verme
- Kütüphane, raflar, rozetler, profil, bildirimler
- Yıl özeti, öneriler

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

## Veri boyutu
IMDb `title.basics.tsv.gz` yaklaşık 232 MB (açılmış ~1.1 GB), `title.ratings.tsv.gz` yaklaşık 9 MB (açılmış ~29 MB) indirilir. Bu dosyalar Supabase'e yüklenmez; akış okunarak sadece `movie`/`tvMovie` satırları ve gerekli alanlar aktarılır. Afiş URL'si satırda tutulmaz, IMDb ID'den üretilir. Yaklaşık 750–900 bin film için veritabanı büyümesi ~200–350 MB beklenir. Supabase Free planı 500 MB veritabanı sınırı koyar; Pro planı 8 GB sağlar. Aktarım sırasında `pg_database_size()` izlenir; sınırdaya yaklaşılırsa gereksiz index/TV filmleri sadeleştirilir.

## Not
Anon/publishable key frontend'de güvenle kullanılabilir (RLS korur). Service role key asla frontend'e konmaz.
