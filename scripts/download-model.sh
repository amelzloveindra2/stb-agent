#!/bin/bash
# ============================================================
# STB Agent — Model Downloader
# Download AI models yang cocok buat STB (2GB RAM)
# ============================================================
#
# Usage:
#   ./scripts/download-model.sh                    # Show menu
#   ./scripts/download-model.sh qwen2.5-0.5b      # Download specific model
#   ./scripts/download-model.sh list               # List available models
# ============================================================

set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
RED='\033[0;31m'
NC='\033[0m'

MODELS_DIR="./models"
mkdir -p "$MODELS_DIR"

# Model registry
declare -A MODELS
declare -A MODEL_URLS
declare -A MODEL_SIZES
declare -A MODEL_REQ_RAM

# Qwen2.5 series
MODELS[qwen2.5-0.5b]="Qwen2.5-0.5B (Recommended for 2GB RAM)"
MODEL_URLS[qwen2.5-0.5b]="https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf"
MODEL_SIZES[qwen2.5-0.5b]="~400MB"
MODEL_REQ_RAM[qwen2.5-0.5b]="~1GB"

MODELS[qwen2.5-1.5b]="Qwen2.5-1.5B (Better quality, needs more RAM)"
MODEL_URLS[qwen2.5-1.5b]="https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf"
MODEL_SIZES[qwen2.5-1.5b]="~1GB"
MODEL_REQ_RAM[qwen2.5-1.5b]="~2GB"

# SmolLM series (ultra-light)
MODELS[smolm-135m]="SmolLM-135M (Ultra-light, fast)"
MODEL_URLS[smolm-135m]="https://huggingface.co/HuggingFaceTB/SmolLM-135M-Instruct-GGUF/resolve/main/smollm-135m-instruct-q4_k_m.gguf"
MODEL_SIZES[smolm-135m]="~100MB"
MODEL_REQ_RAM[smolm-135m]="~500MB"

# TinyLlama
MODELS[tinyllama-1.1b]="TinyLlama-1.1B (Good balance)"
MODEL_URLS[tinyllama-1.1b]="https://huggingface.co/TheBloke/TinyLlama-1.1B-1T-Forward/GGUF/resolve/main/tinyllama-1.1b-1t-forward-q4_k_m.gguf"
MODEL_SIZES[tinyllama-1.1b]="~700MB"
MODEL_REQ_RAM[tinyllama-1.1b]="~1.5GB"

# Phi-3 Mini (if 4GB+ RAM)
MODELS[phi3-mini]="Phi-3 Mini 3.8B (Best quality, needs 4GB+ RAM)"
MODEL_URLS[phi3-mini]="https://huggingface.co/microsoft/Phi-3-mini-4k-instruct-gguf/resolve/main/Phi-3-mini-4k-instruct-q4_k_m.gguf"
MODEL_SIZES[phi3-mini]="~2.5GB"
MODEL_REQ_RAM[phi3-mini]="~4GB"


show_menu() {
    echo -e "${CYAN}"
    echo "╔══════════════════════════════════════════════╗"
    echo "║  📦 Model Downloader for STB Agent          ║"
    echo "╚══════════════════════════════════════════════╝"
    echo -e "${NC}"
    
    echo -e "${GREEN}Available models:${NC}\n"
    
    for key in "${!MODELS[@]}"; do
        echo -e "  ${CYAN}${key}${NC}"
        echo -e "    ${MODELS[$key]}"
        echo -e "    Size: ${MODEL_SIZES[$key]} | RAM needed: ${MODEL_REQ_RAM[$key]}"
        echo
    done
    
    echo -e "${YELLOW}Usage: ./scripts/download-model.sh <model_name>${NC}"
    echo -e "${YELLOW}       ./scripts/download-model.sh list${NC}"
    echo
    echo -e "${GREEN}Recommended for ZTE B866H (2GB RAM):${NC}"
    echo -e "  ${CYAN}./scripts/download-model.sh qwen2.5-0.5b${NC}"
    echo
}


download_model() {
    local model_key="$1"
    
    if [ -z "${MODEL_URLS[$model_key]}" ]; then
        echo -e "${RED}❌ Unknown model: ${model_key}${NC}"
        echo -e "Run './scripts/download-model.sh' to see available models."
        exit 1
    fi
    
    local url="${MODEL_URLS[$model_key]}"
    local filename=$(basename "$url")
    local dest="$MODELS_DIR/$filename"
    
    # Check if already downloaded
    if [ -f "$dest" ]; then
        echo -e "${GREEN}✅ Model already exists: ${dest}${NC}"
        echo -e "   Delete it first if you want to re-download."
        exit 0
    fi
    
    echo -e "${CYAN}📥 Downloading: ${MODELS[$model_key]}${NC}"
    echo -e "   URL: ${url}"
    echo -e "   Destination: ${dest}"
    echo -e "   Size: ${MODEL_SIZES[$model_key]}"
    echo
    
    # Download with progress
    if command -v wget &> /dev/null; then
        wget --progress=bar:force -O "$dest" "$url"
    elif command -v curl &> /dev/null; then
        curl -L --progress-bar -o "$dest" "$url"
    else
        echo -e "${RED}❌ Neither wget nor curl found. Install one:${NC}"
        echo -e "   sudo apt-get install wget"
        exit 1
    fi
    
    # Verify download
    if [ -f "$dest" ] && [ -s "$dest" ]; then
        echo -e "\n${GREEN}✅ Download complete!${NC}"
        echo -e "   File: ${dest}"
        echo -e "   Size: $(du -h "$dest" | cut -f1)"
        echo
        echo -e "${CYAN}To use this model:${NC}"
        echo -e "   Edit config/config.json and set:"
        echo -e "   \"path\": \"./models/${filename}\""
        echo
    else
        echo -e "${RED}❌ Download failed or file is empty${NC}"
        rm -f "$dest"
        exit 1
    fi
}


# Main
case "${1:-}" in
    ""|help|--help|-h)
        show_menu
        ;;
    list)
        show_menu
        ;;
    *)
        download_model "$1"
        ;;
esac
