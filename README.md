# 🤖 STB Agent — Offline AI Assistant for Set-Top Box

> AI assistant yang jalan **100% offline** di STB (Set-Top Box) berbasis Ubuntu/Armbian.
> Powered by llama.cpp + Qwen2.5 / SmolLM / TinyLlama

---

## 🎯 Fitur

### 🧠 AI Chat
- 💬 Chat & tanya jawab offline (tanpa internet)
- 🔧 Tool calling — agent otomatis panggil tools kalo dibutuhin
- 🧠 Memory sederhana (conversation history auto-save)
- 🔌 Plugin system — gampang tambahin tools baru

### ⚡ 36 Built-in Tools

| Kategori | Tools | Deskripsi |
|----------|-------|-----------|
| **📁 File System** | `read_file` `write_file` `list_dir` `run_command` `search_file` | Baca/tulis/list file, jalankan command |
| **⏰ Alarm** | `set_alarm` `list_alarms` `cancel_alarm` `set_reminder` | Alarm & reminder dengan timer |
| **📝 Notes** | `save_note` `read_note` `list_notes` `delete_note` `search_notes` | Catatan dengan tags & search |
| **🧮 Calculator** | `calculate` `convert_unit` | Kalkulasi math + konversi satuan |
| **🌤️ Weather** | `get_weather` | Cek cuaca (butuh WiFi) |
| **📊 System Monitor** | `get_system_info` `get_time` `dashboard` `get_cpu_info` `get_processes` | Dashboard & monitoring sistem |
| **🔊 Voice** | `speak` | Text-to-speech (piper/espeak) |
| **🌐 Web** | `fetch_url` `shorten_url` `read_rss` `add_feed` `list_feeds` | Web scraper + RSS reader |
| **🎬 Media** | `play_media` `list_media` `set_volume` | Control media player & volume |
| **🏠 Smart Home** | `add_device` `control_device` `list_devices` `remove_device` `scene` | Kontrol device IoT |

---

## 📋 Spesifikasi Minimum

| Komponen | Minimum | Recommended |
|----------|---------|-------------|
| RAM | 2GB | 4GB+ |
| Storage | 4GB free | 8GB+ free |
| CPU | ARM Cortex-A53 quad-core | ARM Cortex-A55+ |
| OS | Ubuntu 22.04 ARM64 / Armbian | Armbian 24.x |
| WiFi | USB dongle (kalo STB nggak support) | Built-in |

### 🎯 Model yang Didukung

| Model | RAM Required | Quality | Speed | Best For |
|-------|-------------|---------|-------|----------|
| Qwen2.5-0.5B | ~1GB | ⭐⭐ | ⭐⭐⭐⭐ | 2GB RAM STB (recommended) |
| SmolLM-135M | ~500MB | ⭐ | ⭐⭐⭐⭐⭐ | Ultra-light, fastest |
| Qwen2.5-1.5B | ~2GB | ⭐⭐⭐ | ⭐⭐ | 4GB+ RAM STB |
| TinyLlama-1.1B | ~1.5GB | ⭐⭐ | ⭐⭐⭐ | Good balance |
| Phi-3 Mini 3.8B | ~4GB | ⭐⭐⭐⭐ | ⭐ | 8GB+ RAM only |

---

## 🚀 Quick Start

### 1. Setup STB

```bash
# Copy project ke STB
scp -r stb-agent/ root@<STB_IP>:/root/

# SSH ke STB
ssh root@<STB_IP>

# Jalankan setup (install dependencies + build llama.cpp + swap)
cd /root/stb-agent
sudo chmod +x scripts/*.sh
sudo ./scripts/setup-stb.sh
```

### 2. Download Model

```bash
# Recommended untuk 2GB RAM
./scripts/download-model.sh qwen2.5-0.5b

# Atau pilih model lain
./scripts/download-model.sh              # Show menu
./scripts/download-model.sh list         # List semua model
```

### 3. Jalankan Agent

```bash
source venv/bin/activate
python3 run.py
```

### 4. Mulai Chat!

```
╔══════════════════════════════════════════════╗
║  🤖 STB Agent v0.1.0                       ║
║  Offline AI Assistant for Set-Top Box       ║
║                                              ║
║  Type 'help' for commands, 'quit' to exit   ║
╚══════════════════════════════════════════════╝

You: Hi, what time is it?
🤔 Thinking...
Agent: The current time is 2026-05-21 19:30:00 (Thursday).

You: Set an alarm for 07:00 to wake me up
🤔 Thinking...
Agent: ⏰ Alarm set for 07:00: wake me up (ID: a1b2c3d4)

You: Calculate 15% tip on $85
🤔 Thinking...
Agent: 🧮 85 * 0.15 = 12.75

You: What's the weather in Jakarta?
🤔 Thinking...
Agent: 🌤️ Weather for Jakarta, Indonesia:
  🌡️ Temperature: 32°C (90°F)
  💧 Humidity: 75%
  💨 Wind: 12 km/h W
  ☁️ Condition: Partly cloudy

You: Save a note: buy groceries — milk, eggs, bread
🤔 Thinking...
Agent: 📝 Note saved: 'buy groceries' (ID: e5f6g7h8)

You: Show my dashboard
🤔 Thinking...
Agent: 📊 SYSTEM DASHBOARD
  🖥️ CPU: aarch64 ARM Cortex-A55
  💾 RAM: 2048 MB total, 890 MB used (43%) [████████░░]
  💿 Disk: 8192 MB total, 2048 MB used (25%) [███░░░░░░░]
  ⏱️ Uptime: 3d 12h 45m

You: quit
👋 Goodbye!
```

---

## 📁 Project Structure

```
stb-agent/
├── agent/
│   ├── __init__.py          # Module init
│   ├── config.py            # Configuration management
│   ├── llm.py               # LLM interface (llama.cpp)
│   ├── stb_agent.py         # Main agent logic
│   └── tools.py             # 36 built-in tools
├── scripts/
│   ├── setup-stb.sh         # Full STB setup script
│   ├── install-llamacpp.sh  # Build llama.cpp from source
│   └── download-model.sh    # Download AI models
├── config/
│   └── config.json          # Default configuration
├── data/                    # Auto-created (notes, alarms, devices)
├── models/                  # AI models (after download)
├── run.py                   # Entry point
├── requirements.txt         # Python dependencies
└── README.md
```

---

## 🔧 CLI Arguments

```bash
python3 run.py              # Start interactive chat
python3 run.py --info       # Show system info
python3 run.py --config     # Show current config
python3 run.py --reset      # Reset conversation history
```

### Chat Commands

| Command | Deskripsi |
|---------|-----------|
| `help` | Show available commands |
| `reset` | Reset conversation history |
| `save` | Save conversation to file |
| `load` | Load conversation from file |
| `config` | Show current config |
| `tools` | List all available tools |
| `info` | Show system info |
| `quit` | Exit agent |

---

## 🛠️ Customization

### Tambah Tool Baru

Buka `agent/tools.py` dan tambahin function dengan decorator `@tool`:

```python
@tool("my_new_tool", "Deskripsi tool. Args: param1 (str), param2 (int, default=0)")
def my_new_tool(param1: str, param2: int = 0) -> str:
    # Logic tool di sini
    result = do_something(param1, param2)
    return f"Result: {result}"
```

Tool otomatis ter-register dan langsung bisa dipake sama agent.

### Ganti Model

Edit `config/config.json`:

```json
{
  "model": {
    "name": "qwen2.5-0.5b",
    "path": "./models/qwen2.5-0.5b-instruct-q4_k_m.gguf",
    "n_ctx": 2048,
    "n_threads": 4,
    "temperature": 0.7
  }
}
```

### Konfigurasi untuk Hardware Berbeda

**2GB RAM (ZTE B866H, STB murah):**
```json
{
  "model": {
    "name": "qwen2.5-0.5b",
    "n_ctx": 1024,
    "n_threads": 2,
    "max_tokens": 256
  }
}
```

**4GB RAM (STB menengah):**
```json
{
  "model": {
    "name": "qwen2.5-1.5b",
    "n_ctx": 2048,
    "n_threads": 4,
    "max_tokens": 512
  }
}
```

**8GB+ RAM (RK3588, SBC powerful):**
```json
{
  "model": {
    "name": "phi3-mini",
    "n_ctx": 4096,
    "n_threads": 6,
    "n_gpu_layers": 10,
    "max_tokens": 1024
  }
}
```

---

## 📊 Smart Home Setup

### Tambah Device

```
You: Add my living room light as a smart light with IP 192.168.1.100
Agent: 🏠 Device added: 'living room light' (light) [ID: abc12345]
```

### Kontrol Device

```
You: Turn on the living room light
Agent: 💡 living room light turned ON

You: Toggle the bedroom light
Agent: 💡 bedroom light turned OFF
```

### Scenes

```
You: Turn on all lights
Agent: 💡 Scene 'all': 3 devices turned ON

You: Turn off everything
Agent: 🌙 Scene 'all': 3 devices turned OFF
```

---

## 📰 RSS Reader Setup

```bash
# Add feeds
You: Add BBC News RSS feed
Agent: ✅ Feed 'BBC News' added: http://feeds.bbci.co.uk/news/rss.xml

You: Add TechCrunch feed
Agent: ✅ Feed 'TechCrunch' added: https://techcrunch.com/feed/

# Read feeds
You: Read BBC News
Agent: 📰 Feed (5 items):
  📰 Breaking: Major Event Happens
     http://bbc.co.uk/news/...
     Description of the article...

You: List my feeds
Agent: Saved feeds:
  1. BBC News: http://feeds.bbci.co.uk/news/rss.xml
  2. TechCrunch: https://techcrunch.com/feed/
```

---

## ⚠️ Limitations

| Limitation | Keterangan |
|------------|------------|
| **RAM** | 2GB = model kecil (0.5B), response lambat (~1-5 t/d) |
| **Tool calling** | Model kecil = sering salah interpretasi tool call |
| **Offline** | Tanpa internet = no weather, web, RSS |
| **Voice Input** | Whisper terlalu berat untuk 2GB RAM |
| **RAG/Memory** | Embedding model butuh RAM ekstra (~500MB) |
| **GPU** | CPU-only inference (Mali GPU nggak support CUDA) |

---

## 🐛 Troubleshooting

### Model not found
```bash
# Pastikan model sudah didownload
ls -la models/
# Kalo belum:
./scripts/download-model.sh qwen2.5-0.5b
```

### llama-cli not found
```bash
# Rebuild llama.cpp
./scripts/install-llamacpp.sh
# Atau cek manual:
which llama-cli
```

### STB lambat / freeze
```bash
# Cek swap
free -m
# Kalo swap < 1GB, tambah:
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
```

### WiFi nggak jalan di Ubuntu
```bash
# Paksa load driver
sudo modprobe brcmfmac    # Broadcom
sudo modprobe rtl8xxxu     # Realtek
# Atau pake USB WiFi dongle
```

---

## 📄 License

MIT — Bebas dipake, dimodif, dan didistribusi.

---

## 🙏 Credits

- [llama.cpp](https://github.com/ggerganov/llama.cpp) — Inference engine
- [Qwen2.5](https://huggingface.co/Qwen) — AI model
- [Armbian](https://www.armbian.com/) — Linux for ARM
- [Piper TTS](https://github.com/rhasspy/piper) — Text-to-speech
