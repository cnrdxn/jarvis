#!/bin/bash

# Jarvis Control Script - Quick management commands

set -e

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

log_info() { echo -e "${GREEN}[INFO]${NC} $1"; }
log_warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }

# Check which session manager is available
if command -v tmux &> /dev/null; then
    USE_TMUX=true
    SESSION_CMD="tmux"
else
    USE_TMUX=false
    SESSION_CMD="screen"
fi

show_usage() {
    cat << EOF
Jarvis Control Script - Quick management for running Jarvis sessions

Usage: $0 COMMAND

COMMANDS:
    status      Show status of all Jarvis sessions
    stop        Stop all Jarvis sessions
    restart     Stop and restart all sessions (requires card name)
    logs        Show recent logs from all sessions
    attach      Interactive session selector
    brain       Attach to brain session
    visual      Attach to visual session
    listener    Attach to listener session
    telegram    Attach to telegram session
    kill        Force kill all sessions

Examples:
    $0 status
    $0 stop
    $0 brain
    $0 restart --card-name "bluez_card.00_11_22_33_44_55"

EOF
}

get_sessions() {
    if [ "$USE_TMUX" = true ]; then
        tmux list-sessions 2>/dev/null | grep "jarvis-" | cut -d: -f1 || true
    else
        screen -list 2>/dev/null | grep "jarvis-" | awk '{print $1}' | cut -d. -f2 || true
    fi
}

session_exists() {
    local session_name=$1
    if [ "$USE_TMUX" = true ]; then
        tmux has-session -t "$session_name" 2>/dev/null
    else
        screen -list 2>/dev/null | grep -q "$session_name"
    fi
}

show_status() {
    log_info "Jarvis Session Status (using $SESSION_CMD):"
    echo
    
    local sessions=("jarvis-brain" "jarvis-listener" "jarvis-telegram" "jarvis-visual")
    local running_count=0
    
    for session in "${sessions[@]}"; do
        if session_exists "$session"; then
            log_info "✓ $session"
            ((running_count++))
        else
            log_warn "✗ $session"
        fi
    done
    
    echo
    log_info "$running_count of 4 sessions running"
    
    if [ $running_count -gt 0 ]; then
        echo
        if [ "$USE_TMUX" = true ]; then
            log_info "Attach with: tmux attach-session -t <session-name>"
        else
            log_info "Attach with: screen -r <session-name>"
        fi
    fi
}

stop_all() {
    log_info "Performing comprehensive Jarvis termination..."
    
    # Step 1: Kill tmux/screen sessions gracefully
    log_info "Step 1: Terminating sessions..."
    local sessions
    sessions=$(get_sessions)
    
    if [ -n "$sessions" ]; then
        for session in $sessions; do
            log_info "  Stopping session: $session"
            if [ "$USE_TMUX" = true ]; then
                tmux kill-session -t "$session" 2>/dev/null || true
            else
                screen -S "$session" -X quit 2>/dev/null || true
            fi
        done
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
    local final_sessions
    final_sessions=$(get_sessions)
    
    local final_ecosystem
    final_ecosystem=$(ps aux | grep -E "ecosystem\.(brain|telegram_client|listener_client|manual_input)" | grep -v grep | awk '{print $2}' || true)
    
    local final_port
    final_port=$(lsof -ti:8001 2>/dev/null || true)
    
    if [ -z "$final_sessions" ] && [ -z "$final_ecosystem" ] && [ -z "$final_port" ]; then
        log_info "✓ All Jarvis components successfully terminated"
        log_info "✓ All sessions cleaned up"
        log_info "✓ Port 8001 is free"
        return 0
    else
        log_error "✗ Some components may still be running:"
        [ -n "$final_sessions" ] && log_error "  Active sessions: $final_sessions"
        [ -n "$final_ecosystem" ] && log_error "  Active processes: $final_ecosystem"
        [ -n "$final_port" ] && log_error "  Port 8001 processes: $final_port"
        return 1
    fi
}

attach_session() {
    local session_name=$1
    
    if ! session_exists "$session_name"; then
        log_error "Session $session_name is not running"
        log_info "Run '$0 status' to see available sessions"
        exit 1
    fi
    
    log_info "Attaching to $session_name..."
    if [ "$USE_TMUX" = true ]; then
        tmux attach-session -t "$session_name"
    else
        screen -r "$session_name"
    fi
}

interactive_attach() {
    local sessions
    sessions=$(get_sessions)
    
    if [ -z "$sessions" ]; then
        log_warn "No Jarvis sessions found"
        return 1
    fi
    
    echo "Available sessions:"
    local i=1
    local session_array=()
    for session in $sessions; do
        echo "$i) $session"
        session_array+=("$session")
        ((i++))
    done
    
    echo
    read -p "Select session (1-$((i-1))): " selection
    
    if [[ "$selection" =~ ^[0-9]+$ ]] && [ "$selection" -ge 1 ] && [ "$selection" -lt "$i" ]; then
        local selected_session=${session_array[$((selection-1))]}
        attach_session "$selected_session"
    else
        log_error "Invalid selection"
        exit 1
    fi
}

show_logs() {
    log_info "Recent session activity:"
    echo
    
    # For tmux, we can capture pane content
    if [ "$USE_TMUX" = true ]; then
        local sessions=("jarvis-brain" "jarvis-listener" "jarvis-telegram" "jarvis-visual")
        for session in "${sessions[@]}"; do
            if session_exists "$session"; then
                echo "=== $session ==="
                tmux capture-pane -t "$session" -p | tail -10
                echo
            fi
        done
    else
        log_warn "Log viewing not supported with screen. Use '$0 attach' instead."
    fi
}

# Main command handling
case "${1:-}" in
    status)
        show_status
        ;;
    stop|kill)
        stop_all
        ;;
    restart)
        log_info "Restarting Jarvis..."
        stop_all
        sleep 2
        if [ -f "./master_launch.sh" ]; then
            shift  # Remove 'restart' from args
            ./master_launch.sh "$@"
        else
            log_error "master_launch.sh not found in current directory"
            exit 1
        fi
        ;;
    logs)
        show_logs
        ;;
    attach)
        interactive_attach
        ;;
    brain)
        attach_session "jarvis-brain"
        ;;
    visual)
        attach_session "jarvis-visual"
        ;;
    listener)
        attach_session "jarvis-listener"
        ;;
    telegram)
        attach_session "jarvis-telegram"
        ;;
    help|--help|-h)
        show_usage
        ;;
    "")
        log_error "No command specified"
        show_usage
        exit 1
        ;;
    *)
        log_error "Unknown command: $1"
        show_usage
        exit 1
        ;;
esac