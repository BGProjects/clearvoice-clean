#!/usr/bin/env python3
import boto3
from botocore.exceptions import ClientError, NoCredentialsError
import json
from io import BytesIO

# RunPod S3 credentials from web project
RUNPOD_S3_ACCESS_KEY_ID = "user_317sOPs3P7C5V5akhEJquORntYD"
RUNPOD_S3_SECRET_ACCESS_KEY = "rps_HZEXSZ36UPGQWXFWKTP3NDVWQPMGPOP2O0C5UWVVymeyew"
RUNPOD_S3_ENDPOINT_URL = "https://s3api-eu-ro-1.runpod.io"
RUNPOD_S3_BUCKET_NAME = "7z79eg0uur"
RUNPOD_S3_REGION = "eu-ro-1"

def create_runpod_client():
    """RunPod S3 client oluştur"""
    return boto3.client(
        's3',
        region_name=RUNPOD_S3_REGION,
        endpoint_url=RUNPOD_S3_ENDPOINT_URL,
        aws_access_key_id=RUNPOD_S3_ACCESS_KEY_ID,
        aws_secret_access_key=RUNPOD_S3_SECRET_ACCESS_KEY
    )

def copy_object(client, source_key, destination_key):
    """S3'te dosya kopyala"""
    try:
        copy_source = {'Bucket': RUNPOD_S3_BUCKET_NAME, 'Key': source_key}
        client.copy_object(
            CopySource=copy_source,
            Bucket=RUNPOD_S3_BUCKET_NAME,
            Key=destination_key
        )
        print(f"✅ Kopyalama başarılı: {source_key} -> {destination_key}")
        return True
    except ClientError as e:
        print(f"❌ Kopyalama hatası: {e}")
        return False

def delete_object(client, key):
    """S3'ten dosya sil"""
    try:
        client.delete_object(Bucket=RUNPOD_S3_BUCKET_NAME, Key=key)
        print(f"✅ Dosya silindi: {key}")
        return True
    except ClientError as e:
        print(f"❌ Silme hatası: {e}")
        return False

def create_empty_folder(client, folder_path):
    """S3'te boş klasör oluştur (placeholder object ile)"""
    try:
        # S3'te klasör yoktur, placeholder dosya ile simüle edilir
        placeholder_key = f"{folder_path}.keep"
        client.put_object(
            Bucket=RUNPOD_S3_BUCKET_NAME,
            Key=placeholder_key,
            Body=b"# This file is created to maintain folder structure"
        )
        print(f"✅ Klasör oluşturuldu: {folder_path}")
        return True
    except ClientError as e:
        print(f"❌ Klasör oluşturma hatası: {e}")
        return False

def organize_folder_structure(folder_name):
    """Belirtilen klasör için isType=false test yapısını oluştur"""
    print(f"🔧 {folder_name} klasörü için yapı organize ediliyor...")
    print("=" * 60)
    
    try:
        client = create_runpod_client()
        
        # Mevcut dosyaları kontrol et
        base_path = f"audio/{folder_name}/"
        wav_file_key = f"{base_path}1.wav"
        
        # 1.wav dosyasının varlığını kontrol et
        try:
            client.head_object(Bucket=RUNPOD_S3_BUCKET_NAME, Key=wav_file_key)
            print(f"✅ {wav_file_key} dosyası bulundu")
        except ClientError:
            print(f"❌ {wav_file_key} dosyası bulunamadı")
            return False
        
        # 1. parts/ klasörü oluştur
        parts_path = f"{base_path}parts/"
        print(f"\n📁 {parts_path} klasörü oluşturuluyor...")
        
        # 2. 1.wav dosyasını parts/ klasörüne taşı
        parts_wav_key = f"{parts_path}1.wav"
        print(f"\n📦 1.wav dosyası parts/ klasörüne taşınıyor...")
        
        # Önce kopyala
        if copy_object(client, wav_file_key, parts_wav_key):
            # Sonra orijinali sil
            if delete_object(client, wav_file_key):
                print(f"✅ {wav_file_key} başarıyla {parts_wav_key} konumuna taşındı")
            else:
                print(f"⚠️  Kopyalama başarılı ama orijinal silinemedi")
        else:
            print(f"❌ Taşıma işlemi başarısız")
            return False
        
        # 3. final/ klasörü oluştur
        final_path = f"{base_path}final/"
        print(f"\n📁 {final_path} klasörü oluşturuluyor...")
        
        # 4. final/ klasörüne 1.wav kopyası ekle (işlenmiş ses için)
        final_wav_key = f"{final_path}1.wav"
        print(f"\n📦 İşlenmiş ses için final/ klasörüne 1.wav kopyası ekleniyor...")
        
        if copy_object(client, parts_wav_key, final_wav_key):
            print(f"✅ {final_wav_key} oluşturuldu (test için)")
        else:
            print(f"❌ final/ klasörüne kopyalama başarısız")
            return False
        
        print(f"\n🎉 {folder_name} klasörü için yapı organizasyonu tamamlandı!")
        print(f"📁 Oluşturulan yapı:")
        print(f"   audio/{folder_name}/")
        print(f"   ├── parts/")
        print(f"   │   └── 1.wav (orijinal ses)")
        print(f"   ├── final/")
        print(f"   │   └── 1.wav (işlenmiş ses - test için)")
        print(f"   └── diğer dosyalar (meta.json, run.json, etc.)")
        
        return True
        
    except NoCredentialsError:
        print("❌ Kimlik bilgileri bulunamadı")
        return False
    except Exception as e:
        print(f"❌ Beklenmeyen hata: {e}")
        return False

def verify_structure(folder_name):
    """Oluşturulan yapıyı doğrula"""
    print(f"\n🔍 {folder_name} klasörü yapısı doğrulanıyor...")
    
    try:
        client = create_runpod_client()
        
        # Klasör içeriğini listele
        prefix = f"audio/{folder_name}/"
        response = client.list_objects_v2(
            Bucket=RUNPOD_S3_BUCKET_NAME,
            Prefix=prefix
        )
        
        if 'Contents' not in response:
            print("❌ Klasör bulunamadı veya boş")
            return False
        
        files = [obj['Key'] for obj in response['Contents']]
        
        print(f"📋 Bulunan dosyalar:")
        for file in sorted(files):
            relative_path = file[len(prefix):]
            print(f"   📄 {relative_path}")
        
        # Gerekli dosyaları kontrol et
        required_files = [
            f"{prefix}parts/1.wav",
            f"{prefix}final/1.wav"
        ]
        
        missing_files = []
        for required_file in required_files:
            if required_file not in files:
                missing_files.append(required_file)
        
        if missing_files:
            print(f"\n❌ Eksik dosyalar:")
            for missing_file in missing_files:
                print(f"   📄 {missing_file}")
            return False
        else:
            print(f"\n✅ Tüm gerekli dosyalar mevcut")
            print(f"✅ isType=false testi için yapı hazır!")
            return True
            
    except Exception as e:
        print(f"❌ Doğrulama hatası: {e}")
        return False

if __name__ == "__main__":
    folder_name = "20250816094904GIWVRP"
    
    print(f"🚀 RunPod S3 Klasör Organizer")
    print(f"📂 Hedef klasör: {folder_name}")
    print(f"🎯 Amaç: isType=false testi için doğru yapı oluşturmak")
    
    # Organizasyon işlemini başlat
    if organize_folder_structure(folder_name):
        # Yapıyı doğrula
        verify_structure(folder_name)
    else:
        print("❌ Organizasyon işlemi başarısız")