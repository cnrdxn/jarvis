#!/bin/bash

# Jarvis Master Launch Script
# Launches all components of the Jarvis Home Assistant system

set -e

# Configuration variables - Edit these for your setup
BRAIN_PORT=8001
CLIENT_NAME="main-client"
CARD_NAME="bluez_card.XX_XX_XX_XX_XX_XX"  # Replace with your Bluetooth device
VISUAL_WIDTH=1920
VISUAL_HEIGHT=1080
USER_ID=""  # Optional: Add your Telegram user ID here
USE_TMUX=true  # Set to false to use screen instead

# Component enablement flags
ENABLE_BRAIN=true
ENABLE_LISTENER=true
ENABLE_TELEGRAM=true
ENABLE_VISUAL=true

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Helper functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

log_step() {
    echo -e "${BLUE}[STEP]${NC} $1"
}

# Function to check if a process is running in tmux/screen
check_session() {
    local session_name=$1
    if [ "$USE_TMUX" = true ]; then
        tmux has-session -t "$session_name" 2>/dev/null
    else
        screen -list | grep -q "$session_name"
    fi
}

# Function to comprehensively terminate all Jarvis components
cleanup_sessions() {
    log_step "Performing comprehensive Jarvis cleanup..."
    
    # Step 1: Kill tmux/screen sessions gracefully
    log_info "Step 1: Terminating sessions..."
    local sessions=("jarvis-brain" "jarvis-listener" "jarvis-telegram" "jarvis-visual")
    local found_sessions=false
    
    for session in "${sessions[@]}"; do
        if check_session "$session"; then
            log_info "  Stopping session: $session"
            if [ "$USE_TMUX" = true ]; then
                tmux kill-session -t "$session" 2>/dev/null || true
            else
                screen -S "$session" -X quit 2>/dev/null || true
            fi
            found_sessions=true
        fi
    done
    
    if [ "$found_sessions" = true ]; then
        sleep 3
    else
        log_info "  No active sessions found"
    fi
    
    # Step 2: Kill processes by name (graceful SIGTERM)
    log_info "Step 2: Terminating processes by name..."
    local ecosystem_processes
    ecosystem_processes=$(ps aux | grep -E "ecosystem\.(brain|telegram_client|listener_client|manual_input)" | grep -v grep | awk '{print $2}' || true)
    
    if [ -n "$ecosystem_processes" ]; then
        log_info "  Found ecosystem processes: $(echo $ecosystem_processes | tr '\n' ' ')"
        for pid in $ecosystem_processes; do
            log_info "  Terminating PID $pid (SIGTERM)"
            kill -TERM "$pid" 2>/dev/null || true
        done
        sleep 3
    else
        log_info "  No ecosystem processes found"
    fi
    
    # Step 3: Kill any remaining processes on port 8001
    log_info "Step 3: Checking port 8001..."
    local port_pids
    port_pids=$(lsof -ti:8001 2>/dev/null || true)
    
    if [ -n "$port_pids" ]; then
        log_warn "  Found processes on port 8001: $(echo $port_pids | tr '\n' ' ')"
        for pid in $port_pids; do
            log_info "  Terminating port process PID $pid (SIGTERM)"
            kill -TERM "$pid" 2>/dev/null || true
        done
        sleep 2
    else
        log_info "  Port 8001 is free"
    fi
    
    # Step 4: Force kill any stubborn processes (SIGKILL)
    log_info "Step 4: Force killing any remaining processes..."
    ecosystem_processes=$(ps aux | grep -E "ecosystem\.(brain|telegram_client|listener_client|manual_input)" | grep -v grep | awk '{print $2}' || true)
    port_pids=$(lsof -ti:8001 2>/dev/null || true)
    
    local remaining_pids="$ecosystem_processes $port_pids"
    remaining_pids=$(echo $remaining_pids | tr ' ' '\n' | sort -u | tr '\n' ' ')
    
    if [ -n "$remaining_pids" ] && [ "$remaining_pids" != " " ]; then
        log_warn "  Force killing stubborn processes: $remaining_pids"
        for pid in $remaining_pids; do
            if [ -n "$pid" ]; then
                log_info "  Force killing PID $pid (SIGKILL)"
                kill -KILL "$pid" 2>/dev/null || true
            fi
        done
        sleep 1
    else
        log_info "  No remaining processes to force kill"
    fi
    
    # Step 5: Final verification
    log_info "Step 5: Verification..."
    local final_sessions=false
    for session in "${sessions[@]}"; do
        if check_session "$session"; then
            final_sessions=true
            break
        fi
    done
    
    local final_ecosystem
    final_ecosystem=$(ps aux | grep -E "ecosystem\.(brain|telegram_client|listener_client|manual_input)" | grep -v grep | awk '{print $2}' || true)
    
    local final_port
    final_port=$(lsof -ti:8001 2>/dev/null || true)
    
    if [ "$final_sessions" = false ] && [ -z "$final_ecosystem" ] && [ -z "$final_port" ]; then
        log_info "✓ All Jarvis components successfully terminated"
        log_info "✓ All sessions cleaned up"
        log_info "✓ Port 8001 is free"
    else
        log_warn "⚠ Some components may still be running (will attempt restart anyway):"
        [ "$final_sessions" = true ] && log_warn "  Some sessions still active"
        [ -n "$final_ecosystem" ] && log_warn "  Active processes: $final_ecosystem"
        [ -n "$final_port" ] && log_warn "  Port 8001 processes: $final_port"
    fi
}

# Function to start a component
start_component() {
    local session_name=$1
    local command=$2
    local description=$3
    
    log_step "Starting $description..."
    
    if [ "$USE_TMUX" = true ]; then
        tmux new-session -d -s "$session_name" "$command"
        if tmux has-session -t "$session_name" 2>/dev/null; then
            log_info "✓ $description started in tmux session: $session_name"
        else
            log_error "✗ Failed to start $description"
            return 1
        fi
    else
        screen -dmS "$session_name" bash -c "$command"
        if screen -list | grep -q "$session_name"; then
            log_info "✓ $description started in screen session: $session_name"
        else
            log_error "✗ Failed to start $description"
            return 1
        fi
    fi
}

# Function to show usage
show_usage() {
    cat << EOF
Jarvis Master Launch Script

Usage: $0 [OPTIONS]

OPTIONS:
    --port PORT          Brain server port (default: 8001)
    --client-name NAME   Client identifier (default: main-client)  
    --card-name CARD     Bluetooth card name (required for listener)
    --visual-size WxH    Visual client size (default: 1920x1080)
    --user-id ID         Telegram user ID (optional)
    --use-screen         Use screen instead of tmux
    --brain-only         Launch only brain server
    --no-listener        Skip listener client
    --no-telegram        Skip telegram client
    --no-visual          Skip visual client
    --cleanup-only       Only cleanup existing sessions
    --status             Show status of running sessions
    --help              Show this help

Examples:
    $0 --card-name "bluez_card.00_11_22_33_44_55"
    $0 --port 8002 --client-name "bedroom-client" --use-screen
    $0 --visual-size 1366x768 --user-id 123456789
    $0 --brain-only                    # Launch only brain server
    $0 --no-listener --no-visual       # Launch brain and telegram only

Configuration:
    Edit the configuration variables at the top of this script
    to set your default values.

EOF
}

# Function to show status
show_status() {
    log_step "Checking session status..."
    
    local sessions=("jarvis-brain" "jarvis-listener" "jarvis-telegram" "jarvis-visual")
    
    for session in "${sessions[@]}"; do
        if check_session "$session"; then
            log_info "✓ $session is running"
        else
            log_warn "✗ $session is not running"
        fi
    done
    
    if [ "$USE_TMUX" = true ]; then
        echo
        log_info "To attach to sessions: tmux attach-session -t <session-name>"
        log_info "To list all sessions: tmux list-sessions"
        log_info "To kill a session: tmux kill-session -t <session-name>"
    else
        echo
        log_info "To attach to sessions: screen -r <session-name>"
        log_info "To list all sessions: screen -list"
        log_info "To kill a session: screen -S <session-name> -X quit"
    fi
}

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --port)
            BRAIN_PORT="$2"
            shift 2
            ;;
        --client-name)
            CLIENT_NAME="$2"
            shift 2
            ;;
        --card-name)
            CARD_NAME="$2"
            shift 2
            ;;
        --visual-size)
            IFS='x' read -r VISUAL_WIDTH VISUAL_HEIGHT <<< "$2"
            shift 2
            ;;
        --user-id)
            USER_ID="$2"
            shift 2
            ;;
        --use-screen)
            USE_TMUX=false
            shift
            ;;
        --brain-only)
            ENABLE_BRAIN=true
            ENABLE_LISTENER=false
            ENABLE_TELEGRAM=false
            ENABLE_VISUAL=false
            shift
            ;;
        --no-listener)
            ENABLE_LISTENER=false
            shift
            ;;
        --no-telegram)
            ENABLE_TELEGRAM=false
            shift
            ;;
        --no-visual)
            ENABLE_VISUAL=false
            shift
            ;;
        --cleanup-only)
            cleanup_sessions
            log_info "Cleanup complete."
            exit 0
            ;;
        --status)
            show_status
            exit 0
            ;;
        --help)
            show_usage
            exit 0
            ;;
        *)
            log_error "Unknown option: $1"
            show_usage
            exit 1
            ;;
    esac
done

# Validate required parameters
if [ "$ENABLE_LISTENER" = true ] && [ "$CARD_NAME" = "bluez_card.XX_XX_XX_XX_XX_XX" ]; then
    log_error "Please set your Bluetooth card name using --card-name or disable listener with --no-listener"
    log_info "To find your card name, run: pactl list cards | grep -E '(Name:|device.description)'"
    exit 1
fi

# Check if required tools are installed
if [ "$USE_TMUX" = true ]; then
    if ! command -v tmux &> /dev/null; then
        log_error "tmux is not installed. Install it or use --use-screen"
        exit 1
    fi
else
    if ! command -v screen &> /dev/null; then
        log_error "screen is not installed. Install it or remove --use-screen"
        exit 1
    fi
fi

# Check if we're in the right directory
if [ ! -f "ecosystem/brain.py" ]; then
    log_error "Please run this script from the house-butler project root directory"
    exit 1
fi

# Main execution
log_info "=== Jarvis Master Launch Script ==="
log_info "Session manager: $([ "$USE_TMUX" = true ] && echo "tmux" || echo "screen")"
log_info "Components: Brain=$([ "$ENABLE_BRAIN" = true ] && echo "✓" || echo "✗") Listener=$([ "$ENABLE_LISTENER" = true ] && echo "✓" || echo "✗") Telegram=$([ "$ENABLE_TELEGRAM" = true ] && echo "✓" || echo "✗") Visual=$([ "$ENABLE_VISUAL" = true ] && echo "✓" || echo "✗")"
log_info "Brain port: $BRAIN_PORT"
[ "$ENABLE_LISTENER" = true ] && log_info "Client name: $CLIENT_NAME"
[ "$ENABLE_LISTENER" = true ] && log_info "Card name: $CARD_NAME"
[ "$ENABLE_VISUAL" = true ] && log_info "Visual size: ${VISUAL_WIDTH}x${VISUAL_HEIGHT}"
[ -n "$USER_ID" ] && [ "$ENABLE_TELEGRAM" = true ] && log_info "Telegram user ID: $USER_ID"

# Cleanup existing sessions
cleanup_sessions

# Start components in order
log_step "Starting Jarvis components..."

# 1. Start Brain (server must be up first)
if [ "$ENABLE_BRAIN" = true ]; then
    start_component "jarvis-brain" \
        "cd $(pwd) && python3 -m ecosystem.brain" \
        "Brain Server"
    
    # Wait for brain to initialize
    log_info "Waiting for brain server to initialize..."
    sleep 3
fi

# 2. Start Listener Client
if [ "$ENABLE_LISTENER" = true ]; then
    start_component "jarvis-listener" \
        "cd $(pwd) && python3 -m ecosystem.listener_client --port $BRAIN_PORT --client-name '$CLIENT_NAME' --card-name '$CARD_NAME'" \
        "Listener Client"
fi

# 3. Start Telegram Client
if [ "$ENABLE_TELEGRAM" = true ]; then
    telegram_cmd="cd $(pwd) && python3 -m ecosystem.telegram_client --port $BRAIN_PORT"
    [ -n "$USER_ID" ] && telegram_cmd="$telegram_cmd --user-id $USER_ID"
    
    start_component "jarvis-telegram" \
        "$telegram_cmd" \
        "Telegram Client"
fi

# 4. Start Visual Client
if [ "$ENABLE_VISUAL" = true ]; then
    start_component "jarvis-visual" \
        "cd $(pwd) && export DISPLAY=:0 && python3 -m ecosystem.visual_client --width $VISUAL_WIDTH --height $VISUAL_HEIGHT --brain-host localhost --brain-port $BRAIN_PORT" \
        "Visual Client"
fi

# Final status check
sleep 2
echo
log_info "=== Launch Complete ==="
show_status

echo
log_info "=== Quick Commands ==="
if [ "$USE_TMUX" = true ]; then
    log_info "View all sessions: tmux list-sessions"
    log_info "Attach to brain:   tmux attach-session -t jarvis-brain"
    log_info "Attach to visual:  tmux attach-session -t jarvis-visual"
    log_info "Kill all sessions: tmux kill-server"
else
    log_info "View all sessions: screen -list"
    log_info "Attach to brain:   screen -r jarvis-brain"
    log_info "Attach to visual:  screen -r jarvis-visual"
    log_info "Kill session:      screen -S jarvis-brain -X quit"
fi

log_info "Re-run with --status to check session health"
log_info "Re-run with --cleanup-only to stop all components"

echo
log_info "System is now online! All components should be running."