# Kaotik Şifreleme ile Müşteriye Özel E-Ticaret Sipariş Arşivi

İki kişilik yerel bitirme projesi. Ödeme satırları veritabanından müşterinin tarayıcısına kadar şifreli gider ve yalnızca orada, müşterinin parolasından türetilen anahtarla çözülür. Yönetici bağımsız bir kaos deneyi çalıştırabilir. Sepet, kart bilgisi, canlı ödeme ve kargo entegrasyonu yoktur.

## Windows PowerShell

Windows 10 x64, Git, curl.exe ve Python 3.13.5 ile sınandı. macOS ve Linux için aşağıdaki bölüme bakın. Komutları proje kökünden çalıştırın. Etkinleştirme ve yürütme ilkesi değişikliği gerekmez.

```powershell
if (!(Test-Path local/reference)) { $env:CHAOS_SOURCE_URL = Read-Host "Harici chaos-encryption deposunun HTTPS adresi" }
python -m venv .venv
$p = (Resolve-Path .venv\Scripts\python.exe).Path
& $p -m pip install -r requirements.txt ziglang==0.13.0
& $p setup_demo.py --tools
& $p -m pytest -q
Get-Content local\demo.json
& $p -m uvicorn app:app --host 127.0.0.1 --port 8000 --no-access-log
```

## macOS ve Linux

Git ve Python 3.13 yeterlidir. curl varsa kullanılır, yoksa Python indirir. Komutları proje kökünden çalıştırın. setup_demo.py ve pytest başka bir klasörden çağrılsa da proje kökündeki raw ve local dizinlerine yazar.

```bash
[ -d local/reference ] || { read -rp "Harici chaos-encryption deposunun HTTPS adresi: " CHAOS_SOURCE_URL; export CHAOS_SOURCE_URL; }
python3 -m venv .venv
p="$PWD/.venv/bin/python"
"$p" -m pip install -r requirements.txt ziglang==0.13.0
"$p" setup_demo.py --tools
"$p" -m pytest -q
cat local/demo.json
"$p" -m uvicorn app:app --host 127.0.0.1 --port 8000 --no-access-log
```

Bu sistemlerde --tools, ENT'yi resmi ZIP içindeki C kaynağından, STS'yi de Windows'taki gibi Zig C ile derler. Programlar uzantısız ent ve assess adlarıyla oluşur. Aşağıdaki PowerShell komutlarında & $p yerine "$p" yazın.

[Arşivi açın](http://127.0.0.1:8000). Ctrl+C ile kapatın. Sonraki oturumlarda yalnızca $p tanımı ve son komut yeterli. Giriş dosyasını sadece özel terminalde görüntüleyin. Ekran paylaşmadan önce kapatın.

Kurulum belirtilen kaynak deposunu indirir, Olist dosyalarını hazırlar ve 100 müşteri (demo1–demo100) ile bir yönetici üretir. --tools, resmi ENT Windows programını açar ve STS kaynaklarını Zig C ile derler. Bu seçenek ve ziglang paketi olmadan arşiv çalışır, panel eksik araçları belirtir. İndirme dosyalarının SHA-256 değerleri ilk incelenen arşivlere sabitlidir. Değişirse yeni kaynağı inceleyin. İlk indirme internet gerektirir.

Kaggle API kapalıysa [Olist sayfasından](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) Download ile ZIP alın. [Veri raporundaki](VERI.md) üç CSV'yi doğrudan raw altına çıkarıp setup_demo.py komutunu tekrar çalıştırın. Token paylaşmayın.

```powershell
& $p audit.py
& $p archive.py
& $p -m pip check
& $p -m pytest -q -rs
```

İlk komut tüm veriyi kontrol eder. İkincisi yalnızca demo alt kümesini ekler ve mevcut kayıtları çözerek kaynakla karşılaştırır. Değişen kayıtları ezmez. İsteğe bağlı .env için .env.example örneğini kullanın. ARCHIVE_HOME sadece uygulama verilerini taşır. Araçlar ve kaynak local altında kalır. Testler proje kökündeki local/pytest-scratch dizinini her çalışmada yeniden oluşturur. Buraya kişisel dosya koymayın. Gerçek CSV, araç veya Node.js yoksa ilgili test atlanır. Node.js yalnızca tarayıcı kodunu Python ile karşılaştıran test için gerekir.

## İki veritabanı

- local/main.db şifresiz ana veridir. users, orders ve payments adlı üç tablodan oluşur. Sütunlar CSV dosyalarındaki asıl adlarını korur.
- local/archive.db şifreli arşivdir. Aynı adlı üç tablosu vardır, ödemeler yalnızca şifreli paket olarak durur. Web uygulaması sadece bu dosyayı okur.

İki dosyayı sipariş numarası bağlar: main.db içinde orders.order_id, archive.db içinde orders.id ve payments.id. Müşteride users.customer_unique_id ile users.uid aynıdır. archive.py demo müşterilerini main.db üzerinden okuyup şifreler. main.db CSV veya ayar değişince kendiliğinden yenilenir. Tek başına oluşturmak için & $p main_db.py çalıştırın. TablePlus'ta yan yana görmek için main.db bağlantısında local/compare.sql içindeki iki komutu sırayla çalıştırın.

Başka bir veri seti için datasets/olist.json örneğini yeni adla kopyalayın, sütun adlarını yazın ve .env içinde DATASET ile yeni bir ARCHIVE_HOME verin. = ile başlayan değer sütun yerine sabit kabul edilir, örneğin "installments": "=1". Tarih YYYY-MM-DD HH:MM:SS, tutar iki ondalıklı olmalıdır. Uymayan satırlar aktarılmaz ve raporda sayılır.

## Uçtan uca şifreleme

1. Girişte tarayıcı sunucudan hesabın rastgele tuzunu alır. PBKDF2-SHA256 (600.000 tur) ile paroladan bir kök değer, ondan da iki ayrı değer türetir: veri anahtarı ve giriş kanıtı.
2. Sunucuya yalnızca giriş kanıtı gider. Parola ve veri anahtarı tarayıcıdan çıkmaz. Anahtar o sekmede durur, çıkışta veya sekme kapanınca silinir.
3. Sunucu sipariş sayfasında ödemeyi şifreli paket olarak yollar. static/vault.js paketi tarayıcıda açar ve tabloyu doldurur.

archive.db içinde anahtar yoktur, yalnızca tuz ve giriş kanıtının Argon2id karması vardır. local/master.key artık veri açmaz, sadece oturum çerezlerini imzalar. Göstermek için bir sipariş sayfasının kaynağını görüntüleyin: tutar yerine data-blob içinde şifreli metin görünür.

Sınırlar:

- Parola unutulursa o müşterinin ödemeleri açılamaz. Parola değişirse kayıtlar yeniden şifrelenmelidir.
- Demo hesaplarını archive.py açtığı için parolaları local/demo.json içinde durur ve ilk şifrelemeyi bu komut yapar. Gerçek kullanımda parolayı müşteri belirler, bu dosya olmaz. Sunucunun sonradan gelen siparişi anahtarı bilmeden şifreleyebilmesi için müşteriye özel açık anahtar gerekir, bu sürümde yoktur.
- Sipariş numarası, tarihi ve durumu şifreli değildir.
- Tarayıcıdaki şifreleme işlevleri yalnızca HTTPS veya 127.0.0.1 üzerinde çalışır. Çözen kodu da sunucu gönderdiği için sunucunun bu kodu değiştirmediğine güvenilir.

Bu sürümden önce oluşturulmuş archive.db kullanılamaz. Dosyayı yedekleyip local dışına taşıyın ve archive.py komutunu yeniden çalıştırın. demo.json yerinde kalırsa parolalar değişmez.

## Dosyalar

- main_db.py şifresiz ana veritabanını kurar. datasets altındaki dosyalar sütun eşlemelerini tutar.
- audit.py veri kontrollerini, archive.py SQLAlchemy şemasını ve aktarımı yönetir.
- vault.py şifreleme bağdaştırıcısıdır. static/vault.js aynı çözme adımlarını tarayıcıda yapar. Yazma işlemi archive.py içindeki seed'dedir. read_payment yalnızca bu aktarımı denetler, web sunucusu kullanmaz.
- app.py ve webapp.py FastAPI giriş noktası ve rotalarıdır. templates ve static Türkçe arayüzü içerir.
- experiment.py yalnızca sayısal başlangıç değerleriyle çalışır. [Deney raporu](DENEY.md) kaynakları, anahtarları ve ölçümleri açıklar.
- tests altında kurgusal kayıt, gerçek veri ve araç testleri bulunur. raw, local ve .venv Git dışındadır.

## Demo sırası

100 müşteride 256 sipariş ve 334 ödeme satırı var. demo7 ile 17 sipariş üzerinde numara veya tarih aramasını, durum filtresini ve sıralamayı deneyin. Tek hesabın parolasını özel terminalde görmek için (Get-Content local/demo.json -Raw | ConvertFrom-Json).demo7 kullanın.

Önceki kurulumu genişletmek için sunucuyu durdurup aynı ortamda & $p archive.py çalıştırın. Mevcut hesapların tuzları ve parolaları korunur. Yeni hesapların parolaları local/demo.json içine eklenir.

1. demo1 ile girin. İki siparişi açın ve çoklu ödeme satırlarını gösterin. Bir detay adresini kopyalayın.
2. Çıkıştan sonra demo2 ile aynı adrese gidin. 404 sonucunu ve kendi siparişlerinin açıldığını gösterin. /analiz için 403 beklenir.
3. yonetici ile /siparisler için 403 gösterin. /analiz ekranında varsayılan değerlerle çalıştırın. Eğriyi, ENT çıktısını ve NonOverlappingTemplate ayrıntısını açın.
4. Sunucuyu durdurup yeniden başlatın. Aynı müşteriyle aynı detayın açıldığını gösterin. Anahtar dosyasını göstermeyin.

## Yönetici için denklem girişi

1. yonetici ile giriş yapıp /analiz sayfasını açın. Referans sistem düğmesi kaynak denklemlerini ve başlangıç değerlerini geri getirir. Alanları serbestçe düzenleyebilirsiniz. Deney müşteri anahtarlarını veya şifreleme ayarlarını değiştirmez. Hibrit depolama bu görevin kapsamı dışındadır.
2. Lojistik · kaotik düğmesine basın veya türü Ayrık zamanlı harita, değişkeni x, denklemi x = r*x*(1-x), parametreyi r=4, başlangıcı x=0.2, kaynağı x girin. Birden fazla değişkeni virgülle ayırın, her denklemi ayrı satıra yazın. Haritada sağ taraf bir sonraki değeri, adi diferansiyel denklemde türevi verir. Zamanı açıkça içermeyen sistemler desteklenir.
3. 2000 geçiş ve 10000 ölçüm adımıyla Yalnız kaos analizi seçip çalıştırın. Grafik ve üssü inceleyin. r=3.2 ile tekrarlayın. Beklenen sonuç iki nokta arasında periyodik harekettir.
4. r=4 değerine dönün. Kaos + NIST STS + ENT seçip çalıştırın. Tek değişken adı o bileşeni, all listelenen tüm değişkenleri sırayla kullanır. Sonuçtaki test isimlerini genişleterek p-değerlerini görün. ENT aynı bölümün altındadır.
5. Hesaplanamayan örneklerde işaretli alanı düzeltin. Parametreleri a=0.6,b=8 biçiminde girin. İzinli işlevler sin, cos, tanh, exp, log, sqrt, abs. Çarpma için *, tam sayı üs için ** kullanın. systems.py sözdizimi ağacında izinli işlemleri tek tek yorumlar.

## Katkı ve teslim

Önerilen iş bölümü bir ekip üyesi için sistem ve deneylerin akademik değerlendirmesi, diğer ekip üyesi için veri, web ve erişim kontrolleri, birlikte demo ve rapor kontrolüdür. Bu paylaşım teyit bekler. Önceden var olan kaynak katkısı [deney raporunda](DENEY.md) belirtilmiştir. Yeni uygulama ve testler Codex desteğiyle oluşturuldu.

Yerel prototipte aşama 0–5 işlevleri sınandı. Yalnızca uygulama kodu, kurulum dosyaları, testler ve raporlar paylaşım adayıdır. Yayın öncesinde git status --short -uall ve git diff --cached ile tekrar inceleyin. Harici kod ve veri depoya eklenmemelidir.
