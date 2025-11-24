/**
 * Test Script for WhatsApp Cloud API Emulator
 * 
 * This script demonstrates how to send messages through the emulator
 * and test your webhook integration.
 * 
 * Usage:
 *   npm test
 *   or
 *   node test_emulator.js
 */

import { sendTextMessage } from '@whatsapp-cloudapi/client';
import dotenv from 'dotenv';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

// Load environment variables
const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
dotenv.config({ path: join(__dirname, '.env') });

// Configuration
const PHONE_NUMBER_ID = process.env.PHONE_NUMBER_ID || '123456789012345';
const EMULATOR_PORT = parseInt(process.env.EMULATOR_PORT || '4004', 10);
const EMULATOR_URL = `http://localhost:${EMULATOR_PORT}`;
const TEST_RECIPIENT = process.env.TEST_RECIPIENT || '+1234567890';

console.log('🧪 Testing WhatsApp Cloud API Emulator...\n');
console.log('Configuration:');
console.log(`  Emulator URL: ${EMULATOR_URL}`);
console.log(`  From (Phone Number ID): ${PHONE_NUMBER_ID}`);
console.log(`  To (Test Recipient): ${TEST_RECIPIENT}\n`);

/**
 * Test sending a text message through the emulator
 */
async function testSendMessage() {
  try {
    console.log('📤 Sending test message...');
    
    const response = await sendTextMessage({
      accessToken: 'fake-token', // Any string works with the emulator
      from: PHONE_NUMBER_ID,
      to: TEST_RECIPIENT,
      text: 'Hello! This is a test message from the WhatsApp Cloud API Emulator.',
      baseUrl: EMULATOR_URL, // Point to the emulator instead of real API
    });

    console.log('✅ Message sent successfully!');
    console.log('Response:', JSON.stringify(response, null, 2));
    return response;
  } catch (error) {
    console.error('❌ Failed to send message:', error.message);
    if (error.response) {
      console.error('Response:', error.response.data);
    }
    throw error;
  }
}

/**
 * Test sending multiple messages
 */
async function testMultipleMessages() {
  const messages = [
    'I want to browse cars',
    'What is the price of a Honda City?',
    'I need to calculate EMI',
    'Book a service for my car',
  ];

  console.log('\n📤 Sending multiple test messages...\n');

  for (let i = 0; i < messages.length; i++) {
    try {
      console.log(`Sending message ${i + 1}/${messages.length}: "${messages[i]}"`);
      
      await sendTextMessage({
        accessToken: 'fake-token',
        from: PHONE_NUMBER_ID,
        to: TEST_RECIPIENT,
        text: messages[i],
        baseUrl: EMULATOR_URL,
      });

      console.log(`✅ Message ${i + 1} sent successfully\n`);
      
      // Wait a bit between messages
      await new Promise(resolve => setTimeout(resolve, 1000));
    } catch (error) {
      console.error(`❌ Failed to send message ${i + 1}:`, error.message);
    }
  }
}

// Main execution
async function main() {
  try {
    // Test single message
    await testSendMessage();
    
    // Uncomment to test multiple messages
    // await testMultipleMessages();
    
    console.log('\n✅ All tests completed successfully!');
    console.log('\n💡 Check your webhook endpoint to see if messages were received.');
    console.log(`   Webhook URL: ${process.env.WEBHOOK_URL || 'http://localhost:8000/webhook'}\n`);
  } catch (error) {
    console.error('\n❌ Test failed:', error);
    process.exit(1);
  }
}

// Run tests
main();

