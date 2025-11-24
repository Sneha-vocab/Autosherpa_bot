# Quick Start: WhatsApp Emulator

## 🚀 3-Step Setup

### 1. Install Dependencies
```bash
npm install
```

### 2. Add to `.env` (if not already present)
```env
EMULATOR_PORT=4004
WEBHOOK_URL=http://localhost:8000/webhook
TEST_RECIPIENT=+1234567890
```

### 3. Start Everything

**Terminal 1 - Start Emulator:**
```bash
npm start
```

**Terminal 2 - Start Python Server:**
```bash
python main.py
```

**Terminal 3 - Test It:**
```bash
npm test
```

## ✅ That's It!

The emulator is now running on `http://localhost:4004` and forwarding webhooks to your Python server at `http://localhost:8000/webhook`.

## 📝 Quick Test Commands

```bash
# Send a test message
npm test

# Or use CLI to simulate messages
npx wa-emulator simulate text --message "I want to browse cars"
```

## 🔍 Verify It's Working

1. Check emulator terminal - should show "✅ Emulator started successfully!"
2. Check Python server terminal - should show incoming webhook requests
3. Run `npm test` - should see message sent and webhook received

## 📖 Full Documentation

See [WHATSAPP_EMULATOR_SETUP.md](./WHATSAPP_EMULATOR_SETUP.md) for detailed documentation.

