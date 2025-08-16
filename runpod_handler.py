#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RunPod Serverless Handler for ClearVoiceSilence
Handles serverless requests for audio processing
"""

import runpod
import os
import sys
import json
from pathlib import Path

# Add current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import main processing function
from main import main as process_audio


def handler(job):
    """
    RunPod serverless handler function
    
    Expected input:
    {
        "specialFolderName": "20250815222807Z7FIKI",
        "isType": true  # optional, defaults to true
    }
    """
    try:
        # Extract job inputs
        job_input = job.get("input", {})
        
        if not job_input:
            return {"error": "No input provided"}
        
        special_folder_name = job_input.get("specialFolderName")
        if not special_folder_name:
            return {"error": "specialFolderName is required"}
        
        is_type = job_input.get("isType", True)
        
        print(f"🎵 Processing job for folder: {special_folder_name}")
        print(f"🔄 Process type: {'İLK AŞAMA' if is_type else 'FINAL BİRLEŞTİRME'}")
        
        # Verify Network Volume is mounted
        volume_path = Path("/runpod-volume")
        if not volume_path.exists():
            return {"error": "Network volume not mounted at /runpod-volume"}
        
        audio_path = volume_path / "audio" / special_folder_name
        if not audio_path.exists():
            return {"error": f"Folder not found: {audio_path}"}
        
        # Run the main processing
        success = process_audio(
            special_folder_name=special_folder_name,
            is_type=is_type,
            base_dir="/runpod-volume/audio"
        )
        
        if success:
            return {
                "status": "success",
                "message": f"Audio processing completed for {special_folder_name}",
                "specialFolderName": special_folder_name,
                "isType": is_type
            }
        else:
            return {
                "status": "error", 
                "message": f"Audio processing failed for {special_folder_name}",
                "specialFolderName": special_folder_name
            }
            
    except Exception as e:
        print(f"❌ Handler error: {e}")
        import traceback
        traceback.print_exc()
        return {
            "status": "error",
            "message": str(e),
            "traceback": traceback.format_exc()
        }


if __name__ == "__main__":
    # Start RunPod serverless worker
    runpod.serverless.start({"handler": handler})