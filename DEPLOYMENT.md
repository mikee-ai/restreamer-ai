# Deployment Guide for Restreamer AI

## Deploying to restreamer.mikee.ai Server

### Prerequisites

Your server already has:
- ✅ Docker installed
- ✅ Restreamer running on port 8080
- ✅ Caddy reverse proxy configured

### Deployment Steps

#### 1. Clone Repository on Server

```bash
ssh root@31.97.145.136
cd /opt
git clone https://github.com/mikee-ai/restreamer-ai.git
cd restreamer-ai
```

#### 2. Configure Environment

```bash
cp .env.example .env
nano .env
```

Edit the following:

```bash
# Your OpenAI API key
OPENAI_API_KEY=sk-your-actual-key-here

# Input: Read from OBS or another source
# Option 1: Direct from OBS
INPUT_RTMP_URL=rtmp://localhost:1937/live/input

# Option 2: Read from Restreamer's output
# INPUT_RTMP_URL=rtmp://localhost:8080/live/stream

# Output: Send to Restreamer for distribution
OUTPUT_RTMP_URL=rtmp://localhost:8080/3f647b15-f0fe-4449-9cf2-3928cb081650.stream/mikeshattuck231!@

# Commentary settings
FRAME_INTERVAL=5
COMMENTARY_STYLE=casual
TTS_VOICE=nova
```

#### 3. Build and Start

```bash
docker-compose up -d
```

#### 4. Verify Running

```bash
docker-compose ps
docker-compose logs -f
```

### Integration Options

#### Option A: OBS → Restreamer AI → Restreamer → Social Media

**Flow**: Your stream gets AI commentary added before going to social media

**OBS Settings**:
- Server: `rtmp://restreamer.mikee.ai:1937/`
- Stream Key: `live/input`

**Restreamer AI Settings** (in .env):
```bash
INPUT_RTMP_URL=rtmp://localhost:1937/live/input
OUTPUT_RTMP_URL=rtmp://localhost:8080/YOUR_RESTREAMER_KEY
```

**Pros**:
- Commentary on all platforms
- Single OBS stream

**Cons**:
- Added latency (~3-5 seconds)
- All streams get commentary

#### Option B: OBS → Restreamer → Multiple Destinations

**Flow**: Stream normally, optionally enable AI commentary for specific platforms

**OBS Settings**:
- Server: `rtmp://restreamer.mikee.ai/`
- Stream Key: `3f647b15-f0fe-4449-9cf2-3928cb081650.stream/mikeshattuck231!@`

**Restreamer**: Configure multiple outputs:
1. Direct to YouTube/Facebook (no commentary)
2. Through Restreamer AI to Twitter (with commentary)

**Pros**:
- Flexible per-platform
- No latency on direct streams

**Cons**:
- More complex setup
- Need multiple Restreamer outputs

### Recommended Setup

For your use case, I recommend **Option A**:

1. **Stream from OBS** to Restreamer AI (port 1937)
2. **Restreamer AI** adds commentary and sends to Restreamer
3. **Restreamer** distributes to all social platforms

This gives you AI commentary on all platforms with minimal configuration.

### Port Configuration

If port 1937 is not accessible externally, update Caddy:

```bash
nano /root/reverse-proxy/Caddyfile
```

Add:

```
restreamer-ai.mikee.ai {
    reverse_proxy localhost:1937
}
```

Then restart Caddy:

```bash
cd /root/reverse-proxy
docker compose restart
```

Now you can stream to: `rtmp://restreamer-ai.mikee.ai/live/input`

### Monitoring

#### Check Logs

```bash
cd /opt/restreamer-ai
docker-compose logs -f
```

#### Check Resource Usage

```bash
docker stats restreamer-ai
```

#### Restart Service

```bash
docker-compose restart
```

#### Stop Service

```bash
docker-compose down
```

### Troubleshooting

#### Can't Connect to Input Stream

1. Check if port 1937 is open:
   ```bash
   netstat -tulpn | grep 1937
   ```

2. Check Docker logs:
   ```bash
   docker-compose logs restreamer-ai
   ```

3. Test RTMP connection:
   ```bash
   ffmpeg -re -i test.mp4 -f flv rtmp://localhost:1937/live/input
   ```

#### No Commentary Generated

1. Verify API key:
   ```bash
   docker-compose exec restreamer-ai env | grep OPENAI
   ```

2. Check API quota at: https://platform.openai.com/usage

3. Review logs for API errors:
   ```bash
   docker-compose logs | grep -i error
   ```

#### High CPU Usage

1. Increase frame interval in .env:
   ```bash
   FRAME_INTERVAL=10
   ```

2. Restart:
   ```bash
   docker-compose restart
   ```

### Cost Management

Monitor your OpenAI usage at: https://platform.openai.com/usage

**Expected costs** (with 5-second intervals):
- ~$0.37/hour of streaming
- ~$3/day for 8 hours
- ~$90/month for daily 8-hour streams

**To reduce costs**:
- Increase FRAME_INTERVAL to 10 seconds
- Use only for important streams
- Set up usage limits in OpenAI dashboard

### Updates

To update to the latest version:

```bash
cd /opt/restreamer-ai
git pull
docker-compose down
docker-compose build
docker-compose up -d
```

### Backup

Backup your configuration:

```bash
cp .env .env.backup
```

### Support

- GitHub: https://github.com/mikee-ai/restreamer-ai
- Issues: https://github.com/mikee-ai/restreamer-ai/issues
