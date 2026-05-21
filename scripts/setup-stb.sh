#!/bin/bash
# ============================================================
# STB Agent — Setup Script for Ubuntu/Armbian STB
# ============================================================
# Jalankan di STB setelah install Ubuntu/Armbian:
#   sudo chmod +x scripts/setup-stb.sh
#   sudo ./scripts/setup-stb.sh
# ============================================================

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

echo -e "${CYAN}"
echo "╔══════════════════════════════════════════════╗"
echo "║  🤖 STB Agent Setup Script                 ║"
echo "║  Setting up offline AI on your STB          ║"
echo "╚══════════════════════════════════════════════╝"
echo -e "${NC}"

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    echo -e "${RED}❌ Please run as root (sudo ./scripts/setup-stb.sh)${NC}"
    exit 1
fi

# Detect architecture
ARCH=$(uname -m)
echo -e "${CYAN}📋 Detected architecture: ${ARCH}${NC}"

if [[ "$ARCH" != "aarch64" && "$ARCH" != "armv7l" ]]; then
    echo -e "${YELLOW}⚠️  Warning: This script is optimized for ARM. Detected: ${ARCH}${NC}"
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Step 1: Update system
echo -e "\n${GREEN}Step 1/6: Updating system...${NC}"
apt-get update -qq
apt-get upgrade -y -qq

# Step 2: Install dependencies
echo -e "\n${GREEN}Step 2/6: Installing dependencies...${NC}"
apt-get install -y -qq \
    build-essential \
    cmake \
    git \
    python3 \
    python3-pip \
    python3-venv \
    curl \
    wget \
    htop \
    jq

echo -e "${GREEN}✅ Dependencies installed${NC}"

# Step 3: Install llama.cpp
echo -e "\n${GREEN}Step 3/6: Installing llama.cpp...${NC}"
chmod +x scripts/install-llamacpp.sh
./scripts/install-llamacpp.sh

echo -e "${GREEN}✅ llama.cpp installed${NC}"

# Step 4: Setup Python venv
echo -e "\n${GREEN}Step 4/6: Setting up Python environment...${NC}"
cd "$(dirname "$0")/.."
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip -q
pip install -r requirements.txt -q

echo -e "${GREEN}✅ Python environment ready${NC}"

# Step 5: Create models directory
echo -e "\n${GREEN}Step 5/6: Creating models directory...${NC}"
mkdir -p models
echo -e "${GREEN}✅ Models directory created${NC}"

# Step 6: Configure swap (important for 2GB RAM devices)
echo -e "\n${GREEN}Step 6/6: Configuring swap...${NC}"

# Check current swap
CURRENT_SWAP=$(free -m | awk '/Swap/{print $2}')
if [ "$CURRENT_SWAP" -lt 1024 ]; then
    echo -e "${YELLOW}⚠️  Current swap: ${CURRENT_SWAP}MB — increasing to 2GB...${NC}"
    
    # Create 2GB swap file
    fallocate -l 2G /swapfile 2>/dev/null || dd if=/dev/zero of=/swapfile bs=1M count=2048
    chmod 600 /swapfile
    mkswap /swapfile -q
    swapon /swapfile
    
    # Make persistent
    if ! grep -q "/swapfile" /etc/fstab; then
        echo "/swapfile none swap sw 0 0" >> /etc/fstab
    fi
    
    echo -e "${GREEN}✅ Swap configured (2GB)${NC}"
else
    echo -e "${GREEN}✅ Swap already configured (${CURRENT_SWAP}MB)${NC}"
fi

# Done!
echo -e "\n${CYAN}"
echo "╔══════════════════════════════════════════════╗"
echo "║  ✅ Setup Complete!                         ║"
echo "║                                              ║"
echo "║  Next steps:                                 ║"
echo "║  1. Download a model:                        ║"
echo "║     ./scripts/download-model.sh qwen2.5-0.5b ║"
echo "║                                              ║"
echo "║  2. Run the agent:                           ║"
echo "║     source venv/bin/activate                 ║"
echo "║     python3 run.py                           ║"
echo "╚══════════════════════════════════════════════╝"
echo -e "${NC}"
