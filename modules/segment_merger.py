#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Hızlı Birleştirme (Tek Geçişte Orijinal Formata Dönüşüm)

- Segmentleri concat demuxer ile okurken aynı anda hedef (orijinal) formata dönüştürür
- Ara dosya oluşturmaz; IO ve toplam süre kısalır
- Birleştirilmiş WAV için meta (meta.json benzeri) üretir
- Projedeki modüllere bağımlı değildir

Kullanım:
    python merge_segments_fast.py \
        --segments-dir RunpodStorage/segments \
        --original-meta RunpodStorage/metadata/meta.json \
        --output-file RunpodStorage/audio_files/merged_as_original_format_fast.wav \
        --meta-output RunpodStorage/metadata/merged_meta_as_original_fast.json
"""

import re
import json
import wave
import argparse
import subprocess
from pathlib import Path
from datetime import datetime
import tempfile
import time


def check_ffmpeg_available() -> bool:
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True, check=True)
        return True
    except Exception:
        return False


def list_segment_files(segments_dir: Path) -> list[Path]:
    """Klasördeki .wav segment dosyalarını numaraya göre sırala"""
    if not segments_dir.exists() or not segments_dir.is_dir():
        raise FileNotFoundError(f"Segment klasörü bulunamadı: {segments_dir}")

    files = [p for p in segments_dir.iterdir() if p.is_file() and p.suffix.lower() == ".wav"]

    def extract_num(p: Path) -> int:
        m = re.search(r"_segment_(\d+)", p.stem)
        return int(m.group(1)) if m else 1_000_000  # eşleşmezse sona at

    files.sort(key=extract_num)
    return files


def build_concat_file(segment_paths: list[Path], tmp_dir: Path) -> Path:
    list_path = tmp_dir / "concat_list.txt"
    with open(list_path, "w", encoding="utf-8") as f:
        for p in segment_paths:
            # FFmpeg concat listesi için absolute ve POSIX uyumlu yol kullan, apostrofları kaçır
            safe_path = p.resolve().as_posix().replace("'", "\\'")
            f.write(f"file '{safe_path}'\n")
    return list_path


def analyze_wav(file_path: Path) -> dict:
    info = {}
    try:
        with wave.open(str(file_path), "rb") as w:
            frames = w.getnframes()
            sample_rate = w.getframerate()
            channels = w.getnchannels()
            sample_width = w.getsampwidth()
            duration_seconds = frames / float(sample_rate) if sample_rate else 0.0
            info.update({
                "ses_suresi_saniye": round(duration_seconds, 2),
                "ses_suresi_dakika": round(duration_seconds / 60, 2),
                "ornekleme_hizi": sample_rate,
                "kanal_sayisi": channels,
                "bit_derinligi": sample_width * 8,
                "toplam_frame_sayisi": frames,
                "ses_formati": "WAV",
            })
            try:
                bitrate = int(sample_rate * channels * sample_width * 8)
                info["bit_hizi"] = bitrate
            except Exception:
                pass
    except Exception as e:
        info["wav_analiz_hatasi"] = str(e)
    return info


def build_meta_for_file(file_path: Path) -> dict:
    st = file_path.stat()
    meta = {
        "dosya_adi": file_path.name,
        "dosya_yolu": str(file_path.absolute()),
        "dosya_boyutu_bytes": st.st_size,
        "dosya_boyutu_mb": round(st.st_size / (1024 * 1024), 2),
        "olusturma_tarihi": datetime.fromtimestamp(st.st_ctime).isoformat(),
        "degistirilme_tarihi": datetime.fromtimestamp(st.st_mtime).isoformat(),
        "dosya_uzantisi": file_path.suffix.lower(),
        "analiz_tarihi": datetime.now().isoformat(),
    }
    meta.update(analyze_wav(file_path))
    return meta


def ffmpeg_single_pass_concat_convert(segment_paths: list[Path], output_path: Path, sr: int, ch: int, bit_depth: int) -> None:
    """Concat + hedef formata dönüştürmeyi TEK geçişte yap."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Bit derinliği için uygun sample_fmt ve codec seçimi
    sample_fmt = "s16"
    codec = "pcm_s16le"
    if bit_depth == 8:
        sample_fmt = "u8"; codec = "pcm_u8"
    elif bit_depth == 16:
        sample_fmt = "s16"; codec = "pcm_s16le"
    elif bit_depth == 24:
        sample_fmt = "s24"; codec = "pcm_s24le"
    elif bit_depth == 32:
        sample_fmt = "s32"; codec = "pcm_s32le"

    with tempfile.TemporaryDirectory() as td:
        list_file = build_concat_file(segment_paths, Path(td))
        cmd = [
            "ffmpeg",
            "-f", "concat",
            "-safe", "0",
            "-i", str(list_file),
            "-ar", str(sr),
            "-ac", str(ch),
            "-sample_fmt", sample_fmt,
            "-c:a", codec,
            "-y",
            str(output_path)
        ]
        subprocess.run(cmd, check=True)


def main():
    parser = argparse.ArgumentParser(description="Tek geçişte concat + orijinal formata dönüştür ve meta oluştur")
    parser.add_argument("--segments-dir", default="RunpodStorage/segments", help="Segmentlerin bulunduğu klasör")
    parser.add_argument("--original-meta", default="RunpodStorage/metadata/meta.json", help="Orijinal meta.json yolu")
    parser.add_argument("--output-file", default="RunpodStorage/audio_files/merged_as_original_format_fast.wav", help="Orijinal formatta çıktı WAV")
    parser.add_argument("--meta-output", default="RunpodStorage/metadata/merged_meta_as_original_fast.json", help="Meta JSON çıktı yolu")
    args = parser.parse_args()

    print("⚡ Tek Geçiş Birleştirme + Orijinal Formata Dönüşüm Başlıyor")
    print("=" * 70)
    print(f"📁 Segment klasörü: {args.segments_dir}")
    print(f"🎯 Çıktı (orijinal format): {args.output_file}")

    if not check_ffmpeg_available():
        print("❌ FFmpeg bulunamadı. Lütfen sistemi kurun ve PATH'e ekleyin.")
        raise SystemExit(1)

    t_start = time.perf_counter()

    # Hedef formatı orijinal meta'dan oku
    try:
        with open(args.original_meta, "r", encoding="utf-8") as f:
            orig = json.load(f)
        target_sr = int(orig.get("ornekleme_hizi", 44100))
        target_ch = int(orig.get("kanal_sayisi", 2))
        target_bd = int(orig.get("bit_derinligi", 16))
    except FileNotFoundError:
        print("⚠️ Orijinal meta bulunamadı, varsayılana düşüyorum (44100 Hz, 2 kanal, 16-bit)")
        target_sr, target_ch, target_bd = 44100, 2, 16

    # Segmentleri listele
    t0 = time.perf_counter()
    segments = list_segment_files(Path(args.segments_dir))
    if not segments:
        print("❌ Segment bulunamadı.")
        raise SystemExit(1)
    print(f"📊 Bulunan segment sayısı: {len(segments)}")
    for i, p in enumerate(segments, 1):
        print(f"   {i:02d}. {p.name}")
    t_list = time.perf_counter() - t0

    # Tek geçişte concat + convert
    t1 = time.perf_counter()
    ffmpeg_single_pass_concat_convert(segments, Path(args.output_file), target_sr, target_ch, target_bd)
    t_proc = time.perf_counter() - t1

    # Meta oluştur
    t2 = time.perf_counter()
    meta = build_meta_for_file(Path(args.output_file))
    Path(args.meta_output).parent.mkdir(parents=True, exist_ok=True)
    with open(args.meta_output, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=4)
    t_meta = time.perf_counter() - t2

    total = time.perf_counter() - t_start

    print("\n✅ Tamamlandı")
    print("-" * 70)
    print(f"Dosya adı        : {meta['dosya_adi']}")
    print(f"Süre (sn)        : {meta.get('ses_suresi_saniye', 'N/A')}")
    print(f"Örnekleme hızı   : {meta.get('ornekleme_hizi', 'N/A')}")
    print(f"Kanal sayısı     : {meta.get('kanal_sayisi', 'N/A')}")
    print(f"Bit derinliği    : {meta.get('bit_derinligi', 'N/A')}")
    print(f"Bit hızı         : {meta.get('bit_hizi', 'N/A')}")

    print("\n⏱️ SÜRELER (tek geçiş)")
    print("-" * 70)
    print(f"Listeleme        : {t_list:.2f} sn")
    print(f"Concat+Convert   : {t_proc:.2f} sn")
    print(f"Meta oluşturma   : {t_meta:.2f} sn")
    print(f"TOPLAM           : {total:.2f} sn")


if __name__ == "__main__":
    main()