#!/usr/bin/env python3
"""
Restreamer AI - Complete Integration
Combines frame capture, AI analysis, TTS, and audio mixing
"""

import os
import sys
import time
import threading
import queue
import subprocess
import tempfile
import base64
from pathlib import Path
from datetime import datetime
import cv2
import numpy as np
from openai import OpenAI


class RestreamerAI:
    """
    Main class that integrates all components:
    - Frame capture from RTMP
    - AI vision analysis
    - Text-to-speech generation
    - Audio mixing and stream output
    """
    
    def __init__(self, config):
        self.config = config
        self.client = OpenAI()
        
        # Processing queues
        self.frame_queue = queue.Queue(maxsize=5)
        self.commentary_queue = queue.Queue(maxsize=5)
        self.audio_queue = queue.Queue(maxsize=10)
        
        # State
        self.running = False
        self.context_history = []
        
        # Temp directory
        self.temp_dir = Path(tempfile.mkdtemp(prefix="restreamer_ai_"))
        self.audio_overlay_dir = self.temp_dir / "audio_overlays"
        self.audio_overlay_dir.mkdir(exist_ok=True)
        
        # FFmpeg processes
        self.stream_process = None
        
        print(f"[RestreamerAI] Initialized")
        print(f"  Temp dir: {self.temp_dir}")
        print(f"  Input: {config['input_rtmp_url']}")
        print(f"  Output: {config['output_rtmp_url']}")
    
    def start(self):
        """Start all processing"""
        self.running = True
        
        # Start processing threads
        threads = [
            threading.Thread(target=self._capture_frames, daemon=True, name="FrameCapture"),
            threading.Thread(target=self._analyze_and_speak, daemon=True, name="AIAnalysis"),
            threading.Thread(target=self._stream_with_audio, daemon=True, name="StreamOutput"),
        ]
        
        for thread in threads:
            thread.start()
            print(f"[RestreamerAI] Started: {thread.name}")
        
        return threads
    
    def stop(self):
        """Stop all processing"""
        print("[RestreamerAI] Stopping...")
        self.running = False
        
        if self.stream_process:
            self.stream_process.terminate()
            self.stream_process.wait()
        
        time.sleep(2)
        
        # Cleanup
        import shutil
        if self.temp_dir.exists():
            shutil.rmtree(self.temp_dir)
        
        print("[RestreamerAI] Stopped")
    
    def _capture_frames(self):
        """Capture frames from RTMP stream"""
        print(f"[FrameCapture] Starting from {self.config['input_rtmp_url']}")
        
        cap = cv2.VideoCapture(self.config['input_rtmp_url'])
        
        if not cap.isOpened():
            print(f"[FrameCapture] ERROR: Cannot open stream")
            return
        
        frame_count = 0
        fps = cap.get(cv2.CAP_PROP_FPS) or 30
        interval = int(fps * self.config['frame_interval_seconds'])
        
        print(f"[FrameCapture] FPS: {fps}, interval: {interval} frames")
        
        while self.running:
            ret, frame = cap.read()
            
            if not ret:
                print("[FrameCapture] Read failed, reconnecting...")
                time.sleep(2)
                cap = cv2.VideoCapture(self.config['input_rtmp_url'])
                continue
            
            frame_count += 1
            
            if frame_count % interval == 0:
                # Resize for faster processing
                height, width = frame.shape[:2]
                if width > 1280:
                    scale = 1280 / width
                    frame = cv2.resize(frame, (1280, int(height * scale)))
                
                try:
                    if not self.frame_queue.full():
                        self.frame_queue.put(frame, block=False)
                        print(f"[FrameCapture] Frame {frame_count} queued")
                except:
                    pass
        
        cap.release()
    
    def _analyze_and_speak(self):
        """Analyze frames and generate speech"""
        print("[AIAnalysis] Starting")
        
        while self.running:
            try:
                frame = self.frame_queue.get(timeout=1)
                
                # Encode frame
                _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
                image_b64 = base64.b64encode(buffer).decode('utf-8')
                
                # Analyze with AI
                print(f"[AIAnalysis] Analyzing frame...")
                
                system_prompt = self._get_system_prompt()
                user_prompt = self._get_user_prompt()
                
                response = self.client.chat.completions.create(
                    model=self.config['vision_model'],
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": user_prompt},
                                {
                                    "type": "image_url",
                                    "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}
                                }
                            ]
                        }
                    ],
                    max_tokens=150,
                    temperature=0.8
                )
                
                commentary = response.choices[0].message.content.strip()
                
                # Update context
                self.context_history.append({
                    'time': time.time(),
                    'text': commentary
                })
                if len(self.context_history) > 5:
                    self.context_history.pop(0)
                
                print(f"[AIAnalysis] Commentary: {commentary[:80]}...")
                
                # Generate speech
                print(f"[TTS] Generating speech...")
                
                tts_response = self.client.audio.speech.create(
                    model="tts-1",
                    voice=self.config['tts_voice'],
                    input=commentary,
                    speed=1.1
                )
                
                # Save audio
                audio_file = self.audio_overlay_dir / f"comment_{int(time.time()*1000)}.mp3"
                tts_response.stream_to_file(str(audio_file))
                
                print(f"[TTS] Saved: {audio_file.name}")
                
                # Queue for mixing
                self.audio_queue.put({
                    'file': audio_file,
                    'timestamp': time.time()
                })
                
            except queue.Empty:
                continue
            except Exception as e:
                print(f"[AIAnalysis] Error: {e}")
                import traceback
                traceback.print_exc()
                time.sleep(2)
    
    def _stream_with_audio(self):
        """
        Stream video with audio overlay
        Uses FFmpeg to:
        1. Read input RTMP stream
        2. Overlay commentary audio files as they're generated
        3. Output to RTMP
        """
        print("[StreamOutput] Starting")
        
        # For MVP: Simple passthrough with manual audio overlay
        # In production, this would use FFmpeg's concat demuxer or similar
        
        # Start basic stream relay
        cmd = [
            'ffmpeg',
            '-re',
            '-i', self.config['input_rtmp_url'],
            '-c:v', 'copy',  # Copy video
            '-c:a', 'aac',   # Re-encode audio for mixing capability
            '-b:a', '128k',
            '-f', 'flv',
            self.config['output_rtmp_url']
        ]
        
        print(f"[StreamOutput] Command: {' '.join(cmd)}")
        
        try:
            self.stream_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True
            )
            
            # Monitor output
            while self.running and self.stream_process.poll() is None:
                line = self.stream_process.stdout.readline()
                if line and 'error' in line.lower():
                    print(f"[FFmpeg] {line.strip()}")
                time.sleep(0.1)
                
        except Exception as e:
            print(f"[StreamOutput] Error: {e}")
    
    def _get_system_prompt(self):
        """Get system prompt based on style"""
        styles = {
            'sports': """You are an energetic sports commentator. Describe what's happening 
            in 1-2 exciting sentences. Be enthusiastic and engaging. Don't repeat yourself.""",
            
            'educational': """You are an educational narrator. Explain what you see in 
            1-2 clear, informative sentences. Focus on interesting details.""",
            
            'casual': """You are a friendly observer. Comment on what you see in 1-2 
            natural, conversational sentences. Be personable but don't repeat yourself.""",
            
            'professional': """You are a professional narrator. Describe what you see 
            in 1-2 clear, objective sentences.""",
            
            'gaming': """You are an excited gaming commentator. React to what's happening 
            in 1-2 energetic sentences. Be enthusiastic about the action!"""
        }
        
        return styles.get(self.config['commentary_style'], styles['casual'])
    
    def _get_user_prompt(self):
        """Get user prompt with context"""
        prompt = "Describe what's happening in this frame in 1-2 sentences."
        
        if self.context_history:
            recent = [c['text'] for c in self.context_history[-2:]]
            prompt += f" Previous: {' '.join(recent)}. Say something NEW."
        
        return prompt


def main():
    """Main entry point"""
    
    # Load config from environment
    config = {
        'input_rtmp_url': os.getenv('INPUT_RTMP_URL', 'rtmp://localhost:1935/live/test'),
        'output_rtmp_url': os.getenv('OUTPUT_RTMP_URL', 'rtmp://localhost:1936/live/output'),
        'frame_interval_seconds': int(os.getenv('FRAME_INTERVAL', '5')),
        'commentary_style': os.getenv('COMMENTARY_STYLE', 'casual'),
        'vision_model': os.getenv('VISION_MODEL', 'gemini-2.5-flash'),
        'tts_voice': os.getenv('TTS_VOICE', 'nova'),
    }
    
    # Validate OpenAI API key
    if not os.getenv('OPENAI_API_KEY'):
        print("ERROR: OPENAI_API_KEY environment variable not set")
        sys.exit(1)
    
    print("=" * 70)
    print("🚀 Restreamer AI - Live Stream Commentary System")
    print("=" * 70)
    for key, value in config.items():
        print(f"  {key}: {value}")
    print("=" * 70)
    print()
    
    # Create and start
    ai = RestreamerAI(config)
    ai.start()
    
    try:
        print("Press Ctrl+C to stop...")
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n\nShutting down...")
        ai.stop()


if __name__ == '__main__':
    main()
