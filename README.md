# ClearVoiceSilence

Bir ses dosyasını analiz eden ve meta verilerini JSON formatında kaydeden Python projesi.

## Özellikler

- Ses dosyası meta verilerini çıkarma (isim, süre, boyut, vb.)
- Meta verileri JSON formatında kaydetme
- RunPod storage simülasyonu

## Kurulum

```bash
pip install -r requirements.txt
```

## Kullanım

```bash
python main.py
```

## Proje Yapısı

- `main.py` - Ana uygulama dosyası
- `audio_analyzer.py` - Ses dosyası analiz modülü
- `storage_manager.py` - Storage yönetim modülü
- `requirements.txt` - Gerekli Python paketleri
- `RunpodStorage/` - Simüle edilmiş storage klasörü