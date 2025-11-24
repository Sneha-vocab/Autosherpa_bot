# WhatsApp Cloud API Emulator Setup Guide

This guide will help you set up and test the `@whatsapp-cloudapi/emulator` package for local development and testing of your AutoSherpa WhatsApp bot.

## 📋 Overview

The WhatsApp Cloud API Emulator allows you to:
- Test your WhatsApp bot locally without using the real WhatsApp API
- Simulate incoming messages and webhook events
- Develop and debug without consuming API quotas
- Test webhook integrations locally

## 🚀 Quick Start

### Prerequisites

1. **Node.js** (v16 or higher) - [Download here](https://nodejs.org/)
2. **npm** (comes with Node.js)
3. Your Python FastAPI server running (for webhook testing)

### Step 1: Install Dependencies

```bash
npm install
```

This will install:
- `@whatsapp-cloudapi/emulator` - The emulator server
- `@whatsapp-cloudapi/client` - Client library for sending messages
- `@whatsapp-cloudapi/cli` - CLI tools for simulating messages

### Step 2: Configure Environment Variables

Add these to your `.env` file:

```env
# WhatsApp Emulator Configuration
EMULATOR_PORT=4004
PHONE_NUMBER_ID=123456789012345  # Use your actual phone number ID or a test value
WEBHOOK_URL=http://localhost:8000/webhook
WEBHOOK_SECRET=your_webhook_secret_here  # Optional, but recommended
TEST_RECIPIENT=+1234567890  # Test phone number (can be any format)
```

**Note:** The emulator uses fake tokens, so you can use any values for testing. The `PHONE_NUMBER_ID` should match what your Python app expects.

### Step 3: Start the Emulator

```bash
npm start
```

Or directly:
```bash
node emulator.js
```

You should see:
```
🚀 Starting WhatsApp Cloud API Emulator...

Configuration:
  Phone Number ID: 123456789012345
  Port: 4004
  Webhook URL: http://localhost:8000/webhook
  Webhook Secret: ***configured***

✅ Emulator started successfully!
📡 Emulator API: http://localhost:4004
🔗 Webhook forwarding: http://localhost:8000/webhook
```

### Step 4: Start Your Python Server

In a separate terminal, start your FastAPI server:

```bash
python main.py
```

Or:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Step 5: Test the Integration

#### Option A: Using the Test Script

```bash
npm test
```

This will send a test message through the emulator to your webhook.

#### Option B: Using the CLI Tool

Install the CLI globally (optional):
```bash
npm install -g @whatsapp-cloudapi/cli
```

Then simulate messages:
```bash
# Simulate a text message
wa-emulator simulate text --message "I want to browse cars"

# Simulate with specific recipient
wa-emulator simulate text --message "Hello" --to "+1234567890"
```

#### Option C: Using the Client Library Programmatically

See `test_emulator.js` for examples of sending messages programmatically.

## 📝 How It Works

1. **Emulator Server**: Runs on port 4004 (configurable) and mimics the WhatsApp Cloud API
2. **Webhook Forwarding**: When messages are sent through the emulator, it forwards webhook events to your configured webhook URL
3. **Your Server**: Receives webhook events as if they came from the real WhatsApp API
4. **Response**: Your server can send responses back through the emulator

## 🔧 Configuration Options

### Emulator Configuration

In `emulator.js`, you can configure:

- **businessPhoneNumberId**: Your WhatsApp Business Phone Number ID
- **port**: Port for the emulator (default: 4004)
- **webhook.url**: Your webhook endpoint URL
- **webhook.secret**: Webhook secret for signature verification (optional)

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `EMULATOR_PORT` | Port for the emulator | `4004` |
| `PHONE_NUMBER_ID` | WhatsApp Business Phone Number ID | `123456789012345` |
| `WEBHOOK_URL` | Your webhook endpoint | `http://localhost:8000/webhook` |
| `WEBHOOK_SECRET` | Webhook secret for verification | (empty) |
| `TEST_RECIPIENT` | Test phone number for sending messages | `+1234567890` |

## 🧪 Testing Scenarios

### Test 1: Basic Message Sending

```bash
npm test
```

This sends a simple text message and verifies the webhook receives it.

### Test 2: Multiple Messages

Edit `test_emulator.js` and uncomment the `testMultipleMessages()` call to test multiple messages in sequence.

### Test 3: Different Message Types

You can extend `test_emulator.js` to test:
- Text messages
- Image messages
- Location messages
- etc.

### Test 4: Flow Testing

Test your bot's conversation flows:
1. Send "I want to browse cars" → Should trigger browse car flow
2. Send "value my car" → Should trigger valuation flow
3. Send "calculate EMI" → Should trigger EMI flow
4. Send "book service" → Should trigger service booking flow

## 🔍 Debugging

### Check Emulator Logs

The emulator will log all incoming requests and webhook forwarding attempts.

### Check Your Server Logs

Your FastAPI server should log:
- Incoming webhook requests
- Message processing
- Responses sent

### Common Issues

1. **Webhook not receiving messages**
   - Ensure your FastAPI server is running
   - Check that `WEBHOOK_URL` is correct
   - Verify the webhook endpoint is accessible

2. **Port already in use**
   - Change `EMULATOR_PORT` in `.env`
   - Or stop any other service using port 4004

3. **CORS issues**
   - The emulator should handle CORS, but if you see issues, check your server's CORS settings

## 📚 Advanced Usage

### Custom Webhook Events

You can simulate custom webhook events using the CLI:

```bash
wa-emulator simulate status --message-id "msg_123" --status "delivered"
```

### Integration with Your Python Code

To use the emulator with your existing code, you need to:

1. **Update your `.env`** to point to the emulator when testing:
   ```env
   # For testing with emulator
   WHATSAPP_API_BASE_URL=http://localhost:4004
   ```

2. **Modify `send_whatsapp_message` in `main.py`** to use the emulator URL when in test mode:
   ```python
   base_url = os.getenv("WHATSAPP_API_BASE_URL", "https://graph.facebook.com/v18.0")
   url = f"{base_url}/{phone_number_id}/messages"
   ```

### Running Both Servers

You can run both the emulator and your Python server simultaneously:

**Terminal 1:**
```bash
npm start  # Emulator on port 4004
```

**Terminal 2:**
```bash
python main.py  # Your FastAPI server on port 8000
```

**Terminal 3:**
```bash
npm test  # Send test messages
```

## 🛑 Stopping the Emulator

Press `Ctrl+C` in the terminal where the emulator is running. It will gracefully shut down.

## 📖 Additional Resources

- [WhatsApp Cloud API Emulator Documentation](https://www.npmjs.com/package/@whatsapp-cloudapi/emulator)
- [WhatsApp Cloud API Client Documentation](https://www.npmjs.com/package/@whatsapp-cloudapi/client)
- [WhatsApp Cloud API CLI Documentation](https://www.npmjs.com/package/@whatsapp-cloudapi/cli)

## 🎯 Next Steps

1. ✅ Set up the emulator
2. ✅ Test basic message sending
3. ✅ Test your bot's conversation flows
4. ✅ Integrate with your Python code
5. ✅ Add more test scenarios

Happy testing! 🚀

