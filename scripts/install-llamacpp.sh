#!/bin/bash
# ============================================================
# Install llama.cpp from source (ARM optimized)
# ============================================================

set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

echo -e "${CYAN}📦 Installing llama.cpp...${NC}"

INSTALL_DIR="${HOME}/.local"
BUILD_DIR="/tmp/llama-build"

# Check if already installed
if command -v llama-cli &> /dev/null; then
    echo -e "${GREEN}✅ llama.cpp already installed: $(which llama-cli)${NC}"
    exit 0
fi

# Clone or update
if [ -d "$BUILD_DIR/llama.cpp" ]; then
    echo -e "${YELLOW}📂 Updating existing clone...${NC}"
    cd "$BUILD_DIR/llama.cpp"
    git pull --quiet
else
    echo -e "${CYAN}📥 Cloning llama.cpp...${NC}"
    mkdir -p "$BUILD_DIR"
    cd "$BUILD_DIR"
    git clone --depth 1 https://github.com/ggerganov/llama.cpp.git
    cd llama.cpp
fi

# Build with ARM optimizations
echo -e "${CYAN}🔨 Building llama.cpp (this may take a while on STB)...${NC}"

# Detect number of CPU cores
CORES=$(nproc 2>/dev/null || echo 4)
echo -e "   Using ${CORES} CPU cores for build"

mkdir -p build
cd build

# Configure with ARM NEON support
cmake .. \
    -DCMAKE_BUILD_TYPE=Release \
    -DGGML_NATIVE=ON \
    -DLLAMA_NATIVE=ON \
    -DCMAKE_INSTALL_PREFIX="$INSTALL_DIR" \
    2>&1 | tail -5

# Build
cmake --build . --config Release -j${CORES} 2>&1 | tail -5

# Install
echo -e "${CYAN}📥 Installing to ${INSTALL_DIR}...${NC}"
cmake --install . 2>/dev/null || {
    # Manual install if cmake install fails
    mkdir -p "$INSTALL_DIR/bin"
    cp bin/llama-cli "$INSTALL_DIR/bin/" 2>/dev/null || true
    cp bin/llama-server "$INSTALL_DIR/bin/" 2>/dev/null || true
    cp bin/llama-quantize "$INSTALL_DIR/bin/" 2>/dev/null || true
}

# Make sure it's in PATH
if ! echo "$PATH" | grep -q "$INSTALL_DIR/bin"; then
    echo "export PATH=\"$INSTALL_DIR/bin:\$PATH\"" >> ~/.bashrc
    export PATH="$INSTALL_DIR/bin:$PATH"
fi

# Verify installation
if command -v llama-cli &> /dev/null; then
    echo -e "\n${GREEN}✅ llama.cpp installed successfully!${NC}"
    echo -e "   Binary: $(which llama-cli)"
else
    echo -e "\n${YELLOW}⚠️  llama.cpp built but not in PATH.${NC}"
    echo -e "   Binary should be at: $INSTALL_DIR/bin/llama-cli"
    echo -e "   You may need to add: export PATH=\"$INSTALL_DIR/bin:\$PATH\""
fi

# Cleanup
echo -e "${CYAN}🧹 Cleaning up build files...${NC}"
rm -rf "$BUILD_DIR"

echo -e "${GREEN}✅ Done!${NC}"
