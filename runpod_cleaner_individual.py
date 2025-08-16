#!/usr/bin/env python3
import boto3
from botocore.exceptions import ClientError, NoCredentialsError
import time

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

def list_all_objects(client, bucket_name):
    """Bucket'taki tüm objeleri listele"""
    objects = []
    try:
        paginator = client.get_paginator('list_objects_v2')
        pages = paginator.paginate(Bucket=bucket_name)
        
        for page in pages:
            if 'Contents' in page:
                objects.extend(page['Contents'])
        
        return objects
    except ClientError as e:
        print(f"❌ Obje listesi alınırken hata: {e}")
        return []

def delete_objects_individually(client, bucket_name, objects):
    """Objeleri tek tek sil"""
    if not objects:
        print("📭 Silinecek obje yok")
        return True
    
    total_deleted = 0
    failed_deletions = []
    
    for i, obj in enumerate(objects, 1):
        try:
            client.delete_object(Bucket=bucket_name, Key=obj['Key'])
            total_deleted += 1
            print(f"✅ ({i}/{len(objects)}) Silindi: {obj['Key']}")
            
            # Her 5 silme işleminden sonra kısa bekleme
            if i % 5 == 0:
                time.sleep(0.2)
                
        except ClientError as e:
            failed_deletions.append(obj['Key'])
            print(f"❌ ({i}/{len(objects)}) Silinemedi: {obj['Key']} - Hata: {e}")
        except Exception as e:
            failed_deletions.append(obj['Key'])
            print(f"❌ ({i}/{len(objects)}) Beklenmeyen hata: {obj['Key']} - {e}")
    
    print(f"\n📊 Özet:")
    print(f"✅ Başarıyla silinen: {total_deleted}")
    print(f"❌ Silinemeden: {len(failed_deletions)}")
    
    if failed_deletions:
        print(f"\n❌ Silinemeden dosyalar:")
        for key in failed_deletions:
            print(f"  📄 {key}")
    
    return len(failed_deletions) == 0

def clean_runpod_bucket():
    """RunPod bucket'ını tamamen temizle"""
    print("🧹 RunPod S3 Bucket Temizleniyor (Tek Tek Silme)...")
    print("=" * 60)
    print(f"📦 Bucket: {RUNPOD_S3_BUCKET_NAME}")
    
    try:
        client = create_runpod_client()
        
        # Tüm objeleri listele
        print("📋 Dosyalar listeleniyor...")
        objects = list_all_objects(client, RUNPOD_S3_BUCKET_NAME)
        
        if not objects:
            print("📭 Bucket zaten boş!")
            return True
        
        print(f"📊 Bulunan dosya sayısı: {len(objects)}")
        
        print("\n🗑️ Silme işlemi başlıyor...")
        
        # Tek tek silme
        success = delete_objects_individually(client, RUNPOD_S3_BUCKET_NAME, objects)
        
        if success:
            print("\n✅ Bucket başarıyla temizlendi!")
        else:
            print("\n⚠️ Bazı dosyalar silinemedi!")
            
        # Doğrulama
        print("\n🔍 Doğrulama yapılıyor...")
        remaining_objects = list_all_objects(client, RUNPOD_S3_BUCKET_NAME)
        
        if not remaining_objects:
            print("✅ Bucket tamamen boş!")
        else:
            print(f"⚠️ {len(remaining_objects)} dosya hala var:")
            for obj in remaining_objects:
                print(f"  📄 {obj['Key']}")
        
        return len(remaining_objects) == 0
        
    except NoCredentialsError:
        print("❌ Kimlik bilgileri bulunamadı")
        return False
    except Exception as e:
        print(f"❌ Beklenmeyen hata: {e}")
        return False

if __name__ == "__main__":
    success = clean_runpod_bucket()
    if not success:
        exit(1)