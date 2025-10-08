#!/usr/bin/env python3
"""
Audio mixing module using FFmpeg
Handles real-time audio mixing of commentary with original stream
"""

import os
import subprocess
import threading
import queue
import time
from pathlib import Path


class AudioMixer:
    """
    Mixes commentary audio with original stream audio using FFmpeg
    """
    
    def __init__(self, input_rtmp, output_rtmp, commentary_volume=0.7, original_volume=0.5):
        self.input_rtmp = input_rtmp
        self.output_rtmp = output_rtmp
        self.commentary_volume = commentary_volume
        self.original_volume = original_volume
        
        self.audio_queue = queue.Queue()
        self.running = False
        self.ffmpeg_process = None
        
        # Named pipe for audio injection
        self.audio_pipe = Path(f"/tmp/restreamer_ai_audio_{os.getpid()}.pipe")
        
    def start(self):
        """Start the audio mixing process"""
        self.running = True
        
        # Create named pipe for audio
        if self.audio_pipe.exists():
            self.audio_pipe.unlink()
        os.mkfifo(str(self.audio_pipe))
        
        # Start FFmpeg process
        threading.Thread(target=self._run_ffmpeg, daemon=True).start()
        
        # Start audio feeder thread
        threading.Thread(target=self._feed_audio, daemon=True).start()
        
        print(f"[AudioMixer] Started with pipe: {self.audio_pipe}")
    
    def stop(self):
        """Stop the audio mixing process"""
        self.running = False
        
        if self.ffmpeg_process:
            self.ffmpeg_process.terminate()
            self.ffmpeg_process.wait()
        
        if self.audio_pipe.exists():
            self.audio_pipe.unlink()
        
        print("[AudioMixer] Stopped")
    
    def add_commentary(self, audio_file_path):
        """Add commentary audio file to the mixing queue"""
        self.audio_queue.put(audio_file_path)
    
    def _run_ffmpeg(self):
        """Run FFmpeg process for stream mixing"""
        
        # FFmpeg command for mixing audio
        # This is a complex command that:
        # 1. Takes RTMP input stream
        # 2. Takes audio from named pipe
        # 3. Mixes both audio streams
        # 4. Outputs to RTMP
        
        cmd = [
            'ffmpeg',
            '-re',  # Read input at native frame rate
            '-i', self.input_rtmp,  # Input RTMP stream
            '-f', 'mp3',
            '-i', str(self.audio_pipe),  # Commentary audio pipe
            '-filter_complex',
            f'[0:a]volume={self.original_volume}[a0];'
            f'[1:a]volume={self.commentary_volume}[a1];'
            '[a0][a1]amix=inputs=2:duration=first[aout]',
            '-map', '0:v',  # Use video from input stream
            '-map', '[aout]',  # Use mixed audio
            '-c:v', 'copy',  # Copy video codec (no re-encoding)
            '-c:a', 'aac',  # Encode audio as AAC
            '-b:a', '128k',  # Audio bitrate
            '-f', 'flv',  # Output format
            self.output_rtmp  # Output RTMP URL
        ]
        
        print(f"[AudioMixer] Starting FFmpeg: {' '.join(cmd)}")
        
        try:
            self.ffmpeg_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                stdin=subprocess.PIPE
            )
            
            # Monitor FFmpeg output
            while self.running:
                line = self.ffmpeg_process.stderr.readline()
                if line:
                    print(f"[FFmpeg] {line.decode().strip()}")
                if self.ffmpeg_process.poll() is not None:
                    break
                    
        except Exception as e:
            print(f"[AudioMixer] FFmpeg error: {e}")
    
    def _feed_audio(self):
        """Feed commentary audio to the named pipe"""
        
        # Wait for pipe to be ready
        time.sleep(2)
        
        while self.running:
            try:
                # Get audio file from queue
                audio_file = self.audio_queue.get(timeout=1)
                
                if not Path(audio_file).exists():
                    print(f"[AudioMixer] Audio file not found: {audio_file}")
                    continue
                
                print(f"[AudioMixer] Feeding audio: {audio_file}")
                
                # Write audio data to pipe
                with open(audio_file, 'rb') as f:
                    audio_data = f.read()
                
                with open(self.audio_pipe, 'wb') as pipe:
                    pipe.write(audio_data)
                
                # Clean up audio file
                Path(audio_file).unlink()
                
            except queue.Empty:
                # No audio to mix, write silence
                continue
            except Exception as e:
                print(f"[AudioMixer] Feed error: {e}")


class SimpleStreamRelay:
    """
    Simplified version that just relays the stream with commentary overlay
    Uses a simpler approach: overlay audio files as they come in
    """
    
    def __init__(self, input_rtmp, output_rtmp, temp_dir):
        self.input_rtmp = input_rtmp
        self.output_rtmp = output_rtmp
        self.temp_dir = Path(temp_dir)
        self.running = False
        self.ffmpeg_process = None
        
    def start(self):
        """Start stream relay with audio overlay capability"""
        self.running = True
        
        # For MVP, we'll use a simpler approach:
        # 1. Capture stream to file segments
        # 2. Process segments with audio overlay
        # 3. Stream processed segments
        
        # This is a placeholder for the full implementation
        print("[SimpleStreamRelay] Starting stream relay...")
        
        # Basic passthrough command
        cmd = [
            'ffmpeg',
            '-re',
            '-i', self.input_rtmp,
            '-c', 'copy',  # Copy both video and audio
            '-f', 'flv',
            self.output_rtmp
        ]
        
        try:
            self.ffmpeg_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            print(f"[SimpleStreamRelay] Started: {' '.join(cmd)}")
            
            # Monitor process
            while self.running and self.ffmpeg_process.poll() is None:
                time.sleep(1)
                
        except Exception as e:
            print(f"[SimpleStreamRelay] Error: {e}")
    
    def stop(self):
        """Stop stream relay"""
        self.running = False
        if self.ffmpeg_process:
            self.ffmpeg_process.terminate()
            self.ffmpeg_process.wait()
        print("[SimpleStreamRelay] Stopped")
    
    def overlay_audio(self, audio_file, start_time):
        """
        Overlay audio at specific time in stream
        This would require a more sophisticated approach with segment processing
        """
        # Placeholder for audio overlay functionality
        print(f"[SimpleStreamRelay] Would overlay {audio_file} at {start_time}")


def test_audio_mixer():
    """Test the audio mixer with sample files"""
    
    input_url = "rtmp://localhost:1935/live/input"
    output_url = "rtmp://localhost:1936/live/output"
    
    mixer = AudioMixer(input_url, output_url)
    mixer.start()
    
    try:
        # Keep running
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        mixer.stop()


if __name__ == '__main__':
    test_audio_mixer()
