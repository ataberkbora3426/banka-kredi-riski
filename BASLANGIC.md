# İlk çalıştırma, GitHub ve yayımlama

**[Web demosunu açın](https://ataberk-banka-kredi-riski.streamlit.app/)** — bilgisayarınıza kurulum yapmadan uygulamayı deneyebilirsiniz.

Kaynak kodu [GitHub deposunda](https://github.com/ataberkbora3426/banka-kredi-riski) bulunur. Bu rehber, bilgisayarda çalıştırma ve kendi kopyanızı GitHub ile Streamlit Community Cloud üzerinde yayımlama adımlarını açıklar.

## 1. Dosyaları hazırlayın

1. ZIP dosyasını indirin ve çift tıklayarak açın.
2. İçindeki `banka-kredi-riski` klasörünü kolay bulacağınız bir yere taşıyın.
3. Klasörde `app.py`, `ui_components.py`, `risk_core.py`, `finance_core.py`, `finance_demo.py`, `currency_utils.py`, `currency_ui.py`, `requirements.txt` ve `kredi_riski_model.joblib` dosyalarının birlikte durduğunu kontrol edin. Alt klasörleri de paketteki gibi koruyun.

`joblib` dosyası sizin Colab'dan dışa aktardığınız modeldir. Bu dosyanın adını değiştirmeyin. Model dosyaları çalıştırılabilir içerik taşıyabildiği için yalnız kendi oluşturduğunuz veya kaynağına güvendiğiniz dosyaları açın. [scikit-learn model kaydetme rehberi](https://scikit-learn.org/stable/model_persistence.html).

## 2. Uygulamayı bilgisayarda açın

Python 3.13 kuruluysa aşağıya geçin. Kurulu değilse [resmî Python indirme sayfasından](https://www.python.org/downloads/) 3.13 sürümünü kurun. Windows yükleyicisinde Python'ı komut satırından çalıştırmayı sağlayan PATH seçeneğini açın.

### Mac

Terminal'i açın. `cd ` yazın; sonrasında proje klasörünü Terminal penceresine sürükleyip Enter'a basın. Böylece Terminal doğru klasöre geçer. Ardından satırları sırayla çalıştırın:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

### Windows

Proje klasörünü Dosya Gezgini'nde açın. Adres çubuğuna `cmd` yazıp Enter'a basın. Açılan pencerede:

```bat
py -3.13 -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Son komuttan sonra tarayıcıda uygulama açılır. Otomatik açılmazsa terminalde gösterilen `Local URL` adresine tıklayın. Terminal açık kaldıkça uygulama çalışır; durdurmak için **Ctrl + C** kullanın.

Sonraki açılışlarda kurulumu tekrarlamanız gerekmez. Aynı klasörde `.venv` ortamını etkinleştirip `python -m streamlit run app.py` komutunu çalıştırmanız yeterlidir.

## 3. Sonucu doğru okuyun

### Risk senaryosu · NTD

Arayüz masaüstü ve mobil ekranlara uyarlanır. **Risk senaryosu** sekmesinde önce **Medyan örnek** düğmesine basın: form dolarken örneğin gerçek modelle hesaplanan sonucu tahmin panelinde görünür. Ardından **İki ay gecikme** düğmesini deneyin. Bu ikinci örnek, aynı başlangıç girdilerinden yalnız Eylül ve Ağustos ödeme durumlarını 2 ay gecikme koduna değiştirir. İki örnek de sentetiktir; gerçek bir kişiyi temsil etmez ve aradaki model çıktısı farkı bir neden-sonuç kanıtı değildir.

Kendi sentetik senaryonuz için formdaki alanları değiştirip **Riski hesapla** düğmesine basın. Sonrasında karar eşiği kaydırıcısını değiştirerek **aynı olasılık tahmininin** hangi sınıfa atanacağını inceleyin. Formdaki değerleri değiştirirseniz yeni senaryo için hesaplama düğmesine tekrar basın. Panel, son hesaplanan senaryoya aittir. **Senaryo sonucunu indir · CSV** ile bu girdileri, olasılığı, seçili eşiği ve sınıfı indirebilirsiniz.

Uygulamadaki risk tahmini, tarihsel veriyle eğitilmiş modelin çıktısıdır. Eşik **0,20** iken olasılık tahmini bu değere eşit veya daha yüksekse kayıt sınıf 1 olarak işaretlenir. Eşik düştüğünde daha çok kayıt işaretlenebilir; yanlış alarm da artabilir.

Değerlendirme bölümündeki kaçan temerrüt / yanlış alarm grafiği ve kayıtlı eşik tablosu, aynı 4.800 doğrulama kaydında ölçülmüş dört eşiğe aittir; kaydırıcı bu sonuçları yeniden hesaplamaz. README'deki ilk test sonuçları ayrı bir model aşamasındandır. Bu iki tabloyu aynı modelin sonucu olarak sunmayın. Risk senaryosundaki parasal girişler NTD birimindedir; TL tutarları doğrudan girilmemelidir.

### Bütçe ve borç takibi · TL kayıtlar, sekiz rapor birimi

Bu sekme kredi riski modelinden ayrı bir planlama demosudur. Her ziyaretçinin oturumunda örnek gelir, giderler ve borçlar açılır; uygulamada kullanıcı girişi, ortak kayıt veya kalıcı veritabanı bulunmaz.

1. **Plan yılı** ve **Bütçe ayı** seçin. Her yıl ve ayın gelir/gider profili oturumda ayrı tutulur; bir ayı düzenlemek diğer ayları değiştirmez. Yeni aylar aynı sentetik başlangıç değerleriyle açılır. **Ocak–Aralık** grafiği ve yıllık bütçe tablosu seçili yılın 12 ayını gösterir.
2. Seçili ayın bütçe formunda gelir, fatura ve diğer giderleri **TL olarak** değiştirip **Bütçeyi güncelle** düğmesine basın. Taksitleri giderlere tekrar eklemeyin; uygulama seçili ayın bütün planlı taksitlerini ayrıca düşer.
3. İsterseniz yeni bir örnek borç adı, başlangıç tarihi, ilk vade, taksit sayısı ve sabit **TL** tutarı girin. Son vade otomatik hesaplanır.
4. **Taksit takvimi ve ödeme durumu** tablosundaki **Ödendi** kutularını değiştirin. Kalan plan ve aylık özetler güncellenir. Bu işaretler banka ödemesini doğrulamaz; son vadenin geçmesi de borcu kapatmaz. Bütün taksitler ödendi işaretlenince borç **Kapandı** görünür.
5. Seçili ay içindeki **Vade değerlendirme tarihi** ile vade durumunu inceleyin. **Taksit takvimini CSV indir** veya **Yıllık bütçe planını CSV indir** ile planın o anki görünümünü alın; **Örnek senaryoyu sıfırla** ile örnek verilere dönün.

Aylık bütçe farkı = gelir − faturalar − diğer sabit giderler − yaşam giderleri − o ayın bütün planlı taksitleri. Bir taksiti ödendi işaretlemek bu farkı artırmaz. Önceki aylardan geciken tutarlar ayrıca gösterilir; bu bir banka hesabı bakiyesi değildir. Kalan plan, ödenmemiş taksitlerin toplamıdır; anapara ve faiz dökümü değildir.

**Rapor para birimi** alanından **TRY, USD, EUR, GBP, CHF, CAD, AUD veya JPY** seçebilirsiniz. Bunlar sırasıyla Türk lirası, ABD doları, Euro, İngiliz sterlini, İsviçre frangı, Kanada doları, Avustralya doları ve Japon yenidir.

Yabancı para görünümünde **TCMB referansı** seçilirse kamuya açık günlük verinin seçili para birimine ait döviz satış kuru, kaynağı ve yayın tarihi gösterilir. `ForexSelling` değeri `Unit` alanına bölünür; gösterilen kur **1 birim yabancı para kaç TL?** sorusunun karşılığıdır. Bu anlık işlem kuru değildir. Kur alınamazsa veya kendi karşılaştırmanızı yapmak isterseniz **Kendi senaryo kurum** seçeneğinden seçili para biriminin bir birimi için TL karşılığını girin. Bu değer sizin varsayımınızdır; canlı kur diye sunulmaz. Kur girmeden yabancı para raporu gösterilmez; isterseniz TL'ye dönün.

**Başka rapor birimi seçiliyken de bütçe ve borç girişlerini TL olarak yapın.** Kayıtlar TL kalır; yalnız rapor tutarları seçilen kura bölünerek dönüştürülür. Aynı tek kur bütün yıl ve aylara uygulanır; her ayın tarihsel kuruyla hesap yapılmaz. Taksit ve yıllık bütçe CSV'lerinde rapor birimi ve dönüşüm kuru bulunur. Döviz alım/satımı veya piyasa işlemi yapılmaz. Kur kaynağı: [TCMB günlük XML](https://www.tcmb.gov.tr/kurlar/today.xml).

Bu bölümdeki tutarlar risk modeline aktarılmaz; modelin tarihsel NTD girdileri aynı kalır. Faiz, erken kapama veya kredi uygunluğu hesaplanmaz. Veriler yalnız oturumda tutulur ve oturum sona erdiğinde kaybolabilir. İndirilen CSV uygulamaya geri yüklenmez; kalıcı kayıt gerekiyorsa bu sürüm bunu sağlamaz.

## 4. İsteğe bağlı: GitHub'da yeni bir kopya oluşturun

[Projenin GitHub deposu](https://github.com/ataberkbora3426/banka-kredi-riski) zaten hazırdır; aynı adla yeniden oluşturmanız gerekmez. Aşağıdaki adımlar, kendi hesabında yeni bir kopya oluşturmak isteyenler içindir.

1. [GitHub](https://github.com/) hesabınıza girin ve **New repository** seçin.
2. Hesabınızda kullanılmayan bir depo adı yazın; örneğin `banka-kredi-riski-demo`.
3. Açıklama için şunu kullanabilirsiniz: `UCI kredi kartı verisiyle lojistik regresyon, eşik analizi ve Streamlit eğitim demosu.`
4. Portföyünüz herkesçe görülsün istiyorsanız **Public** seçin; **Private** seçeneği de kullanılabilir.
5. Paketinizde README ve `.gitignore` zaten var. Oluşturma ekranında bunları yeniden ekleme seçeneklerini boş bırakıp **Create repository** düğmesine basın.
6. Yeni depoda **uploading an existing file** bağlantısını veya **Add file → Upload files** seçeneğini açın.
7. ZIP'in kendisini yüklemeyin. Açtığınız klasörün **içeriğini** yükleyin. `app.py` ve `requirements.txt` deponun ana düzeyinde görünmelidir.
8. **Commit changes** ile kaydedin.

`.venv`, kişisel dosyalar veya gizli anahtarlar eklemeyin. `.gitignore` gizli bir dosya olduğundan web üzerinden yüklerken görünmeyebilir; uygulamanın çalışması için zorunlu değildir. Gerekirse GitHub'da **Add file → Create new file** ile `.gitignore` adını ve paketteki içeriğini ekleyebilirsiniz.

Resmî rehberler: [Yeni depo oluşturma](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-new-repository), [dosya yükleme](https://docs.github.com/en/repositories/working-with-files/managing-files/adding-a-file-to-a-repository).

## 5. Streamlit'te web adresi oluşturun

1. [Streamlit Community Cloud](https://share.streamlit.io/)'a GitHub hesabınızla giriş yapın ve deponuza erişim sağlayın.
2. **Create app → Deploy from repo** seçin.
3. Deponuzu seçin; dal olarak **main**, başlangıç dosyası olarak **app.py** girin. Deponuzda dal adı farklıysa o adı kullanın.
4. **Advanced settings** içinden Python sürümünü **3.13** seçip **Save** ile kaydedin. Model Colab'da Python 3.13 ile oluşturulmuştur; varsayılan sürümü kontrol etmeden bırakmayın.
5. **Deploy** ile başlatın ve kurulumun bitmesini bekleyin.
6. Uygulama açıldığında oluşan gerçek web adresini kopyalayın. GitHub deponuzun **About → Website** alanına bu adresi ekleyebilirsiniz.

Uygulama, kök dizindeki `requirements.txt` dosyasını kullanır; bu demo için API anahtarı gerekmez. Adımlar ve Python sürüm ayarı [resmî Streamlit yayımlama rehberine](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) dayanır.

## Bir sorun çıkarsa

| Görünen durum | İlk kontrol |
|---|---|
| `python3.13` veya `py` bulunamadı | Python 3.13 kurulumu ve PATH ayarı |
| `No module named ...` | `.venv` etkin mi ve `requirements.txt` kurulumu tamamlandı mı? |
| Model dosyası bulunamadı | `kredi_riski_model.joblib`, `app.py` ile aynı klasörde mi? |
| Paket/model sürümü uyumsuzluğu | Python 3.13 ve paketteki `requirements.txt` kullanılıyor mu? |
| Bulut kurulumunda hata | **Manage app → Logs** içindeki ilk hata mesajını inceleyin. |

Takıldığınızda hata metnini paylaşın. Çözüm ararken model dosyasını yeniden eğitmeniz veya test verisinde eşik denemeniz gerekmez.

## Portföyü tamamlamak için

Uygulamanın ekran görüntüleri README'de bulunur. Colab defterinizi de isterseniz `.ipynb` olarak ekleyebilirsiniz; paylaşmadan önce kişisel dosya yollarını ve özel bilgileri temizleyin. İlk eğitim/test ayrımı ve veri hazırlama kodunun da depoya eklenmesi, eğitimin baştan yeniden yapılabilmesini sağlayacaktır.
