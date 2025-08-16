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

def delete_objects_batch(client, bucket_name, objects):
    """Objeleri toplu olarak sil"""
    if not objects:
        print("📭 Silinecek obje yok")
        return True
    
    # AWS S3 toplu silme maksimum 1000 obje
    batch_size = 1000
    total_deleted = 0
    
    for i in range(0, len(objects), batch_size):
        batch = objects[i:i + batch_size]
        
        # Silme formatı hazırla
        delete_objects = {
            'Objects': [{'Key': obj['Key']} for obj in batch]
        }
        
        try:
            response = client.delete_objects(
                Bucket=bucket_name,
                Delete=delete_objects
            )
            
            deleted_count = len(response.get('Deleted', []))
            total_deleted += deleted_count
            
            print(f"✅ {deleted_count} dosya silindi (Toplam: {total_deleted}/{len(objects)})")
            
            # Hata var mı kontrol et
            if 'Errors' in response:
                for error in response['Errors']:
                    print(f"❌ Silme hatası: {error['Key']} - {error['Message']}")
            
            # Kısa bekleme
            time.sleep(0.1)
            
        except ClientError as e:
            print(f"❌ Toplu silme hatası: {e}")
            return False
    
    print(f"🎉 Toplam {total_deleted} dosya başarıyla silindi!")
    return True

def clean_runpod_bucket():
    """RunPod bucket'ını tamamen temizle"""
    print("🧹 RunPod S3 Bucket Temizleniyor...")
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
        
        # Dosyaları göster
        print("\n🗂️ Silinecek dosyalar:")
        for obj in objects[:10]:  # İlk 10'unu göster
            print(f"  📄 {obj['Key']} ({obj['Size']} bytes)")
        
        if len(objects) > 10:
            print(f"  ... ve {len(objects) - 10} dosya daha")
        
        # Otomatik onay (kullanıcı zaten onaylamış)
        print(f"\n⚠️  DİKKAT: {len(objects)} dosya silinecek!")
        print("🔄 Otomatik olarak devam ediliyor...")
        
        print("\n🗑️ Silme işlemi başlıyor...")
        
        # Toplu silme
        success = delete_objects_batch(client, RUNPOD_S3_BUCKET_NAME, objects)
        
        if success:
            print("\n✅ Bucket başarıyla temizlendi!")
            
            # Doğrulama
            print("🔍 Doğrulama yapılıyor...")
            remaining_objects = list_all_objects(client, RUNPOD_S3_BUCKET_NAME)
            
            if not remaining_objects:
                print("✅ Bucket tamamen boş!")
            else:
                print(f"⚠️ {len(remaining_objects)} dosya hala var")
                for obj in remaining_objects:
                    print(f"  📄 {obj['Key']}")
        
        return success
        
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