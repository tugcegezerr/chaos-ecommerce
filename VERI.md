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

Temizlikte dışlanan satır yok. En az iki siparişli, her siparişinde ödeme bulunan müşteriler en yüksek tek sipariş ödeme sayısına göre azalan, eşitlikte kimliğe göre artan sırada seçildi. demo1 için 2 sipariş ve 33 satır, demo2 için 2 sipariş ve 13 satır aktarıldı. SQLite içinde 2 müşteri, 1 yönetici, 4 sipariş ve 46 satırı kapsayan 4 şifreli paket var. Demo dışında 99.437 sipariş ve 103.840 ödeme bırakıldı. İkinci aktarım yeni kopya oluşturmadı. Kurgusal testler bu sayımlara dahil değildir.
