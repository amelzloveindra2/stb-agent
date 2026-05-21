"""
STB Agent — LLM Interface
Wrapper untuk llama.cpp via subprocess (ringan, nggak butuh binding).
"""

import os
import json
import subprocess
import shutil
from typing import Optional, Generator

# Path ke llama.cpp binaries
LLAMACPP_BIN = shutil.which("llama-cli") or shutil.which("llama.cpp") or "./llama.cpp/build/bin/llama-cli"
LLAMACPP_SERVER = shutil.which("llama-server") or "./llama.cpp/build/bin/llama-server"


class LLMInterface:
    """Interface ke llama.cpp buat inference."""
    
    def __init__(self, model_path: str, n_ctx: int = 2048, n_threads: int = 4,
                 n_gpu_layers: int = 0, temperature: float = 0.7,
                 top_p: float = 0.9, max_tokens: int = 512):
        self.model_path = model_path
        self.n_ctx = n_ctx
        self.n_threads = n_threads
        self.n_gpu_layers = n_gpu_layers
        self.temperature = temperature
        self.top_p = top_p
        self.max_tokens = max_tokens
        self._server_process = None
        self._server_url = None
    
    def _check_model(self) -> bool:
        """Check apakah model file ada."""
        if not os.path.exists(self.model_path):
            print(f"❌ Model not found: {self.model_path}")
            print(f"   Run: ./scripts/download-model.sh")
            return False
        return True
    
    def _find_binary(self) -> Optional[str]:
        """Find llama-cli binary."""
        candidates = [
            "llama-cli",
            "./llama.cpp/build/bin/llama-cli",
            "/usr/local/bin/llama-cli",
            os.path.expanduser("~/.local/bin/llama-cli"),
        ]
        for c in candidates:
            if os.path.isfile(c) and os.access(c, os.X_OK):
                return c
        return None
    
    def generate(self, prompt: str, system_prompt: str = "") -> str:
        """Generate response dari model."""
        if not self._check_model():
            return "Error: Model not found. Please download a model first."
        
        binary = self._find_binary()
        if not binary:
            return "Error: llama-cli not found. Run: ./scripts/install-llamacpp.sh"
        
        # Build full prompt
        full_prompt = ""
        if system_prompt:
            full_prompt = f"<|system|>\n{system_prompt}\n<|user|>\n"
        full_prompt += prompt
        full_prompt += "\n<|assistant|>\n"
        
        cmd = [
            binary,
            "-m", self.model_path,
            "-c", str(self.n_ctx),
            "-t", str(self.n_threads),
            "--temp", str(self.temperature),
            "--top-p", str(self.top_p),
            "-n", str(self.max_tokens),
            "--no-display-prompt",
            "-p", full_prompt,
            "--log-disable",
        ]
        
        if self.n_gpu_layers > 0:
            cmd.extend(["-ngl", str(self.n_gpu_layers)])
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120,
            )
            
            if result.returncode != 0:
                return f"Error: {result.stderr[:500]}"
            
            return result.stdout.strip()
        except subprocess.TimeoutExpired:
            return "Error: Generation timed out (120s)"
        except FileNotFoundError:
            return f"Error: Binary not found at {binary}"
        except Exception as e:
            return f"Error: {str(e)}"
    
    def generate_stream(self, prompt: str, system_prompt: str = "") -> Generator[str, None, None]:
        """Generate response dengan streaming output."""
        if not self._check_model():
            yield "Error: Model not found."
            return
        
        binary = self._find_binary()
        if not binary:
            yield "Error: llama-cli not found."
            return
        
        full_prompt = ""
        if system_prompt:
            full_prompt = f"<|system|>\n{system_prompt}\n<|user|>\n"
        full_prompt += prompt
        full_prompt += "\n<|assistant|>\n"
        
        cmd = [
            binary,
            "-m", self.model_path,
            "-c", str(self.n_ctx),
            "-t", str(self.n_threads),
            "--temp", str(self.temperature),
            "--top-p", str(self.top_p),
            "-n", str(self.max_tokens),
            "--no-display-prompt",
            "-p", full_prompt,
            "--log-disable",
        ]
        
        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            
            for line in proc.stdout:
                yield line
            
            proc.wait()
        except Exception as e:
            yield f"\nError: {str(e)}"
    
    def start_server(self, port: int = 8080) -> bool:
        """Start llama.cpp server (opsional, buat mode batch)."""
        binary = LLAMACPP_SERVER
        if not os.path.isfile(binary):
            print(f"⚠️  llama-server not found at {binary}")
            return False
        
        cmd = [
            binary,
            "-m", self.model_path,
            "-c", str(self.n_ctx),
            "-t", str(self.n_threads),
            "--host", "127.0.0.1",
            "--port", str(port),
        ]
        
        self._server_process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        self._server_url = f"http://127.0.0.1:{port}"
        print(f"✅ Server started at {self._server_url}")
        return True
    
    def stop_server(self):
        """Stop llama.cpp server."""
        if self._server_process:
            self._server_process.terminate()
            self._server_process.wait()
            self._server_process = None
            print("✅ Server stopped")
