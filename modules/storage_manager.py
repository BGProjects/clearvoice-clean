import os
import shutil
import json
from pathlib import Path
from datetime import datetime

class StorageManager:
    """RunPod storage simülasyonunu yöneten sınıf"""
    
    def __init__(self, storage_root="RunpodStorage"):
        self.storage_root = Path(storage_root)
        self.ensure_storage_structure()
    
    def ensure_storage_structure(self):
        """Storage klasör yapısını oluşturur"""
        # Ana storage klasörü
        self.storage_root.mkdir(exist_ok=True)
        
        # Alt klasörler
        subdirs = [
            "audio_files",
            "metadata",
            "processed",
            "logs"
        ]
        
        for subdir in subdirs:
            (self.storage_root / subdir).mkdir(exist_ok=True)
        
        print(f"Storage yapısı hazırlandı: {self.storage_root.absolute()}")
    
    def upload_audio_file(self, source_path, filename=None):
        """Ses dosyasını storage'a yükler (simüle eder)"""
        source_path = Path(source_path)
        
        if not source_path.exists():
            raise FileNotFoundError(f"Kaynak dosya bulunamadı: {source_path}")
        
        # Hedef dosya adı
        if filename is None:
            filename = source_path.name
        
        destination = self.storage_root / "audio_files" / filename
        
        try:
            # Dosyayı kopyala
            shutil.copy2(source_path, destination)
            
            # Upload log'u oluştur
            upload_info = {
                "kaynak_dosya": str(source_path.absolute()),
                "hedef_dosya": str(destination.absolute()),
                "upload_tarihi": datetime.now().isoformat(),
                "dosya_boyutu": source_path.stat().st_size,
                "durum": "başarılı"
            }
            
            self._save_upload_log(upload_info)
            
            print(f"Dosya başarıyla yüklendi: {destination}")
            return str(destination)
        
        except Exception as e:
            upload_info = {
                "kaynak_dosya": str(source_path.absolute()),
                "hedef_dosya": str(destination.absolute()),
                "upload_tarihi": datetime.now().isoformat(),
                "durum": "hatalı",
                "hata_mesaji": str(e)
            }
            
            self._save_upload_log(upload_info)
            raise e
    
    def save_metadata(self, metadata, filename="meta.json"):
        """Meta verileri storage'a kaydeder"""
        metadata_path = self.storage_root / "metadata" / filename
        
        try:
            with open(metadata_path, 'w', encoding='utf-8') as json_file:
                json.dump(metadata, json_file, ensure_ascii=False, indent=4)
            
            print(f"Meta veriler kaydedildi: {metadata_path}")
            return str(metadata_path)
        
        except Exception as e:
            print(f"Meta veri kaydetme hatası: {e}")
            raise e
    
    def _save_upload_log(self, upload_info):
        """Upload log'unu kaydeder"""
        log_file = self.storage_root / "logs" / "upload_log.json"
        
        # Mevcut log'ları oku
        logs = []
        if log_file.exists():
            try:
                with open(log_file, 'r', encoding='utf-8') as f:
                    logs = json.load(f)
            except:
                logs = []
        
        # Yeni log'u ekle
        logs.append(upload_info)
        
        # Log'ları kaydet
        try:
            with open(log_file, 'w', encoding='utf-8') as f:
                json.dump(logs, f, ensure_ascii=False, indent=4)
        except Exception as e:
            print(f"Log kaydetme hatası: {e}")
    
    def list_storage_contents(self):
        """Storage içeriğini listeler"""
        contents = {
            "audio_files": [],
            "metadata": [],
            "processed": [],
            "logs": []
        }
        
        for category in contents.keys():
            category_path = self.storage_root / category
            if category_path.exists():
                contents[category] = [f.name for f in category_path.iterdir() if f.is_file()]
        
        return contents
    
    def get_storage_info(self):
        """Storage hakkında genel bilgi döndürür"""
        total_size = 0
        file_count = 0
        
        for root, dirs, files in os.walk(self.storage_root):
            for file in files:
                file_path = Path(root) / file
                total_size += file_path.stat().st_size
                file_count += 1
        
        return {
            "storage_yolu": str(self.storage_root.absolute()),
            "toplam_dosya_sayisi": file_count,
            "toplam_boyut_bytes": total_size,
            "toplam_boyut_mb": round(total_size / (1024 * 1024), 2),
            "son_guncelleme": datetime.now().isoformat()
        }
    
    def cleanup_storage(self):
        """Storage'ı temizler (dikkatli kullanın!)"""
        try:
            if self.storage_root.exists():
                shutil.rmtree(self.storage_root)
            self.ensure_storage_structure()
            print("Storage temizlendi ve yeniden oluşturuldu.")
        except Exception as e:
            print(f"Storage temizleme hatası: {e}")