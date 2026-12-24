# Şifreleme ve deney raporu

## Köken ve kayıt biçimi

Harici chaos-encryption kaynağı (sürüm setup_demo.py içinde REV ile sabitlenmiştir) local/reference altında ayrı tutuldu. chaos/system.py, keys.py, binary.py ve cipher.py doğrudan bağımlılık olarak kullanılıyor. image.py görüntü boyutu, kanal ve dtype bilgisini koruyarak ham baytlarla çalışıyor. text.py zaten UTF-8 destekliyor. Yeni katkı sıralı ödeme listesini kompakt UTF-8 JSON olarak paketlemek, müşteri anahtarını türetmek, kaydı doğrulamak ve web erişimini sınırlandırmak. Kaynak denklemler ve iki geçişli dönüşüm değişmedi. Yalnız RK4 çözücüsü vault.py içinde aynı işlem sırasıyla yeniden yazıldı ve x**2 yerine x*x kullanıldı. x**2 sonucunun son biti işletim sisteminin pow işlevine göre değişebiliyor ve kaos bu farkı büyütüyor. Bu Mac'te rastgele 2.000.000 değerin 2.595'inde fark görüldü. x*x ile Python ve tarayıcı aynı baytları üretir. 0–1499 baytlık 6000 rastgele pakette fark çıkmadı. Genel lisans dosyası görülmediği için eski kod bu repoda yeniden dağıtılmıyor.

Sürekli sistem x′ = y − z − ax, y′ = bx − cy − xz, z′ = x² − dz. a=0,6, b=8, c=d=0,5. Anahtar sınıfının varsayılan başlangıcı (0,1, 0,1, 0,1). RK4 adımı 0,01 ve geçici rejim 2000 adım.

Her hesap için os.urandom ile 16 baytlık tuz üretilir. Kök değer PBKDF2-SHA256(parola, tuz, 600.000 tur) ile bulunur. HMAC-SHA256 ile data-v2 etiketi 32 baytlık müşteri anahtarını, login-v2 etiketi giriş kanıtını verir. Bu hesabı tarayıcı yapar, sunucuya yalnızca giriş kanıtı gider. Veritabanında tuz ve kanıtın Argon2id karması durur, anahtarın sarılı hali de yoktur. local/master.key yalnızca oturum çerezlerini imzalar, kaybolursa kayıtlar yine parolayla açılır. Veritabanını ele geçiren biri parolaları deneyerek tahmin edebilir, bu yüzden parola güçlü olmalıdır. local/demo.json sadece yerel demoda oluşturulan parolaları içerir. Aynı Windows hesabına erişebilen biri bu dosyaları okuyabilir. Üretim için ayrılmış anahtar hizmeti, HTTPS, oturum iptali ve giriş deneme sınırlaması gerekir.

v1 sözleşmesi vault.py ve sabit kaynak sürümünde tanımlı. Müşteri anahtarıyla HMAC-SHA256(trajectory-v1) çıktısının ilk üç büyük uçlu 64 bit sözcüğünün üst 53 biti 2⁵³ ile bölünür. Her f için 0,1 + 0,1f başlangıç bileşenidir. Kaynak Key bu temele, sekiz double ve geçiş sayısının ikili gösterimi ile rastgele 16 bayt nonce birleşiminin SHA-256 özetinden aynı kesir yöntemiyle 0,1f ekler. xyz dizisi sırayla düzleştirilir. |v|×10³ kesirlerinin sırası permütasyonu, nicemlenmiş akış ve 256 konum kaydırılmış hali iki yayılma dizisini, son 256 değerin |v|×10⁶ kesir sırası S-kutusunu verir. İleri ve geri zincirleme geçişler çözmede tersine alınır.

Her sipariş için tek BLOB içinde 12 bayt GCM nonce ve ardından şifreli iç paket ile 16 bayt etiket bulunur. İç paket kaos nonce, 32 bayt doğrulama özeti ve deneysel şifreli baytlardır. HMAC-SHA256 ile outer ve check etiketleri ayrı anahtarlar üretir. Ek doğrulanmış veri v1/müşteri/sipariş biçimindedir. İç HMAC farklı platformlardaki kayan nokta sapmalarını fark etmek içindir ve tarayıcıda da denetlenir. Sürüm yükseltmeden önce eski ortamda açma testi yapılmalıdır.

Tek kurgusal ödeme ve sonra iki gerçek müşteri için yazma, tekrar okuma ve özgün JSON baytlarını karşılaştırma geçti. İkinci Python sürecinde archive.py eski veriyi açtı. tests/test_vault.py deneysel çözmenin yanlış anahtar ve tek bit değişiminde hata vermeden farklı bayt döndürdüğünü gösterdi. Dış [AES-GCM](https://cryptography.io/en/latest/hazmat/primitives/aead/) yanlış anahtar, değişmiş metin veya başka bağlam için InvalidTag üretti.

## Dinamik analiz

Yönetici deneyi için izlenecek adımlar

1. /analiz ekranında Referans sistem örneğini seçin. x=y=z=0,1 başlangıcıyla 2000 geçiş, 10000 ölçüm ve h=0.01 ayarlarını bırakın. Kaynak all iken Kaos + NIST STS + ENT ile çalıştırın. Yörünge ve Lyapunov tahminini okuyun, NIST satırlarını açın.
2. Ayrık haritayı seçip değişken x, denklem x = r*x*(1-x), başlangıç x=0.2, parametre r=4 ve kaynak x yazın. Aynı iki adım sayısıyla çalıştırın. Frequency ve NonOverlappingTemplate satırlarını açın, aşağıdaki ENT değerini kontrol edin.
3. Sadece r=3.2 olarak değiştirip Yalnız kaos analizi seçin. İki noktalı yörüngeyi ve tahminin işaretini karşılaştırın. [Lojistik harita ve periyot katlanması](https://cpoli.github.io/physicskit/api/gallery/chaos/maps/plot_logistic_map.html) kontrol modeli olarak kullanıldı.

| Örnek | En büyük üs tahmini | Yorum |
|---|---:|---|
| Referans sistem | 0,274269 | Kaotik davranış gözlendi |
| Lojistik r=4 | 0,693158 | Kaotik davranış gözlendi |
| Lojistik r=3,2 | −0,916293 | Kaotik davranış gözlenmedi, periyot 2 |

Diferansiyel sistemde klasik RK4, haritada tüm değişkenler için eşzamanlı güncelleme kullanılır. İkinci yörüngeye 10⁻⁷ büyüklüğünde normalize edilmiş (1,2,…,n) yönünde sapma verilir. Önceki deneyde yalnız x yönü kullanıldığı için Referans sistem tahmini 0,294854 idi. Asıl yörünge ve üretilen baytlar değişmedi. Her 10 RK4 adımında veya her harita adımında uzaklık ilk büyüklüğe geri ölçeklenir. ln(d/10⁻⁷) toplamı geçen zamana veya iterasyon sayısına bölünür. Doğrusal ±0,1 kontrolleri geçti.

Tam süre ve iki yarı için tahminlerin tümü 0,02 üzerinde olduğunda, iki yarının genlikleri benzer, durum değerleri sınırlı ve son bölüm hareketliyse pozitif bulgu verilir. Tümü −0,02 altındaysa kaotik davranış gözlenmedi denir. Diğer durumlar belirsizdir. Bu eşikler deneysel tercihlerdir. Tek yönlü sonlu zaman tahmini tüm yönleri, sayısal yakınsamayı veya farklı başlangıçları garanti etmez.

## Dizi testleri

Referans sistem örneğinde nonce olmadan 41.667 adımın xyz değerlerinden ilk 125.000 tanesine floor(abs(v)×10¹²) mod 256 uygulanır. Ödeme ya da piksel kullanılmaz. SHA-256 değeri 41bc6b214fe6b120e8099a2fed2d9d19da20a914ea2fe21752215d6d3ca14237.

[ENT](https://www.fourmilab.ch/random/) bayt modunda entropi 7,998381 bit/bayt, ki-kare 281,16 ve aşım oranı %12,50, ortalama 127,6794, Monte Carlo π 3,134642154 ve seri korelasyon 0,001292 verdi.

[NIST STS 2.1.2](https://csrc.nist.gov/projects/random-bit-generation/documentation-and-software) Windows için Zig 0.13.0 ile kaynak değişmeden derlendi. assess.exe 1000000, dosya seçimi 0, input.bin, tüm testler 1, varsayılan ayarlar 0, tek akış 1, ikili mod 1. Blok 128, şablonlar 9, yaklaşık entropi 10, seri 16, doğrusal karmaşıklık 500. assess.c başarıda 1 döndürüyor. Tamamlanma mesajı ve freq.txt bit sayısı ayrıca denetlenir.

15 aile çalıştı. Frequency p=0,495239, Runs p=0,377525, FFT p=0,236498. NonOverlappingTemplate ailesinde p=0,008360 ve 0,008549 değerleri α=0,01 eşiğinin altında kaldı. Diğer ailelerde eşik altı gözlenmedi. Panel results.txt değerlerini araç sırasıyla gösterir. Yetersiz çevrim uyarılarında ilgili test yorumlanmaz. Tek akışla ikinci düzey geçiş oranı ve p-değeri düzgünlüğü yorumlanamaz. Çoklu karşılaştırmalar nedeniyle tekil düşük değerler dikkatle ele alınmalıdır. [NIST SP 800-22](https://csrc.nist.gov/pubs/sp/800/22/r1/upd1/final) istatistiksel testlerin kriptanalizin yerini tutmadığını belirtir.

## Yeni harita için bağımsız doğrulama

Lojistik r=4 için geçişten sonra aynı x yörüngesi 125.000 ölçüme kadar sürdürülür. Aynı nicemleme sonucu SHA-256 31d7dc3a5ccd02df84c8861bffae2a97dadd29fe7e6397af425136105098f15f. ENT 7,998514 bit/bayt ölçtü. Frequency p=0,506690 ve Runs p=0,990074. NonOverlappingTemplate p=0,001665 ve 0,007500 eşik altında kaldı.

tests/test_analysis.py içindeki test_raw_sts önce paneli çalıştırır. Ardından ayrı bir skaler döngüyle diziyi yeniden üretir, özeti karşılaştırır ve STS’yi ikinci kez çalıştırır. 15 ailenin results.txt dosyalarındaki 188 değer panel HTML’siyle aynı sırada ve birebir eşleşti. Denetim dosyaları sonraki teste kadar local/pytest-scratch altında kalır. Tekrar için PowerShell üzerinden & $p -m pytest tests/test_analysis.py -k raw_sts -s çalıştırın.

Her sunucu sürecinde en fazla iki deney ve her deney için benzersiz geçici klasör kullanılır. Aynı anda iki farklı HTTP isteğinde her yanıt yalnız kendi özetini içerdi. 1–5 değişken, en fazla 12 parametre, denklem başına 160 karakter ve 64 sözdizimi düğümü, 0–5000 geçiş, 1000–20000 ölçüm, RK4 adımı 0,0001–0,1. ENT 6, STS 30, analiz süreci 55 saniye ile sınırlı. Tamamlanan çalışmalarda form değerleri, yöntem türü ve sonuçlar local/experiments.jsonl dosyasına kaydedilir. Formül girişleri bu yüzden gizli bilgi içermemeli.
