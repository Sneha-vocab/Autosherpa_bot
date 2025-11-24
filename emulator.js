/**
 * WhatsApp Cloud API Emulator Setup
 * 
 * This script starts the WhatsApp Cloud API emulator for local testing.
 * The emulator mimics the WhatsApp Cloud API and can forward webhooks to your local server.
 * 
 * Usage:
 *   npm start
 *   or
 *   node emulator.js
 */

import { WhatsAppEmulator } from '@whatsapp-cloudapi/emulator';
import dotenv from 'dotenv';
import express from 'express';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

// Load environment variables
const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
dotenv.config({ path: join(__dirname, '.env') });

// Configuration
const PHONE_NUMBER_ID = process.env.PHONE_NUMBER_ID || '654273804442510';
const PORT = parseInt(process.env.EMULATOR_PORT || '4004', 10);
const WEBHOOK_URL = process.env.WEBHOOK_URL || 'https://a47bec0d09f4.ngrok-free.app/webhook';
const WEBHOOK_SECRET = process.env.WEBHOOK_SECRET || 'auto';

console.log('🚀 Starting WhatsApp Cloud API Emulator...\n');
console.log('Configuration:');
console.log(`  Phone Number ID: ${PHONE_NUMBER_ID}`);
console.log(`  Port: ${PORT}`);
console.log(`  Webhook URL: ${WEBHOOK_URL}`);
console.log(`  Webhook Secret: ${WEBHOOK_SECRET ? '***configured***' : 'not set'}\n`);

// Create Express app for serving UI
const app = express();
app.use(express.json());
app.use(express.static(join(__dirname, 'public')));

// Proxy route to forward API requests to emulator (avoids CORS issues)
// Express 5 compatible route handler
app.use((req, res, next) => {
    if (req.path.startsWith('/api/')) {
        const targetPath = req.path.replace('/api', '');
        const targetUrl = `http://localhost:${PORT}${targetPath}`;
        
        (async () => {
            try {
                const fetch = (await import('node-fetch')).default;
                const response = await fetch(targetUrl, {
                    method: req.method,
                    headers: {
                        'Content-Type': 'application/json',
                        'Authorization': req.headers.authorization || 'Bearer test_token',
                        ...req.headers
                    },
                    body: req.method !== 'GET' && req.method !== 'HEAD' ? JSON.stringify(req.body) : undefined
                });
                
                const data = await response.json();
                res.status(response.status).json(data);
            } catch (error) {
                res.status(500).json({ error: error.message });
            }
        })();
    } else {
        next();
    }
});

// Create emulator instance
const emulator = new WhatsAppEmulator({
  businessPhoneNumberId: PHONE_NUMBER_ID,
  port: PORT,
  webhook: WEBHOOK_URL ? {
    url: WEBHOOK_URL,
    secret: WEBHOOK_SECRET || undefined,
  } : undefined,
});

// Start the emulator
emulator.start()
  .then(() => {
    // Start Express server for UI
    app.listen(PORT + 1, () => {
      console.log(`✅ Emulator started successfully!`);
      console.log(`📡 Emulator API: http://localhost:${PORT}`);
      console.log(`🌐 Web UI: http://localhost:${PORT + 1}`);
      console.log(`🔗 Webhook forwarding: ${WEBHOOK_URL}`);
      console.log(`\n💡 Tips:`);
      console.log(`   - Access the web UI at: http://localhost:${PORT + 1}`);
      console.log(`   - Use the test script: npm test`);
      console.log(`   - Or use the CLI: npx wa-emulator simulate text --message "Hello"`);
      console.log(`\nPress Ctrl+C to stop the emulator.\n`);
    });
  })
  .catch((error) => {
    console.error('❌ Failed to start emulator:', error);
    process.exit(1);
  });

// Graceful shutdown
process.on('SIGINT', async () => {
  console.log('\n\n🛑 Shutting down emulator...');
  try {
    await emulator.stop();
    console.log('✅ Emulator stopped successfully');
    process.exit(0);
  } catch (error) {
    console.error('❌ Error stopping emulator:', error);
    process.exit(1);
  }
});

process.on('SIGTERM', async () => {
  console.log('\n\n🛑 Shutting down emulator...');
  try {
    await emulator.stop();
    console.log('✅ Emulator stopped successfully');
    process.exit(0);
  } catch (error) {
    console.error('❌ Error stopping emulator:', error);
    process.exit(1);
  }
});

