# AI Command Assistant (`lai`) Setup & Usage Guide

An ultra-fast, local-friendly AI command assistant for Ubuntu/Linux shell environments. It translates natural language requests into executable shell commands.

By default, it utilizes **OpenCode Zen Free Models** remotely (with zero local resource usage, zero API keys required, and sub-second generation times) but can easily fall back to a local **Ollama** server.

---

## 📂 Package Contents
* `lai.py`: Core python logic communicating with APIs, processing proposed commands, and running execution loops.
* `lai.sh`: Location-agnostic wrapper script redirecting terminal commands to the python file.
* `setup.sh`: Installation script to configure executable permissions and shell aliases.

---

## ⚡ Quick Setup on a New System

1. **Move this folder** to any directory on the new system (e.g., `~/lai-assistant`).
2. Open a terminal in the folder and run the setup script:
   ```bash
   chmod +x setup.sh
   ./setup.sh
   ```
3. **Reload your shell** configuration:
   ```bash
   source ~/.bashrc  # (or source ~/.zshrc if you use Zsh)
   ```

---

## 🚀 How to Use

### 1. Single Command Mode
Request a command in quotes to generate it and run it immediately after confirmation:
```bash
lai "show disk usage"
```
It will propose the command `df -h` and prompt:
```text
Execute this command? [y/N]:
```

### 2. Interactive TUI Mode
Run `lai` without any arguments to enter a persistent interactive shell:
```bash
lai
```
This launches a CLI shell environment:
```text
🤖 AI Command Assistant (hy3-free via remote)
Type your request to generate and run a command, or 'exit' to quit.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

lai>
```

### 3. Agent Mode (Multi-Step Tasks)
For complex tasks that require multiple command executions, output observations, and decision-making steps, you can run `lai` in Agent Mode by using the `-a` or `--agent` flag:
```bash
lai -a "find the process running on port 8080 and kill it"
```
The agent will:
* Propose the first command and explain what it does.
* Prompt you for confirmation.
* Run the command, capture stdout/stderr, and format any JSON outputs.
* Feed the output back into the model to decide the next command.
* Stop once it detects the task is complete (outputs `DONE`).

If you do not want to run a proposed command, you can type **custom feedback** in the prompt (e.g., `"no, check port 9000 instead"`) to guide the agent dynamically.

---

## ⚙️ Advanced Configuration (Providers & Models)

You can toggle between remote cloud models (free) and local models (via Ollama) by configuring shell environment variables:

### 🌐 Option A: Remote Mode (Default)
Queries hosted free models on the OpenCode Zen gateway. No setup or keys needed.
* **Default Model:** `hy3-free` (Tencent Hy3)
* **Alternative Model:** `deepseek-v4-flash-free` (DeepSeek V4 Flash)

**Usage examples:**
```bash
# Query using DeepSeek V4 Flash instead
LAI_MODEL=deepseek-v4-flash-free lai "list files in home directory"
```

### 🏠 Option B: Local Mode (via Ollama)
If you want complete offline/air-gapped operation, you can configure it to query a local Ollama server:
* **Default Model:** `llama3.2:3b`

**Requirements:**
1. Install Ollama: `curl -fsSL https://ollama.com/install.sh | sh`
2. Start Ollama: `ollama serve`
3. Pull the model: `ollama pull llama3.2:3b`

**Usage examples:**
```bash
# Run using local Ollama model
LAI_PROVIDER=local lai "show uptime"
```

### 🔄 Permanent Configuration
To make a model or provider your permanent default, add the variables to your `~/.bashrc` (or `~/.zshrc`):
```bash
export LAI_PROVIDER="remote"
export LAI_MODEL="deepseek-v4-flash-free"
```
