"""Streamlit arayüzünden bağımsız model yükleme ve tahmin yardımcıları."""

from pathlib import Path
from collections.abc import Mapping
import math

import joblib
import numpy as np
import pandas as pd


PAY_COLUMNS = ("PAY_0", "PAY_2", "PAY_3", "PAY_4", "PAY_5", "PAY_6")
MODEL_FILENAME = "kredi_riski_model.joblib"


def validate_bundle(bundle):
    """Kaydedilen paketin uygulamanın ihtiyaç duyduğu bilgileri taşıdığını denetle."""
    if not isinstance(bundle, dict):
        raise ValueError("Model dosyası bir model paketi içermiyor.")
    required = {
        "pipeline", "threshold", "input_columns", "defaults", "categories",
        "training_rows", "validation_rows", "validation_thresholds",
        "validation_brier", "versions",
    }
    missing = sorted(required.difference(bundle))
    if missing:
        raise ValueError("Model paketinde eksik bilgi var: " + ", ".join(missing))
    pipeline = bundle["pipeline"]
    if not hasattr(pipeline, "predict_proba") or not hasattr(pipeline, "classes_"):
        raise ValueError("Paket, eğitilmiş bir olasılık tahmin Pipeline'ı içermiyor.")
    if 1 not in list(pipeline.classes_):
        raise ValueError("Modelin sınıfları içinde temerrüt sınıfı (1) bulunamadı.")
    columns = list(bundle["input_columns"])
    if not columns or len(columns) != len(set(columns)):
        raise ValueError("Girdi sütunları boş veya yinelenmiş.")
    if not isinstance(bundle["defaults"], Mapping):
        raise ValueError("Varsayılan girdi değerleri geçerli değil.")
    if any(c not in bundle["defaults"] for c in columns):
        raise ValueError("Bazı girdi sütunlarının varsayılan değeri eksik.")
    if not 0 < float(bundle["threshold"]) < 1:
        raise ValueError("Kaydedilen karar eşiği 0 ile 1 arasında olmalı.")
    for column in PAY_COLUMNS:
        if not list(bundle["categories"].get(column, [])):
            raise ValueError(f"{column} için ödeme durumu kategorileri eksik.")
    get_active_features(bundle)
    return bundle


def load_bundle(path):
    """Yalnızca projenin yanında bulunan, güvenilen yerel model dosyasını yükle."""
    model_path = Path(path)
    if not model_path.is_file():
        raise FileNotFoundError(
            f"{model_path.name} bulunamadı. Dosyayı app.py ile aynı klasöre koyun."
        )
    return validate_bundle(joblib.load(model_path))


def get_active_features(bundle):
    """ColumnTransformer tarafından kullanılan adlandırılmış sütunları döndür."""
    pipeline = bundle["pipeline"]
    try:
        transformer = pipeline.named_steps["hazirlik"]
        specifications = transformer.transformers_
    except (KeyError, AttributeError) as exc:
        raise ValueError("Beklenen 'hazirlik' ön işleme adımı bulunamadı.") from exc
    active = []
    all_columns = list(bundle["input_columns"])
    for _, operation, selectors in specifications:
        if isinstance(operation, str) and operation == "drop":
            continue
        if isinstance(selectors, str):
            selectors = [selectors]
        elif isinstance(selectors, slice):
            selectors = all_columns[selectors]
        for selector in selectors:
            if isinstance(selector, (int, np.integer)):
                column = all_columns[int(selector)]
            else:
                column = selector
            if column not in all_columns:
                raise ValueError(f"Modelin kullandığı sütun girdilerde yok: {column}")
            if column not in active:
                active.append(column)
    if not active:
        raise ValueError("Modelin kullandığı girdi sütunları bulunamadı.")
    return active


def validate_inputs(values, active_features=None):
    """Sonlu sayıları kabul et; limit ve ödeme tutarlarının alan koşullarını denetle."""
    if not isinstance(values, Mapping):
        raise ValueError("Girdiler sütun adı ve değer çiftlerinden oluşmalı.")
    columns = list(active_features) if active_features is not None else list(values)
    cleaned = {}
    for column in columns:
        if column not in values:
            raise ValueError(f"Eksik girdi: {column}")
        value = values[column]
        if isinstance(value, (bool, np.bool_)):
            raise ValueError(f"{column} için sayısal bir değer girin.")
        try:
            numeric = float(value)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError(f"{column} için sayısal bir değer girin.") from exc
        if not math.isfinite(numeric):
            raise ValueError(f"{column} için sonlu bir sayı girin.")
        if column == "LIMIT_BAL" and numeric <= 0:
            raise ValueError("Kredi limiti sıfırdan büyük olmalı.")
        if column.startswith("PAY_AMT") and numeric < 0:
            raise ValueError("Ödeme tutarları negatif olamaz.")
        if column in PAY_COLUMNS and not numeric.is_integer():
            raise ValueError(f"{column} için bir ödeme durumu kodu seçin.")
        cleaned[column] = numeric
    return cleaned


def build_frame(bundle, values):
    """Aktif girdileri medyan varsayılanlarla birleştirip eğitimdeki sıraya getir."""
    active_features = get_active_features(bundle)
    cleaned = validate_inputs(values, active_features)
    for column in PAY_COLUMNS:
        if column in cleaned:
            categories = [float(x) for x in bundle["categories"][column]]
            if cleaned[column] not in categories:
                raise ValueError(f"{column} için pakette bulunan kategorilerden birini seçin.")
    row = {column: bundle["defaults"][column] for column in bundle["input_columns"]}
    row.update(cleaned)
    frame = pd.DataFrame([row], columns=list(bundle["input_columns"]))
    try:
        finite = np.isfinite(frame.to_numpy(dtype=float)).all()
    except (TypeError, ValueError) as exc:
        raise ValueError("Girdi tablosu geçerli sayılara dönüştürülemedi.") from exc
    if not finite:
        raise ValueError("Model girdilerinde eksik veya sonlu olmayan bir değer var.")
    return frame


def predict_risk(bundle, values):
    """Sınıf 1 (temerrüt) olasılığını, Pipeline'ın sınıf sırasını kullanarak döndür."""
    frame = build_frame(bundle, values)
    pipeline = bundle["pipeline"]
    class_index = list(pipeline.classes_).index(1)
    probability = float(pipeline.predict_proba(frame)[0, class_index])
    if not math.isfinite(probability) or not 0 <= probability <= 1:
        raise ValueError("Model geçerli bir olasılık üretemedi.")
    return probability
