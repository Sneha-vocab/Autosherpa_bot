# Complete Browse Used Cars Flow Testing Guide

This guide explains how to test the complete browse used cars functionality.

## Prerequisites

1. **Python Server Running**: The FastAPI server must be running on port 8000
2. **Emulator Running**: The WhatsApp emulator must be running on port 4004
3. **Database**: Ensure the database is initialized with car data

## Quick Start

### Step 1: Start the Emulator
```bash
npm start
```

This starts the WhatsApp emulator on `http://localhost:4004`

### Step 2: Start the Python Server
In a separate terminal:
```bash
python main.py
```

This starts the FastAPI server on `http://localhost:8000`

### Step 3: Run the Complete Test Suite
In a third terminal:
```bash
npm run test:browse
```

Or directly:
```bash
node test_browse_car_complete.js
```

## Test Scenarios

The test script runs 8 comprehensive scenarios:

### Scenario 1: Complete Sequential Flow
- User provides information step by step (brand → budget → type)
- Selects a car
- Books a test drive with all details
- Completes booking with home pickup

### Scenario 2: All Information at Once
- User provides brand, budget, and type in a single message
- Selects a car
- Chooses EMI calculation

### Scenario 3: Changing Criteria Mid-Flow
- User starts a search
- Changes criteria mid-conversation
- Completes search with new criteria

### Scenario 4: No Results Handling
- User searches for a rare brand with low budget
- System handles no results gracefully
- User changes brand and gets results

### Scenario 5: Test Drive Booking - No License
- User books test drive without a driving license
- System handles this case appropriately
- Completes booking with showroom visit

### Scenario 6: Exit and Return to Main Menu
- User exits browse flow mid-conversation
- Returns to main menu
- Starts browse flow again

### Scenario 7: Invalid Car Selection
- User selects invalid car number
- System handles error gracefully
- User selects valid car number

### Scenario 8: Complete Flow with Showroom Visit
- Complete flow from start to finish
- Books test drive with showroom visit option
- All details collected and booking confirmed

## What to Check

While the tests are running, monitor:

1. **Emulator Terminal**: Should show messages being sent
2. **Python Server Terminal**: Should show:
   - Webhook requests received
   - Intent extraction results
   - Flow state transitions
   - Database queries
   - Response generation

3. **Expected Behavior**:
   - Each user message should receive an appropriate bot response
   - Flow should progress through states correctly
   - Test drive bookings should be created in database
   - Error cases should be handled gracefully

## Test Output

The test script will:
- Print each step being executed
- Show the user message being sent
- Indicate success/failure for each message
- Provide summary at the end

## Troubleshooting

### Messages not being received
- Check that emulator is running: `http://localhost:4004`
- Check that Python server is running: `http://localhost:8000`
- Verify `WEBHOOK_URL` in `.env` points to `http://localhost:8000/webhook`

### Database errors
- Ensure database is initialized: `python main.py` (auto-initializes on startup)
- Check database connection settings in `.env`

### Flow not progressing
- Check Python server logs for errors
- Verify conversation state is being managed correctly
- Check that car data exists in database for test scenarios

## Manual Testing

You can also test manually using the emulator UI:
1. Open `http://localhost:4005` (emulator UI)
2. Send messages manually
3. Observe responses in real-time

## Test Data Requirements

The database should have cars matching these criteria:
- **Maruti** brand, **Sedan** type, **5-8 lakh** budget
- **Honda** brand, **SUV** type, **under 15 lakh** budget
- **Toyota** brand, **Hatchback** type, **10-15 lakh** budget
- **Ferrari** brand (should return no results for low budget)
- **Hyundai** brand, **Sedan** type, **5 lakh** budget
- **Tata** brand, **SUV** type, **8-12 lakh** budget
- **Nissan** brand, **Sedan** type, **8 lakh** budget
- **MG** brand, **SUV** type, **12-18 lakh** budget

## Next Steps

After running tests:
1. Review server logs for any errors
2. Check database for created test drive bookings
3. Verify all conversation flows completed successfully
4. Test edge cases manually if needed

