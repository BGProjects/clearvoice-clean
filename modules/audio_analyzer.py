import os
import wave
import json
from pathlib import Path
from datetime import datetime
try:
    from mutagen import File
except ImportError:
    File = None

class AudioAnalyzer:
    """Ses dosyalarını analiz eden ve meta verilerini çıkaran sınıf"""
    
    def __init__(self, file_path):
        self.file_path = file_path
        self.metadata = {}
    
    def analyze_audio_file(self):
        """Ses dosyasını analiz eder ve meta verileri döndürür"""
        if not os.path.exists(self.file_path):
            raise FileNotFoundError(f"Ses dosyası bulunamadı: {self.file_path}")
        
        # Temel dosya bilgileri
        file_stats = os.stat(self.file_path)
        file_path_obj = Path(self.file_path)
        
        self.metadata = {
            "dosya_adi": file_path_obj.name,
            "dosya_yolu": str(file_path_obj.absolute()),
            "dosya_boyutu_bytes": file_stats.st_size,
            "dosya_boyutu_mb": round(file_stats.st_size / (1024 * 1024), 2),
            "olusturma_tarihi": datetime.fromtimestamp(file_stats.st_ctime).isoformat(),
            "degistirilme_tarihi": datetime.fromtimestamp(file_stats.st_mtime).isoformat(),
            "dosya_uzantisi": file_path_obj.suffix.lower(),
            "analiz_tarihi": datetime.now().isoformat()
        }
        
        # WAV dosyası için özel analiz
        if file_path_obj.suffix.lower() == '.wav':
            self._analyze_wav_file()
        
        # Mutagen ile genel ses dosyası analizi (eğer mevcut ise)
        if File is not None:
            self._analyze_with_mutagen()
        
        return self.metadata
    
    def _analyze_wav_file(self):
        """WAV dosyası için özel analiz"""
        try:
            with wave.open(self.file_path, 'rb') as wav_file:
                frames = wav_file.getnframes()
                sample_rate = wav_file.getframerate()
                channels = wav_file.getnchannels()
                sample_width = wav_file.getsampwidth()
                
                # Süre hesaplama
                duration_seconds = frames / float(sample_rate)
                
                self.metadata.update({
                    "ses_suresi_saniye": round(duration_seconds, 2),
                    "ses_suresi_dakika": round(duration_seconds / 60, 2),
                    "ornekleme_hizi": sample_rate,
                    "kanal_sayisi": channels,
                    "bit_derinligi": sample_width * 8,
                    "toplam_frame_sayisi": frames,
                    "ses_formati": "WAV"
                })
        except Exception as e:
            self.metadata["wav_analiz_hatasi"] = str(e)
    
    def _analyze_with_mutagen(self):
        """Mutagen kütüphanesi ile genel ses dosyası analizi"""
        try:
            audio_file = File(self.file_path)
            if audio_file is not None:
                # Süre bilgisi
                if hasattr(audio_file, 'info') and hasattr(audio_file.info, 'length'):
                    duration = audio_file.info.length
                    self.metadata.update({
                        "mutagen_suresi_saniye": round(duration, 2),
                        "mutagen_suresi_dakika": round(duration / 60, 2)
                    })
                
                # Bit rate bilgisi
                if hasattr(audio_file, 'info') and hasattr(audio_file.info, 'bitrate'):
                    self.metadata["bit_hizi"] = audio_file.info.bitrate
                
                # Tag bilgileri (eğer varsa)
                if audio_file.tags:
                    tag_info = {}
                    for key, value in audio_file.tags.items():
                        tag_info[str(key)] = str(value[0]) if isinstance(value, list) else str(value)
                    self.metadata["tag_bilgileri"] = tag_info
        
        except Exception as e:
            self.metadata["mutagen_analiz_hatasi"] = str(e)
    
    def save_metadata_to_json(self, output_path):
        """Meta verileri JSON dosyasına kaydeder"""
        try:
            # Çıktı klasörünü oluştur (eğer yoksa)
            output_dir = Path(output_path).parent
            output_dir.mkdir(parents=True, exist_ok=True)
            
            with open(output_path, 'w', encoding='utf-8') as json_file:
                json.dump(self.metadata, json_file, ensure_ascii=False, indent=4)
            
            print(f"Meta veriler başarıyla kaydedildi: {output_path}")
            return True
        
        except Exception as e:
            print(f"JSON kaydetme hatası: {e}")
            return False
    
    def get_metadata(self):
        """Meta verileri döndürür"""
        return self.metadata