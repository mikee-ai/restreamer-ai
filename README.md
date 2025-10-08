# 🎙️ Restreamer AI - Live Stream Commentary System

An AI-powered middleware that adds real-time audio commentary to live video streams by analyzing video frames and generating natural speech.

## 🌟 Features

- **Real-time Video Analysis**: Uses AI vision models (Gemini 2.5 Flash) to understand what's happening in your stream
- **Natural Commentary**: Generates context-aware commentary that doesn't repeat itself
- **Text-to-Speech**: Converts commentary to natural-sounding speech using OpenAI TTS
- **Multiple Styles**: Choose from sports, educational, casual, professional, or gaming commentary styles
- **RTMP Compatible**: Works with any RTMP stream source (OBS, Restreamer, etc.)
- **Low Latency**: Optimized for minimal delay (~3-5 seconds)
- **Docker Ready**: Easy deployment with Docker and Docker Compose

## 🏗️ Architecture

```
OBS/Video Source → Restreamer AI → Restreamer → Social Media
                   (adds commentary)
```

**How it works:**
1. Captures frames from your RTMP stream every few seconds
2. Analyzes frames with AI vision model to understand the content
3. Generates contextual commentary based on what's happening
4. Converts commentary to speech using TTS
5. Mixes audio commentary with original stream
6. Outputs enhanced stream to Restreamer or any RTMP endpoint

## 📋 Prerequisites

- Docker and Docker Compose
- OpenAI API key (for vision and TTS)
- RTMP stream source (OBS, camera, etc.)
- RTMP destination (Restreamer or similar)

## 🚀 Quick Start

### 1. Clone and Setup

```bash
cd ~/restreamer-ai
cp .env.example .env
```

### 2. Configure Environment

Edit `.env` file:

```bash
# Required: Your OpenAI API key
OPENAI_API_KEY=sk-your-key-here

# Input: Where to read the stream from
INPUT_RTMP_URL=rtmp://localhost:1935/live/input

# Output: Where to send the enhanced stream
OUTPUT_RTMP_URL=rtmp://restreamer.mikee.ai/YOUR_STREAM_KEY

# Optional: Customize behavior
FRAME_INTERVAL=5
COMMENTARY_STYLE=casual
TTS_VOICE=nova
```

### 3. Build and Run

```bash
docker-compose up -d
```

### 4. Check Logs

```bash
docker-compose logs -f
```

## 🎮 Usage with OBS

### Setup 1: OBS → Restreamer AI → Restreamer

1. **Configure OBS** to stream to Restreamer AI:
   - Server: `rtmp://your-server:1937/`
   - Stream Key: `live/input`

2. **Restreamer AI** processes and outputs to Restreamer:
   - Automatically sends to your configured OUTPUT_RTMP_URL

3. **Restreamer** distributes to social media platforms

### Setup 2: OBS → Restreamer → Restreamer AI → Social Media

1. Stream from OBS to Restreamer normally
2. Configure Restreamer AI to read from Restreamer's output
3. Restreamer AI adds commentary and streams to social platforms

## ⚙️ Configuration Options

### Commentary Styles

- **sports**: Energetic, exciting play-by-play commentary
- **educational**: Informative, clear explanations
- **casual**: Friendly, conversational observations
- **professional**: Objective, formal narration
- **gaming**: Enthusiastic gaming commentary

### TTS Voices

- **alloy**: Neutral, balanced
- **echo**: Clear, professional
- **fable**: Warm, engaging
- **onyx**: Deep, authoritative
- **nova**: Friendly, energetic (recommended)
- **shimmer**: Soft, pleasant

### Frame Interval

- **3 seconds**: Frequent commentary, higher cost
- **5 seconds**: Balanced (recommended)
- **10 seconds**: Less frequent, lower cost

## 💰 Cost Estimation

Based on OpenAI API pricing:

**Per hour of streaming (5-second intervals):**
- Vision API: ~720 calls × $0.0001 = $0.07
- TTS: ~720 calls × $0.015/1M chars ≈ $0.30
- **Total: ~$0.37/hour**

**Cost optimization:**
- Increase frame interval to 10 seconds: ~$0.18/hour
- Use for specific segments only
- Adjust based on stream importance

## 🔧 Advanced Configuration

### Custom RTMP Ports

Edit `docker-compose.yml`:

```yaml
ports:
  - "YOUR_PORT:1935"  # Input
  - "YOUR_PORT:1936"  # Output
```

### Resource Limits

Add to `docker-compose.yml`:

```yaml
deploy:
  resources:
    limits:
      cpus: '2'
      memory: 4G
```

### Multiple Instances

Run multiple instances with different ports and configurations for different streams.

## 📊 Monitoring

### View Logs

```bash
# All logs
docker-compose logs -f

# Last 100 lines
docker-compose logs --tail=100

# Specific component
docker-compose logs -f restreamer-ai
```

### Check Status

```bash
docker-compose ps
```

### Resource Usage

```bash
docker stats restreamer-ai
```

## 🐛 Troubleshooting

### Stream Not Connecting

1. Check input RTMP URL is correct
2. Verify firewall allows RTMP ports
3. Check logs for connection errors

### No Commentary Generated

1. Verify OPENAI_API_KEY is set correctly
2. Check API quota and billing
3. Review logs for API errors

### High Latency

1. Increase FRAME_INTERVAL
2. Use faster vision model
3. Check network bandwidth

### Audio Not Mixed

This is a known limitation in the current version. The system generates commentary but audio mixing is simplified. For full audio mixing:

1. Use the generated audio files manually
2. Or wait for the advanced audio mixing feature

## 🔐 Security

- Store API keys in `.env` file (never commit to git)
- Use environment variables in production
- Restrict RTMP access with authentication
- Monitor API usage and costs

## 📝 Development

### Local Testing

```bash
# Install dependencies
pip3 install -r requirements.txt

# Run locally
export OPENAI_API_KEY=your_key
python3 restreamer_ai.py
```

### Build Docker Image

```bash
docker build -t restreamer-ai .
```

## 🚧 Roadmap

- [ ] Advanced audio mixing with FFmpeg filters
- [ ] Web UI for configuration and monitoring
- [ ] Support for local AI models (LLaVA, Whisper)
- [ ] Multi-language commentary
- [ ] Highlight detection and emphasis
- [ ] Custom voice training
- [ ] Analytics dashboard
- [ ] Multi-stream support

## 📄 License

MIT License - feel free to use and modify

## 🤝 Contributing

Contributions welcome! Please open issues or pull requests.

## 💬 Support

For issues and questions:
- Check logs first
- Review troubleshooting section
- Open a GitHub issue

## 🙏 Credits

Built with:
- OpenAI (Vision & TTS)
- FFmpeg (Stream processing)
- OpenCV (Frame capture)
- Python (Core logic)

---

**Made with ❤️ for the live streaming community**
