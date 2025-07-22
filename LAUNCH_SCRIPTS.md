# Jarvis Launch Scripts

Two scripts have been created to manage your Jarvis Home Assistant system with intelligent component selection:

## 🚀 master_launch.sh
The main launcher that starts Jarvis components in separate sessions with selective component control.

### Quick Start
```bash
# Minimal setup (no Bluetooth/display required) - RECOMMENDED
./master_launch.sh --no-listener --no-visual

# Full setup (requires Bluetooth device connected)
pactl list cards | grep -E "(Name:|device.description)"  # Find your card first
./master_launch.sh --card-name "bluez_card.00_11_22_33_44_55"
```

### Components Available
- **jarvis-brain**: Main server (ecosystem/brain.py) - ✅ Always works
- **jarvis-listener**: Bluetooth audio client (ecosystem/listener_client.py) - ⚠️ Requires Bluetooth device
- **jarvis-telegram**: Telegram bot interface (ecosystem/telegram_client.py) - ✅ Always works
- **jarvis-visual**: Visual interface (ecosystem/visual_client.py) at 1920x1080 - ⚠️ Requires display

### Full Options
```bash
./master_launch.sh [OPTIONS]

OPTIONS:
    --port PORT          Brain server port (default: 8001)
    --client-name NAME   Client identifier (default: main-client)  
    --card-name CARD     Bluetooth card name (required for listener)
    --visual-size WxH    Visual client size (default: 1920x1080)
    --user-id ID         Telegram user ID (optional)
    --use-screen         Use screen instead of tmux
    --brain-only         Launch only brain server
    --no-listener        Skip listener client (useful if no Bluetooth)
    --no-telegram        Skip telegram client
    --no-visual          Skip visual client (useful if no display)
    --cleanup-only       Only cleanup existing sessions
    --status             Show status of running sessions
    --help              Show help
```

### Examples
```bash
# Brain and Telegram only (no Bluetooth/display needed) - MOST COMMON
./master_launch.sh --no-listener --no-visual

# Just brain server (minimal setup)
./master_launch.sh --brain-only

# Full launch (requires Bluetooth device connected)
./master_launch.sh --card-name "bluez_card.00_11_22_33_44_55"

# Custom size and port with selective components
./master_launch.sh --visual-size 1366x768 --port 8002 --no-listener

# With Telegram user ID, skip visual
./master_launch.sh --card-name "your_card" --user-id 123456789 --no-visual

# Use screen instead of tmux
./master_launch.sh --no-listener --no-visual --use-screen

# Check status only
./master_launch.sh --status

# Stop all sessions
./master_launch.sh --cleanup-only
```

## 🎮 jarvis_control.sh
Quick management commands for running sessions.

### Commands
```bash
./jarvis_control.sh COMMAND

COMMANDS:
    status      Show status of all sessions
    stop        Stop all sessions  
    restart     Stop and restart (needs card name)
    attach      Interactive session selector
    brain       Attach to brain session
    visual      Attach to visual session  
    listener    Attach to listener session
    telegram    Attach to telegram session
    logs        Show recent logs (tmux only)
```

### Examples
```bash
# Check what's running
./jarvis_control.sh status

# Stop everything
./jarvis_control.sh stop

# Restart with new settings
./jarvis_control.sh restart --no-listener --no-visual

# Attach to specific session
./jarvis_control.sh brain
./jarvis_control.sh telegram

# Interactive session selector
./jarvis_control.sh attach
```

## 🔧 Configuration

### Component Requirements

**Brain Server (Always Available)**
- No additional setup required
- Runs on port 8001 by default

**Telegram Client (Always Available)**
- Bot token should be in `classes/conf.conf` under `[API_KEYS] telegram-api`
- Optional: Get your Telegram user ID from @userinfobot for security

**Listener Client (Bluetooth Required)**
- Requires Bluetooth audio device connected
- Find your card name: `pactl list cards | grep -E "(Name:|device.description)"`
- Card name format: `bluez_card.XX_XX_XX_XX_XX_XX`
- Use `--no-listener` to skip if no Bluetooth

**Visual Client (Display Required)**
- Requires X11/Wayland display (won't work over SSH without X forwarding)
- Default size: 1920x1080
- Use `--visual-size WxH` to change size
- Use `--no-visual` to skip if running headless

## 🖥️ Session Management

### With Tmux (Default)
```bash
# List sessions
tmux list-sessions

# Attach to session
tmux attach-session -t jarvis-brain

# Kill specific session  
tmux kill-session -t jarvis-brain

# Kill all sessions
tmux kill-server
```

### With Screen (--use-screen flag)
```bash
# List sessions
screen -list

# Attach to session
screen -r jarvis-brain

# Kill session
screen -S jarvis-brain -X quit
```

## 🚨 Troubleshooting

### Common Issues
1. **"Please set your Bluetooth card name"**
   - Solution: Use `--no-listener` to skip Bluetooth component
   - Or find card name: `pactl list cards | grep -E "(Name:|device.description)"`

2. **"tmux not found"**
   - Install tmux: `sudo apt install tmux`
   - Or use: `--use-screen`

3. **Brain server won't start (port in use)**
   - Check existing process: `lsof -i :8001`
   - Kill existing: Kill the PID shown, or use `--cleanup-only`
   - Use different port: `--port 8002`

4. **Visual client fails (display issues)**
   - Solution: Use `--no-visual` to skip visual component
   - For SSH: Enable X forwarding or run headless
   - Local display: Check if X11/Wayland is running

5. **Listener client fails (Bluetooth)**
   - Solution: Use `--no-listener` to skip audio component
   - Check device connection: `pactl list cards`
   - Ensure device is paired and connected

### Logs and Debugging
- Use `./jarvis_control.sh logs` to see recent output (tmux only)
- Attach to individual sessions to see live logs
- Check `ecosystem/` directory for component-specific issues

## 💡 Tips

1. **Edit Default Values**: Modify the configuration variables at the top of `master_launch.sh` to avoid typing arguments every time.

2. **Quick Aliases**: Add these to your `.bashrc`:
   ```bash
   # Full setup (if you have Bluetooth + display)
   alias jarvis-start="./master_launch.sh --card-name 'your_card_here'"
   
   # Minimal setup (brain + telegram only) - RECOMMENDED
   alias jarvis-minimal="./master_launch.sh --no-listener --no-visual"
   
   # Control commands
   alias jarvis-stop="./jarvis_control.sh stop"
   alias jarvis-status="./jarvis_control.sh status"
   ```

3. **Environment-Specific Setups**:
   ```bash
   # Headless server (no display)
   ./master_launch.sh --no-visual --card-name "your_card"
   
   # SSH/Remote (no Bluetooth or display) - MOST COMMON
   ./master_launch.sh --no-listener --no-visual
   
   # Development (brain only)
   ./master_launch.sh --brain-only
   ```

4. **Auto-start**: Add to crontab for system startup:
   ```bash
   # Full setup
   @reboot cd /home/cnrdxn/projects/house-butler && ./master_launch.sh --card-name "your_card"
   
   # Headless setup (RECOMMENDED for servers)
   @reboot cd /home/cnrdxn/projects/house-butler && ./master_launch.sh --no-listener --no-visual
   ```

5. **Monitor Health**: Use `./jarvis_control.sh status` regularly to ensure all components are running.

## 🎯 Workflow Examples

**Minimal Setup (Brain + Telegram only) - RECOMMENDED:**
```bash
# Start core components
./master_launch.sh --no-listener --no-visual

# Check what's running
./jarvis_control.sh status

# Stop when done
./jarvis_control.sh stop
```

**Full Setup (with Bluetooth + Display):**
```bash
# Start everything
./master_launch.sh --card-name "bluez_card.XX_XX_XX_XX_XX_XX"

# Check status
./jarvis_control.sh status

# View logs
./jarvis_control.sh brain

# Stop everything
./jarvis_control.sh stop
```

**Development Workflow:**
```bash
# Just brain for testing
./master_launch.sh --brain-only

# Add telegram when needed
./jarvis_control.sh stop
./master_launch.sh --no-listener --no-visual
```

**Environment-Aware Launch:**
- **Full desktop**: All components
- **Headless server**: `--no-visual`  
- **SSH/Remote**: `--no-listener --no-visual` ← **Most Common**
- **Development**: `--brain-only`

This system automatically adapts to your environment and available hardware, replacing manual screen session management with intelligent component selection. **For most use cases, start with `--no-listener --no-visual` which provides brain + telegram functionality without hardware dependencies.**