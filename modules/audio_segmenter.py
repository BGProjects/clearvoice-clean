#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Audio Segmenter - Ses Dosyası Parçalama Modülü

Bu modül, sessizlik verilerini kullanarak ses dosyalarını 
DeepFilterNet için optimal boyutlara böler.
"""

import json
import math
from typing import List, Tuple, Dict, Optional
from pathlib import Path
import subprocess


class AudioSegmenter:
    """
    Ses dosyalarını sessizlik noktalarını kullanarak 
    akıllı şekilde parçalara ayıran sınıf.
    """
    
    def __init__(self, min_segment_duration: int = 20):
        """
        AudioSegmenter başlatıcı
        
        Args:
            min_segment_duration: Minimum segment süresi (dakika)
        """
        self.min_segment_duration = min_segment_duration * 60  # dakikadan saniyeye çevir
        self.silence_segments = []
        self.total_duration = 0
        
    def load_silence_data(self, detector_json_path: str) -> bool:
        """
        detector.json dosyasından sessizlik verilerini yükle
        
        Args:
            detector_json_path: detector.json dosyasının yolu
            
        Returns:
            bool: Başarılı ise True
        """
        try:
            with open(detector_json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            self.silence_segments = data.get('silence_segments', [])
            self.total_duration = data.get('detection_info', {}).get('total_audio_duration', 0)
            
            print(f"✅ Sessizlik verisi yüklendi:")
            print(f"   📊 Toplam süre: {self.total_duration:.2f} saniye ({self.total_duration/60:.1f} dakika)")
            print(f"   🔇 Sessiz bölüm sayısı: {len(self.silence_segments)}")
            
            return True
            
        except Exception as e:
            print(f"❌ Sessizlik verisi yüklenirken hata: {e}")
            return False
    
    def calculate_optimal_segments(self) -> List[Dict]:
        """
        Ses dosyasını optimal şekilde parçalara ayırmak için
        segment noktalarını hesapla
        
        Returns:
            List[Dict]: Segment bilgileri listesi
        """
        if self.total_duration < self.min_segment_duration:
            print(f"ℹ️ Dosya süresi {self.total_duration/60:.1f} dakika, minimum {self.min_segment_duration/60} dakikadan kısa. Parçalamaya gerek yok.")
            return [{
                'segment_id': 1,
                'start_time': 0,
                'end_time': self.total_duration,
                'duration': self.total_duration,
                'cut_reason': 'Tek parça (çok kısa)'
            }]
        
        # Hedef segment sayısını hesapla
        target_segments = math.ceil(self.total_duration / self.min_segment_duration)
        ideal_segment_duration = self.total_duration / target_segments
        
        print(f"📊 Segmentasyon hesaplaması:")
        print(f"   🎯 Hedef segment sayısı: {target_segments}")
        print(f"   ⏱️ İdeal segment süresi: {ideal_segment_duration/60:.1f} dakika")
        
        segments = []
        current_start = 0
        
        for i in range(target_segments):
            if i == target_segments - 1:  # Son segment
                # Son segmenti dosyanın sonuna kadar uzat
                end_time = self.total_duration
                cut_reason = "Son segment (dosya sonu)"
            else:
                # İdeal bitiş noktasını hesapla
                ideal_end = current_start + ideal_segment_duration
                
                # İdeal noktaya en yakın sessizlik noktasını bul
                closest_silence = self._find_closest_silence(ideal_end)
                
                if closest_silence:
                    end_time = closest_silence['end_time']
                    cut_reason = f"Sessizlik noktası (ideal: {ideal_end/60:.1f}dk, gerçek: {end_time/60:.1f}dk)"
                else:
                    # Sessizlik bulunamazsa ideal noktayı kullan
                    end_time = ideal_end
                    cut_reason = f"İdeal nokta (sessizlik bulunamadı)"
            
            # Segment bilgisini ekle
            segment = {
                'segment_id': i + 1,
                'start_time': current_start,
                'end_time': end_time,
                'duration': end_time - current_start,
                'cut_reason': cut_reason
            }
            segments.append(segment)
            
            # Bir sonraki segmentin başlangıcını ayarla
            current_start = end_time
            
            print(f"   📐 Segment {i+1}: {current_start/60:.1f} - {end_time/60:.1f} dk ({segment['duration']/60:.1f} dk)")
        
        return segments
    
    def _find_closest_silence(self, target_time: float, search_range: float = 120) -> Optional[Dict]:
        """
        Belirtilen zamana en yakın sessizlik bölümünü bul
        
        Args:
            target_time: Hedef zaman (saniye)
            search_range: Arama aralığı (saniye) ±60 saniye varsayılan
            
        Returns:
            Optional[Dict]: En yakın sessizlik bölümü veya None
        """
        min_time = target_time - search_range
        max_time = target_time + search_range
        
        closest_silence = None
        min_distance = float('inf')
        
        for silence in self.silence_segments:
            silence_end = silence['end_time']
            
            # Arama aralığında mı kontrol et
            if min_time <= silence_end <= max_time:
                distance = abs(silence_end - target_time)
                if distance < min_distance:
                    min_distance = distance
                    closest_silence = silence
        
        return closest_silence
    
    def create_segments_with_ffmpeg(self, input_file: str, output_dir: str, segments: List[Dict], prefix: str = "segment4A7_") -> List[str]:
        """
        FFmpeg kullanarak ses dosyasını segmentlere ayır
        
        Args:
            input_file: Giriş ses dosyası
            output_dir: Çıkış dizini
            segments: Segment bilgileri
            prefix: Dosya adı prefix'i (ör: "segment4A7_")
            
        Returns:
            List[str]: Oluşturulan segment dosyalarının yolları
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        input_path = Path(input_file)
        extension = input_path.suffix
        
        segment_files = []
        
        print(f"\n🔪 FFmpeg ile segmentlere ayırma başlıyor...")
        print(f"   📁 Çıkış dizini: {output_dir}")
        print(f"   🏷️ Prefix: {prefix}")
        
        for segment in segments:
            segment_id = segment['segment_id']
            start_time = segment['start_time']
            duration = segment['duration']
            
            # Flat file isimlendirme: segment4A7_001.wav
            output_filename = f"{prefix}{segment_id:03d}{extension}"
            output_path = output_dir / output_filename
            
            # FFmpeg komutu
            cmd = [
                'ffmpeg',
                '-i', str(input_file),
                '-ss', str(start_time),      # Başlangıç zamanı
                '-t', str(duration),         # Süre
                '-c', 'copy',                # Codec kopyalama (hızlı)
                '-avoid_negative_ts', 'make_zero',
                '-y',                        # Üzerine yaz
                str(output_path)
            ]
            
            try:
                print(f"   ⚙️ Segment {segment_id} oluşturuluyor: {start_time/60:.1f} - {(start_time+duration)/60:.1f} dk")
                
                # FFmpeg çalıştır
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    check=True
                )
                
                segment_files.append(str(output_path))
                print(f"   ✅ Oluşturuldu: {output_filename}")
                
            except subprocess.CalledProcessError as e:
                print(f"   ❌ Hata (Segment {segment_id}): {e}")
                print(f"   📝 FFmpeg çıktısı: {e.stderr}")
        
        print(f"\n✅ Segmentleme tamamlandı: {len(segment_files)} dosya oluşturuldu")
        return segment_files
    
    def save_segmentation_info(self, segments: List[Dict], output_file: str = "segmentation_info.json"):
        """
        Segmentasyon bilgilerini JSON dosyasına kaydet
        
        Args:
            segments: Segment bilgileri
            output_file: Çıkış dosyası adı
        """
        segmentation_data = {
            "segmentation_info": {
                "total_duration": self.total_duration,
                "min_segment_duration": self.min_segment_duration,
                "total_segments": len(segments),
                "created_at": __import__('datetime').datetime.now().isoformat()
            },
            "segments": segments
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(segmentation_data, f, indent=2, ensure_ascii=False)
        
        print(f"💾 Segmentasyon bilgileri kaydedildi: {output_file}")


def segment_audio_file(audio_file_path: str, detector_json_path: str, 
                      output_dir: str = "segments", min_segment_minutes: int = 20) -> List[str]:
    """
    Ses dosyasını sessizlik noktalarını kullanarak akıllı şekilde böl
    
    Args:
        audio_file_path: Bölünecek ses dosyası
        detector_json_path: Sessizlik verilerini içeren JSON dosyası
        output_dir: Çıkış dizini
        min_segment_minutes: Minimum segment süresi (dakika)
        
    Returns:
        List[str]: Oluşturulan segment dosyalarının yolları
    """
    print("🔪" + "=" * 50)
    print("SES DOSYASI SEGMENTASYONU BAŞLATILIYOR")
    print("🔪" + "=" * 50)
    
    # Segmenter'ı oluştur ve sessizlik verilerini yükle
    segmenter = AudioSegmenter(min_segment_duration=min_segment_minutes)
    
    if not segmenter.load_silence_data(detector_json_path):
        print("❌ Segmentasyon iptal edildi: Sessizlik verileri yüklenemedi")
        return []
    
    # Optimal segmentleri hesapla
    segments = segmenter.calculate_optimal_segments()
    
    if len(segments) <= 1:
        print("ℹ️ Dosya parçalamaya uygun değil, mevcut dosya kullanılacak")
        return [audio_file_path]
    
    # Segmentasyon bilgilerini kaydet
    segmenter.save_segmentation_info(segments)
    
    # FFmpeg ile segmentlere ayır
    segment_files = segmenter.create_segments_with_ffmpeg(audio_file_path, output_dir, segments)
    
    print(f"\n🎯 SEGMENTASYON SONUCU:")
    print(f"   📊 Toplam segment: {len(segment_files)}")
    print(f"   ⏱️ Ortalama segment süresi: {(segmenter.total_duration/len(segments))/60:.1f} dakika")
    print(f"   📁 Segment dosyaları: {output_dir}")
    
    return segment_files


if __name__ == "__main__":
    # Test amaçlı direkt çalıştırma
    test_audio = "RunpodStorage/audio_files/videoplayback_dfn3.wav"
    test_detector = "detector.json"
    
    if Path(test_audio).exists() and Path(test_detector).exists():
        segment_files = segment_audio_file(test_audio, test_detector)
        print(f"\n✅ Test tamamlandı: {len(segment_files)} segment oluşturuldu")
    else:
        print("⚠️ Test dosyaları bulunamadı")