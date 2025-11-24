#!/usr/bin/env python3
"""Quick diagnostic script to check configuration and API connectivity."""

import os
from dotenv import load_dotenv

load_dotenv()

print("=" * 60)
print("AutoSherpa Configuration Check")
print("=" * 60)

# Check environment variables
print("\n📋 Environment Variables:")
env_vars = {
    "PHONE_NUMBER_ID": os.getenv("PHONE_NUMBER_ID"),
    "ACCESS_TOKEN": os.getenv("ACCESS_TOKEN"),
    "GOOGLE_API_KEY": os.getenv("GOOGLE_API_KEY"),
    "VERIFY_TOKEN": os.getenv("VERIFY_TOKEN"),
    "DATABASE_URL": os.getenv("DATABASE_URL"),
}

all_set = True
for key, value in env_vars.items():
    if value:
        masked = value[:10] + "..." if len(value) > 10 else value
        print(f"  ✅ {key}: {masked}")
    else:
        print(f"  ❌ {key}: NOT SET")
        all_set = False

if not all_set:
    print("\n⚠️  WARNING: Some environment variables are missing!")
    print("   Make sure your .env file is configured correctly.")
else:
    print("\n✅ All required environment variables are set!")

# Test API connectivity
print("\n🌐 Testing WhatsApp API Connectivity:")
import httpx
import asyncio

async def test_api():
    phone_number_id = os.getenv("PHONE_NUMBER_ID")
    access_token = os.getenv("ACCESS_TOKEN")
    
    if not phone_number_id or not access_token:
        print("  ⚠️  Cannot test API - credentials missing")
        return
    
    url = f"https://graph.facebook.com/v18.0/{phone_number_id}"
    headers = {"Authorization": f"Bearer {access_token}"}
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, headers=headers)
            if response.status_code == 200:
                print("  ✅ WhatsApp API connection successful!")
                data = response.json()
                print(f"     Phone Number: {data.get('display_phone_number', 'N/A')}")
            else:
                print(f"  ❌ WhatsApp API returned status {response.status_code}")
                try:
                    error = response.json()
                    print(f"     Error: {error}")
                except:
                    print(f"     Error: {response.text[:200]}")
    except Exception as e:
        print(f"  ❌ Failed to connect to WhatsApp API: {e}")

asyncio.run(test_api())

print("\n" + "=" * 60)
print("Check complete!")
print("=" * 60)

