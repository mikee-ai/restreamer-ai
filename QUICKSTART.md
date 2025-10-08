# 🚀 Quick Start Guide - Restreamer AI

Get your AI commentary system running in 5 minutes!

## Step 1: Deploy to Server

```bash
# SSH to your server
ssh root@31.97.145.136

# Clone the repository
cd /opt
git clone https://github.com/mikee-ai/restreamer-ai.git
cd restreamer-ai
```

## Step 2: Configure

```bash
# Copy environment template
cp .env.example .env

# Edit configuration
nano .env
```

**Minimum required configuration:**

```bash
# Your OpenAI API key (REQUIRED)
OPENAI_API_KEY=sk-your-key-here

# Where AI reads the stream from
INPUT_RTMP_URL=rtmp://localhost:1937/live/input

# Where AI sends the enhanced stream
OUTPUT_RTMP_URL=rtmp://localhost:8080/YOUR_RESTREAMER_STREAM_KEY
```

Save and exit (Ctrl+X, Y, Enter)

## Step 3: Start

```bash
docker-compose up -d
```

## Step 4: Configure OBS

In OBS Studio:

**Settings → Stream**

- Service: **Custom...**
- Server: `rtmp://restreamer.mikee.ai:1937/`
- Stream Key: `live/input`

Click **OK** and **Start Streaming**

## Step 5: Verify

```bash
# Check if it's running
docker-compose ps

# Watch the logs
docker-compose logs -f
```

You should see:
- ✅ Frame capture starting
- ✅ AI analysis running
- ✅ Commentary generation
- ✅ Stream output

## That's It! 🎉

Your stream now has AI commentary!

The enhanced stream is being sent to your Restreamer, which will distribute it to all your social media platforms.

## What's Happening?

1. **OBS** sends your stream to Restreamer AI (port 1937)
2. **Restreamer AI** analyzes video frames every 5 seconds
3. **AI** generates commentary about what's happening
4. **TTS** converts commentary to speech
5. **Output** sends enhanced stream to Restreamer
6. **Restreamer** distributes to YouTube, Facebook, Twitter, etc.

## Customize Commentary

Edit `.env` to change the style:

```bash
# Options: sports, educational, casual, professional, gaming
COMMENTARY_STYLE=sports

# Options: alloy, echo, fable, onyx, nova, shimmer
TTS_VOICE=onyx

# How often to comment (in seconds)
FRAME_INTERVAL=5
```

Then restart:

```bash
docker-compose restart
```

## Monitor Costs

Check your OpenAI usage: https://platform.openai.com/usage

**Expected**: ~$0.37/hour with default settings

## Troubleshooting

### OBS can't connect

Make sure port 1937 is accessible:

```bash
# Check if port is listening
netstat -tulpn | grep 1937

# Check firewall
ufw status
```

### No commentary being generated

1. Check API key is correct
2. Verify OpenAI account has credits
3. Check logs: `docker-compose logs -f`

### Want to stop it?

```bash
docker-compose down
```

## Need Help?

- Read full README: [README.md](README.md)
- Deployment guide: [DEPLOYMENT.md](DEPLOYMENT.md)
- GitHub issues: https://github.com/mikee-ai/restreamer-ai/issues

---

**Enjoy your AI-powered streams! 🎙️✨**
