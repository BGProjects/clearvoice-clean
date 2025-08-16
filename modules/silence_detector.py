#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sessizlik Tespit Sistemi - Direct Mod (Gürültülü Ortam Optimizasyonu)

Bu sistem ses dosyalarında sessizlik tespiti yapar:
- Direct Mod kullanır (en hızlı)
- Amplitude eşiği: 0.02 (gürültülü ortam için)
- Minimum sessizlik süresi: 0.5 saniye
- Step: 10
- Sonuçları detector.json olarak kaydeder
"""

import os
import json
import time
import wave
import numpy as np
from pathlib import Path
from datetime import datetime


class SilenceDetector:
    """Sessizlik Tespit Sınıfı - Direct Mod"""
    
    def __init__(self, file_path, silence_threshold=0.02, min_silence_duration=0.5, step=10):
        self.file_path = file_path
        self.silence_threshold = silence_threshold
        self.min_silence_duration = min_silence_duration
        self.step = step
        self.sample_rate = None
        self.total_duration = None
        
    def detect_silence(self):
        """Sessizlik tespiti yapar"""
        print("🔍 Sessizlik tespiti başlatılıyor...")
        start_time = time.time()
        
        # Ses dosyasını oku
        with wave.open(self.file_path, 'rb') as wav_file:
            self.sample_rate = wav_file.getframerate()
            n_channels = wav_file.getnchannels()
            n_frames = wav_file.getnframes()
            self.total_duration = n_frames / self.sample_rate
            
            # Tüm veriyi oku
            audio_data = wav_file.readframes(n_frames)
            
        # PCM'den float32'ye dönüştür
        if wav_file.getsampwidth() == 2:  # 16-bit
            audio_array = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32768.0
        else:  # 32-bit
            audio_array = np.frombuffer(audio_data, dtype=np.int32).astype(np.float32) / 2147483648.0
            
        # Stereo ise mono'ya çevir
        if n_channels == 2:
            audio_array = audio_array.reshape(-1, 2).mean(axis=1)
            
        # Örnekleme (step ile)
        sampled = audio_array[::self.step]
        
        # Sessizlik tespiti
        silent_mask = np.abs(sampled) < self.silence_threshold
        
        # Sessiz bölgeleri bul
        silent_changes = np.diff(np.concatenate(([False], silent_mask, [False])).astype(int))
        silent_starts = np.where(silent_changes == 1)[0]
        silent_ends = np.where(silent_changes == -1)[0]
        
        # Minimum süre kontrolü
        silence_segments = []
        for start, end in zip(silent_starts, silent_ends):
            start_time_sec = start * self.step / self.sample_rate
            end_time_sec = end * self.step / self.sample_rate
            duration = end_time_sec - start_time_sec
            
            if duration >= self.min_silence_duration:
                silence_segments.append({
                    "start_time": start_time_sec,
                    "end_time": end_time_sec,
                    "duration": duration
                })
        
        detection_time = time.time() - start_time
        
        print(f"✅ Sessizlik tespiti tamamlandı!")
        print(f"   📊 Bulunan sessiz bölüm sayısı: {len(silence_segments)}")
        print(f"   ⏱️ Tespit süresi: {detection_time:.2f} saniye")
        
        return silence_segments, detection_time
        
    def analyze_results(self, silence_segments):
        """Sonuçları analiz eder"""
        if not silence_segments:
            return {
                "total_silence_count": 0,
                "total_silence_duration": 0,
                "silence_percentage": 0,
                "average_silence_duration": 0,
                "min_silence_duration": 0,
                "max_silence_duration": 0
            }
            
        durations = [seg["duration"] for seg in silence_segments]
        total_silence = sum(durations)
        
        return {
            "total_silence_count": len(silence_segments),
            "total_silence_duration": total_silence,
            "silence_percentage": (total_silence / self.total_duration) * 100,
            "average_silence_duration": np.mean(durations),
            "min_silence_duration": min(durations),
            "max_silence_duration": max(durations)
        }


def detect_silence_in_audio(audio_file_path, output_file="detector.json"):
    """Ana sessizlik tespit fonksiyonu"""
    print("🚀 Sessizlik Tespit Sistemi başlatılıyor...")
    print("=" * 60)
    
    print(f"📁 Analiz edilecek dosya: {audio_file_path}")
    
    if not os.path.exists(audio_file_path):
        print(f"❌ HATA: Ses dosyası bulunamadı: {audio_file_path}")
        return None
    
    try:
        # Sessizlik tespit parametreleri
        config = {
            "name": "Direct Mod Sessizlik Tespiti (Gürültülü Ortam Optimizasyonu)",
            "threshold": 0.02,  # Gürültülü ortam için yüksek eşik
            "min_duration": 0.5,
            "step": 10
        }
        
        print(f"\n🧪 {config['name']}")
        print("-" * 50)
        print(f"📊 Parametreler:")
        print(f"   🎚️ Amplitude Eşiği: {config['threshold']}")
        print(f"   ⏱️ Minimum Sessizlik Süresi: {config['min_duration']} saniye")
        print(f"   📏 Analiz Adımı: {config['step']} (her {config['step']}. örnek)")
        
        # SilenceDetector oluştur
        detector = SilenceDetector(
            file_path=audio_file_path,
            silence_threshold=config["threshold"],
            min_silence_duration=config["min_duration"],
            step=config["step"]
        )
        
        # Sessizlik tespiti yap
        silence_segments, detection_time = detector.detect_silence()
        
        # Sonuçları analiz et
        analysis = detector.analyze_results(silence_segments)
        
        # Detaylı sonuç objesi oluştur
        results = {
            "detection_info": {
                "file_path": audio_file_path,
                "detection_date": datetime.now().isoformat(),
                "detection_time_seconds": detection_time,
                "total_audio_duration": detector.total_duration,
                "sample_rate": detector.sample_rate
            },
            "parameters": config,
            "analysis": analysis,
            "silence_segments": silence_segments
        }
        
        # JSON dosyasına kaydet
        json_start_time = time.time()
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        json_end_time = time.time()
        json_duration = json_end_time - json_start_time
        
        print(f"\n💾 Sonuçlar kaydedildi: {output_file}")
        print(f"⏱️ Detector.json kaydetme süresi: {json_duration:.3f} saniye")
        print("\n✅ Sessizlik tespiti başarıyla tamamlandı!")
        
        # Kısa özet
        print("\n📋 ÖZET:")
        print(f"   🔍 Bulunan sessiz bölüm sayısı: {analysis['total_silence_count']}")
        print(f"   📊 Toplam sessizlik süresi: {analysis['total_silence_duration']:.2f} saniye")
        print(f"   📈 Sessizlik oranı: %{analysis['silence_percentage']:.2f}")
        print(f"   ⏱️ Ortalama sessizlik süresi: {analysis['average_silence_duration']:.2f} saniye")
        
        return results
        
    except Exception as e:
        print(f"❌ HATA: {e}")
        import traceback
        traceback.print_exc()
        return None


if __name__ == "__main__":
    # Test için varsayılan dosya yolu
    test_audio_path = "RunpodStorage/audio_files/videoplayback.wav"
    
    if os.path.exists(test_audio_path):
        results = detect_silence_in_audio(test_audio_path)
        if results:
            print("\n🎉 Sessizlik tespiti başarıyla tamamlandı!")
        else:
            print("\n💥 Sessizlik tespiti sırasında hata oluştu!")
    else:
        print(f"❌ Test dosyası bulunamadı: {test_audio_path}")
        print("💡 Önce main.py'yi çalıştırarak ses dosyası oluşturun")