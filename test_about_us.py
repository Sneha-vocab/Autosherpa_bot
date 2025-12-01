#!/usr/bin/env python3
"""
Test script for about_us flow
Tests various messages that should trigger and navigate the about_us flow
"""

import requests
import json
import time

API_URL = "http://localhost:8003/route-message"
USER_ID = "test_about_us_user"

def test_message(message_text, description=""):
    """Send a test message and display the response."""
    print(f"\n{'='*80}")
    if description:
        print(f"TEST: {description}")
    print(f"Message: {message_text}")
    print(f"{'='*80}")
    
    payload = {
        "user_id": USER_ID,
        "message_text": message_text
    }
    
    try:
        response = requests.post(API_URL, json=payload, timeout=30)
        response.raise_for_status()
        result = response.json()
        
        print(f"✅ Status: {response.status_code}")
        print(f"📊 Intent: {result.get('intent', 'N/A')}")
        print(f"🎯 Confidence: {result.get('confidence', 'N/A')}")
        print(f"📝 Response:")
        print(f"   {result.get('response_from_flow', 'No response')}")
        
        state_after = result.get('state_after', {})
        if state_after:
            print(f"📌 State After:")
            print(f"   Flow: {state_after.get('flow_name', 'N/A')}")
            print(f"   Step: {state_after.get('step', 'N/A')}")
        
        return result
        
    except requests.exceptions.RequestException as e:
        print(f"❌ Error: {e}")
        if hasattr(e, 'response') and e.response is not None:
            try:
                error_detail = e.response.json()
                print(f"   Details: {json.dumps(error_detail, indent=2)}")
            except:
                print(f"   Response: {e.response.text}")
        return None
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return None


def main():
    """Run a series of tests for the about_us flow."""
    print("🧪 Testing About Us Flow")
    print("=" * 80)
    print("Make sure intent_route.py is running on http://localhost:8003")
    print("=" * 80)
    
    # Test 1: Initial trigger - various ways to ask about the company
    test_cases = [
        ("I want to know about the company", "Initial trigger - direct request"),
        ("tell me about your company", "Initial trigger - alternative phrasing"),
        ("about us", "Initial trigger - short form"),
        ("company information", "Initial trigger - formal"),
        ("achievements of the company", "Initial trigger - specific topic"),
    ]
    
    print("\n" + "="*80)
    print("PHASE 1: Testing Initial Triggers")
    print("="*80)
    
    for message, desc in test_cases:
        test_message(message, desc)
        time.sleep(1)  # Small delay between requests
    
    # Test 2: Menu navigation - selecting options
    print("\n" + "="*80)
    print("PHASE 2: Testing Menu Navigation")
    print("="*80)
    
    navigation_tests = [
        ("1", "Select option 1 - Company Story"),
        ("2", "Select option 2 - Why Choose Us"),
        ("3", "Select option 3 - Locations"),
        ("4", "Select option 4 - Services"),
        ("5", "Select option 5 - Achievements"),
        ("6", "Select option 6 - Contact Team"),
        ("company story", "Select by name - Company Story"),
        ("locations", "Select by name - Locations"),
    ]
    
    for message, desc in navigation_tests:
        test_message(message, desc)
        time.sleep(1)
    
    # Test 3: Navigation within sections
    print("\n" + "="*80)
    print("PHASE 3: Testing Section Navigation")
    print("="*80)
    
    section_tests = [
        ("back", "Go back to menu"),
        ("menu", "Return to main menu"),
        ("show me services", "Navigate to services"),
        ("what are your achievements", "Navigate to achievements"),
    ]
    
    for message, desc in section_tests:
        test_message(message, desc)
        time.sleep(1)
    
    print("\n" + "="*80)
    print("✅ Testing Complete!")
    print("="*80)


if __name__ == "__main__":
    main()

