# Olist veri hazırlama raporu

[Olist, Brazilian E-Commerce Public Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) arşivinden üç gerçek CSV okundu. [Kaggle metaverisi](https://www.kaggle.com/api/v1/datasets/view/olistbr/brazilian-ecommerce) CC BY-NC-SA 4.0 bildiriyor. [Lisans koşulları](https://creativecommons.org/licenses/by-nc-sa/4.0/) atıf, lisans bağlantısı, değişiklik bildirimi, ticari olmayan kullanım ve uyarlamaların aynı lisansla paylaşılmasını gerektirir. Bu rapor yalnızca toplu sayımlar içerir. Veriler, türetilmiş satırlar ve veritabanı yayımlanmaz.

| raw altındaki kaynak | Satır | Sütunlar |
|---|---:|---|
| olist_customers_dataset.csv | 99.441 | customer_id, customer_unique_id, customer_zip_code_prefix, customer_city, customer_state |
| olist_orders_dataset.csv | 99.441 | order_id, customer_id, order_status, order_purchase_timestamp, order_approved_at, order_delivered_carrier_date, order_delivered_customer_date, order_estimated_delivery_date |
| olist_order_payments_dataset.csv | 103.886 | order_id, payment_sequential, payment_type, payment_installments, payment_value |

audit.py iki müşteri kimliğini, siparişte ilk dört sütunu ve tüm ödeme alanlarını zorunlu sayar. Bu alanlarda boş satır, hatalı satın alma tarihi, eşleşmeyen bağlantı ve geçersiz ödeme biçimi sayısı sıfır. Satın alma zamanı YYYY-MM-DD HH:MM:SS, yerel saat dönüşümü yok. Diğer tarih ve adres alanları kullanılmıyor. Müşteri ve sipariş birincil kimlikleri ile (order_id, payment_sequential) çiftlerinde tekrar yok. Yinelenen anahtar aktarımı durdurur.

customer_id bağlantısı üzerinden 96.096 farklı customer_unique_id bulundu. Tekrarlanan müşteri kimliklerinin ilklerinden sonra 3.345 satır daha var. order_id sözlüğü 99.441 siparişi tekil tutuyor. Ödeme sırasına göre gruplanınca 2.961 siparişte birden çok satır var. Ödemesiz tek sipariş denetimde korundu, demo seçimine girmedi.

Kredi kartı 76.795, boleto 19.784, kupon 5.775, banka kartı 1.529 ve tanımsız yöntem 3. İki sıfır taksit ve dokuz sıfır tutar kaynakta mevcut. Bunlar değiştirilmedi. BRL tutarları tam iki ondalıklı metin olarak korunur, kayan nokta dönüşümü ve eksik değer doldurma yok.

Temizlikte dışlanan satır yok. Her siparişinde ödeme bulunan çok siparişli müşteriler en yüksek tek sipariş ödeme sayısına göre azalan, eşitlikte kimliğe göre artan sırada seçildi. İlk iki hesap korundu. Sonraki hesaplar için aynı sıralamada sırasıyla 3, 4, 5 ve 6 siparişli ilk müşteriler alındı.

| Hesap | Sipariş | Ödeme satırı |
|---|---:|---:|
| demo1 | 2 | 33 |
| demo2 | 2 | 13 |
| demo3 | 3 | 14 |
| demo4 | 4 | 8 |
| demo5 | 5 | 5 |
| demo6 | 6 | 6 |
| demo7–demo100 | 234 | 255 |
| Toplam | 256 | 334 |

İlk altı hesabın ardından kalan uygun müşteriler, farklı sipariş durumu sayısı ve ardından sipariş sayısı azalan sırada, eşitlikte müşteri kimliği artan sırada seçildi. Böylece 94 hesap daha eklendi. Bu örneklem durum çeşitliliğini göstermek için seçildiği için genel veri dağılımını temsil etmez.

SQLite içinde 100 müşteri, 1 yönetici ve sipariş başına bir şifreli paket var. Demo dışında 99.185 sipariş ve 103.552 ödeme bırakıldı. Tekrar aktarım kayıtları çoğaltmaz. Kurgusal testler sayımlara dahil değildir.
