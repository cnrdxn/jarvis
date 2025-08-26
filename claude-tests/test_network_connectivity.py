#!/usr/bin/env python3
"""
Test basic network connectivity to the Tuya device
"""

import socket
import subprocess
import time

def ping_device(ip_address):
    """Test if device responds to ping"""
    print(f"=== Testing ping connectivity to {ip_address} ===")
    try:
        result = subprocess.run(['ping', '-c', '4', ip_address], 
                              capture_output=True, text=True, timeout=10)
        print(f"Ping result (return code {result.returncode}):")
        print(result.stdout)
        if result.stderr:
            print("Ping errors:")
            print(result.stderr)
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        print("Ping timed out after 10 seconds")
        return False
    except Exception as e:
        print(f"Ping failed: {e}")
        return False

def test_port_connectivity(ip_address, port=6668):
    """Test if device is listening on Tuya default port"""
    print(f"=== Testing port {port} connectivity to {ip_address} ===")
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        start_time = time.time()
        result = sock.connect_ex((ip_address, port))
        end_time = time.time()
        sock.close()
        
        print(f"Port test took {end_time - start_time:.2f} seconds")
        if result == 0:
            print(f"✓ Port {port} is open and reachable")
            return True
        else:
            print(f"✗ Port {port} is not reachable (error code: {result})")
            return False
    except Exception as e:
        print(f"✗ Port test failed: {e}")
        return False

def test_arp_table(ip_address):
    """Check if device is in ARP table"""
    print(f"=== Checking ARP table for {ip_address} ===")
    try:
        result = subprocess.run(['arp', '-a'], capture_output=True, text=True)
        if ip_address in result.stdout:
            print("✓ Device found in ARP table:")
            for line in result.stdout.split('\n'):
                if ip_address in line:
                    print(f"  {line.strip()}")
            return True
        else:
            print("✗ Device not found in ARP table")
            return False
    except Exception as e:
        print(f"ARP check failed: {e}")
        return False

def scan_tuya_discovery():
    """Try to discover Tuya devices on the network"""
    print("=== Running TinyTuya device discovery ===")
    try:
        import tinytuya
        devices = tinytuya.deviceScan(debug=False, maxretry=3)
        print(f"Found {len(devices)} devices via discovery:")
        for device in devices:
            print(f"  {device}")
        return len(devices) > 0
    except Exception as e:
        print(f"Device discovery failed: {e}")
        return False

def main():
    device_ip = "192.168.0.63"
    
    print("Testing network connectivity to Tuya curtain device")
    print("=" * 60)
    
    # Test basic ping
    ping_ok = ping_device(device_ip)
    
    # Test ARP table
    arp_ok = test_arp_table(device_ip)
    
    # Test common Tuya ports
    ports_to_test = [6668, 6667, 8080, 80]
    port_results = {}
    for port in ports_to_test:
        port_results[port] = test_port_connectivity(device_ip, port)
    
    # Try device discovery
    discovery_ok = scan_tuya_discovery()
    
    print("=" * 60)
    print("SUMMARY:")
    print(f"Ping:      {'✓ OK' if ping_ok else '✗ FAILED'}")
    print(f"ARP:       {'✓ OK' if arp_ok else '✗ FAILED'}")
    for port, result in port_results.items():
        print(f"Port {port}:  {'✓ OK' if result else '✗ FAILED'}")
    print(f"Discovery: {'✓ OK' if discovery_ok else '✗ FAILED'}")
    
    if not ping_ok:
        print("\nRECOMMENDATIONS:")
        print("1. Check if the device is powered on")
        print("2. Verify the device is connected to the same network")
        print("3. Check if the device IP address has changed")
        print("4. Try running 'python3 -m tinytuya wizard' to rediscover devices")

if __name__ == "__main__":
    main()