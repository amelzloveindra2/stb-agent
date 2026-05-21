"""
STB Agent — Tool Definitions (Full Feature Set)
Tools yang bisa dipake sama agent buat interaksi dengan sistem.
"""

import os
import json
import subprocess
import datetime
import platform
import threading
import time
import math
import hashlib
from typing import Any, Callable, Dict, List, Optional

# Data directory for notes, alarms, etc.
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
os.makedirs(DATA_DIR, exist_ok=True)

# Tool registry
TOOLS: Dict[str, Dict[str, Any]] = {}


def tool(name: str, description: str):
    """Decorator untuk register tool."""
    def decorator(func: Callable):
        import inspect
        sig = inspect.signature(func)
        parameters = {}
        for pname, param in sig.parameters.items():
            param_info = {
                "type": "string",
                "required": param.default == inspect.Parameter.empty,
            }
            if param.default != inspect.Parameter.empty:
                param_info["default"] = param.default
            parameters[pname] = param_info
        
        TOOLS[name] = {
            "name": name,
            "description": description,
            "function": func,
            "parameters": parameters,
        }
        return func
    return decorator


def get_tools_schema() -> str:
    """Return tools schema untuk system prompt."""
    schema = []
    for name, info in TOOLS.items():
        params = []
        for pname, pinfo in info["parameters"].items():
            req = " [required]" if pinfo["required"] else f" [default={pinfo.get('default', '')}]"
            params.append(f"  - {pname}: {pinfo['type']}{req}")
        
        schema.append(f"- {name}: {info['description']}\n" + "\n".join(params))
    
    return "\n\n".join(schema)


def call_tool(name: str, args: Dict[str, Any]) -> str:
    """Call a tool by name with arguments."""
    if name not in TOOLS:
        return f"Error: Tool '{name}' not found. Available: {', '.join(TOOLS.keys())}"
    
    try:
        result = TOOLS[name]["function"](**args)
        return str(result)
    except Exception as e:
        return f"Error calling {name}: {str(e)}"


# ============================================================
# 📁 File System Tools
# ============================================================

@tool("read_file", "Read the contents of a file. Args: path (str)")
def read_file(path: str) -> str:
    try:
        with open(path, "r", errors="replace") as f:
            content = f.read(10000)
        if len(content) == 10000:
            content += "\n... (truncated)"
        return content
    except FileNotFoundError:
        return f"Error: File '{path}' not found"
    except PermissionError:
        return f"Error: Permission denied for '{path}'"


@tool("write_file", "Write content to a file. Creates parent dirs. Args: path (str), content (str)")
def write_file(path: str, content: str) -> str:
    try:
        os.makedirs(os.path.dirname(path) if os.path.dirname(path) else ".", exist_ok=True)
        with open(path, "w") as f:
            f.write(content)
        return f"OK: Written {len(content)} bytes to {path}"
    except Exception as e:
        return f"Error: {str(e)}"


@tool("list_dir", "List files in a directory. Args: path (str, default='.')")
def list_dir(path: str = ".") -> str:
    try:
        entries = os.listdir(path)
        dirs = sorted([e for e in entries if os.path.isdir(os.path.join(path, e))])
        files = sorted([e for e in entries if os.path.isfile(os.path.join(path, e))])
        
        result = []
        for d in dirs:
            result.append(f"  📁 {d}/")
        for f in files:
            size = os.path.getsize(os.path.join(path, f))
            result.append(f"  📄 {f} ({size} bytes)")
        
        if not result:
            return f"Directory '{path}' is empty"
        return f"Contents of {path}:\n" + "\n".join(result)
    except FileNotFoundError:
        return f"Error: Directory '{path}' not found"
    except PermissionError:
        return f"Error: Permission denied for '{path}'"


@tool("run_command", "Run a shell command. Args: command (str). Returns stdout+stderr.")
def run_command(command: str) -> str:
    dangerous = ["rm -rf /", "mkfs", "dd if=", "> /dev/", ":(){ :|:& };:"]
    for d in dangerous:
        if d in command:
            return f"Error: Command blocked for safety: '{d}'"
    
    try:
        result = subprocess.run(
            command, shell=True, capture_output=True, text=True, timeout=30,
        )
        output = result.stdout
        if result.stderr:
            output += f"\n[stderr]\n{result.stderr}"
        if not output.strip():
            output = "(no output)"
        return output[:5000]
    except subprocess.TimeoutExpired:
        return "Error: Command timed out after 30 seconds"
    except Exception as e:
        return f"Error: {str(e)}"


@tool("search_file", "Search for files matching a pattern. Args: pattern (str), path (str, default='.')")
def search_file(pattern: str, path: str = ".") -> str:
    try:
        import glob
        full_pattern = os.path.join(path, "**", pattern)
        matches = glob.glob(full_pattern, recursive=True)[:20]
        if not matches:
            return f"No files matching '{pattern}' in {path}"
        return "\n".join(matches)
    except Exception as e:
        return f"Error: {str(e)}"


# ============================================================
# ⏰ Alarm & Reminder Tools
# ============================================================

ALARMS_FILE = os.path.join(DATA_DIR, "alarms.json")

def _load_alarms() -> List[Dict]:
    if os.path.exists(ALARMS_FILE):
        with open(ALARMS_FILE, "r") as f:
            return json.load(f)
    return []

def _save_alarms(alarms: List[Dict]):
    with open(ALARMS_FILE, "w") as f:
        json.dump(alarms, f, indent=2)

def _alarm_callback(alarm_id: str, message: str):
    """Called when alarm triggers."""
    print(f"\n\n⏰ ALARM [{alarm_id}]: {message}\n")
    # Try to use terminal bell
    print("\a", end="", flush=True)


@tool("set_alarm", "Set an alarm. Args: time_str (HH:MM format), message (str)")
def set_alarm(time_str: str, message: str = "Alarm!") -> str:
    try:
        now = datetime.datetime.now()
        hour, minute = map(int, time_str.split(":"))
        target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        
        if target <= now:
            target += datetime.timedelta(days=1)
        
        alarms = _load_alarms()
        alarm_id = hashlib.md5(f"{time_str}{message}".encode()).hexdigest()[:8]
        
        alarm_entry = {
            "id": alarm_id,
            "time": time_str,
            "message": message,
            "target": target.isoformat(),
            "active": True,
        }
        alarms.append(alarm_entry)
        _save_alarms(alarms)
        
        # Start timer
        delay = (target - now).total_seconds()
        timer = threading.Timer(delay, _alarm_callback, args=[alarm_id, message])
        timer.daemon = True
        timer.start()
        
        return f"⏰ Alarm set for {time_str}: {message} (ID: {alarm_id})"
    except ValueError:
        return "Error: Invalid time format. Use HH:MM (e.g., 14:30)"


@tool("list_alarms", "List all active alarms. No args.")
def list_alarms() -> str:
    alarms = _load_alarms()
    if not alarms:
        return "No alarms set."
    
    now = datetime.datetime.now()
    result = []
    for a in alarms:
        if a.get("active", True):
            target = datetime.datetime.fromisoformat(a["target"])
            if target > now:
                remaining = target - now
                hours = int(remaining.total_seconds() // 3600)
                mins = int((remaining.total_seconds() % 3600) // 60)
                result.append(f"  ⏰ [{a['id']}] {a['time']} — {a['message']} (in {hours}h {mins}m)")
    
    if not result:
        return "No active alarms."
    return "Active alarms:\n" + "\n".join(result)


@tool("cancel_alarm", "Cancel an alarm. Args: alarm_id (str)")
def cancel_alarm(alarm_id: str) -> str:
    alarms = _load_alarms()
    for a in alarms:
        if a["id"] == alarm_id:
            a["active"] = False
            _save_alarms(alarms)
            return f"✅ Alarm [{alarm_id}] cancelled: {a['message']}"
    return f"Error: Alarm '{alarm_id}' not found"


@tool("set_reminder", "Set a reminder in N minutes. Args: minutes (int), message (str)")
def set_reminder(minutes: int, message: str = "Reminder!") -> str:
    try:
        now = datetime.datetime.now()
        target = now + datetime.timedelta(minutes=int(minutes))
        time_str = target.strftime("%H:%M")
        return set_alarm(time_str, f"📌 Reminder: {message}")
    except (ValueError, TypeError):
        return "Error: Invalid minutes value"


# ============================================================
# 📝 Notes Tools
# ============================================================

NOTES_FILE = os.path.join(DATA_DIR, "notes.json")

def _load_notes() -> List[Dict]:
    if os.path.exists(NOTES_FILE):
        with open(NOTES_FILE, "r") as f:
            return json.load(f)
    return []

def _save_notes(notes: List[Dict]):
    with open(NOTES_FILE, "w") as f:
        json.dump(notes, f, indent=2)


@tool("save_note", "Save a note. Args: title (str), content (str), tags (str, optional, comma-separated)")
def save_note(title: str, content: str, tags: str = "") -> str:
    notes = _load_notes()
    note_id = hashlib.md5(f"{title}{time.time()}".encode()).hexdigest()[:8]
    
    note = {
        "id": note_id,
        "title": title,
        "content": content,
        "tags": [t.strip() for t in tags.split(",") if t.strip()] if tags else [],
        "created": datetime.datetime.now().isoformat(),
    }
    notes.append(note)
    _save_notes(notes)
    return f"📝 Note saved: '{title}' (ID: {note_id})"


@tool("read_note", "Read a note by ID or title. Args: query (str)")
def read_note(query: str) -> str:
    notes = _load_notes()
    for n in notes:
        if n["id"] == query or n["title"].lower() == query.lower():
            tags = f" [tags: {', '.join(n['tags'])}]" if n.get("tags") else ""
            return f"📝 {n['title']}{tags}\n\n{n['content']}\n\n(created: {n['created']})"
    return f"Error: Note '{query}' not found"


@tool("list_notes", "List all notes. Args: tag (str, optional, filter by tag)")
def list_notes(tag: str = "") -> str:
    notes = _load_notes()
    if not notes:
        return "No notes saved."
    
    if tag:
        notes = [n for n in notes if tag.lower() in [t.lower() for t in n.get("tags", [])]]
        if not notes:
            return f"No notes with tag '{tag}'"
    
    result = []
    for n in notes:
        tags = f" [{', '.join(n['tags'])}]" if n.get("tags") else ""
        result.append(f"  📝 [{n['id']}] {n['title']}{tags}")
    
    return f"Notes ({len(result)}):\n" + "\n".join(result)


@tool("delete_note", "Delete a note by ID. Args: note_id (str)")
def delete_note(note_id: str) -> str:
    notes = _load_notes()
    for i, n in enumerate(notes):
        if n["id"] == note_id:
            deleted = notes.pop(i)
            _save_notes(notes)
            return f"🗑️ Deleted note: '{deleted['title']}'"
    return f"Error: Note '{note_id}' not found"


@tool("search_notes", "Search notes by keyword. Args: keyword (str)")
def search_notes(keyword: str) -> str:
    notes = _load_notes()
    keyword_lower = keyword.lower()
    matches = []
    
    for n in notes:
        if (keyword_lower in n["title"].lower() or 
            keyword_lower in n["content"].lower() or
            keyword_lower in [t.lower() for t in n.get("tags", [])]):
            matches.append(n)
    
    if not matches:
        return f"No notes matching '{keyword}'"
    
    result = []
    for n in matches:
        result.append(f"  📝 [{n['id']}] {n['title']}")
    
    return f"Found {len(matches)} notes:\n" + "\n".join(result)


# ============================================================
# 🧮 Calculator Tools
# ============================================================

@tool("calculate", "Calculate a math expression. Args: expression (str, e.g. '2+2', 'sqrt(16)', 'sin(3.14)')")
def calculate(expression: str) -> str:
    # Safe math functions
    safe_dict = {
        "__builtins__": {},
        "abs": abs, "round": round, "min": min, "max": max,
        "sum": sum, "len": len, "int": int, "float": float,
        "pi": math.pi, "e": math.e, "tau": math.tau,
        "sqrt": math.sqrt, "cbrt": lambda x: x ** (1/3),
        "pow": pow, "log": math.log, "log2": math.log2, "log10": math.log10,
        "sin": math.sin, "cos": math.cos, "tan": math.tan,
        "asin": math.asin, "acos": math.acos, "atan": math.atan,
        "ceil": math.ceil, "floor": math.floor,
        "factorial": math.factorial, "gcd": math.gcd,
        "radians": math.radians, "degrees": math.degrees,
    }
    
    try:
        result = eval(expression, safe_dict)
        return f"🧮 {expression} = {result}"
    except Exception as e:
        return f"Error calculating '{expression}': {str(e)}"


@tool("convert_unit", "Convert between units. Args: value (str), from_unit (str), to_unit (str)")
def convert_unit(value: str, from_unit: str, to_unit: str) -> str:
    conversions = {
        # Length
        ("km", "m"): lambda x: x * 1000,
        ("m", "km"): lambda x: x / 1000,
        ("m", "cm"): lambda x: x * 100,
        ("cm", "m"): lambda x: x / 100,
        ("cm", "mm"): lambda x: x * 10,
        ("mm", "cm"): lambda x: x / 10,
        ("miles", "km"): lambda x: x * 1.60934,
        ("km", "miles"): lambda x: x / 1.60934,
        ("ft", "m"): lambda x: x * 0.3048,
        ("m", "ft"): lambda x: x / 0.3048,
        ("in", "cm"): lambda x: x * 2.54,
        ("cm", "in"): lambda x: x / 2.54,
        # Weight
        ("kg", "g"): lambda x: x * 1000,
        ("g", "kg"): lambda x: x / 1000,
        ("kg", "lbs"): lambda x: x * 2.20462,
        ("lbs", "kg"): lambda x: x / 2.20462,
        ("oz", "g"): lambda x: x * 28.3495,
        ("g", "oz"): lambda x: x / 28.3495,
        # Temperature
        ("c", "f"): lambda x: x * 9/5 + 32,
        ("f", "c"): lambda x: (x - 32) * 5/9,
        ("c", "k"): lambda x: x + 273.15,
        ("k", "c"): lambda x: x - 273.15,
        # Time
        ("hr", "min"): lambda x: x * 60,
        ("min", "hr"): lambda x: x / 60,
        ("min", "sec"): lambda x: x * 60,
        ("sec", "min"): lambda x: x / 60,
    }
    
    try:
        val = float(value)
        key = (from_unit.lower(), to_unit.lower())
        if key in conversions:
            result = conversions[key](val)
            return f"📐 {val} {from_unit} = {result:.4g} {to_unit}"
        else:
            return f"Error: Conversion '{from_unit}' → '{to_unit}' not supported"
    except ValueError:
        return f"Error: '{value}' is not a valid number"


# ============================================================
# 🌤️ Weather Tool (needs WiFi)
# ============================================================

@tool("get_weather", "Get weather for a city. Args: city (str). Needs WiFi.")
def get_weather(city: str) -> str:
    try:
        import urllib.request
        import urllib.parse
        
        url = f"https://wttr.in/{urllib.parse.quote(city)}?format=j1"
        req = urllib.request.Request(url, headers={"User-Agent": "STB-Agent/0.1"})
        
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())
        
        current = data["current_condition"][0]
        area = data["nearest_area"][0]
        
        result = []
        result.append(f"🌤️ Weather for {area['areaName'][0]['value']}, {area['country'][0]['value']}:")
        result.append(f"  🌡️ Temperature: {current['temp_C']}°C ({current['temp_F']}°F)")
        result.append(f"  🤔 Feels like: {current['FeelsLikeC']}°C")
        result.append(f"  💧 Humidity: {current['humidity']}%")
        result.append(f"  💨 Wind: {current['windspeedKmph']} km/h {current['winddir16Point']}")
        result.append(f"  ☁️ Condition: {current['weatherDesc'][0]['value']}")
        result.append(f"  👁️ Visibility: {current['visibility']} km")
        
        return "\n".join(result)
    except ImportError:
        return "Error: urllib not available"
    except Exception as e:
        return f"Error getting weather: {str(e)}\n(Make sure WiFi is connected)"


# ============================================================
# 📊 System Monitor Tools
# ============================================================

@tool("get_time", "Get current date and time. No args.")
def get_time() -> str:
    now = datetime.datetime.now()
    return now.strftime("%Y-%m-%d %H:%M:%S (%A)")


@tool("get_system_info", "Get detailed system info (RAM, CPU, disk, temp). No args.")
def get_system_info() -> str:
    info = []
    
    # CPU
    info.append(f"🖥️ CPU: {platform.machine()} {platform.processor() or 'N/A'}")
    info.append(f"   Platform: {platform.platform()}")
    
    # CPU Load
    try:
        load1, load5, load15 = os.getloadavg()
        info.append(f"   Load: {load1:.1f} (1m) {load5:.1f} (5m) {load15:.1f} (15m)")
    except:
        pass
    
    # RAM
    try:
        with open("/proc/meminfo", "r") as f:
            mem = f.read()
        for line in mem.split("\n"):
            if line.startswith("MemTotal"):
                total = int(line.split()[1]) // 1024
                info.append(f"\n💾 RAM Total: {total} MB")
            elif line.startswith("MemAvailable"):
                avail = int(line.split()[1]) // 1024
                used = total - avail
                pct = (used / total * 100) if total > 0 else 0
                bar = "█" * int(pct // 10) + "░" * (10 - int(pct // 10))
                info.append(f"   Used: {used} MB ({pct:.0f}%) [{bar}]")
                info.append(f"   Free: {avail} MB")
    except:
        info.append("💾 RAM: Unable to read")
    
    # Disk
    try:
        st = os.statvfs("/")
        total = (st.f_blocks * st.f_frsize) // (1024 * 1024)
        free = (st.f_bavail * st.f_frsize) // (1024 * 1024)
        used = total - free
        pct = (used / total * 100) if total > 0 else 0
        bar = "█" * int(pct // 10) + "░" * (10 - int(pct // 10))
        info.append(f"\n💿 Disk Total: {total} MB")
        info.append(f"   Used: {used} MB ({pct:.0f}%) [{bar}]")
        info.append(f"   Free: {free} MB")
    except:
        info.append("💿 Disk: Unable to read")
    
    # Temperature (if available)
    try:
        with open("/sys/class/thermal/thermal_zone0/temp", "r") as f:
            temp = int(f.read().strip()) / 1000
        info.append(f"\n🌡️ CPU Temp: {temp:.1f}°C")
    except:
        pass
    
    # Uptime
    try:
        with open("/proc/uptime", "r") as f:
            uptime_secs = float(f.read().split()[0])
        days = int(uptime_secs // 86400)
        hours = int((uptime_secs % 86400) // 3600)
        mins = int((uptime_secs % 3600) // 60)
        info.append(f"\n⏱️ Uptime: {days}d {hours}h {mins}m")
    except:
        pass
    
    return "\n".join(info)


@tool("dashboard", "Show a full system dashboard. No args.")
def dashboard() -> str:
    lines = []
    lines.append("╔══════════════════════════════════════╗")
    lines.append("║       📊 SYSTEM DASHBOARD           ║")
    lines.append("╚══════════════════════════════════════╝")
    lines.append("")
    lines.append(get_system_info())
    lines.append("")
    
    # Show notes count
    notes = _load_notes()
    lines.append(f"📝 Notes: {len(notes)} saved")
    
    # Show active alarms
    alarms = _load_alarms()
    active = [a for a in alarms if a.get("active", True)]
    lines.append(f"⏰ Alarms: {len(active)} active")
    
    return "\n".join(lines)


@tool("get_cpu_info", "Get detailed CPU info. No args.")
def get_cpu_info() -> str:
    try:
        with open("/proc/cpuinfo", "r") as f:
            cpuinfo = f.read()
        
        info = []
        for line in cpuinfo.split("\n"):
            if any(key in line for key in ["model name", "Hardware", "CPU part", "processor"]):
                info.append(f"  {line.strip()}")
        
        return "CPU Info:\n" + "\n".join(info[:10]) if info else "CPU info not available"
    except:
        return "Error: Cannot read CPU info"


@tool("get_processes", "List top processes by memory usage. Args: count (int, default=10)")
def get_processes(count: int = 10) -> str:
    try:
        result = subprocess.run(
            f"ps aux --sort=-%mem | head -{int(count) + 1}",
            shell=True, capture_output=True, text=True, timeout=5
        )
        return result.stdout
    except:
        return "Error: Cannot get process list"


# ============================================================
# 🔊 Voice Output (TTS) Tool
# ============================================================

@tool("speak", "Convert text to speech and play it. Args: text (str). Needs piper-tts installed.")
def speak(text: str) -> str:
    # Check if piper is available
    piper_path = subprocess.run(
        "which piper", shell=True, capture_output=True, text=True
    ).stdout.strip()
    
    if not piper_path:
        # Fallback: use espeak if available
        espeak_path = subprocess.run(
            "which espeak", shell=True, capture_output=True, text=True
        ).stdout.strip()
        
        if espeak_path:
            try:
                subprocess.run(
                    f'espeak "{text[:500]}"',
                    shell=True, timeout=30
                )
                return f"🔊 Spoken: {text[:100]}{'...' if len(text) > 100 else ''}"
            except:
                return "Error: espeak playback failed"
        
        return "Error: No TTS engine found. Install piper-tts or espeak:\n  sudo apt-get install espeak-ng"
    
    try:
        # Use piper to generate audio, then play with aplay/paplay
        wav_path = "/tmp/stb_agent_tts.wav"
        subprocess.run(
            f'echo "{text[:1000]}" | {piper_path} --output_file {wav_path}',
            shell=True, timeout=30
        )
        
        # Try to play the audio
        for player in ["paplay", "aplay", "mpv --no-video"]:
            player_path = subprocess.run(
                f"which {player.split()[0]}", shell=True, capture_output=True, text=True
            ).stdout.strip()
            if player_path:
                subprocess.run(f"{player} {wav_path}", shell=True, timeout=30)
                os.remove(wav_path)
                return f"🔊 Spoken: {text[:100]}{'...' if len(text) > 100 else ''}"
        
        return f"Audio generated at {wav_path} but no player found"
    except Exception as e:
        return f"Error with TTS: {str(e)}"


# ============================================================
# 🌐 Web Scraper Tool (needs WiFi)
# ============================================================

@tool("fetch_url", "Fetch content from a URL. Args: url (str), max_length (int, default=5000). Needs WiFi.")
def fetch_url(url: str, max_length: int = 5000) -> str:
    try:
        import urllib.request
        import re
        
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (STB-Agent/0.1)"
        })
        
        with urllib.request.urlopen(req, timeout=15) as resp:
            content = resp.read().decode("utf-8", errors="replace")
        
        # Strip HTML tags for readable text
        text = re.sub(r'<script[^>]*>.*?</script>', '', content, flags=re.DOTALL)
        text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL)
        text = re.sub(r'<[^>]+>', ' ', text)
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text[:max_length]
    except Exception as e:
        return f"Error fetching URL: {str(e)}\n(Make sure WiFi is connected)"


@tool("shorten_url", "Get a short description of a URL (title + meta). Args: url (str). Needs WiFi.")
def shorten_url(url: str) -> str:
    try:
        import urllib.request
        import re
        
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (STB-Agent/0.1)"
        })
        
        with urllib.request.urlopen(req, timeout=10) as resp:
            html = resp.read().decode("utf-8", errors="replace")
        
        # Extract title
        title_match = re.search(r'<title[^>]*>(.*?)</title>', html, re.DOTALL | re.IGNORECASE)
        title = title_match.group(1).strip() if title_match else "No title"
        
        # Extract meta description
        desc_match = re.search(r'<meta[^>]*name=["\']description["\'][^>]*content=["\'](.*?)["\']', 
                              html, re.IGNORECASE)
        if not desc_match:
            desc_match = re.search(r'<meta[^>]*content=["\'](.*?)["\'][^>]*name=["\']description["\']', 
                                  html, re.IGNORECASE)
        desc = desc_match.group(1).strip() if desc_match else "No description"
        
        return f"🌐 {title}\n\n{desc}"
    except Exception as e:
        return f"Error: {str(e)}"


# ============================================================
# 📰 RSS Reader Tool (needs WiFi)
# ============================================================

@tool("read_rss", "Read RSS/Atom feed. Args: url (str), max_items (int, default=5). Needs WiFi.")
def read_rss(url: str, max_items: int = 5) -> str:
    try:
        import urllib.request
        import re
        import xml.etree.ElementTree as ET
        
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (STB-Agent/0.1)"
        })
        
        with urllib.request.urlopen(req, timeout=15) as resp:
            xml_data = resp.read().decode("utf-8", errors="replace")
        
        root = ET.fromstring(xml_data)
        items = []
        
        # Handle both RSS and Atom
        # RSS format
        for item in root.findall(".//item")[:max_items]:
            title = item.findtext("title", "No title")
            link = item.findtext("link", "")
            desc = item.findtext("description", "")
            # Strip HTML from description
            desc = re.sub(r'<[^>]+>', '', desc)[:200]
            items.append(f"📰 {title}\n   {link}\n   {desc}\n")
        
        # Atom format
        if not items:
            ns = {"atom": "http://www.w3.org/2005/Atom"}
            for entry in root.findall(".//atom:entry", ns)[:max_items]:
                title = entry.findtext("atom:title", "No title", ns)
                link_el = entry.find("atom:link", ns)
                link = link_el.get("href", "") if link_el is not None else ""
                summary = entry.findtext("atom:summary", "", ns)
                summary = re.sub(r'<[^>]+>', '', summary)[:200]
                items.append(f"📰 {title}\n   {link}\n   {summary}\n")
        
        if not items:
            return "No items found in feed"
        
        return f"📰 Feed ({len(items)} items):\n\n" + "\n".join(items)
    except Exception as e:
        return f"Error reading RSS: {str(e)}\n(Make sure WiFi is connected)"


@tool("add_feed", "Add an RSS feed to favorites. Args: name (str), url (str)")
def add_feed(name: str, url: str) -> str:
    feeds_file = os.path.join(DATA_DIR, "feeds.json")
    feeds = []
    if os.path.exists(feeds_file):
        with open(feeds_file, "r") as f:
            feeds = json.load(f)
    
    feeds.append({"name": name, "url": url})
    
    with open(feeds_file, "w") as f:
        json.dump(feeds, f, indent=2)
    
    return f"✅ Feed '{name}' added: {url}"


@tool("list_feeds", "List saved RSS feeds. No args.")
def list_feeds() -> str:
    feeds_file = os.path.join(DATA_DIR, "feeds.json")
    if not os.path.exists(feeds_file):
        return "No feeds saved."
    
    with open(feeds_file, "r") as f:
        feeds = json.load(f)
    
    if not feeds:
        return "No feeds saved."
    
    result = []
    for i, feed in enumerate(feeds, 1):
        result.append(f"  {i}. {feed['name']}: {feed['url']}")
    
    return "Saved feeds:\n" + "\n".join(result)


# ============================================================
# 🎬 Media Controller Tools
# ============================================================

@tool("play_media", "Play a media file. Args: file_path (str)")
def play_media(file_path: str) -> str:
    if not os.path.exists(file_path):
        return f"Error: File '{file_path}' not found"
    
    # Try different players
    players = [
        ("mpv", f"mpv --no-video '{file_path}' &"),
        ("cvlc", f"cvlc '{file_path}' &"),
        ("aplay", f"aplay '{file_path}'"),
        ("xdg-open", f"xdg-open '{file_path}' &"),
    ]
    
    for player_cmd, run_cmd in players:
        player_path = subprocess.run(
            f"which {player_cmd}", shell=True, capture_output=True, text=True
        ).stdout.strip()
        
        if player_path:
            subprocess.Popen(run_cmd, shell=True)
            return f"▶️ Playing: {file_path} (using {player_cmd})"
    
    return "Error: No media player found. Install mpv:\n  sudo apt-get install mpv"


@tool("list_media", "List media files in a directory. Args: path (str, default='.'), media_type (str, default='all', options: audio/video/image)")
def list_media(path: str = ".", media_type: str = "all") -> str:
    audio_ext = {".mp3", ".wav", ".ogg", ".flac", ".aac", ".m4a", ".wma"}
    video_ext = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".flv"}
    image_ext = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"}
    
    ext_map = {
        "audio": audio_ext,
        "video": video_ext,
        "image": image_ext,
        "all": audio_ext | video_ext | image_ext,
    }
    
    extensions = ext_map.get(media_type, audio_ext | video_ext | image_ext)
    
    try:
        files = []
        for f in os.listdir(path):
            ext = os.path.splitext(f)[1].lower()
            if ext in extensions:
                full = os.path.join(path, f)
                size = os.path.getsize(full)
                files.append(f"  📄 {f} ({size // 1024} KB)")
        
        if not files:
            return f"No {media_type} files found in {path}"
        
        return f"Media in {path} ({len(files)} files):\n" + "\n".join(files)
    except Exception as e:
        return f"Error: {str(e)}"


@tool("set_volume", "Set system volume. Args: level (int, 0-100)")
def set_volume(level: int = 50) -> str:
    try:
        level = max(0, min(100, int(level)))
        # Try amixer (ALSA)
        result = subprocess.run(
            f"amixer set Master {level}%", shell=True, capture_output=True, text=True
        )
        if result.returncode == 0:
            return f"🔊 Volume set to {level}%"
        
        # Try pactl (PulseAudio)
        result = subprocess.run(
            f"pactl set-sink-volume @DEFAULT_SINK@ {level}%", 
            shell=True, capture_output=True, text=True
        )
        if result.returncode == 0:
            return f"🔊 Volume set to {level}%"
        
        return "Error: No volume control found (amixer/pactl)"
    except Exception as e:
        return f"Error: {str(e)}"


# ============================================================
# 🏠 Smart Home Hub Tools
# ============================================================

DEVICES_FILE = os.path.join(DATA_DIR, "devices.json")

def _load_devices() -> List[Dict]:
    if os.path.exists(DEVICES_FILE):
        with open(DEVICES_FILE, "r") as f:
            return json.load(f)
    return []

def _save_devices(devices: List[Dict]):
    with open(DEVICES_FILE, "w") as f:
        json.dump(devices, f, indent=2)


@tool("add_device", "Add a smart home device. Args: name (str), device_type (str, e.g. 'light','switch','sensor'), ip (str, optional)")
def add_device(name: str, device_type: str, ip: str = "") -> str:
    devices = _load_devices()
    device_id = hashlib.md5(f"{name}{time.time()}".encode()).hexdigest()[:8]
    
    device = {
        "id": device_id,
        "name": name,
        "type": device_type,
        "ip": ip,
        "state": "off",
        "added": datetime.datetime.now().isoformat(),
    }
    devices.append(device)
    _save_devices(devices)
    return f"🏠 Device added: '{name}' ({device_type}) [ID: {device_id}]"


@tool("control_device", "Control a smart device. Args: device_id (str), action (str, e.g. 'on','off','toggle','status')")
def control_device(device_id: str, action: str = "status") -> str:
    devices = _load_devices()
    
    for d in devices:
        if d["id"] == device_id:
            if action == "status":
                state = d.get("state", "unknown")
                return f"🏠 {d['name']} ({d['type']}): {state.upper()}"
            
            elif action in ("on", "off", "toggle"):
                if action == "toggle":
                    d["state"] = "off" if d.get("state") == "on" else "on"
                else:
                    d["state"] = action
                
                _save_devices(devices)
                
                # If device has IP, try to control via HTTP
                if d.get("ip"):
                    try:
                        import urllib.request
                        url = f"http://{d['ip']}/state?state={d['state']}"
                        urllib.request.urlopen(url, timeout=5)
                    except:
                        pass
                
                emoji = "💡" if d["type"] == "light" else "🔌"
                return f"{emoji} {d['name']} turned {d['state'].upper()}"
            
            else:
                return f"Error: Unknown action '{action}'. Use: on, off, toggle, status"
    
    return f"Error: Device '{device_id}' not found"


@tool("list_devices", "List all smart home devices. No args.")
def list_devices() -> str:
    devices = _load_devices()
    if not devices:
        return "No devices registered. Use 'add_device' to add one."
    
    result = []
    for d in devices:
        state = d.get("state", "unknown").upper()
        emoji = {"light": "💡", "switch": "🔌", "sensor": "📡", "camera": "📷"}.get(d["type"], "🏠")
        ip_info = f" ({d['ip']})" if d.get("ip") else ""
        result.append(f"  {emoji} [{d['id']}] {d['name']} — {state}{ip_info}")
    
    return f"🏠 Smart Home Devices ({len(devices)}):\n" + "\n".join(result)


@tool("remove_device", "Remove a smart device. Args: device_id (str)")
def remove_device(device_id: str) -> str:
    devices = _load_devices()
    for i, d in enumerate(devices):
        if d["id"] == device_id:
            removed = devices.pop(i)
            _save_devices(devices)
            return f"🗑️ Removed device: '{removed['name']}'"
    return f"Error: Device '{device_id}' not found"


@tool("scene", "Activate a scene (control multiple devices). Args: scene_name (str), state (str, 'on' or 'off')")
def scene(scene_name: str, state: str = "on") -> str:
    devices = _load_devices()
    
    # Simple scene: control all devices of a type or all devices
    controlled = 0
    for d in devices:
        if scene_name.lower() in ("all", "everything", "semua"):
            d["state"] = state
            controlled += 1
        elif scene_name.lower() in d["type"].lower():
            d["state"] = state
            controlled += 1
        elif scene_name.lower() in d["name"].lower():
            d["state"] = state
            controlled += 1
    
    if controlled > 0:
        _save_devices(devices)
        emoji = "💡" if state == "on" else "🌙"
        return f"{emoji} Scene '{scene_name}': {controlled} devices turned {state.upper()}"
    
    return f"No devices matched scene '{scene_name}'"
