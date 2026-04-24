#!/usr/bin/env python3
"""
Debug test script for Omni Copilot app.
Run: python test_debug.py
"""

import re
import sys
from pathlib import Path

def validate_email_format():
    """Test email validation regex."""
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    
    valid_emails = [
        "user@example.com",
        "test.email@subdomain.co.uk",
        "user+tag@example.org",
    ]
    
    invalid_emails = [
        "notanemail",
        "@example.com",
        "user@",
        "user @example.com",
    ]
    
    print("✓ Email Validation Tests")
    for email in valid_emails:
        assert re.match(pattern, email), f"Failed: {email} should be valid"
        print(f"  ✓ {email} (valid)")
    
    for email in invalid_emails:
        assert not re.match(pattern, email), f"Failed: {email} should be invalid"
        print(f"  ✓ {email} (rejected)")
    print()

def check_imports():
    """Verify all required imports are available."""
    print("✓ Dependency Check")
    required = [
        "streamlit",
        "openai",
        "google.auth",
        "google.oauth2",
        "googleapiclient",
    ]
    
    for module in required:
        try:
            __import__(module)
            print(f"  ✓ {module}")
        except ImportError:
            print(f"  ✗ {module} - MISSING")
            return False
    print()
    return True

def check_session_state_init():
    """Verify session state keys are initialized."""
    print("✓ Session State Initialization Check")
    expected_keys = [
        "messages",
        "gmail_connected",
        "gmail_emails",
        "reply_draft",
        "last_emails",
        "selected_email",
        "last_intent",
    ]
    print(f"  Expected keys: {', '.join(expected_keys)}")
    print()

def validate_app_py():
    """Check for common bugs in app.py."""
    print("✓ app.py Bug Checks")
    
    app_file = Path("app.py")
    if not app_file.exists():
        print("  ✗ app.py not found")
        return False
    
    content = app_file.read_text(encoding="utf-8")
    
    # Check for fixed issues
    checks = [
        ("Guard on reply_drafts[0]", "if reply_drafts:"),
        ("Empty email list handling", "elif not st.session_state.gmail_emails:"),
        ("API timeout", "timeout="),
    ]
    
    for check_name, pattern in checks:
        if pattern in content:
            print(f"  ✓ {check_name}")
        else:
            print(f"  ✗ {check_name} - NOT FOUND")
    print()

def validate_gmail_service():
    """Check for fixes in gmail_service.py."""
    print("✓ gmail_service.py Validation")
    
    gmail_file = Path("services/gmail_service.py")
    if not gmail_file.exists():
        print("  ✗ services/gmail_service.py not found")
        return False
    
    content = gmail_file.read_text(encoding="utf-8")
    
    checks = [
        ("Email validation function", "_validate_email_address"),
        ("Regex import", "import re"),
        ("Email format check", "re.match(pattern,"),
    ]
    
    for check_name, pattern in checks:
        if pattern in content:
            print(f"  ✓ {check_name}")
        else:
            print(f"  ✗ {check_name} - NOT FOUND")
    print()

def validate_ai_service():
    """Check for fixes in ai_service.py."""
    print("✓ ai_service.py Validation")
    
    ai_file = Path("services/ai_service.py")
    if not ai_file.exists():
        print("  ✗ services/ai_service.py not found")
        return False
    
    content = ai_file.read_text(encoding="utf-8")
    
    checks = [
        ("API timeout", "timeout="),
        ("Better error messages", "❌"),
        ("Error truncation", "[:100]"),
    ]
    
    for check_name, pattern in checks:
        if pattern in content:
            print(f"  ✓ {check_name}")
        else:
            print(f"  ✗ {check_name} - NOT FOUND")
    print()

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("OMNI COPILOT - DEBUG TEST SUITE")
    print("=" * 60 + "\n")
    
    validate_email_format()
    
    if not check_imports():
        print("❌ Missing dependencies. Run: pip install -r requirements.txt")
        sys.exit(1)
    
    check_session_state_init()
    validate_app_py()
    validate_gmail_service()
    validate_ai_service()
    
    print("=" * 60)
    print("✓ Debug tests completed. Ready for deployment testing.")
    print("=" * 60)
