# perde — film günlüğü

Supabase bağlı, tek sayfa (HTML/CSS/JS) film günlüğü uygulaması.

## Özellikler
- Gerçek film kataloğu (sampleapis.com; tarayıcıdan yüklenir, Supabase `titles` tablosuna önbelleklenir)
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

## Not
Anon/publishable key frontend'de güvenle kullanılabilir (RLS korur). Service role key asla frontend'e konmaz.
