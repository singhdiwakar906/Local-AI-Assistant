#!/usr/bin/env bash

# Colors
RED="\033[0;31m"
GREEN="\033[0;32m"
BLUE="\033[0;34m"
YELLOW="\033[1;33m"
NC="\033[0m"

echo -e "${BLUE}🤖 Setting up AI Command Assistant (lai)...${NC}"

# Check if python3 is installed
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ python3 is not installed on this system.${NC}"
    echo -e "Please install python3 before running the setup."
    exit 1
fi

# Check for clipboard utility on Linux
if [ "$(uname)" = "Linux" ]; then
    if ! command -v xclip &> /dev/null && ! command -v xsel &> /dev/null; then
        echo -e "${YELLOW}⚠️ Note: Neither 'xclip' nor 'xsel' is installed.${NC}"
        echo -e "Install one of them for clipboard integration (e.g., sudo apt install xclip)"
    fi
fi

# Get the absolute path of the current directory
INSTALL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Make files executable
echo -e "${BLUE}Making scripts executable...${NC}"
chmod +x "${INSTALL_DIR}/lai.py"
chmod +x "${INSTALL_DIR}/lai.sh"

# Prompt for Provider configuration
echo -e "\n${BLUE}Configure Provider for this device:${NC}"
echo -e "1) Remote OpenCode Zen API (Default, free, no local setup required)"
echo -e "2) Local Ollama (Requires Ollama running locally)"
read -p "Select provider [1-2] (default 1): " provider_choice

if [ "$provider_choice" = "2" ]; then
    PROVIDER_VAL="local"
    read -p "Enter local Ollama model name (default llama3.2:3b): " model_val
    if [ -z "$model_val" ]; then
        model_val="llama3.2:3b"
    fi
else
    PROVIDER_VAL="remote"
    model_val="hy3-free"
fi

# Add alias and exports to shell config files
ALIAS_LINE="alias lai='${INSTALL_DIR}/lai.sh'"
ENV_PROVIDER="export LAI_PROVIDER='${PROVIDER_VAL}'"
ENV_MODEL="export LAI_MODEL='${model_val}'"

setup_config_file() {
    local config_file="$1"
    if [ -f "$config_file" ]; then
        echo -e "${BLUE}Configuring ${config_file}...${NC}"
        
        # Clean up any existing config to avoid duplication
        grep -v "alias lai=" "$config_file" | grep -v "export LAI_PROVIDER=" | grep -v "export LAI_MODEL=" | grep -v "# AI Command Assistant" > "${config_file}.tmp"
        
        # Append updated config
        echo "" >> "${config_file}.tmp"
        echo "# AI Command Assistant" >> "${config_file}.tmp"
        echo "$ENV_PROVIDER" >> "${config_file}.tmp"
        echo "$ENV_MODEL" >> "${config_file}.tmp"
        echo "$ALIAS_LINE" >> "${config_file}.tmp"
        
        mv "${config_file}.tmp" "$config_file"
        echo -e "${GREEN}✓ Successfully configured ${config_file}${NC}"
        return 0
    fi
    return 1
}

configured_any=false

# Setup .bashrc
if setup_config_file "${HOME}/.bashrc"; then
    configured_any=true
fi

# Setup .zshrc
if setup_config_file "${HOME}/.zshrc"; then
    configured_any=true
fi

if [ "$configured_any" = true ]; then
    echo -e "\n${GREEN}🎉 Setup completed successfully!${NC}"
    echo -e "${YELLOW}Please reload your shell to apply changes:${NC}"
    echo -e "  source ~/.bashrc   # (or source ~/.zshrc if using zsh)"
else
    echo -e "\n${RED}❌ Could not find .bashrc or .zshrc in your home directory.${NC}"
    echo -e "You can manually add these lines to your shell configuration:"
    echo -e "  ${ENV_PROVIDER}"
    echo -e "  ${ENV_MODEL}"
    echo -e "  ${ALIAS_LINE}"
fi
