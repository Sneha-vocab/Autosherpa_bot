/**
 * Complete Browse Used Cars Flow Test
 * 
 * This script tests the complete browse used cars functionality including:
 * - Starting browse flow
 * - Providing brand, budget, and car type
 * - Selecting a car
 * - Booking a test drive
 * - Completing the booking
 * 
 * Usage:
 *   node test_browse_car_complete.js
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

// Delay between messages (in milliseconds)
const MESSAGE_DELAY = 2000; // 2 seconds

console.log('🧪 Testing Complete Browse Used Cars Flow...\n');
console.log('Configuration:');
console.log(`  Emulator URL: ${EMULATOR_URL}`);
console.log(`  From (Phone Number ID): ${PHONE_NUMBER_ID}`);
console.log(`  To (Test Recipient): ${TEST_RECIPIENT}`);
console.log(`  Message Delay: ${MESSAGE_DELAY}ms\n`);

/**
 * Send a message and wait
 */
async function sendMessage(text, stepDescription) {
  try {
    console.log(`\n📤 Step: ${stepDescription}`);
    console.log(`   User: "${text}"`);
    
    const response = await sendTextMessage({
      accessToken: 'fake-token',
      from: PHONE_NUMBER_ID,
      to: TEST_RECIPIENT,
      text: text,
      baseUrl: EMULATOR_URL,
    });

    console.log(`   ✅ Message sent successfully`);
    
    // Wait before next message
    await new Promise(resolve => setTimeout(resolve, MESSAGE_DELAY));
    
    return response;
  } catch (error) {
    console.error(`   ❌ Failed to send message:`, error.message);
    throw error;
  }
}

/**
 * Test Scenario 1: Complete Sequential Flow with Test Drive Booking
 * Based on Conversation 1 from BROWSE_CAR_CONVERSATIONS.md
 */
async function testCompleteSequentialFlow() {
  console.log('\n' + '='.repeat(60));
  console.log('TEST SCENARIO 1: Complete Sequential Flow');
  console.log('='.repeat(60));
  
  const messages = [
    { text: 'I want to browse used cars', step: '1. Start browse flow' },
    { text: 'Maruti', step: '2. Provide brand' },
    { text: '5 to 8 lakh', step: '3. Provide budget range' },
    { text: 'Sedan', step: '4. Provide car type' },
    { text: '2', step: '5. Select car (option 2)' },
    { text: '1', step: '6. Choose test drive booking' },
    { text: 'Rajesh Kumar', step: '7. Provide name' },
    { text: '9876543210', step: '8. Provide phone number' },
    { text: 'Yes', step: '9. Confirm driving license' },
    { text: '2', step: '10. Choose home pickup' },
  ];

  for (const msg of messages) {
    await sendMessage(msg.text, msg.step);
  }
  
  console.log('\n✅ Complete Sequential Flow Test Finished');
  console.log('💡 Check your webhook endpoint to see all responses.\n');
}

/**
 * Test Scenario 2: All Information at Once
 * Based on Conversation 2 from BROWSE_CAR_CONVERSATIONS.md
 */
async function testAllInfoAtOnce() {
  console.log('\n' + '='.repeat(60));
  console.log('TEST SCENARIO 2: All Information at Once');
  console.log('='.repeat(60));
  
  const messages = [
    { text: "I'm looking for a Honda SUV under 15 lakh", step: '1. Provide all criteria at once' },
    { text: '1', step: '2. Select first car' },
    { text: '2', step: '3. Choose EMI calculation' },
  ];

  for (const msg of messages) {
    await sendMessage(msg.text, msg.step);
  }
  
  console.log('\n✅ All Info At Once Test Finished\n');
}

/**
 * Test Scenario 3: Changing Criteria Mid-Flow
 * Based on Conversation 3 from BROWSE_CAR_CONVERSATIONS.md
 */
async function testChangingCriteria() {
  console.log('\n' + '='.repeat(60));
  console.log('TEST SCENARIO 3: Changing Criteria Mid-Flow');
  console.log('='.repeat(60));
  
  const messages = [
    { text: 'Show me Toyota cars', step: '1. Start with brand' },
    { text: '10 lakh', step: '2. Provide budget' },
    { text: 'Hatchback', step: '3. Provide car type' },
    { text: 'change', step: '4. Request to change criteria' },
    { text: 'I want to change the budget to 15 lakh', step: '5. Change budget' },
    { text: '15 lakh', step: '6. Provide new budget' },
    { text: 'Hatchback', step: '7. Provide car type again' },
    { text: '2', step: '8. Select a car' },
  ];

  for (const msg of messages) {
    await sendMessage(msg.text, msg.step);
  }
  
  console.log('\n✅ Changing Criteria Test Finished\n');
}

/**
 * Test Scenario 4: No Results Handling
 * Based on Conversation 4 from BROWSE_CAR_CONVERSATIONS.md
 */
async function testNoResults() {
  console.log('\n' + '='.repeat(60));
  console.log('TEST SCENARIO 4: No Results Handling');
  console.log('='.repeat(60));
  
  const messages = [
    { text: 'I want a Ferrari under 5 lakh', step: '1. Request rare brand with low budget' },
    { text: '5 lakh', step: '2. Confirm budget' },
    { text: 'Sedan', step: '3. Provide car type' },
    { text: 'Let me try a different brand - Hyundai', step: '4. Change brand after no results' },
    { text: '5 lakh', step: '5. Provide budget again' },
    { text: 'Sedan', step: '6. Provide car type again' },
  ];

  for (const msg of messages) {
    await sendMessage(msg.text, msg.step);
  }
  
  console.log('\n✅ No Results Handling Test Finished\n');
}

/**
 * Test Scenario 5: Test Drive Booking - No License
 * Based on Conversation 5 from BROWSE_CAR_CONVERSATIONS.md
 */
async function testTestDriveNoLicense() {
  console.log('\n' + '='.repeat(60));
  console.log('TEST SCENARIO 5: Test Drive Booking - No License');
  console.log('='.repeat(60));
  
  const messages = [
    { text: 'Browse cars', step: '1. Start browse flow' },
    { text: 'Tata', step: '2. Provide brand' },
    { text: '8 to 12 lakh', step: '3. Provide budget range' },
    { text: 'SUV', step: '4. Provide car type' },
    { text: '1', step: '5. Select car' },
    { text: '1', step: '6. Choose test drive' },
    { text: 'Priya Sharma', step: '7. Provide name' },
    { text: '9876543211', step: '8. Provide phone number' },
    { text: 'No', step: '9. No driving license' },
    { text: '1', step: '10. Choose showroom visit' },
  ];

  for (const msg of messages) {
    await sendMessage(msg.text, msg.step);
  }
  
  console.log('\n✅ Test Drive No License Test Finished\n');
}

/**
 * Test Scenario 6: Exit and Return to Main Menu
 * Based on Conversation 6 from BROWSE_CAR_CONVERSATIONS.md
 */
async function testExitAndReturn() {
  console.log('\n' + '='.repeat(60));
  console.log('TEST SCENARIO 6: Exit and Return to Main Menu');
  console.log('='.repeat(60));
  
  const messages = [
    { text: 'I want to browse cars', step: '1. Start browse flow' },
    { text: 'back', step: '2. Exit to main menu' },
    { text: 'I want to browse cars', step: '3. Start browse flow again' },
    { text: 'Mahindra', step: '4. Provide brand' },
    { text: 'menu', step: '5. Exit to main menu again' },
  ];

  for (const msg of messages) {
    await sendMessage(msg.text, msg.step);
  }
  
  console.log('\n✅ Exit and Return Test Finished\n');
}

/**
 * Test Scenario 7: Invalid Car Selection
 * Based on Conversation 8 from BROWSE_CAR_CONVERSATIONS.md
 */
async function testInvalidSelection() {
  console.log('\n' + '='.repeat(60));
  console.log('TEST SCENARIO 7: Invalid Car Selection');
  console.log('='.repeat(60));
  
  const messages = [
    { text: 'Browse used cars', step: '1. Start browse flow' },
    { text: 'Nissan', step: '2. Provide brand' },
    { text: '8 lakh', step: '3. Provide budget' },
    { text: 'Sedan', step: '4. Provide car type' },
    { text: '5', step: '5. Select invalid car number (should fail)' },
    { text: '1', step: '6. Select valid car number' },
  ];

  for (const msg of messages) {
    await sendMessage(msg.text, msg.step);
  }
  
  console.log('\n✅ Invalid Selection Test Finished\n');
}

/**
 * Test Scenario 8: Complete Flow with Showroom Visit
 * Based on Conversation 12 from BROWSE_CAR_CONVERSATIONS.md
 */
async function testShowroomVisit() {
  console.log('\n' + '='.repeat(60));
  console.log('TEST SCENARIO 8: Complete Flow with Showroom Visit');
  console.log('='.repeat(60));
  
  const messages = [
    { text: 'Browse used cars', step: '1. Start browse flow' },
    { text: 'MG', step: '2. Provide brand' },
    { text: '12 to 18 lakh', step: '3. Provide budget range' },
    { text: 'SUV', step: '4. Provide car type' },
    { text: '1', step: '5. Select car' },
    { text: '1', step: '6. Choose test drive' },
    { text: 'Amit Patel', step: '7. Provide name' },
    { text: '9876543212', step: '8. Provide phone number' },
    { text: 'Yes', step: '9. Confirm driving license' },
    { text: '1', step: '10. Choose showroom visit' },
  ];

  for (const msg of messages) {
    await sendMessage(msg.text, msg.step);
  }
  
  console.log('\n✅ Showroom Visit Test Finished\n');
}

/**
 * Main test execution
 */
async function main() {
  try {
    console.log('🚀 Starting Complete Browse Used Cars Flow Tests...\n');
    
    // Run all test scenarios
    await testCompleteSequentialFlow();
    await new Promise(resolve => setTimeout(resolve, 3000)); // Wait between scenarios
    
    await testAllInfoAtOnce();
    await new Promise(resolve => setTimeout(resolve, 3000));
    
    await testChangingCriteria();
    await new Promise(resolve => setTimeout(resolve, 3000));
    
    await testNoResults();
    await new Promise(resolve => setTimeout(resolve, 3000));
    
    await testTestDriveNoLicense();
    await new Promise(resolve => setTimeout(resolve, 3000));
    
    await testExitAndReturn();
    await new Promise(resolve => setTimeout(resolve, 3000));
    
    await testInvalidSelection();
    await new Promise(resolve => setTimeout(resolve, 3000));
    
    await testShowroomVisit();
    
    console.log('\n' + '='.repeat(60));
    console.log('✅ ALL TESTS COMPLETED SUCCESSFULLY!');
    console.log('='.repeat(60));
    console.log('\n💡 Check your webhook endpoint to see all responses.');
    console.log(`   Webhook URL: ${process.env.WEBHOOK_URL || 'http://localhost:8000/webhook'}\n`);
    
  } catch (error) {
    console.error('\n❌ Test suite failed:', error);
    process.exit(1);
  }
}

// Run tests
main();

