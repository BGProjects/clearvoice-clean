#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ClearVoice Logging System - Kapsamlı Log Yönetimi
Her modül için ayrı log dosyaları ve detaylı loglama sistemi
"""

import logging
import os
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any


class ClearVoiceLogger:
    """
    ClearVoice projesi için özelleştirilmiş logger sistemi
    Her modül için ayrı log dosyası oluşturur
    """
    
    def __init__(self, base_dir: str = "/runpod-volume/audio", special_folder_name: str = ""):
        self.base_dir = Path(base_dir)
        self.special_folder_name = special_folder_name
        self.logs_dir = self.base_dir / special_folder_name / "logs" if special_folder_name else Path("logs")
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        
        # Logger'ları saklamak için
        self._loggers = {}
        
        # Ana log dosyası
        self.main_log_path = self.logs_dir / "mainLogs.txt"
        
    def get_logger(self, module_name: str) -> logging.Logger:
        """
        Belirtilen modül için logger oluştur/getir
        
        Args:
            module_name: Modül adı (örn: 'audio_segmenter', 'specialized_processor')
            
        Returns:
            logging.Logger: Yapılandırılmış logger
        """
        if module_name in self._loggers:
            return self._loggers[module_name]
        
        # Logger oluştur
        logger = logging.getLogger(f"clearvoice.{module_name}")
        logger.setLevel(logging.DEBUG)
        
        # Handler zaten varsa ekleme
        if logger.handlers:
            return logger
        
        # Dosya handler
        log_file = self.logs_dir / f"{module_name}Logs.txt"
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s | %(name)s | %(levelname)s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        # Handler'ları ekle
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
        
        # Cache'e al
        self._loggers[module_name] = logger
        
        # İlk log
        logger.info(f"=== {module_name.upper()} LOGGER BAŞLATILDI ===")
        logger.info(f"Log dosyası: {log_file}")
        logger.info(f"Special folder: {self.special_folder_name}")
        
        return logger
    
    def log_audio_info(self, module_name: str, audio_path: str, action: str, **kwargs):
        """
        Ses dosyası bilgilerini logla
        
        Args:
            module_name: Modül adı
            audio_path: Ses dosyası yolu
            action: Yapılan işlem
            **kwargs: Ek bilgiler
        """
        logger = self.get_logger(module_name)
        
        try:
            import subprocess
            
            # FFprobe ile dosya bilgilerini al
            cmd = [
                'ffprobe', '-v', 'quiet', '-print_format', 'json',
                '-show_format', '-show_streams', audio_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                probe_data = json.loads(result.stdout)
                format_info = probe_data.get('format', {})
                stream_info = probe_data.get('streams', [{}])[0]
                
                # Detaylı log
                logger.info(f"🎵 AUDIO INFO - {action}")
                logger.info(f"   📄 Dosya: {Path(audio_path).name}")
                logger.info(f"   📁 Tam yol: {audio_path}")
                logger.info(f"   💾 Boyut: {int(format_info.get('size', 0)) / (1024*1024):.2f} MB")
                logger.info(f"   ⏱️ Süre: {float(format_info.get('duration', 0)):.2f} saniye")
                logger.info(f"   🎧 Codec: {stream_info.get('codec_name', 'N/A')}")
                logger.info(f"   📊 Sample Rate: {stream_info.get('sample_rate', 'N/A')} Hz")
                logger.info(f"   📻 Channels: {stream_info.get('channels', 'N/A')}")
                logger.info(f"   🔢 Bit Rate: {format_info.get('bit_rate', 'N/A')} bps")
                
                # Ek bilgiler varsa
                for key, value in kwargs.items():
                    logger.info(f"   📋 {key}: {value}")
                    
            else:
                logger.warning(f"FFprobe hatası: {result.stderr}")
                logger.info(f"🎵 AUDIO INFO - {action}")
                logger.info(f"   📄 Dosya: {Path(audio_path).name}")
                logger.info(f"   📁 Tam yol: {audio_path}")
                
        except Exception as e:
            logger.error(f"Audio info log hatası: {e}")
    
    def log_folder_structure(self, module_name: str, folder_path: str, description: str = ""):
        """
        Klasör yapısını logla
        
        Args:
            module_name: Modül adı
            folder_path: Klasör yolu
            description: Açıklama
        """
        logger = self.get_logger(module_name)
        folder = Path(folder_path)
        
        logger.info(f"📁 FOLDER STRUCTURE - {description}")
        logger.info(f"   📂 Base: {folder}")
        logger.info(f"   📊 Exists: {folder.exists()}")
        
        if folder.exists():
            try:
                items = list(folder.iterdir())
                logger.info(f"   📋 Items count: {len(items)}")
                
                for item in sorted(items):
                    if item.is_file():
                        size_mb = item.stat().st_size / (1024*1024)
                        logger.info(f"      📄 {item.name} ({size_mb:.2f} MB)")
                    elif item.is_dir():
                        sub_items = len(list(item.iterdir())) if item.exists() else 0
                        logger.info(f"      📂 {item.name}/ ({sub_items} items)")
                        
            except Exception as e:
                logger.error(f"Folder structure log hatası: {e}")
    
    def log_process_step(self, module_name: str, step_name: str, status: str, duration: float = 0, **kwargs):
        """
        İşlem adımını logla
        
        Args:
            module_name: Modül adı
            step_name: Adım adı
            status: Durum (START, COMPLETE, ERROR)
            duration: Süre (saniye)
            **kwargs: Ek bilgiler
        """
        logger = self.get_logger(module_name)
        
        if status == "START":
            logger.info(f"🔄 {step_name} - BAŞLADI")
        elif status == "COMPLETE":
            logger.info(f"✅ {step_name} - TAMAMLANDI ({duration:.2f}s)")
        elif status == "ERROR":
            logger.error(f"❌ {step_name} - HATA ({duration:.2f}s)")
        
        # Ek bilgiler
        for key, value in kwargs.items():
            logger.info(f"   📋 {key}: {value}")
    
    def create_summary_log(self):
        """
        Tüm logları özetleyen ana log dosyası oluştur
        """
        try:
            summary_data = {
                "timestamp": datetime.now().isoformat(),
                "special_folder": self.special_folder_name,
                "logs_directory": str(self.logs_dir),
                "log_files": []
            }
            
            # Tüm log dosyalarını listele
            for log_file in self.logs_dir.glob("*.txt"):
                if log_file.name != "logsSummary.json":
                    summary_data["log_files"].append({
                        "filename": log_file.name,
                        "size_mb": log_file.stat().st_size / (1024*1024),
                        "modified": datetime.fromtimestamp(log_file.stat().st_mtime).isoformat()
                    })
            
            # Summary JSON dosyası
            summary_file = self.logs_dir / "logsSummary.json"
            with open(summary_file, 'w', encoding='utf-8') as f:
                json.dump(summary_data, f, indent=2, ensure_ascii=False)
                
        except Exception as e:
            print(f"Summary log oluşturma hatası: {e}")


# Global logger instance
_global_logger = None

def get_clearvoice_logger(base_dir: str = "/runpod-volume/audio", special_folder_name: str = "") -> ClearVoiceLogger:
    """
    Global ClearVoice logger instance'ını getir
    """
    global _global_logger
    
    if _global_logger is None or _global_logger.special_folder_name != special_folder_name:
        _global_logger = ClearVoiceLogger(base_dir, special_folder_name)
    
    return _global_logger


if __name__ == "__main__":
    # Test
    logger_sys = ClearVoiceLogger(special_folder_name="test_folder")
    test_logger = logger_sys.get_logger("test_module")
    
    test_logger.info("Test log mesajı")
    logger_sys.create_summary_log()
    print("✅ Logger test tamamlandı")