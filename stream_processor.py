#!/usr/bin/env python3
"""
Restreamer AI - Live Stream Commentary System
Main stream processing module
"""

import os
import sys
import time
import threading
import queue
import subprocess
import tempfile
from pathlib import Path
from datetime import datetime
import cv2
import numpy as np
from openai import OpenAI

class StreamProcessor:
    """Main class for processing live streams with AI commentary"""
    
    def __init__(self, config):
        self.config = config
        self.client = OpenAI()  # API key from environment
        
        # Processing queues
        self.frame_queue = queue.Queue(maxsize=10)
        self.commentary_queue = queue.Queue(maxsize=5)
        self.audio_queue = queue.Queue(maxsize=5)
        
        # State management
        self.running = False
        self.context_history = []
        self.last_commentary_time = 0
        
        # Temporary directory for processing
        self.temp_dir = Path(tempfile.mkdtemp(prefix="restreamer_ai_"))
        
        print(f"[StreamProcessor] Initialized with temp dir: {self.temp_dir}")
    
    def start(self):
        """Start all processing threads"""
        self.running = True
        
        # Start processing threads
        threads = [
            threading.Thread(target=self._capture_frames, daemon=True, name="FrameCapture"),
            threading.Thread(target=self._analyze_frames, daemon=True, name="FrameAnalysis"),
            threading.Thread(target=self._generate_speech, daemon=True, name="SpeechGeneration"),
            threading.Thread(target=self._mix_audio, daemon=True, name="AudioMixing"),
        ]
        
        for thread in threads:
            thread.start()
            print(f"[StreamProcessor] Started thread: {thread.name}")
        
        return threads
    
    def stop(self):
        """Stop all processing"""
        print("[StreamProcessor] Stopping...")
        self.running = False
        time.sleep(2)  # Allow threads to finish
        
        # Cleanup temp directory
        import shutil
        if self.temp_dir.exists():
            shutil.rmtree(self.temp_dir)
    
    def _capture_frames(self):
        """Capture frames from input RTMP stream"""
        print(f"[FrameCapture] Starting capture from: {self.config['input_rtmp_url']}")
        
        # Use OpenCV to capture from RTMP stream
        cap = cv2.VideoCapture(self.config['input_rtmp_url'])
        
        if not cap.isOpened():
            print(f"[FrameCapture] ERROR: Could not open stream: {self.config['input_rtmp_url']}")
            return
        
        frame_count = 0
        fps = cap.get(cv2.CAP_PROP_FPS) or 30
        frame_interval = int(fps * self.config['frame_interval_seconds'])
        
        print(f"[FrameCapture] Stream FPS: {fps}, capturing every {frame_interval} frames")
        
        while self.running:
            ret, frame = cap.read()
            
            if not ret:
                print("[FrameCapture] Failed to read frame, reconnecting...")
                time.sleep(2)
                cap = cv2.VideoCapture(self.config['input_rtmp_url'])
                continue
            
            frame_count += 1
            
            # Capture frame at specified interval
            if frame_count % frame_interval == 0:
                try:
                    # Resize frame for faster processing
                    height, width = frame.shape[:2]
                    if width > 1280:
                        scale = 1280 / width
                        new_width = 1280
                        new_height = int(height * scale)
                        frame = cv2.resize(frame, (new_width, new_height))
                    
                    # Add to queue (non-blocking)
                    if not self.frame_queue.full():
                        self.frame_queue.put(frame, block=False)
                        print(f"[FrameCapture] Captured frame {frame_count} (queue size: {self.frame_queue.qsize()})")
                except queue.Full:
                    print("[FrameCapture] Frame queue full, skipping frame")
        
        cap.release()
        print("[FrameCapture] Stopped")
    
    def _analyze_frames(self):
        """Analyze frames using AI vision model"""
        print("[FrameAnalysis] Starting frame analysis")
        
        while self.running:
            try:
                # Get frame from queue
                frame = self.frame_queue.get(timeout=1)
                
                # Convert frame to JPEG for API
                _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
                import base64
                image_base64 = base64.b64encode(buffer).decode('utf-8')
                
                # Prepare prompt based on context
                system_prompt = self._get_system_prompt()
                user_prompt = self._get_user_prompt()
                
                print(f"[FrameAnalysis] Analyzing frame with {self.config['vision_model']}...")
                
                # Call vision model (Gemini 2.5 Flash via OpenAI-compatible API)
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
                                    "image_url": {
                                        "url": f"data:image/jpeg;base64,{image_base64}"
                                    }
                                }
                            ]
                        }
                    ],
                    max_tokens=200,
                    temperature=0.7
                )
                
                commentary_text = response.choices[0].message.content.strip()
                
                # Update context history
                self.context_history.append({
                    'timestamp': time.time(),
                    'commentary': commentary_text
                })
                
                # Keep only recent context (last 5 items)
                if len(self.context_history) > 5:
                    self.context_history.pop(0)
                
                print(f"[FrameAnalysis] Generated commentary: {commentary_text[:100]}...")
                
                # Add to commentary queue
                if not self.commentary_queue.full():
                    self.commentary_queue.put(commentary_text, block=False)
                
            except queue.Empty:
                continue
            except Exception as e:
                print(f"[FrameAnalysis] Error: {e}")
                time.sleep(1)
        
        print("[FrameAnalysis] Stopped")
    
    def _generate_speech(self):
        """Generate speech from commentary text"""
        print("[SpeechGeneration] Starting speech generation")
        
        while self.running:
            try:
                # Get commentary from queue
                commentary_text = self.commentary_queue.get(timeout=1)
                
                print(f"[SpeechGeneration] Generating speech for: {commentary_text[:50]}...")
                
                # Generate speech using OpenAI TTS
                response = self.client.audio.speech.create(
                    model="tts-1",
                    voice=self.config['tts_voice'],
                    input=commentary_text,
                    speed=1.0
                )
                
                # Save audio to temp file
                audio_file = self.temp_dir / f"commentary_{int(time.time() * 1000)}.mp3"
                response.stream_to_file(str(audio_file))
                
                print(f"[SpeechGeneration] Generated audio: {audio_file.name}")
                
                # Add to audio queue
                if not self.audio_queue.full():
                    self.audio_queue.put(audio_file, block=False)
                
            except queue.Empty:
                continue
            except Exception as e:
                print(f"[SpeechGeneration] Error: {e}")
                time.sleep(1)
        
        print("[SpeechGeneration] Stopped")
    
    def _mix_audio(self):
        """Mix generated audio with original stream"""
        print("[AudioMixing] Starting audio mixing")
        
        # This is a placeholder - actual implementation would use FFmpeg
        # to mix audio in real-time with the video stream
        
        while self.running:
            try:
                # Get audio file from queue
                audio_file = self.audio_queue.get(timeout=1)
                
                print(f"[AudioMixing] Processing audio: {audio_file.name}")
                
                # In a full implementation, this would:
                # 1. Convert MP3 to raw audio format
                # 2. Mix with original stream audio
                # 3. Re-encode and output to RTMP
                
                # For now, just log that we received it
                time.sleep(0.5)  # Simulate processing
                
                # Clean up audio file
                if audio_file.exists():
                    audio_file.unlink()
                
            except queue.Empty:
                continue
            except Exception as e:
                print(f"[AudioMixing] Error: {e}")
                time.sleep(1)
        
        print("[AudioMixing] Stopped")
    
    def _get_system_prompt(self):
        """Get system prompt based on commentary style"""
        style = self.config['commentary_style']
        
        prompts = {
            'sports': """You are an enthusiastic sports commentator. Provide exciting, 
            energetic commentary on what you see in the video. Keep it brief (1-2 sentences), 
            engaging, and avoid repeating what you've said recently.""",
            
            'educational': """You are an educational narrator. Explain what's happening 
            in the video in an informative, clear way. Keep it concise (1-2 sentences) 
            and focus on interesting details.""",
            
            'casual': """You are a friendly, casual observer commenting on what you see. 
            Keep it natural, conversational, and brief (1-2 sentences). Add personality 
            but don't repeat yourself.""",
            
            'professional': """You are a professional narrator. Provide clear, objective 
            commentary on the video content. Keep it brief (1-2 sentences) and factual."""
        }
        
        return prompts.get(style, prompts['casual'])
    
    def _get_user_prompt(self):
        """Get user prompt with context"""
        base_prompt = "Describe what's happening in this video frame in 1-2 sentences."
        
        if self.context_history:
            recent_context = " ".join([c['commentary'] for c in self.context_history[-2:]])
            base_prompt += f" Previous context: {recent_context}. Don't repeat this - say something new."
        
        return base_prompt


def main():
    """Main entry point"""
    
    # Configuration from environment variables
    config = {
        'input_rtmp_url': os.getenv('INPUT_RTMP_URL', 'rtmp://localhost:1935/live/test'),
        'output_rtmp_url': os.getenv('OUTPUT_RTMP_URL', 'rtmp://localhost:1936/live/output'),
        'frame_interval_seconds': int(os.getenv('FRAME_INTERVAL_SECONDS', '3')),
        'commentary_style': os.getenv('COMMENTARY_STYLE', 'casual'),
        'vision_model': os.getenv('VISION_MODEL', 'gemini-2.5-flash'),
        'tts_voice': os.getenv('TTS_VOICE', 'nova'),
    }
    
    print("=" * 60)
    print("Restreamer AI - Live Stream Commentary System")
    print("=" * 60)
    print(f"Input:  {config['input_rtmp_url']}")
    print(f"Output: {config['output_rtmp_url']}")
    print(f"Frame Interval: {config['frame_interval_seconds']}s")
    print(f"Commentary Style: {config['commentary_style']}")
    print(f"Vision Model: {config['vision_model']}")
    print(f"TTS Voice: {config['tts_voice']}")
    print("=" * 60)
    
    # Create and start processor
    processor = StreamProcessor(config)
    threads = processor.start()
    
    try:
        # Keep main thread alive
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[Main] Received interrupt signal")
        processor.stop()
        print("[Main] Shutdown complete")


if __name__ == '__main__':
    main()
