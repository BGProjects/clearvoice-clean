#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ClearVoiceSilence - Specialized Audio Processing System

Bu proje özel klasör yapısında ses dosyası işleme sistemidir.
Yeni parametreler:
- specialFolderName (string): İşlenecek özel klasör adı
- isType (boolean): İşlem tipi (True=İlk aşama, False=Final birleştirme)
"""

import os
import sys
import json
import argparse
from pathlib import Path
import time

# Specialized Audio Processor'ı import et
from specialized_audio_processor import SpecializedProcessor


def str2bool(v):
    """Argparse için güvenli bool dönüştürücü."""
    if isinstance(v, bool):
        return v
    if v is None:
        return True
    v = str(v).strip().lower()
    if v in ("yes", "y", "true", "t", "1"):
        return True
    if v in ("no", "n", "false", "f", "0"):
        return False
    raise argparse.ArgumentTypeError("Boolean value expected (true/false)")


def validate_run_json(special_folder_path: Path) -> bool:
    """run.json dosyasının geçerliliğini kontrol et"""
    run_json_path = special_folder_path / "run.json"
    
    if not run_json_path.exists():
        print(f"❌ run.json dosyası bulunamadı: {run_json_path}")
        return False
    
    try:
        with open(run_json_path, 'r', encoding='utf-8') as f:
            run_data = json.load(f)
        
        required_fields = ['filename', 'created_date', 'total_duration']
        for field in required_fields:
            if field not in run_data:
                print(f"❌ run.json eksik alan: {field}")
                return False
        
        # Ses dosyasının varlığını kontrol et - input_filename öncelikli
        if 'input_filename' in run_data:
            audio_file_path = special_folder_path / run_data['input_filename']
            print(f"🔄 Using input_filename: {run_data['input_filename']}")
        else:
            # Backward compatibility
            audio_file_path = special_folder_path / run_data['filename']
            print(f"🔄 Using filename (legacy): {run_data['filename']}")
            
        if not audio_file_path.exists():
            print(f"❌ Ses dosyası bulunamadı: {audio_file_path}")
            return False
        
        print(f"✅ run.json geçerli:")
        print(f"   📄 Dosya: {run_data['filename']}")
        print(f"   📅 Tarih: {run_data['created_date']}")
        print(f"   ⏱️ Süre: {run_data['total_duration']}")
        if 'user_id' in run_data:
            print(f"   👤 Kullanıcı: {run_data['user_id']}")
        
        return True
        
    except Exception as e:
        print(f"❌ run.json okuma hatası: {e}")
        return False


def main(special_folder_name: str, is_type: bool = True, base_dir: str = "/runpod-volume/audio"):
    """
    Ana uygulama fonksiyonu
    
    Args:
        special_folder_name: Özel klasör adı 
        is_type: True=İlk aşama, False=Final birleştirme
        base_dir: Audio kök dizini
    """
    print("🎵" + "=" * 60)
    print("ClearVoiceSilence - Specialized Audio Processing System")
    print("🎵" + "=" * 60)
    print(f"📁 Özel klasör: {special_folder_name}")
    print(f"🔄 İşlem modu: {'İLK AŞAMA' if is_type else 'FINAL BİRLEŞTİRME'}")
    print(f"📦 Base directory: {base_dir}")
    
    total_start_time = time.time()
    
    # Özel klasör geçerliliğini kontrol et
    special_folder_path = Path(base_dir) / special_folder_name
    
    if not special_folder_path.exists():
        print(f"❌ Özel klasör bulunamadı: {special_folder_path}")
        return False
    
    # run.json geçerliliğini kontrol et  
    if not validate_run_json(special_folder_path):
        return False
    
    try:
        # SpecializedProcessor ile akışı yönet
        processor = SpecializedProcessor(special_folder_name, is_type, base_dir=base_dir)
        success = processor.run()

        if not success:
            raise RuntimeError("İşlem başarısız oldu")

    except Exception as e:
        print(f"\n❌ HATA: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        total_time = time.time() - total_start_time
        print("\n" + "=" * 60)
        print(f"⏱️ TOPLAM İŞLEM SÜRESİ: {total_time:.2f} saniye")
        print("=" * 60)
    
    return True


if __name__ == "__main__":
    # CLI argümanları
    parser = argparse.ArgumentParser(description="ClearVoiceSilence - Specialized Audio Processing System")
    parser.add_argument("specialFolderName", type=str, help="İşlenecek özel klasör adı (audio/{specialFolderName})")
    parser.add_argument("--isType", type=str2bool, nargs='?', default=True, help="İşlem tipi: true=İlk aşama, false=Final birleştirme")
    parser.add_argument("--baseDir", type=str, default="/runpod-volume/audio", help="Audio kök dizini")

    args = parser.parse_args()

    # Çalıştır
    ok = main(args.specialFolderName, args.isType, base_dir=args.baseDir)
    if not ok:
        sys.exit(1)