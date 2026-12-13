# Model kartı

## Amaç ve kullanım kapsamı

Bu model, tarihsel kredi kartı verilerinden ikili temerrüt sınıflandırmasını öğrenmek ve sonuçlarını bir Streamlit arayüzünde göstermek için hazırlanmıştır. Hedef **1 = sonraki ay temerrüt**, **0 = temerrüt yok**. Çıktı, modelin veri setindeki hedef için ürettiği olasılık tahminidir.

Demo; model değerlendirme, eşik seçimi ve kalibrasyon konularında eğitim amacı taşır. Güncel müşteriler için kredi verme, reddetme veya limit belirleme sistemi olarak doğrulanmamıştır.

## Veri

- **Kaynak:** [UCI Default of Credit Card Clients](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients).
- **Kapsam:** 30.000 kayıt; Tayvan'da Nisan–Eylül 2005 ödeme geçmişi.
- **Parasal birim:** Yeni Tayvan doları, NTD.
- **Atıf:** Yeh, I. (2009). *Default of Credit Card Clients* [Dataset]. UCI Machine Learning Repository. [DOI: 10.24432/C55S3H](https://doi.org/10.24432/C55S3H).
- **Veri lisansı:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Verinin dönemi ve coğrafyası güncel Türkiye bankacılık müşterilerine genellenebilirliği sınırlar. Bu paket, kayıt düzeyinde ham veri içermez.

## Model ve girdiler

Kayıtlı dosya: `kredi_riski_model.joblib`. İçinde `model_val` Pipeline'ı, giriş şeması, başlangıç değerleri, kategori seçenekleri, eşik ve doğrulama özetleri bulunur.

| Bileşen | Tanım |
|---|---|
| Sayısal girdiler — 13 alan | `LIMIT_BAL`, `BILL_AMT1`–`BILL_AMT6`, `PAY_AMT1`–`PAY_AMT6` |
| Sayısal ön işleme | `SimpleImputer(strategy="median")` ve `StandardScaler` |
| Kategorik girdiler — 6 alan | `PAY_0`, `PAY_2`, `PAY_3`, `PAY_4`, `PAY_5`, `PAY_6` |
| Kategorik ön işleme | `SimpleImputer(strategy="most_frequent")` ve `OneHotEncoder(handle_unknown="ignore")` |
| Tahminleyici | `LogisticRegression(max_iter=2000)` |

Giriş şeması 23 sütun içerirken 19'u işlenir. `AGE`, `SEX`, `EDUCATION` ve `MARRIAGE` dönüştürücü tarafından bırakılır. `ID` ve hedef girdi değildir. Korumalı/demografik alanların çıkarılması, diğer alanlarda dolaylı ilişkiler olmadığını veya modelin adil olduğunu kanıtlamaz; alt grup değerlendirmesi yapılmamıştır.

## Eğitim ve değerlendirme düzeni

İlk eğitim/test boyutları 24.000/6.000'dir. Bu ilk ayrımın rastgelelik ve tabakalama ayarları sağlanan dosyalardan doğrulanamamıştır.

Uygulamada kullanılan Pipeline, ilk Pipeline'ın eğitilmemiş kopyasının **19.200** alt eğitim kaydında eğitilmesiyle oluşmuştur. Kalan **4.800** kayıt doğrulama için ayrılmıştır (`test_size=0.20`, `stratify=y_train`, `random_state=42`). Ön işleme bu kopyanın eğitimi sırasında öğrenilmiştir. Eşik ve kalibrasyon incelemesinde 6.000 test kaydı kullanılmamıştır.

### Uygulama modelinin doğrulama bulguları

| Eşik | Precision | Recall | F1 | FN | FP |
|---|---:|---:|---:|---:|---:|
| 0,50 | 0,670 | 0,344 | 0,454 | 697 | 180 |
| 0,40 | 0,637 | 0,395 | 0,487 | 643 | 239 |
| 0,30 | 0,562 | 0,477 | 0,516 | 555 | 395 |
| 0,20 | 0,466 | 0,595 | 0,523 | 430 | 725 |

Başlangıç eşiği 0,20, bu dört denemedeki en yüksek F1 nedeniyle seçilmiştir. Aynı doğrulama bölümünde seçim ve raporlama yapıldığından sonuç keşif amaçlıdır. FN/FP maliyetleri, kapasite sınırları veya kredi politikası bu seçime dahil edilmemiştir.

Doğrulama Brier skoru 0,1389; alt eğitim sınıf oranını kullanan sabit tahminin skoru 0,1723'tür. Beş eşit sıklıklı grupta güvenilirlik eğrisi ideal çizgiye yakın görünmüştür. Brier skoru yalnız kalibrasyonu ölçmez; beş grup da yerel hataları gizleyebilir. Ek bir olasılık kalibratörü eğitilmemiştir. [Kalibrasyon rehberi](https://scikit-learn.org/stable/modules/calibration.html).

### Ayrı aşama: ilk Pipeline'ın test bulguları

İlk, 24.000 kayıtla eğitilen model için: accuracy %81,58; precision %65,77; recall %34,89; F1 0,456; ROC-AUC 0,7544; AP 0,5210; trapez PR-AUC 0,5202. Karışıklık matrisi TN=4.432, FP=241, FN=864, TP=463'tür. Herkese sınıf 0 diyen referansın accuracy'si %77,88'dir.

**Bu ilk test sonuçları, dışa aktarılan 19.200 kayıtlık modelin sonuçları değildir.** Dışa aktarılan model için bağımsız nihai test raporu bulunmaz. İleride ilk test kümesi kullanılırsa daha önce incelendiği açıkça belirtilmelidir.

## Sınırlar ve yeniden üretilebilirlik

Model ekonomik değişim, veri dağılımı kayması, alt grup adaleti veya gerçek operasyonel maliyetler açısından doğrulanmamıştır. Eşik bir iş kararı içerir; düşük eşik daha fazla temerrüt yakalarken daha fazla yanlış alarm üretebilir.

Paket, kayıtlı modelin yüklenmesini ve uygulama tahminlerini yeniden çalıştırmayı sağlar. Tam Colab eğitim defteri ve veri hazırlama kodu dahil olmadığı için ham veriden eğitimin uçtan uca yeniden üretimi henüz sağlanmaz. Modelle birlikte saklanan sürüm bilgilerine uygun paketler kullanılmalıdır. Yalnız güvenilen model dosyaları yüklenmelidir. [Model kalıcılığı ve sürüm uyumu](https://scikit-learn.org/stable/model_persistence.html).
