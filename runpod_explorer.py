#!/usr/bin/env python3
import boto3
from botocore.exceptions import ClientError, NoCredentialsError
import json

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

def list_bucket_contents(client, bucket_name, prefix="", max_keys=100):
    """Bucket içeriğini listele"""
    try:
        response = client.list_objects_v2(
            Bucket=bucket_name,
            Prefix=prefix,
            MaxKeys=max_keys
        )
        
        if 'Contents' in response:
            return response['Contents']
        else:
            return []
    except ClientError as e:
        print(f"❌ Hata: {e}")
        return []

def examine_file_structure():
    """RunPod dosya yapısını incele"""
    print("🔍 RunPod S3 Dosya Yapısı İnceleniyor...")
    print("=" * 60)
    
    try:
        client = create_runpod_client()
        
        # Bucket içeriğini listele
        print(f"📦 Bucket: {RUNPOD_S3_BUCKET_NAME}")
        objects = list_bucket_contents(client, RUNPOD_S3_BUCKET_NAME)
        
        if not objects:
            print("📭 Bucket boş veya erişim sorunu var")
            return
        
        print(f"📊 Toplam dosya sayısı: {len(objects)}")
        print("\n📁 Dosya yapısı:")
        
        # Klasör yapısını organize et
        folders = {}
        files = []
        
        for obj in objects:
            key = obj['Key']
            size = obj['Size']
            modified = obj['LastModified']
            
            if '/' in key:
                folder_parts = key.split('/')
                if len(folder_parts) >= 2:
                    main_folder = folder_parts[0]
                    sub_folder = folder_parts[1] if len(folder_parts) > 2 else ""
                    filename = folder_parts[-1]
                    
                    if main_folder not in folders:
                        folders[main_folder] = {}
                    if sub_folder and sub_folder not in folders[main_folder]:
                        folders[main_folder][sub_folder] = []
                    
                    file_info = {
                        'name': filename,
                        'size': size,
                        'modified': modified,
                        'full_path': key
                    }
                    
                    if sub_folder:
                        folders[main_folder][sub_folder].append(file_info)
                    else:
                        if 'root_files' not in folders[main_folder]:
                            folders[main_folder]['root_files'] = []
                        folders[main_folder]['root_files'].append(file_info)
            else:
                files.append({
                    'name': key,
                    'size': size,
                    'modified': modified,
                    'full_path': key
                })
        
        # Yapıyı göster
        for folder_name, subfolders in folders.items():
            print(f"\n📂 {folder_name}/")
            for subfolder_name, subfolder_files in subfolders.items():
                if subfolder_name == 'root_files':
                    for file_info in subfolder_files:
                        print(f"  📄 {file_info['name']} ({file_info['size']} bytes)")
                else:
                    print(f"  📂 {subfolder_name}/")
                    for file_info in subfolder_files:
                        print(f"    📄 {file_info['name']} ({file_info['size']} bytes)")
        
        # Root dosyalar
        if files:
            print(f"\n📄 Root dosyalar:")
            for file_info in files:
                print(f"  📄 {file_info['name']} ({file_info['size']} bytes)")
        
        # meta.json dosyalarını incele
        print("\n🔍 meta.json dosyaları inceleniyor...")
        meta_json_files = [obj for obj in objects if obj['Key'].endswith('meta.json')]
        
        if not meta_json_files:
            print("📭 meta.json dosyası bulunamadı")
        
        for meta_json in meta_json_files:
            print(f"\n📋 {meta_json['Key']}:")
            print(f"  📏 Dosya boyutu: {meta_json['Size']} bytes")
            print(f"  📅 Son değişiklik: {meta_json['LastModified']}")
            try:
                response = client.get_object(Bucket=RUNPOD_S3_BUCKET_NAME, Key=meta_json['Key'])
                content = response['Body'].read().decode('utf-8')
                data = json.loads(content)
                
                print(f"  🔍 İçerik analizi:")
                
                # Ses dosyası bilgilerini özellikle vurgula
                if 'dosya_adi' in data:
                    print(f"    📄 Dosya adı: {data['dosya_adi']}")
                if 'dosya_boyutu_mb' in data:
                    print(f"    💾 Dosya boyutu: {data['dosya_boyutu_mb']} MB")
                if 'ses_suresi_saniye' in data:
                    print(f"    ⏱️  Ses süresi (saniye): {data['ses_suresi_saniye']}")
                if 'ses_suresi_dakika' in data:
                    print(f"    ⏱️  Ses süresi (dakika): {data['ses_suresi_dakika']}")
                if 'ornekleme_hizi' in data:
                    print(f"    🎵 Örnekleme hızı: {data['ornekleme_hizi']} Hz")
                if 'kanal_sayisi' in data:
                    print(f"    📻 Kanal sayısı: {data['kanal_sayisi']}")
                if 'bit_derinligi' in data:
                    print(f"    🔢 Bit derinliği: {data['bit_derinligi']} bit")
                if 'ses_formati' in data:
                    print(f"    🎧 Ses formatı: {data['ses_formati']}")
                
                print(f"  📝 Tam içerik:")
                print(f"    {json.dumps(data, indent=4, ensure_ascii=False)}")
                
            except Exception as e:
                print(f"  ❌ İçerik okunamadı: {e}")
        
        # run.json dosyalarını da incele
        print("\n🔍 run.json dosyaları inceleniyor...")
        run_json_files = [obj for obj in objects if obj['Key'].endswith('run.json')]
        
        for run_json in run_json_files:
            print(f"\n📋 {run_json['Key']}:")
            try:
                response = client.get_object(Bucket=RUNPOD_S3_BUCKET_NAME, Key=run_json['Key'])
                content = response['Body'].read().decode('utf-8')
                data = json.loads(content)
                print(f"  🔍 İçerik: {json.dumps(data, indent=2, ensure_ascii=False)}")
            except Exception as e:
                print(f"  ❌ İçerik okunamadı: {e}")
        
    except NoCredentialsError:
        print("❌ Kimlik bilgileri bulunamadı")
    except Exception as e:
        print(f"❌ Beklenmeyen hata: {e}")

if __name__ == "__main__":
    examine_file_structure()