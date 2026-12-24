# Kaynaklar ve literatür notları

Bu dosya, danışmanımızın istediği iki konuda okuduğumuz kaynakları özetler: kaotik sistem türleri ve hibrit kaotik sistemler. Makalelerin kendisi telif hakkı nedeniyle depoda yoktur. Her kaynağın DOI bağlantısı veya tez bilgisi aşağıda verilmiştir.

Bazı kaynakların yalnızca bir kısmını okuyabildik. Bunlar listede **(kısmen okundu)** olarak işaretlidir. Metindeki [1], [2] gibi numaralar, en alttaki kaynak listesindeki sıraya karşılık gelir.

## Birkaç terim

- **Kaotik sistem:** Kuralları belli (deterministik) olduğu hâlde başlangıç değerindeki çok küçük bir farkın zamanla tamamen farklı sonuç verdiği sistem.
- **Harita (map):** Adım adım hesaplanan, ayrık zamanlı kaotik sistem. Örnek: logistic harita.
- **Lyapunov üssü:** Yakın iki başlangıç değerinin ne kadar hızlı ayrıldığını ölçer. Pozitifse sistem kaotiktir.
- **RK4:** Diferansiyel denklemleri bilgisayarda küçük adımlarla çözmek için kullanılan sayısal yöntem.
- **NPCR / UACI:** Görüntü şifrelemede kullanılan iki ölçüt. İdeal değerler yaklaşık %99,61 ve %33,46'dır.
- **NIST testleri:** Bir sayı dizisinin ne kadar rastgele olduğunu ölçen standart test paketi. Bu projenin analiz panelinde de kullanılır.

## Bu projenin yeri

Projede tek bir kaotik sistem kullanılır. Bu sistem sürekli zamanlı, 3 boyutlu, tam sayı mertebeli ve matematiksel bir sistemdir (denklemler [DENEY.md](DENEY.md) içinde). RK4 ile çözülür ve çıktısı `floor(abs(v)×10¹²) mod 256` ile bayta çevrilir. Bu baytlar AES-256-GCM içinde kullanılır. Güvenliği AES-GCM sağlar.

Hibrit kaotik sistemler bu projede uygulanmamıştır. Aşağıdaki hibrit bölümü literatür taramasıdır ve sonraki dönem için bir çalışma konusu olarak düşünülmektedir.

## 1. Kaotik sistem türleri

Okuduğumuz kaynaklara göre kaotik sistemler 6 açıdan sınıflandırılabilir. İlk üçü en temel ayrımlardır, 4. ve 5. ileri teoridir.

1. **Zamana göre: ayrık veya sürekli.** Ayrık sistemler adım adım ilerler (logistic, tent gibi haritalar). Sürekli sistemler diferansiyel denklemle tanımlanır (Lorenz, Chen, Rössler). Kaynak: [1], [2].
2. **Boyuta göre: 1B, 2B, 3B ve üstü.** Boyut, sistemdeki değişken sayısıdır. Birden fazla pozitif Lyapunov üssü olan sistemlere hiperkaotik denir. Sürekli sistemlerde bunun için en az 4 boyut gerekir. Kaynak: [1], [2], [6].
3. **Mertebeye göre: tam sayı veya kesirli.** Klasik sistemlerde türev mertebesi tam sayıdır. Kesirli mertebeli sistemlerde mertebe 0,9 gibi bir değer alır ve sistem geçmiş durumlarından etkilenir. Kaynak: [5].
4. **Denklem yapısına göre.** Sistemler tek değişkenli standart bir forma (jerk formu) çevrilir ve yapısal olarak denk olanlar aynı aileye konur. Kaynak: [3].
5. **Yörünge tipine göre (Shilnikov ölçütü).** Homoklinik, heteroklinik, ikisi birden ve diğer. Kaynak: [4].
6. **Kaynağa göre: matematiksel veya fiziksel.** Matematiksel sistemler yalnızca denklemden gelir. Fiziksel sistemler bir devreden, lazerden ya da gerçek bir olaydan gelir. Kaynak: [6].

## 2. Hibrit kaotik sistemler

"Hibrit" kelimesi okuduğumuz makalelerde 4 farklı anlamda kullanılıyor. İlk üçü yeni bir kaotik sistem kurmanın yollarıdır. Dördüncüsü kaosun şifrelemede nasıl kullanılacağıyla ilgilidir.

1. **Formül karışımı.** Birden fazla kaotik sistemin denklemlerinden parçalar alınıp yeni bir denklem yazılır. Kaynak: [10], [12].
2. **Sürekli ve ayrık sistemin bağlanması.** Sürekli bir sistem ayrık bir haritayı sürekli etkiler. Kaynak: [9].
3. **Analog ve dijital sistemin birleşimi.** Bilgisayardaki kaos sınırlı hassasiyet yüzünden zamanla kendini tekrar etmeye başlar. Analog bir sistem dijital olanı düzelterek bunu önler. Kaynak: [11].
4. **Kaos ve klasik şifre.** Kaotik sistem AES veya RSA gibi bilinen bir şifreyle birlikte kullanılır. Kaynak: [6], [8].

Bu proje 4. türe en yakındır: kaotik sistem AES-GCM ile birlikte kullanılır. Ama proje tek bir kaotik sistem kullandığı için 1–3. anlamlarda hibrit değildir.

## 3. Kaynak listesi

### Kaotik sistem türleri

**[1]** Akmeşe, Ö. F., Emin, B., Alaca, Y., Karaca, Y., Akgül, A. (2024). The Time Series Classification of Discrete-Time Chaotic Systems Using Deep Learning Approaches. *Mathematics*, 12, 3052. https://doi.org/10.3390/math12193052
9 tane tek boyutlu ayrık haritayı (logistic, sine, tent, cubic, Pinchers, Spence, cusp, Ricker, Gauss) formülleriyle verir ve derin öğrenmeyle sınıflandırır.

**[2]** Uzun, S. (2022). Machine learning-based classification of time series of chaotic systems. *Eur. Phys. J. Special Topics*, 231, 493–503. https://doi.org/10.1140/epjs/s11734-021-00346-z
Lorenz, Chen ve Rössler gibi sürekli 3B sistemleri RK4 ile çözer ve makine öğrenmesiyle ayırt eder.

**[3]** Mendes, Lainscsek, Letellier (2026). Classification of chaotic systems by using canonical (jerk) forms: The case of Lorenz-like systems. *Chaos*, 36(5), 053141. https://doi.org/10.1063/5.0331781 **(kısmen okundu: yalnızca özet)**
Lorenz benzeri sistemleri jerk formuna çevirerek yapısal ve dinamik denkliğe göre sınıflandırır.

**[4]** Zhou, T., Chen, G. (2006). Classification of chaos in 3-D autonomous quadratic systems-I: Basic framework and methods. *International Journal of Bifurcation and Chaos*, 16. https://doi.org/10.1142/S0218127406016203 **(kısmen okundu: yalnızca özet)**
3B sistemlerdeki kaosu Shilnikov ölçütüne göre homoklinik, heteroklinik, karışık ve diğer olarak ayırır. Buradaki "hybrid" kelimesi karışık yörünge tipidir, hibrit kaotik sistem anlamına gelmez.

**[5]** Calgan, H., Gokyildirim, A., Ilten, E., Demirtas, M. (2025). Classification of fractional-order chaotic systems using deep learning methods. *Eur. Phys. J. Special Topics*, 234, 4879–4897. https://doi.org/10.1140/epjs/s11734-025-01604-0
Kesirli mertebeli Sprott H ve K sistemlerini inceler ve derin öğrenmeyle sınıflandırır.

**[6]** Zolfaghari, B., Koshiba, T. (2022). Chaotic Image Encryption: State-of-the-Art, Ecosystem, and Future Roadmap. *Applied System Innovation*, 5(3), 57. https://doi.org/10.3390/asi5030057
Derleme makale. Kaotik sistemleri alan, kaynak ve boyuta göre sınıflandırır. Yalnızca kaosa dayanan birçok şifrenin seçilmiş açık metin saldırısıyla kırıldığını gösterir.

**[7]** Tunçer, S. (2016). *Kaotik Sistem Tabanlı Görüntü Şifreleme*. Yüksek lisans tezi, Bilecik Şeyh Edebali Üniversitesi, Fen Bilimleri Enstitüsü. Danışman: Doç. Dr. Cihan Karakuzu.
Tent, cat, Lorenz, Chua, Lü ve Chen sistemlerini Türkçe anlatır ve kaotik görüntü şifreleme yöntemlerini uygular. Not: tezde Lorenz ve Lü denklemlerinin ikinci satırları yer değiştirmiş görünüyor, formüller başka bir kaynaktan kontrol edilmelidir.

### Hibrit kaotik sistemler

**[8]** Çavuşoğlu, Ü. (2016). *Kaos Tabanlı Hibrit Simetrik ve Asimetrik Şifreleme Algoritmaları Tasarımı ve Uygulaması*. Doktora tezi, Sakarya Üniversitesi. Danışman: Doç. Dr. Ahmet Zengin. YÖK Ulusal Tez Merkezi. **(kısmen okundu: ilk 24 sayfa)**
Yeni kaotik sistemler, kaos tabanlı rastgele sayı üreteçleri ve kaotik S-kutusu önerir. Kaosu RSA ve AES ile birleştirir. Bu projeye en yakın tasarım bu tezdedir.

**[9]** Gao, J., Shen, Y., Li, S., Zhang, J. (2025). An enhanced hybrid chaotic system and its application in image encryption. *Journal of King Saud University Computer and Information Sciences*, 37, 295. https://doi.org/10.1007/s44443-025-00320-y
Sürekli Lorenz sistemini ayrık Chebyshev haritasına bağlar. Parametreleri NSGA-II ile seçer.

**[10]** Abdullah, H. A., Abdullah, H. N., Al-Jawher, W. A. M. (2020). A hybrid chaotic map for communication security applications. *International Journal of Communication Systems*, 33, e4236. https://doi.org/10.1002/dac.4236
Hénon ve Rössler sistemlerinden terimler alarak yeni bir 3B ayrık harita kurar. Not: verilen NPCR/UACI değerleri ideal değerlerden uzaktır.

**[11]** Zheng, J., Hu, H. (2022). A highly secure stream cipher based on analog-digital hybrid chaotic system. *Information Sciences*, 587, 226–246. https://doi.org/10.1016/j.ins.2021.12.030
Analog Chen sistemiyle dijital 3B logistic haritayı birleştirerek dijital kaosun bozulmasını önler. Not: analog kısım bilgisayarda simüle edilmiştir.

**[12]** Jiang, M., Yang, H. (2023). Image Encryption Using a New Hybrid Chaotic Map and Spiral Transformation. *Entropy*, 25, 1516. https://doi.org/10.3390/e25111516
Logistic, ICMIC, Tent ve Chebyshev haritalarını birleştirerek tek boyutlu yeni bir harita kurar.

**[13]** Chaudhary, N., Shahi, T. B., Neupane, A. (2022). Secure Image Encryption Using Chaotic, Hybrid Chaotic and Block Cipher Approach. *Journal of Imaging*, 8, 167. https://doi.org/10.3390/jimaging8060167
Cat haritası, cat + logistic ve AES yöntemlerini karşılaştırır. Not: AES'in hangi modda kullanıldığı belirtilmemiştir, bu da AES sonuçlarını zayıf gösteriyor olabilir.

**[14]** Yiğit, A. (1997). *Çok-Boyutlu Kaotik Sistemler ile Şifreleme*. Yüksek lisans tezi, İstanbul Teknik Üniversitesi, Fen Bilimleri Enstitüsü. Danışman: Doç. Dr. Cüneyt Güzeliş. **(kısmen okundu: özet, 8. bölüm ve sonuç)**
Lorenz ve Chua sistemlerinin çıktılarının virgülden sonraki 10–12. basamaklarını toplayıp 256'ya göre modunu alarak bayt üretir ve rastgelelik testlerinden geçirir. Bu projedeki bayt üretme yöntemine en çok benzeyen kaynaktır. Not: testler yalnızca 5 diziyle yapılmıştır ve son basamaklar bilgisayarın yuvarlama davranışına bağlıdır. Bu projede x**2 yerine x*x kullanılmasının nedeni de benzer bir platform farkıdır (bkz. [DENEY.md](DENEY.md)).
