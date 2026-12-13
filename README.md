# Banka Kredi Riski — Lojistik Regresyon ve Streamlit

UCI kredi kartı veri setiyle hazırlanmış, model değerlendirmesinden etkileşimli bir uygulamaya uzanan bir öğrenme ve portföy projesi. Amaç, bir sınıflandırma modelini yalnız doğrulukla değerlendirmek yerine temerrütleri yakalama, yanlış alarm, karar eşiği ve olasılık kalibrasyonunu birlikte incelemek. Uygulamada ayrıca, modelden ayrı çalışan bir TL bütçe ve taksit planlama demosu bulunur.

**[Web demosunu açın](https://ataberk-banka-kredi-riski.streamlit.app/)** — tarayıcıdan kullanmak için kurulum gerekmez.

Kaynak kodu: [GitHub — banka-kredi-riski](https://github.com/ataberkbora3426/banka-kredi-riski). Bilgisayarda çalıştırma adımları aşağıdadır.

**Bu uygulama tarihsel veriye dayalı bir eğitim demosudur. Canlı kredi değerlendirme sistemi değildir.**

![Streamlit senaryo formu](docs/dashboard.png)

![Örnek senaryonun model çıktısı](docs/tahmin-sonucu.png)

## Projenin gösterdiği beceriler

- Sayısal ve kategorik değişkenler için `ColumnTransformer` ve `Pipeline` kullanımı.
- Lojistik regresyonla sınıf ve olasılık tahmini.
- Sınıf dengesizliğinde precision, recall, F1, ROC-AUC ve PR ölçümlerini yorumlama.
- Eşikleri eğitim verisinden ayrılan doğrulama bölümünde karşılaştırma.
- Brier skoru ve güvenilirlik eğrisiyle olasılık tahminlerini inceleme.
- Eğitilmiş Pipeline'ı Streamlit uygulamasında yeniden kullanma.
- Masaüstü ve mobil ekranlara uyarlanan bir arayüz, sentetik örnekler ve CSV çıktıları hazırlama.
- Bütçe ve taksit takibinde tarih, ödeme durumu ve tutar kurallarını model tahmininden ayrı uygulama.

## Uygulamada neler var?

- Lacivert, petrol yeşili ve açık zemin kullanan; masaüstü ve mobil ekranlara uyarlanan bir karşılama alanı ve kart düzeni.
- Limit, altı aylık ödeme durumu ve ekstre/ödeme tutarları için senaryo formu.
- Formu doldurup gerçek modelle tahmin hesaplayan **Medyan örnek** ve **İki ay gecikme** düğmeleri. İkinci örnek, aynı başlangıç girdilerinden yalnız `PAY_0` ve `PAY_2` değerlerini 2 ay gecikme koduna değiştirir; örnekler gerçek müşteri kaydı değildir.
- Son hesaplanan senaryonun olasılığını, eşiğini ve sınıfını birlikte gösteren tahmin paneli; kullanılan girdiler ve altı aylık ekstre/ödeme görünümü.
- Son hesaplanan senaryoda sınıf sonucunu değiştiren karar eşiği kaydırıcısı.
- Senaryo girdileri ve sonucunu indiren CSV çıktısı.
- Aynı 4.800 kayıtta ölçülmüş dört eşik için kaçan temerrüt / yanlış alarm karşılaştırması, kayıtlı doğrulama tablosu ve Brier skoru.
- Ayrı bir **Bütçe ve borç takibi** sekmesinde yıl ve ay seçimi, her yılın Ocak–Aralık 12 aylık görünümü, aylara ayrı gelir/gider profilleri, taksit takvimi, ödeme işaretleri ve CSV çıktısı.
- Bütçe raporlarında **TRY, USD, EUR, GBP, CHF, CAD, AUD ve JPY** seçimi: tarihi gösterilen TCMB referansı veya kullanıcının girdiği senaryo kuruyla dönüşüm. Kayıtlar ve giriş formları TL olarak kalır.

Eşik kaydırıcısı olasılığı veya modeli değiştirmez; aynı tahminin hangi sınıfa atanacağını değiştirir. Değerlendirme tablosu kayıtlı dört doğrulama denemesine aittir ve kaydırıcıya göre yeniden hesaplanmaz.

### Bütçe ve borç takibi demosu

![12 aylık bütçe ve taksit planlama paneli](docs/butce-plani.png)

Bu bölüm, her ziyaretçi için ayrı bir Streamlit oturumunda örnek borçlarla başlar. **Plan yılı** ve **Bütçe ayı** seçilerek her yıl ve ay için ayrı gelir, fatura ve diğer gider profilleri düzenlenir. Yeni aylar aynı sentetik başlangıç değerleriyle açılır; bir ayın düzenlenmesi diğer ayları değiştirmez. Seçili yılın **Ocak–Aralık 12 aylık** taksit grafiği ve bütçe tablosu bütün yılı gösterir.

Sabit tutarlı aylık taksit planı ekleyebilir ve taksitleri **Ödendi** olarak işaretleyebilirsiniz. Yaklaşan vadeler, gecikmiş taksitler ve kalan plan tutarları birlikte güncellenir. Seçili ayın içindeki değerlendirme tarihi vade durumunu belirler; son vadenin geçmesi borcu otomatik kapatmaz. Bir borç, bütün taksitleri ödendi işaretlendiğinde **Kapandı** görünür.

**Aylık bütçe farkı**, gelirden faturalar, diğer sabit giderler, yaşam giderleri ve seçili ayın bütün planlı taksitleri çıkarılarak hesaplanır. Bir taksiti ödendi işaretlemek bu farkı artırmaz. Önceki aylardan geciken tutarlar ayrıca gösterilir. Ödenmemiş taksit toplamı kalan anapara değildir; bütçe farkı da bir banka hesabı bakiyesi değildir.

**Para birimi seçimi yalnız rapor görünümünü değiştirir.** Desteklenen birimler Türk lirası (TRY), ABD doları (USD), Euro (EUR), İngiliz sterlini (GBP), İsviçre frangı (CHF), Kanada doları (CAD), Avustralya doları (AUD) ve Japon yeni (JPY)'dir. Bütçe ve borç girişleri ile oturumdaki kayıtlar daima TL'dir. Yabancı para raporlarında TL tutarları, seçilen para biriminin **bir birimi için TL karşılığına** bölünür.

[TCMB'nin kamuya açık günlük verisindeki](https://www.tcmb.gov.tr/kurlar/today.xml) seçili para biriminin **döviz satış** (`ForexSelling`) değeri, `Unit` alanına bölünerek bir birimin TL karşılığına indirilir. Kaynak ve yayın tarihi gösterilir; bu anlık işlem kuru değildir. Kur alınamazsa kullanıcı kendi senaryo kurunu girebilir veya TL görünümüne dönebilir. Elle girilen değer canlı piyasa kuru olarak sunulmaz. Seçilen **tek kur bütün yıl ve aylara** uygulanır; her ayın tarihsel kuruyla değerleme yapılmaz. Taksit ve yıllık bütçe CSV'leri seçili rapor birimini ve kullanılan dönüşüm kurunu içerir. Döviz alım/satımı veya başka bir piyasa işlemi yapılmaz.

Kayıtlar kalıcı olarak saklanmaz; kullanıcı girişi ve veritabanı yoktur. Oturum sona erdiğinde veriler kaybolabilir. CSV indirme, planın o anki görünümünü dışarı alır; uygulamada CSV'den geri yükleme bulunmaz. **Bu bölüm UCI modelinin NTD girdileriyle bağlantılı değildir.** Ödeme işaretleri banka işlemini doğrulamaz; faiz, erken kapama veya kredi uygunluğu hesaplanmaz.

## Bulgular ve iki farklı model aşaması

### 1. Colab'daki ilk model — test sonuçları

İlk Pipeline 24.000 kayıtla eğitildi ve 6.000 kayıtta değerlendirildi. İlk eğitim/test ayrımının rastgelelik ve tabakalama ayarları bu pakette doğrulanmış değildir.

| Ölçüm | İlk modelin test sonucu |
|---|---:|
| Accuracy | %81,58 |
| Precision — sınıf 1 | %65,77 |
| Recall — sınıf 1 | %34,89 |
| F1 — sınıf 1 | 0,456 |
| ROC-AUC | 0,7544 |
| Average Precision — AP | 0,5210 |
| PR-AUC — trapez | 0,5202 |

Karışıklık matrisi: **TN 4.432 · FP 241 · FN 864 · TP 463**. Testte herkese sınıf 0 diyen referansın accuracy'si %77,88'dir. Accuracy'deki artış 3,70 yüzde puandır; buna karşın model gerçek temerrütlerin yaklaşık üçte ikisini kaçırmıştır.

### 2. Uygulamada kullanılan model — doğrulama sonuçları

Uygulamaya aktarılan `model_val`, ilk Pipeline'ın eğitilmemiş bir kopyasının alt eğitim bölümünde yeniden eğitilmesiyle oluşturulmuştur. İlk 24.000 eğitim kaydı, `stratify=y_train` ve `random_state=42` ile yeniden ayrılmıştır:

- **19.200 kayıt:** Pipeline'ı eğitmek için.
- **4.800 kayıt:** Eşik ve kalibrasyon incelemesi için.

| Eşik | Precision | Recall | F1 | FN: kaçan | FP: yanlış alarm |
|---|---:|---:|---:|---:|---:|
| 0,50 | 0,670 | 0,344 | 0,454 | 697 | 180 |
| 0,40 | 0,637 | 0,395 | 0,487 | 643 | 239 |
| 0,30 | 0,562 | 0,477 | 0,516 | 555 | 395 |
| **0,20** | **0,466** | **0,595** | **0,523** | **430** | **725** |

Değerler Colab çıktılarından yuvarlanarak aktarılmıştır. Demo başlangıç eşiği **0,20**'dir; bu, yalnız denenen dört eşik arasında en yüksek F1'i vermiştir. Gerçek hata maliyetleriyle belirlenmiş bir kredi politikası veya tüm eşikler arasında kanıtlanmış optimum değildir. Aynı doğrulama bölümünde seçildiği için bu eşikteki başarı keşif amaçlı bir tahmindir.

Doğrulama Brier skoru **0,1389**; alt eğitimdeki temerrüt oranını herkese veren sabit tahminin skoru **0,1723**'tür. Beş eşit sıklıklı gruptan oluşan kalibrasyon grafiğinde ortalamalar ideal çizgiye yakındır. Bu kaba kontrol, tüm risk düzeylerinde kusursuz kalibrasyon kanıtı değildir. [Kalibrasyon ve Brier skoru](https://scikit-learn.org/stable/modules/calibration.html).

**İlk modelin test tablosu, uygulamada kullanılan modelin test başarısı değildir.** Uygulama modelinin bağımsız nihai test raporu bu pakette bulunmaz. Eşik denemelerinde test verisi kullanılmamıştır.

## Veri ve model

Veri kaynağı: [UCI — Default of Credit Card Clients](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients). Veri seti 30.000 kaydı ve 23 açıklayıcı değişkeni kapsar; ödeme geçmişi Nisan–Eylül 2005 Tayvan verileridir. Hedefte **1 = sonraki ay temerrüt**, **0 = temerrüt yok**. Parasal alanların birimi **Yeni Tayvan dolarıdır (NTD)**; Türk lirası değildir.

| İşlem | Kullanılan alanlar |
|---|---|
| Medyanla tamamlama + standart ölçekleme | `LIMIT_BAL`, `BILL_AMT1`–`BILL_AMT6`, `PAY_AMT1`–`PAY_AMT6` |
| En sık değerle tamamlama + one-hot kodlama | `PAY_0`, `PAY_2`–`PAY_6` |
| Sınıflandırıcı | `LogisticRegression(max_iter=2000)` |

Pipeline giriş şeması 23 sütundur; **19 sütun modelde aktiftir**. `AGE`, `SEX`, `EDUCATION` ve `MARRIAGE` mevcut `ColumnTransformer` listelerinde yer almadığı için bırakılır. `ID` ve hedef sütunu girdiye dahil değildir. Demografik alanların dışarıda tutulması, modelin adil olduğunu tek başına göstermez.

## Bilgisayarda çalıştırma

Python **3.13** kullanın. Proje klasöründe bir terminal açın ve:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Windows'ta ilk iki satır yerine `py -3.13 -m venv .venv` ve `.venv\Scripts\activate` kullanın. Model dosyası `kredi_riski_model.joblib`, `app.py` ile aynı klasörde kalmalıdır.

İlk kez kurulum yapıyorsanız [BASLANGIC.md](BASLANGIC.md) dosyasındaki adımları izleyin. GitHub'a yükleme ve Streamlit Community Cloud üzerinde yayımlama adımları da bu rehberdedir.

Bu sürüm API anahtarı veya ortam değişkeni gerektirmez. `.env.example`, gelecekteki yerel ayarlar için boş bir şablondur; gerekirse `.env` adıyla kopyalayabilirsiniz. Uygulama `.env` dosyasını otomatik okumaz. `.gitignore`, yerel `.env` dosyalarını ve `.streamlit/secrets.toml` dosyasını Git takibinin dışında bırakır; bu dosyaları web arayüzünden de yüklemeyin.

## Dosyalar

| Dosya | İşlev |
|---|---|
| `app.py` | Streamlit kullanıcı arayüzü |
| `ui_components.py` | Ortak görünüm, karşılama alanı ve model sonuçlarının görsel sunumu |
| `risk_core.py` | Model ve giriş işlemleri |
| `finance_core.py` | Bütçe, taksit tarihleri, toplamlar ve ödeme durumu kuralları |
| `finance_demo.py` | Ziyaretçinin oturumunda çalışan TL bütçe ve borç arayüzü |
| `currency_utils.py` | TL kayıtlarını rapor birimine dönüştürme ve tarihli TCMB referansını okuma |
| `currency_ui.py` | Desteklenen sekiz rapor birimi, kur kaynağı ve elle girilen senaryo kuru |
| `kredi_riski_model.joblib` | Pipeline, başlangıç eşiği ve doğrulama özeti |
| `requirements.txt` | Ortam için paket sürümleri |
| `.env.example` | Gizli değer içermeyen yerel ayar şablonu |
| `.gitignore` | Yerel ayarları, sanal ortamı ve geçici dosyaları Git takibinin dışında tutar |
| `BASLANGIC.md` | Kurulum, GitHub ve yayımlama rehberi |
| `MODEL_KARTI.md` | Modelin kapsamı, değerlendirmesi ve sınırları |
| `model_ozeti.json` | Girdi varsayılanları, gerçek doğrulama ölçümleri ve sürümler |
| `tests/test_dashboard.py` | Gerçek model ve arayüz davranışı kontrolleri |
| `tests/test_finance.py` | Taksit tarihleri, ödeme durumu ve bütçe toplamı kontrolleri |
| `tests/test_finance_ui.py` | Aylık profillerin ve ziyaretçi oturumlarının ayrılığı; para birimi değişirken TL kayıtların korunması |
| `tests/test_currency.py` | Kur dönüşümü ve TCMB yanıtını okuma kontrolleri |

## Kontroller

Paket bağımlılıkları kurulduktan sonra:

```bash
python -m unittest discover -s tests -v
```

Kontroller; modelin girdi sütun sırasını ve sınıf 1 olasılığını, negatif ekstre desteğini,
geçersiz girdilerin reddini, sentetik örneklerde form ile gösterilen sonucun eşleşmesini
ve eşik değişirken olasılık ile kayıtlı doğrulama tablosunun sabit kalmasını denetler.
Bütçe kontrolleri kısa aylar ve artık yıl dahil vade hesaplarını, ödendi/gecikmiş ayrımını,
borcun kapanma koşulunu ve aylık/yıllık toplamları sınar. Arayüz kontrolleri aylık
profillerin ve ziyaretçi oturumlarının ayrılığını, rapor birimi değişirken TL kayıtların
korunmasını denetler. Kur kontrolleri dönüşüm ve TCMB yanıtını okuma kurallarını sınar. Bunlar modelin gerçek dünyadaki
başarısını ölçen performans testleri değildir.

## Sınırlılıklar ve sonraki geliştirmeler

Bu veri seti güncel Türkiye bankacılık müşterilerini temsil etmez. Geçmiş dönemdeki performans; bugünün müşterileri, ürünleri veya ekonomik koşulları için başarı garantisi vermez. Demo çıktısı bireysel kredi kararı için kullanılmamalıdır.

Tam eğitim Colab defteri ve ilk veri hazırlama adımları henüz bu pakete dahil değildir. Paket, kayıtlı modelle uygulamayı çalıştırmayı sağlar; ham veriden tüm eğitimi yeniden üretme iddiası taşımaz. Sonraki geliştirmeler, defteri eklemek, FN/FP maliyetlerini tanımlamak, yeni bağımsız veride değerlendirmek ve alt gruplarda hata oranlarını incelemektir.

## Veri atfı

Yeh, I. (2009). *Default of Credit Card Clients* [Dataset]. UCI Machine Learning Repository. [https://doi.org/10.24432/C55S3H](https://doi.org/10.24432/C55S3H).

UCI, veri setini [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) ile yayımlar. Bu atıf veri setine ilişkindir; proje kodu için ayrıca bir yazılım lisansı seçilmemiştir.
