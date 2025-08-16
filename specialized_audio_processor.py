#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Specialized Audio Processor - Özelleştirilmiş Ses İşleme Sistemi

Bu sistem RunPod Network Storage'da özel klasör yapısı ile çalışır:
- audio/{specialFolderName}/run.json → işlenecek dosya bilgileri
- audio/{specialFolderName}/ → ana ses dosyası ve meta veriler
- audio/{specialFolderName}/parts/ → segmentlere ayrılmış dosyalar (1.wav, 2.wav, ...)
- audio/{specialFolderName}/final/ → DFN3 ile işlenmiş dosyalar
- audio/{specialFolderName}/final/original/ → birleştirilmiş final dosya

İki mod:
1. isType=True: İlk işleme (analiz → segment → DFN3 hazırlık)
2. isType=False: Final birleştirme (final/ klasöründen original/ klasörüne)
"""

import os
import sys
import json
import time
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
import shutil

# Mevcut modülleri kullan
from modules.audio_analyzer import AudioAnalyzer
from modules.audio_segmenter import AudioSegmenter
from modules.silence_detector import detect_silence_in_audio
# audio_format_converter import kaldırıldı - DFN3 işleme yok
from logger_setup import get_clearvoice_logger


def str2bool(v):
    """Argparse için güvenli bool dönüştürücü."""
    if isinstance(v, bool):
        return v
    if v is None:
        return True
    v = str(v).strip().lower()
    if v in ("yes", "y", "true", "t", "1"):  # True değerleri
        return True
    if v in ("no", "n", "false", "f", "0"):  # False değerleri
        return False
    raise argparse.ArgumentTypeError("Boolean value expected (true/false)")


class SpecializedProcessor:
    """Özelleştirilmiş ses işleme sınıfı"""
    
    # Flat file sistem constants
    SEGMENT_PREFIX = "segment4A7_"
    PROCESSED_PREFIX = "processed4A7_"
    TEMP_PREFIX = "temp4A7_"
    
    def __init__(self, special_folder_name: str, is_type: bool = True, base_dir: Optional[str] = None):
        self.special_folder_name = special_folder_name
        self.is_type = is_type
        
        # RunPod Network Storage base audio directory (parametreleştirildi)
        self.base_audio_dir = Path(base_dir) if base_dir else Path("RunpodStorage/audio")
        self.special_dir = self.base_audio_dir / special_folder_name
        self.run_json_path = self.special_dir / "run.json"
        
        # Flat file sistem - klasör yok!
        # self.parts_dir, self.final_dir, self.original_dir artık kullanılmıyor
        
        self.run_data = None
        self.audio_file_path = None
        
        # Logger sistemi
        self.logger_sys = get_clearvoice_logger(str(self.base_audio_dir), special_folder_name)
        self.logger = self.logger_sys.get_logger("specialized_processor")
        
    def validate_special_folder(self) -> bool:
        """Özel klasörün geçerliliğini kontrol et"""
        if not self.special_folder_name or not self.special_folder_name.strip():
            print(f"❌ Geçersiz klasör adı: '{self.special_folder_name}'")
            return False
            
        if not self.special_dir.exists():
            print(f"❌ Özel klasör bulunamadı: {self.special_dir}")
            return False
            
        if not self.run_json_path.exists():
            print(f"❌ run.json dosyası bulunamadı: {self.run_json_path}")
            return False
            
        return True
    
    def load_run_config(self) -> bool:
        """run.json dosyasını yükle"""
        try:
            with open(self.run_json_path, 'r', encoding='utf-8') as f:
                self.run_data = json.load(f)
            
            # Gerekli alanları kontrol et
            required_fields = ['filename', 'created_date', 'total_duration']
            for field in required_fields:
                if field not in self.run_data:
                    print(f"❌ run.json eksik alan: {field}")
                    return False
            
            # Ses dosyası yolunu belirle - input_filename öncelikli
            if 'input_filename' in self.run_data:
                self.audio_file_path = self.special_dir / self.run_data['input_filename']
                print(f"🔄 Using input_filename: {self.run_data['input_filename']}")
            else:
                # Backward compatibility
                self.audio_file_path = self.special_dir / self.run_data['filename']
                print(f"🔄 Using filename (legacy): {self.run_data['filename']}")
            
            if not self.audio_file_path.exists():
                print(f"❌ Ses dosyası bulunamadı: {self.audio_file_path}")
                return False
            
            print(f"✅ run.json yüklendi:")
            print(f"   📄 Dosya: {self.run_data['filename']}")
            print(f"   📅 Tarih: {self.run_data['created_date']}")
            print(f"   ⏱️ Süre: {self.run_data['total_duration']}")
            if 'user_id' in self.run_data:
                print(f"   👤 Kullanıcı: {self.run_data['user_id']}")
            
            return True
            
        except Exception as e:
            print(f"❌ run.json yükleme hatası: {e}")
            return False
    
    def process_initial_stage(self) -> bool:
        """İlk aşama işleme (isType=True)"""
        self.logger.info("🔄 İLK AŞAMA İŞLEME BAŞLATILIYOR")
        self.logger_sys.log_process_step("specialized_processor", "İlk Aşama İşleme", "START")
        
        # Klasör oluşturma YOK! Flat file sistem
        self.special_dir.mkdir(parents=True, exist_ok=True)  # Sadece main klasör
        self.logger.info(f"📁 Ana klasör hazır: {self.special_dir}")
        
        start_time = time.time()
        
        try:
            # 1. Meta veri analizi
            step_start = time.time()
            self.logger_sys.log_process_step("specialized_processor", "Meta Veri Analizi", "START")
            self.logger_sys.log_audio_info("specialized_processor", str(self.audio_file_path), "Meta Analiz Başlıyor")
            
            analyzer = AudioAnalyzer(str(self.audio_file_path))
            metadata = analyzer.analyze_audio_file()
            
            # Meta verileri aynı klasöre kaydet
            meta_path = self.special_dir / "meta.json"
            analyzer.save_metadata_to_json(str(meta_path))
            
            step_duration = time.time() - step_start
            self.logger_sys.log_process_step("specialized_processor", "Meta Veri Analizi", "COMPLETE", step_duration,
                                           meta_file=str(meta_path), metadata_keys=list(metadata.keys()))
            
# Format kontrolü kaldırıldı - DFN3 işleme yok
            
            # 2. Sessizlik tespiti
            step_start = time.time()
            print("\n🔇 Sessizlik tespiti yapılıyor...")
            detector_path = self.special_dir / "detector.json"
            print(f"🎵 Analiz dosyası: {self.audio_file_path.name}")
            
            silence_results = detect_silence_in_audio(str(self.audio_file_path), str(detector_path))
            
            if silence_results:
                print(f"✅ Sessizlik tespiti tamamlandı: {detector_path}")
                analysis = silence_results.get('analysis', {})
                print(f"📊 Sessiz bölüm sayısı: {analysis.get('total_silence_count', 0)}")
                print(f"⏱️ Toplam sessizlik: {analysis.get('total_silence_duration', 0):.2f} saniye")
            else:
                print("⚠️ Sessizlik tespiti başarısız")
            print(f"⏱️ Sessizlik tespit süresi: {time.time() - step_start:.2f} saniye")
            
            # 3. Segmentlere ayırma
            step_start = time.time()
            print("\n🔪 Segmentlere ayırma işlemi...")
            
            # AudioSegmenter kullan
            segmenter = AudioSegmenter(min_segment_duration=20)  # 20 dakika
            
            if not segmenter.load_silence_data(str(detector_path)):
                print("❌ Segmentasyon iptal edildi")
                return False
            
            segments = segmenter.calculate_optimal_segments()
            self.logger.info(f"📊 Segmentasyon sonucu: {len(segments)} segment hesaplandı")
            
            for i, segment in enumerate(segments, 1):
                self.logger.info(f"   📐 Segment {i}: {segment.get('start_time', 0)/60:.1f} - {segment.get('end_time', 0)/60:.1f} dk")
            
            if len(segments) <= 1:
                self.logger.info("ℹ️ Tek segment algılandı - flat file olarak kopyalanıyor...")
                self.logger_sys.log_process_step("specialized_processor", "Tek Segment Kopyalama", "START")
                
                # Tek dosyayı ana klasöre segment4A7_001.wav olarak kopyala
                import shutil
                
                try:
                    # Flat file - segment4A7_001.wav formatında
                    target_filename = f"{self.SEGMENT_PREFIX}001.wav"
                    target_path = self.special_dir / target_filename
                    self.logger.info(f"📋 Dosya kopyalanıyor: {self.audio_file_path.name} → {target_filename}")
                    
                    # Kaynak dosya var mı kontrol et
                    if not self.audio_file_path.exists():
                        raise FileNotFoundError(f"Kaynak dosya bulunamadı: {self.audio_file_path}")
                    
                    shutil.copy2(str(self.audio_file_path), str(target_path))
                    
                    # Hedef dosya oluştu mu kontrol et
                    if not target_path.exists():
                        raise FileNotFoundError(f"Hedef dosya oluşturulamadı: {target_path}")
                    
                    self.logger.info(f"✅ Dosya başarıyla kopyalandı: {target_path}")
                    
                    # Kopyalanan dosyayı logla
                    self.logger_sys.log_audio_info("specialized_processor", str(target_path), "Tek Segment Kopyalandı", 
                                                 source_file=str(self.audio_file_path), copy_method="shutil.copy2")
                    
                    segment_files = [str(target_path)]
                    
                except Exception as copy_error:
                    self.logger.error(f"❌ Tek segment kopyalama hatası: {copy_error}")
                    self.logger_sys.log_process_step("specialized_processor", "Tek Segment Kopyalama", "ERROR", 0, 
                                                   error_message=str(copy_error))
                    return False
            else:
                # Segmentasyon bilgilerini kaydet
                segmentation_path = self.special_dir / "segmentation_info.json"
                segmenter.save_segmentation_info(segments, str(segmentation_path))
                
                # FFmpeg ile segmentlere ayır - flat file olarak
                print(f"🔪 Segmentasyon kaynağı: {self.audio_file_path.name}")
                
                segment_files = segmenter.create_segments_with_ffmpeg(
                    str(self.audio_file_path), 
                    str(self.special_dir),  # Ana klasöre direkt
                    segments,
                    prefix=self.SEGMENT_PREFIX  # segment4A7_ prefix ile
                )
            
            print(f"✅ Segmentleme tamamlandı: {len(segment_files)} dosya")
            print(f"⏱️ Segmentleme süresi: {time.time() - step_start:.2f} saniye")
            
            # Toplam süre raporu
            total_time = time.time() - start_time
            
            # Final klasör yapısını logla
            self.logger_sys.log_folder_structure("specialized_processor", str(self.special_dir), "İlk Aşama Tamamlandı - Flat File")
            
            self.logger_sys.log_process_step("specialized_processor", "İlk Aşama İşleme", "COMPLETE", total_time,
                                           output_folder=str(self.special_dir), segment_count=len(segment_files),
                                           meta_file=str(meta_path))
            
            # Log özeti oluştur
            self.logger_sys.create_summary_log()
            
            return True
            
        except Exception as e:
            total_time = time.time() - start_time
            self.logger_sys.log_process_step("specialized_processor", "İlk Aşama İşleme", "ERROR", total_time,
                                           error_message=str(e))
            self.logger.error(f"❌ İlk aşama işleme hatası: {e}")
            import traceback
            traceback.print_exc()
            self.logger.error(f"Traceback: {traceback.format_exc()}")
            return False
    
    def process_final_merge(self) -> bool:
        """Final birleştirme aşaması (isType=False)"""
        print("\n🔗 FINAL BİRLEŞTİRME AŞAMASI BAŞLATILIYOR")
        print("=" * 50)
        
        # processed4A7_*.wav dosyalarını ana klasörde ara
        processed_pattern = f"{self.PROCESSED_PREFIX}*.wav"
        processed_wavs = sorted(
            [p for p in self.special_dir.glob(processed_pattern) if p.is_file()],
            key=lambda p: p.name  # processed4A7_001.wav, processed4A7_002.wav sırası
        )
        
        if not processed_wavs:
            print(f"❌ {processed_pattern} dosyaları bulunamadı: {self.special_dir}")
            return False
        
        print(f"📁 Ana klasörde {len(processed_wavs)} processed dosyası bulundu")
        
        start_time = time.time()
        
        try:
            # Orijinal meta verileri yükle
            meta_path = self.special_dir / "meta.json"
            if not meta_path.exists():
                print(f"❌ meta.json bulunamadı: {meta_path}")
                return False
            
            with open(meta_path, 'r', encoding='utf-8') as f:
                original_meta = json.load(f)
            
            # Hedef dosya adını run.json'dan al - original filename kullan
            original_filename = self.run_data['filename']  # "My Song.mp3"
            import os
            base_name = os.path.splitext(original_filename)[0]  # "My Song"
            final_filename = f"{base_name}.wav"  # "My Song.wav"
            output_path = self.special_dir / final_filename  # Ana klasöre kaydet
            
            # Birleştirme işlemi (merge_segments_fast.py benzeri)
            print(f"\n🔗 {len(processed_wavs)} dosya birleştiriliyor...")
            print(f"🎯 Hedef dosya: {final_filename}")
            self._merge_final_files(processed_wavs, output_path, original_meta)
            
            total_time = time.time() - start_time
            print(f"\n✅ FINAL BİRLEŞTİRME TAMAMLANDI")
            print(f"⏱️ Toplam süre: {total_time:.2f} saniye")
            print(f"📄 Birleştirilmiş dosya: {output_path}")
            
            return True
            
        except Exception as e:
            print(f"❌ Final birleştirme hatası: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def _merge_final_files(self, final_files: List[Path], output_path: Path, original_meta: Dict) -> None:
        """Final dosyaları orijinal formatta birleştir"""
        import subprocess
        import tempfile
        
        # Orijinal format bilgileri
        sample_rate = original_meta.get('ornekleme_hizi', 44100)
        channels = original_meta.get('kanal_sayisi', 2)
        bit_depth = original_meta.get('bit_derinligi', 16)
        
        print(f"🎵 Hedef format: {sample_rate}Hz, {channels}ch, {bit_depth}bit")
        
        # Geçici concat listesi oluştur
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            for file_path in final_files:
                safe_path = file_path.resolve().as_posix().replace("'", "\\'")
                f.write(f"file '{safe_path}'\n")
            concat_list_path = f.name
        
        # Bit derinliğine göre sample_fmt ve codec eşleşmesi (merge_segments_fast ile uyumlu)
        sample_fmt = "s16"; codec = "pcm_s16le"
        if bit_depth == 8:
            sample_fmt = "u8"; codec = "pcm_u8"
        elif bit_depth == 16:
            sample_fmt = "s16"; codec = "pcm_s16le"
        elif bit_depth == 24:
            sample_fmt = "s24"; codec = "pcm_s24le"
        elif bit_depth == 32:
            sample_fmt = "s32"; codec = "pcm_s32le"
        
        try:
            # FFmpeg tek geçişte concat + convert
            cmd = [
                'ffmpeg',
                '-f', 'concat',
                '-safe', '0',
                '-i', concat_list_path,
                '-ar', str(sample_rate),
                '-ac', str(channels),
                '-sample_fmt', sample_fmt,
                '-c:a', codec,
                '-y',
                str(output_path)
            ]
            
            print(f"⚙️ FFmpeg komutu çalıştırılıyor...")
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True
            )
            
            print(f"✅ Birleştirme başarılı: {output_path.name}")
            
        finally:
            # Geçici dosyayı sil
            Path(concat_list_path).unlink(missing_ok=True)
    
# _create_merged_metadata fonksiyonu kaldırıldı - gereksiz
    
    def run(self) -> bool:
        """Ana işlem döngüsü"""
        print("🎵" + "=" * 60)
        print("SPECİALİZED AUDIO PROCESSOR")
        print("🎵" + "=" * 60)
        print(f"📁 Özel klasör: {self.special_folder_name}")
        print(f"🔄 İşlem modu: {'İLK AŞAMA' if self.is_type else 'FINAL BİRLEŞTİRME'}")
        
        # Klasör geçerliliğini kontrol et
        if not self.validate_special_folder():
            return False
        
        # run.json'u yükle
        if not self.load_run_config():
            return False
        
        # İşlem tipine göre çalıştır
        if self.is_type:
            return self.process_initial_stage()
        else:
            return self.process_final_merge()


def main():
    """Ana fonksiyon"""
    parser = argparse.ArgumentParser(
        description="Specialized Audio Processor - RunPod Network Storage uyumlu ses işleme sistemi"
    )
    parser.add_argument(
        "special_folder_name",
        type=str,
        help="Özel klasör adı (audio/{special_folder_name})"
    )
    parser.add_argument(
        "--is-type",
        type=str2bool,
        nargs='?',
        default=True,
        help="İşlem tipi: true=İlk aşama, false=Final birleştirme (varsayılan: true)"
    )
    parser.add_argument(
        "--base-dir",
        type=str,
        default="RunpodStorage/audio",
        help="Audio kök dizini (varsayılan: RunpodStorage/audio)"
    )
    
    args = parser.parse_args()
    
    # Processor'ı oluştur ve çalıştır
    processor = SpecializedProcessor(args.special_folder_name, args.is_type, base_dir=args.base_dir)
    
    start_time = time.time()
    success = processor.run()
    total_time = time.time() - start_time
    
    if success:
        print(f"\n✅ İŞLEM BAŞARIYLA TAMAMLANDI")
        print(f"⏱️ Toplam süre: {total_time:.2f} saniye")
    else:
        print(f"\n❌ İŞLEM BAŞARISIZ")
        print(f"⏱️ Toplam süre: {total_time:.2f} saniye")
        sys.exit(1)


if __name__ == "__main__":
    main()