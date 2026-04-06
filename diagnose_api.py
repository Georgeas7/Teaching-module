#!/usr/bin/env python3
"""
Senku API Diagnostic Tool
Run this to verify your Flask server is correctly configured and responding.

Usage:
  1. Start server: python server.py
  2. Run diagnostic: python diagnose_api.py
"""

import requests
import sys
import os

BASE_URL = "http://localhost:5000"

def check(name, fn):
    """Run a check and print result."""
    try:
        result, msg = fn()
        status = "✓ PASS" if result else "✗ FAIL"
        color = "\033[92m" if result else "\033[91m"
        reset = "\033[0m"
        print(f"{color}{status}{reset} {name}: {msg}")
        return result
    except Exception as e:
        print(f"\033[91m✗ FAIL\033[0m {name}: {e}")
        return False

def test_server_running():
    """Check if server is responding."""
    try:
        resp = requests.get(f"{BASE_URL}/api/status", timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            return True, f"Server online, models_ready={data.get('models_ready')}"
        return False, f"Status {resp.status_code}"
    except requests.ConnectionError:
        return False, "Cannot connect. Is 'python server.py' running?"

def test_get_sessions():
    """Check GET /api/sessions."""
    resp = requests.get(f"{BASE_URL}/api/sessions", timeout=5)
    if resp.status_code == 200:
        data = resp.json()
        if data.get('success'):
            count = len(data.get('sessions', []))
            return True, f"Returns {count} sessions"
    return False, f"Status {resp.status_code}, response: {resp.text[:200]}"

def test_post_sessions_validation():
    """Check POST /api/sessions returns proper validation error (not 404/405)."""
    resp = requests.post(f"{BASE_URL}/api/sessions", data={}, timeout=5)

    # We expect 400 (validation error) NOT 404 or 405
    if resp.status_code == 400:
        try:
            data = resp.json()
            if 'message' in data or 'error' in data:
                return True, f"Validation works: {data.get('message', data.get('error'))}"
        except:
            pass
        return True, "Route exists and validates (400)"
    elif resp.status_code == 404:
        return False, "404 Not Found - Route not registered! Wrong server running?"
    elif resp.status_code == 405:
        return False, "405 Method Not Allowed - POST not allowed on route!"

    return False, f"Unexpected status {resp.status_code}"

def test_content_type():
    """Check that API returns JSON, not HTML."""
    resp = requests.get(f"{BASE_URL}/api/sessions", timeout=5)
    content_type = resp.headers.get('Content-Type', '')
    if 'application/json' in content_type:
        return True, f"Content-Type: {content_type}"
    return False, f"Content-Type: {content_type} (expected application/json)"

def test_cors_headers():
    """Check CORS is enabled."""
    resp = requests.options(f"{BASE_URL}/api/sessions", timeout=5)
    cors = resp.headers.get('Access-Control-Allow-Origin', '')
    if cors:
        return True, f"CORS enabled: {cors}"
    return False, "No CORS headers"

def main():
    print("\n" + "="*60)
    print("  SENKU API DIAGNOSTIC TOOL")
    print("="*60 + "\n")
    print(f"Testing: {BASE_URL}\n")

    results = []

    # Critical checks
    results.append(check("Server Running", test_server_running))

    if results[-1]:  # Only continue if server is running
        results.append(check("GET /api/sessions", test_get_sessions))
        results.append(check("POST /api/sessions validation", test_post_sessions_validation))
        results.append(check("JSON Content-Type", test_content_type))
        results.append(check("CORS Headers", test_cors_headers))

    # Summary
    print("\n" + "-"*60)
    passed = sum(results)
    total = len(results)

    if passed == total:
        print(f"\n\033[92m✓ All {total} checks passed!\033[0m")
        print("\nYour session API is working correctly.")
    else:
        print(f"\n\033[91m✗ {total - passed} of {total} checks failed\033[0m")
        print("\n\033[93mTROUBLESHOOTING:\033[0m")
        print("1. Make sure you're running: python server.py")
        print("   (NOT api_server.py or api/server.py)")
        print("2. Check that port 5000 is not in use by another process")
        print("3. Look at server console for error messages")

    print()
    return 0 if passed == total else 1

if __name__ == '__main__':
    sys.exit(main())
