#!/usr/bin/env python3
import sys
import json
import urllib.request
import urllib.error
import subprocess
import os
import threading
import time

# Colors
RED = "\033[1;31m"      # Bold Red
GREEN = "\033[1;32m"    # Bold Green
BLUE = "\033[1;36m"     # Bold Cyan (extremely bright and visible)
YELLOW = "\033[1;33m"   # Bold Yellow
WHITE = "\033[1;37m"    # Bold White
NC = "\033[0m"


def spinner_animation(stop_event, base_message=None):
    spinner_chars = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
    idx = 0
    start_time = time.time()
    while not stop_event.is_set():
        elapsed = time.time() - start_time
        if base_message:
            message = base_message
        else:
            if elapsed < 0.4:
                message = "Understanding..."
            elif elapsed < 0.9:
                message = "Searching..."
            else:
                message = "Building command..."
                
        sys.stdout.write(f"\r{GREEN}{spinner_chars[idx]} {message}{NC}")
        sys.stdout.flush()
        idx = (idx + 1) % len(spinner_chars)
        time.sleep(0.08)
    sys.stdout.write("\r" + " " * 50 + "\r")
    sys.stdout.flush()

def print_header():
    print(f"\n{GREEN}╭{'─' * 68}╮{NC}")
    print(f"{GREEN}│{NC}  🤖 {GREEN}LAI{NC}                                              {BLUE}v0.1.0-alpha{NC}  {GREEN}│{NC}")
    print(f"{GREEN}╰{'─' * 68}╯{NC}\n")

def print_proposed_command(cmd):
    bar = "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    print(f"\n{GREEN}{bar}{NC}\n")
    print(f"  {BLUE}💡 Suggested Command{NC}\n")
    print(f"  {cmd}\n")
    print(f"{GREEN}{bar}{NC}\n")

def get_single_key():
    import sys
    import tty
    import termios
    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setraw(sys.stdin.fileno())
        ch = sys.stdin.read(1)
        if ord(ch) == 3: # Ctrl+C
            raise KeyboardInterrupt
        if ord(ch) == 27:
            return "esc"
        if ord(ch) in (10, 13):
            return "enter"
        return ch.lower()
    finally:
        termios.tcsetattr(fd, fd, old_settings)

def copy_to_clipboard(text):
    try:
        if platform.system() == "Darwin":
            process = subprocess.Popen(['pbcopy'], stdin=subprocess.PIPE)
            process.communicate(text.encode('utf-8'))
            return True
        else:
            for cmd in [['xclip', '-selection', 'clipboard'], ['xsel', '--clipboard', '--input']]:
                try:
                    process = subprocess.Popen(cmd, stdin=subprocess.PIPE)
                    process.communicate(text.encode('utf-8'))
                    return True
                except FileNotFoundError:
                    continue
    except Exception:
        pass
    return False

def query_explanation(cmd):
    prompt_content = f"You are a helpful shell command assistant. Briefly explain what the following command does in 1-2 sentences: {cmd}"
    if PROVIDER == "remote":
        payload = {
            "model": MODEL_NAME,
            "messages": [
                {"role": "system", "content": "You are a helpful terminal assistant. Keep your explanation extremely concise (1-2 sentences)."},
                {"role": "user", "content": prompt_content}
            ]
        }
        req = urllib.request.Request(
            REMOTE_URL, 
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "User-Agent": "curl/8.5.0"}
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as response:
                res_body = response.read().decode("utf-8")
                res_json = json.loads(res_body)
                return res_json["choices"][0]["message"]["content"].strip()
        except Exception as e:
            return f"Error fetching explanation: {e}"
    else:
        payload = {
            "model": MODEL_NAME,
            "prompt": f"You are a helpful terminal assistant. Keep your explanation extremely concise (1-2 sentences).\n\nExplain: {cmd}",
            "stream": False,
            "options": {"temperature": 0.3}
        }
        req = urllib.request.Request(
            OLLAMA_URL, 
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(req, timeout=45) as response:
                res_body = response.read().decode("utf-8")
                res_json = json.loads(res_body)
                return res_json.get("response", "").strip()
        except Exception as e:
            return f"Error fetching explanation: {e}"

def clear_lines(n):
    for _ in range(n):
        sys.stdout.write("\033[F\033[K")
    sys.stdout.flush()

def explain_command(cmd):
    stop_event = threading.Event()
    spinner_thread = threading.Thread(target=spinner_animation, args=(stop_event, "Generating explanation..."))
    spinner_thread.daemon = True
    spinner_thread.start()
    try:
        explanation = query_explanation(cmd)
    finally:
        stop_event.set()
        spinner_thread.join()
    print()
    print(f"{BLUE}💡 {explanation}{NC}")
    print()

def print_bordered_card(title, content, color=GREEN):
    header_text = f"Result ({title})" if title else "Result"
    header_base = f"┌── {header_text} "
    remaining_dashes = max(0, 60 - len(header_base))
    header = f"{header_base}{'─' * remaining_dashes}"
    
    print(f"{color}{header}{NC}")
    
    content_stripped = content.strip("\r\n")
    lines = content_stripped.splitlines()
    if not lines:
        lines = [""]
    for line in lines:
        print(f"{color}│{NC} {line}")
        
    footer = "─" * 60
    print(f"{color}└{footer}{NC}")




import platform

# Provider configuration: "remote" (OpenCode Zen Free API) or "local" (Ollama)
PROVIDER = os.environ.get("LAI_PROVIDER", "remote")
MODEL_NAME = os.environ.get("LAI_MODEL", "hy3-free" if PROVIDER == "remote" else "llama3.2:3b")

OLLAMA_URL = "http://localhost:11434/api/generate"
REMOTE_URL = "https://opencode.ai/zen/v1/chat/completions"

# Dynamically detect system OS to tailor commands (macOS vs Ubuntu/Linux vs Windows)
OS_SYSTEM = platform.system()
OS_NAME = "Ubuntu Linux"
if OS_SYSTEM == "Darwin":
    OS_NAME = "macOS"
elif OS_SYSTEM == "Windows":
    OS_NAME = "Windows"

def get_system_context():
    # 1. OS details
    os_detail = OS_NAME
    if OS_SYSTEM == "Linux" and os.path.exists("/etc/os-release"):
        try:
            with open("/etc/os-release", "r") as f:
                for line in f:
                    if line.startswith("PRETTY_NAME="):
                        os_detail = line.split("=")[1].strip().strip('"')
                        break
        except Exception:
            pass

    # 2. Current working directory
    pwd = os.getcwd()

    # 3. Active shell
    shell = os.environ.get("SHELL", "unknown shell")

    # 4. Files in current directory
    try:
        entries = os.listdir(".")
        files = []
        dirs = []
        for entry in entries:
            # Skip common hidden files/dirs except .git to save token space
            if entry.startswith(".") and entry != ".git":
                continue
            if os.path.isdir(entry):
                dirs.append(entry + "/")
            else:
                files.append(entry)
        
        # Sort for clean presentation
        dirs.sort()
        files.sort()
        
        total_items = len(dirs) + len(files)
        limit = 40
        items_to_show = (dirs + files)[:limit]
        files_str = ", ".join(items_to_show)
        if total_items > limit:
            files_str += f" ... (and {total_items - limit} more items)"
        if not files_str:
            files_str = "[empty directory]"
    except Exception as e:
        files_str = f"Error reading directory: {e}"

    context = f"""[System Environment Context]
- Operating System: {os_detail}
- Current Shell: {shell}
- Current Directory (PWD): {pwd}
- Files/directories in PWD: {files_str}"""
    return context

def get_single_command_system_prompt():
    context = get_system_context()
    return f"""You are a terminal command assistant for {OS_NAME}.
Translate the user's request into a single executable shell command.
Do NOT explain anything. Do NOT use markdown. Do NOT wrap in backticks.
Output ONLY the executable command itself.

{context}

Use the actual files, directories, shell, and OS details from the context above to make your command precise and correct. Avoid generic placeholder filenames like 'file.txt' or 'your_file.csv' if there are matching files in the directory.

Examples:
User: show current disk usage
Command: df -h

User: find files larger than 100MB in current directory
Command: find . -type f -size +100M
"""

def get_agent_system_prompt():
    context = get_system_context()
    return f"""You are a terminal agent assistant for {OS_NAME}.
Your goal is to accomplish the user's high-level task step-by-step by generating shell commands.

{context}

Use the actual files, directories, shell, and OS details from the context above to make your commands precise and correct.

After each command runs, you will receive its output. Use this output to decide the next command.
If the task is fully complete, output 'DONE' instead of a command.

Provide your response in a JSON object with the following keys:
1. "command": The next executable command (or "DONE" if the task is complete).
2. "explanation": A brief description of what this command will do, or a concluding summary if you are DONE.

Do NOT output anything outside the JSON block. Output ONLY valid JSON.
"""

def clean_command(cmd):
    # Strip any leading/trailing whitespace
    cmd = cmd.strip()
    # Strip markdown backticks if the model returned them
    if cmd.startswith("```"):
        lines = cmd.splitlines()
        # Remove first line if it starts with ``` (e.g. ```bash)
        if lines[0].startswith("```"):
            lines = lines[1:]
        # Remove last line if it's ```
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        cmd = "\n".join(lines).strip()
    if cmd.startswith("`") and cmd.endswith("`"):
        cmd = cmd[1:-1].strip()
    # Strip common leading shell indicators like '$ ' or '# '
    if cmd.startswith("$ "):
        cmd = cmd[2:].strip()
    elif cmd.startswith("# "):
        cmd = cmd[2:].strip()
    return cmd

def query_remote(user_prompt):
    payload = {
        "model": MODEL_NAME,
        "messages": [
            {"role": "system", "content": get_single_command_system_prompt()},
            {"role": "user", "content": f"User: {user_prompt}\nCommand:"}
        ]
    }
    
    req = urllib.request.Request(
        REMOTE_URL, 
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "User-Agent": "curl/8.5.0"
        }
    )
    
    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            res_body = response.read().decode("utf-8")
            res_json = json.loads(res_body)
            raw_response = res_json["choices"][0]["message"]["content"]
            return clean_command(raw_response)
    except urllib.error.URLError as e:
        print(f"{RED}❌ Error communicating with OpenCode Zen API: {e.reason}{NC}")
        print("Please verify your internet connection.")
        sys.exit(1)
    except Exception as e:
        print(f"{RED}❌ Unexpected remote error: {e}{NC}")
        sys.exit(1)

def query_ollama(user_prompt):
    prompt_content = f"{get_single_command_system_prompt()}\nUser: {user_prompt}\nCommand:"
    payload = {
        "model": MODEL_NAME,
        "prompt": prompt_content,
        "stream": False,
        "options": {
            "temperature": 0.0
        }
    }
    
    req = urllib.request.Request(
        OLLAMA_URL, 
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    
    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            res_body = response.read().decode("utf-8")
            res_json = json.loads(res_body)
            raw_response = res_json.get("response", "")
            return clean_command(raw_response)
    except urllib.error.URLError as e:
        print(f"{RED}❌ Error communicating with Ollama: {e.reason}{NC}")
        print("Please ensure Ollama is running: /home/diwakar-singh/ollama/bin/ollama serve")
        sys.exit(1)
    except Exception as e:
        print(f"{RED}❌ Unexpected local error: {e}{NC}")
        sys.exit(1)

def query_model(user_prompt):
    if PROVIDER == "remote":
        return query_remote(user_prompt)
    else:
        return query_ollama(user_prompt)

def query_remote_messages(messages):
    payload = {
        "model": MODEL_NAME,
        "messages": messages
    }
    
    req = urllib.request.Request(
        REMOTE_URL, 
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "User-Agent": "curl/8.5.0"
        }
    )
    
    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            res_body = response.read().decode("utf-8")
            res_json = json.loads(res_body)
            raw_response = res_json["choices"][0]["message"]["content"]
            
            # Clean possible markdown wrapping of JSON
            content = raw_response.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            content = content.strip()
            
            return json.loads(content)
    except urllib.error.URLError as e:
        print(f"{RED}❌ Error communicating with OpenCode Zen API: {e.reason}{NC}")
        print("Please verify your internet connection.")
        sys.exit(1)
    except Exception as e:
        print(f"{RED}❌ Unexpected remote error: {e}{NC}")
        sys.exit(1)

def query_ollama_messages(messages):
    # Use Ollama chat API for message list
    ollama_chat_url = "http://localhost:11434/api/chat"
    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": 0.0
        }
    }
    
    req = urllib.request.Request(
        ollama_chat_url, 
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    
    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            res_body = response.read().decode("utf-8")
            res_json = json.loads(res_body)
            raw_response = res_json["message"]["content"]
            
            # Clean possible markdown wrapping of JSON
            content = raw_response.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            content = content.strip()
            
            return json.loads(content)
    except urllib.error.URLError as e:
        print(f"{RED}❌ Error communicating with Ollama chat API: {e.reason}{NC}")
        print("Please ensure Ollama is running.")
        sys.exit(1)
    except Exception as e:
        print(f"{RED}❌ Unexpected local error: {e}{NC}")
        sys.exit(1)

def query_messages(messages):
    if PROVIDER == "remote":
        return query_remote_messages(messages)
    else:
        return query_ollama_messages(messages)
def run_agent_flow(task_prompt):
    print(f"\n{GREEN}🤖 Agent task: {NC}{task_prompt}\n")
    
    messages = [
        {"role": "system", "content": get_agent_system_prompt()},
        {"role": "user", "content": f"Task: {task_prompt}"}
    ]
    
    step = 1
    while True:
        stop_event = threading.Event()
        spinner_thread = threading.Thread(target=spinner_animation, args=(stop_event, f"🤖 Step {step} - Thinking..."))
        spinner_thread.daemon = True
        spinner_thread.start()
        
        try:
            response = query_messages(messages)
        finally:
            stop_event.set()
            spinner_thread.join()
        
        if not response:
            print(f"{RED}❌ Agent failed to generate next step.{NC}")
            break
            
        command = response.get("command")
        explanation = response.get("explanation")
        
        print(f"🤖 Step {step}\n")
        print(f"{BLUE}💡 {explanation}{NC}\n")
        
        if command == "DONE":
            print(f"🎉 {GREEN}Task Completed Successfully!{NC}\n")
            break
            
        print(f"🤖 {command}\n")
        
        try:
            choice = input(f" {GREEN}↵ Run{NC}    {RED}q Cancel{NC}    Or type instruction: ").strip()
            if choice.lower() in ("q", "cancel", "exit", "n", "no"):
                print(f"\n{BLUE}Agent cancelled by user.{NC}")
                break
            elif choice == "" or choice.lower() in ("y", "yes"):
                start_time = time.time()
                
                # Check if command is likely interactive
                interactive_keywords = ["sudo", "nano", "vim", "vi", "top", "htop", "apt", "ssh", "systemctl", "journalctl", "watch"]
                is_interactive = any(kw in command for kw in interactive_keywords)
                
                actual_cmd, shell_path = prepare_command_and_shell(command)
                if is_interactive:
                    subprocess.run(actual_cmd, shell=True, executable=shell_path)
                    elapsed_ms = int((time.time() - start_time) * 1000)
                    print(f"\n{GREEN}✔ Success • {elapsed_ms} ms  by  {WHITE}v0.1.0-alpha{NC}\n")
                    output = "(command completed, interactive)"
                else:
                    result = subprocess.run(actual_cmd, shell=True, capture_output=True, text=True, executable=shell_path)
                    elapsed_ms = int((time.time() - start_time) * 1000)
                    output = ""
                    if result.stdout:
                        output += result.stdout
                    if result.stderr:
                        output += result.stderr
                    if not output:
                        output = "(command completed with no output)"
                    
                    if result.returncode == 0:
                        print(f"\n{GREEN}✔ Success • {elapsed_ms} ms  by  {WHITE}v0.1.0-alpha{NC}\n")
                        stdout_stripped = output.strip()
                        if "\n" in stdout_stripped:
                            print(f"{GREEN}Result ={NC}")
                            try:
                                # Check if the output is JSON
                                parsed = json.loads(stdout_stripped)
                                print(json.dumps(parsed, indent=2))
                            except json.JSONDecodeError:
                                print(output, end="")
                                if not output.endswith("\n"):
                                    print()
                        else:
                            print(f"{GREEN}Result ={NC} {stdout_stripped}")
                    else:
                        print(f"\n{RED}❌ Failed • {elapsed_ms} ms  by  {WHITE}v0.1.0-alpha{NC} (Exit Code {result.returncode})\n")
                        stdout_stripped = output.strip()
                        if "\n" in stdout_stripped:
                            print(f"{RED}Error ={NC}")
                            print(output, end="")
                            if not output.endswith("\n"):
                                print()
                        else:
                            print(f"{RED}Error ={NC} {stdout_stripped}")
                    print()
                            
                # Feed back to the model
                messages.append({"role": "assistant", "content": json.dumps(response)})
                messages.append({"role": "user", "content": f"Command output:\n{output}"})
            else:
                # Custom feedback
                print(f"\n{BLUE}Sending custom instruction to agent: {NC}\"{choice}\"\n")
                messages.append({"role": "assistant", "content": json.dumps(response)})
                messages.append({"role": "user", "content": f"User instruction: {choice}"})
        except (KeyboardInterrupt, EOFError):
            print(f"\n{BLUE}Agent cancelled by user.{NC}")
            break
        step += 1


def prepare_command_and_shell(cmd):
    shell_path = os.environ.get("SHELL", "/bin/bash")
    actual_cmd = cmd
    if "history" in cmd:
        if "bash" in shell_path:
            actual_cmd = f"HISTFILE={os.path.expanduser('~/.bash_history')}; set -o history; {cmd}"
        elif "zsh" in shell_path:
            actual_cmd = f"HISTFILE={os.path.expanduser('~/.zsh_history')}; set -o history; {cmd}"
    return actual_cmd, shell_path


def execute_command(cmd):
    try:
        # Check if the command contains sudo and if sudo is cached/interactive
        is_sudo_interactive = False
        if "sudo" in cmd:
            shell_path = os.environ.get("SHELL", "/bin/bash")
            cache_check = subprocess.run("sudo -n true 2>/dev/null", shell=True, executable=shell_path)
            if cache_check.returncode != 0:
                is_sudo_interactive = True
                
        # Print result prefix emoji before the result starts
        prefix = "🔑 " if is_sudo_interactive else "✅ "
        sys.stdout.write(prefix)
        sys.stdout.flush()
        
        actual_cmd, shell_path = prepare_command_and_shell(cmd)
        
        # Run command directly in the terminal (inherits stdin, stdout, stderr)
        result = subprocess.run(actual_cmd, shell=True, executable=shell_path)
        
        if result.returncode == 1:
            search_keywords = ["lsof", "grep", "ss", "netstat", "find", "locate", "pgrep", "awk"]
            if any(kw in cmd for kw in search_keywords):
                if is_sudo_interactive:
                    print(f"\n✅ {YELLOW}No results found.{NC}")
                else:
                    print(f"{YELLOW}No results found.{NC}")
        elif result.returncode != 0:
            if is_sudo_interactive:
                print(f"\n{RED}Command failed with exit code {result.returncode}.{NC}")
            else:
                print(f"{RED}Command failed with exit code {result.returncode}.{NC}")
        print()
    except KeyboardInterrupt:
        print(f"\n{RED}⚠️ Interrupted{NC}\n")


def run_prompt_flow(user_prompt):
    stop_event = threading.Event()
    spinner_thread = threading.Thread(target=spinner_animation, args=(stop_event, None))
    spinner_thread.daemon = True
    spinner_thread.start()
    
    try:
        cmd = query_model(user_prompt)
    finally:
        stop_event.set()
        spinner_thread.join()
    
    if not cmd:
        print(f"{RED}❌ Could not generate a valid command.{NC}")
        return
        
    cmd_stripped = cmd.strip()
    if cmd_stripped.startswith("echo ") or cmd_stripped.startswith("echo\t"):
        text = cmd_stripped[4:].strip()
        if (text.startswith('"') and text.endswith('"')) or (text.startswith("'") and text.endswith("'")):
            text = text[1:-1]
        print(f"{text}\n")
        return
        
    explanation_lines = 0
    print()
    print(f"🤖 {cmd}")
    print()
    print(f" {GREEN}↵ Run{NC}    {YELLOW}i Explain{NC}    {RED}q Cancel{NC}")
    
    while True:
        try:
            key = get_single_key()
            if key == "enter":
                clear_lines(4 + explanation_lines)
                print()
                print(f"🤖 {cmd}")
                print()
                execute_command(cmd)
                break
            elif key == "i":
                clear_lines(4 + explanation_lines)
                explain_command(cmd)
                explanation_lines = 3
                print(f"🤖 {cmd}")
                print()
                print(f" {GREEN}↵ Run{NC}    {YELLOW}i Explain{NC}    {RED}q Cancel{NC}")
            elif key in ("esc", "q"):
                clear_lines(4 + explanation_lines)
                print()
                print(f"🤖 {cmd}")
                print()
                print(f"{RED}❌ Cancelled.{NC}")
                print()
                break
        except KeyboardInterrupt:
            clear_lines(4 + explanation_lines)
            print()
            print(f"🤖 {cmd}")
            print()
            print(f"{RED}❌ Cancelled.{NC}")
            print()
            break


def interactive_loop():
    print("Type your request to generate and run a command, or 'exit' to quit.")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    while True:
        try:
            prompt = input(f"\n🤖 ").strip()
            if not prompt:
                continue
            if prompt.lower() in ("exit", "quit", "q"):
                print("Goodbye!")
                break
            run_prompt_flow(prompt)
        except (KeyboardInterrupt, EOFError):
            print("\nGoodbye!")
            break

def main():
    if len(sys.argv) > 1:
        args = sys.argv[1:]
        if args[0] in ("-a", "--agent"):
            if len(args) > 1:
                task_prompt = " ".join(args[1:])
                run_agent_flow(task_prompt)
            else:
                print(f"{RED}❌ Please specify a task for the agent. Example: lai -a \"kill process on port 8080\"{NC}")
        else:
            # Single command execution mode
            user_prompt = " ".join(args)
            run_prompt_flow(user_prompt)
    else:
        # Interactive shell mode
        interactive_loop()


if __name__ == "__main__":
    main()
