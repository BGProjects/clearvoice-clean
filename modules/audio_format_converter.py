#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Audio Format Converter

DeepFilterNet3 uyumluluğu için ses dosyalarını dönüştürür.
Hedef format: WAV, 48 kHz, mono, 16-bit PCM

Notlar:
- FFmpeg komut satırı aracı kullanılır. Sisteminizde ffmpeg kurulu değilse kurmanız gerekir.
- Mevcut dosya zaten uyumluysa dönüşüm yapılmaz ve orijinal dosya yolu döndürülür.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Tuple

import wave

DFN_TARGET_SR = 48000
DFN_TARGET_CHANNELS = 1
DFN_TARGET_SAMPLE_FMT = "s16"  # 16-bit PCM


def _check_ffmpeg_available() -> bool:
    """Sistemde ffmpeg var mı kontrol eder."""
    try:
        subprocess.run(["ffmpeg", "-version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        return True
    except Exception:
        return False


def _is_wav_compatible(file_path: Path) -> bool:
    """WAV ise 48kHz, mono, 16-bit mi kontrol eder."""
    if file_path.suffix.lower() != ".wav":
        return False
    try:
        with wave.open(str(file_path), "rb") as wf:
            sr = wf.getframerate()
            ch = wf.getnchannels()
            sw = wf.getsampwidth()  # bytes
            return (sr == DFN_TARGET_SR) and (ch == DFN_TARGET_CHANNELS) and (sw * 8 == 16)
    except Exception:
        return False


def ensure_deepfilternet3_format(input_path: str | Path, output_dir: str | Path | None = None,
                                 use_soxr: bool = True) -> Tuple[str, bool]:
    """
    Girdi dosyasını DeepFilterNet3 hedef formatına çevirir.

    Parametreler:
        input_path: Dönüştürülecek dosya yolu (mp3/wav/...)
        output_dir: Çıktı klasörü (None ise input ile aynı klasör)
        use_soxr: FFmpeg derlemesi destekliyorsa soxr resampler dene

    Döndürür:
        (output_path, converted)
        output_path: Uyumlu dosyanın yolu
        converted: True ise dönüşüm yapıldı, False ise gerek yoktu
    """
    in_path = Path(input_path)
    if not in_path.exists():
        raise FileNotFoundError(f"Girdi dosyası bulunamadı: {in_path}")

    # Zaten uyumluysa direkt döndür
    if _is_wav_compatible(in_path):
        return str(in_path), False

    if not _check_ffmpeg_available():
        raise RuntimeError("ffmpeg bulunamadı. Lütfen ffmpeg kurun ve PATH'e ekleyin.")

    # Çıktı dosya adı
    if output_dir is None:
        out_dir = in_path.parent
    else:
        out_dir = Path(output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

    out_name = f"{in_path.stem}_dfn3.wav"
    out_path = out_dir / out_name

    # FFmpeg komutunu hazırla
    base_cmd = [
        "ffmpeg", "-y",
        "-i", str(in_path),
        "-vn",                 # video yok say
        "-ac", str(DFN_TARGET_CHANNELS),
        "-ar", str(DFN_TARGET_SR),
        "-sample_fmt", DFN_TARGET_SAMPLE_FMT,
    ]

    # soxr dene (bazı derlemelerde mevcut değil)
    if use_soxr:
        # aresample ile belirterek dene, başarısız olursa fallback
        cmd = base_cmd + [
            "-af", "aresample=resampler=soxr",  # varsa soxr kullanır, yoksa hata verebilir
            str(out_path)
        ]
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if proc.returncode != 0:
            # fallback: varsayılan swr ile yeniden dene
            cmd = base_cmd + [str(out_path)]
            proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if proc.returncode != 0:
                raise RuntimeError(f"FFmpeg dönüşüm hatası: {proc.stderr.decode(errors='ignore')}")
    else:
        cmd = base_cmd + [str(out_path)]
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if proc.returncode != 0:
            raise RuntimeError(f"FFmpeg dönüşüm hatası: {proc.stderr.decode(errors='ignore')}")

    return str(out_path), True