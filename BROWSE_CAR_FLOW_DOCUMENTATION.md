# Browse Used Car - Complete Conversation Flow Documentation

## Overview
The browse used car flow is an AI-driven conversation system that helps users search for and select used cars. It uses Gemini LLM to understand user intent and guide the conversation through multiple states.

## Flow States

The flow has the following main states:
1. **collecting_criteria** - Collecting search criteria (brand, budget, car type)
2. **showing_cars** - Displaying search results
3. **car_selected** - User has selected a car
4. **test_drive_name** - Collecting name for test drive booking
5. **test_drive_phone** - Collecting phone for test drive booking
6. **test_drive_dl** - Asking about driving license
7. **test_drive_location** - Collecting test drive location preference

---

## Complete Flow Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                    ENTRY POINT                                   │
│  User says: "browse cars", "show me cars", "I want a car", etc.│
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│              STATE: collecting_criteria                         │
│  Flow: browse_car                                               │
│  Step: collecting_criteria                                        │
│  Data: {}                                                        │
└────────────────────────┬────────────────────────────────────────┘
                         │
         ┌───────────────┼───────────────┐
         │               │               │
         ▼               ▼               ▼
    [Budget]        [Brand]         [Car Type]
         │               │               │
         └───────────────┼───────────────┘
                         │
                         ▼
         ┌───────────────────────────────┐
         │  AI Action: collect_info      │
         │  - Extract budget/brand/type  │
         │  - Store in state.data       │
         │  - Ask for missing info       │
         └───────────────┬───────────────┘
                         │
                         ▼
         ┌───────────────────────────────┐
         │  AI Action: search_cars       │
         │  (When budget is valid)        │
         └───────────────┬───────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│              STATE: showing_cars                                 │
│  Flow: browse_car                                                │
│  Step: showing_cars                                               │
│  Data: {                                                          │
│    brand: "Toyota",                                               │
│    budget: [None, 800000],                                        │
│    car_type: null,                                               │
│    cars: [...],                                                   │
│    total_count: 15                                                │
│  }                                                                │
└────────────────────────┬────────────────────────────────────────┘
                         │
         ┌───────────────┼───────────────┐
         │               │               │
         ▼               ▼               ▼
    [Select #]      [Change]        [Car Name]
         │               │               │
         └───────────────┼───────────────┘
                         │
                         ▼
         ┌───────────────────────────────┐
         │  AI Action: select_car        │
         └───────────────┬───────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│              STATE: car_selected                                 │
│  Flow: browse_car                                                │
│  Step: car_selected                                               │
│  Data: {                                                          │
│    ...previous data...,                                           │
│    selected_car: {...}                                           │
│  }                                                                │
└────────────────────────┬────────────────────────────────────────┘
                         │
         ┌───────────────┼───────────────┐
         │               │               │
         ▼               ▼               ▼
    [Test Drive]    [Calculate EMI]  [Change]
         │               │               │
         └───────────────┼───────────────┘
                         │
         ┌───────────────┼───────────────┐
         │               │               │
         ▼               ▼               ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│ Test Drive  │  │  EMI Flow    │  │ Reset to     │
│ Flow        │  │  (switches)  │  │ collecting   │
└──────┬──────┘  └──────────────┘  └──────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────────┐
│              STATE: test_drive_name                              │
│  Step: test_drive_name                                           │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│              STATE: test_drive_phone                              │
│  Step: test_drive_phone                                          │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│              STATE: test_drive_dl                                │
│  Step: test_drive_dl                                             │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│              STATE: test_drive_location                          │
│  Step: test_drive_location                                       │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
         ┌───────────────────────────────┐
         │  Create Test Drive Booking    │
         │  Clear State                   │
         │  Show Confirmation            │
         └───────────────────────────────┘
```

---

## Detailed State Transitions

### 1. Entry & Initialization

**Trigger:** User message with intent "browse_car"

**Actions:**
- Check for exit keywords: "back", "menu", "exit", "cancel", "quit", "stop", "done"
- If exit keyword found → Clear state, return to main menu
- Initialize state:
  ```python
  flow_name: "browse_car"
  step: "collecting_criteria"
  data: {}
  ```

---

### 2. STATE: collecting_criteria

**Purpose:** Collect search criteria (brand, budget, car_type)

**Required Information:**
- **Budget:** REQUIRED (must be valid before searching)
- **Brand:** Optional (can be null for "all brands")
- **Car Type:** Optional (can be null for "all types")
- **Unit Requirement:** Always capture the budget in lakhs. Rupee amounts below ₹1 lakh (e.g., "10 rs") should be rejected and the user must be asked to restate their budget in lakhs.

**Budget Formats Accepted:**
- "5 lakh" → `[500000, 500000]`
- "5 to 10 lakh" → `[500000, 1000000]`
- "under 10 lakh" → `[None, 1000000]`
- "above 5 lakh" → `[500000, None]`
- "10 lakh" → `[1000000, 1000000]`
- "5-10 lakh" → `[500000, 1000000]`
- "₹5 lakh" → `[500000, 500000]`
- "500000" → `[500000, 500000]`
- "5L" or "5 lacs" → `[500000, 500000]`

**AI Actions:**

#### Action: `collect_info`
- **When:** User provides partial information or missing criteria
- **Behavior:**
  - Extract brand/budget/car_type from message
  - Store in `state.data`
  - Ask for missing information
  - **Safeguard:** If budget already exists and is valid, don't ask for it again
- **Response:** AI-generated friendly message asking for missing info
- **Next Step:** `collecting_criteria` (stays in same step)

#### Action: `search_cars`
- **When:** Budget is valid AND all criteria collected (or user wants to search)
- **Prerequisites:** Budget MUST be valid (at least one value not None)
- **Behavior:**
  1. Validate budget exists and is valid
  2. Query database with criteria:
     - `brand` (can be None)
     - `car_type` (can be None)
     - `min_price`, `max_price` from budget
  3. Get total count and cars (limit 10)
  4. Store results in state:
     ```python
     data: {
       ...previous data...,
       cars: [...],  # List of car dicts
       total_count: 15
     }
     ```
  5. Transition to `showing_cars` step
- **Response:** Formatted car list with serial numbers

#### Action: `reset_criteria` or `change_criteria`
- **When:** User wants to start over or change search
- **Behavior:**
  - Clear all criteria: `brand=None`, `budget=None`, `car_type=None`
  - Clear `cars` and `selected_car`
  - Stay in `collecting_criteria` step
- **Response:** "No problem! Let's start fresh. What would you like to search for?"

**Example Conversation:**
```
User: "Under 8 lakhs"
Bot: "Okay, I've noted that you're looking for cars under 8 lakh. 
      To help me narrow down the search, is there a specific brand 
      or car type you have in mind?"

User: "Toyota"
Bot: "Perfect! I have your budget. Which type of car are you 
      interested in? (e.g., Sedan, SUV, Hatchback) Or say 'all types' 
      to see everything."

User: "all types"
Bot: [Searches and shows results]
```

---

### 3. STATE: showing_cars

**Purpose:** Display search results and allow car selection

**Data Available:**
- `cars`: List of car objects (up to 10)
- `total_count`: Total matching cars
- `brand`, `budget`, `car_type`: Search criteria used

**Car Display Format:**
```
Great! I found 5 car(s) for you:

*1. Toyota Camry (2020)*
   💰 Price: ₹7.50 Lakh
   🚗 Type: Sedan
   ⛽ Fuel: Petrol
   🔧 Transmission: Automatic
   📊 Mileage: 25,000 km
   🆔 Reg: ABC1234

*2. Toyota Innova (2019)*
   ...

Please select the *serial number* (1, 2, 3, etc.) of the car you want 
to select, or type 'change' to modify your search criteria.
```

**AI Actions:**

#### Action: `select_car`
- **When:** User provides:
  - Serial number: "1", "2", "3", etc.
  - Car name: "Toyota Camry", "Camry", "Tigor EV", etc. (AI matches to serial number)
- **Behavior:**
  1. Extract car number from message
  2. Validate number is within range (1 to len(cars))
  3. Store selected car:
     ```python
     data: {
       ...previous data...,
       selected_car: {...car object...}
     }
     ```
  4. Transition to `car_selected` step
- **Response:** "Excellent choice! You've selected the *Toyota Camry* 🎉\n\nWhat would you like to do next?\n\n1️⃣ Book a test drive\n2️⃣ Calculate EMI\n3️⃣ Change search criteria"

#### Action: `change_criteria`
- **When:** User says "change", "modify", "different", etc.
- **Behavior:**
  - Clear `cars` and `selected_car`
  - Reset to `collecting_criteria` step
  - Keep existing criteria (user can modify)
- **Response:** AI-generated message about changing criteria

**Example Conversation:**
```
Bot: [Shows car list]

User: "1"
Bot: "Excellent choice! You've selected the *Toyota Camry* 🎉
      What would you like to do next?
      1️⃣ Book a test drive
      2️⃣ Calculate EMI
      3️⃣ Change search criteria"
```

---

### 4. STATE: car_selected

**Purpose:** Handle post-selection actions (test drive, EMI, change)

**Data Available:**
- `selected_car`: The car object user selected
- All previous search data

**AI Actions:**

#### Action: `book_test_drive`
- **When:** User says "test drive", "book test drive", "1", etc.
- **Behavior:**
  - Transition to `test_drive_name` step
- **Response:** "Perfect! Let's get your test drive booked! 🚗💨\n\nTo get started, could you please share your name?"

#### Action: `calculate_emi`
- **When:** User says "emi", "loan", "finance", "2", etc.
- **Behavior:**
  - Check if confirmation needed (`needs_confirmation` flag)
  - If ambiguous → Ask for confirmation
  - If clear → Switch to EMI flow
  - Clear current state
  - Initialize EMI flow with `selected_car` data
- **Response:** Confirmation message or direct switch to EMI flow

#### Action: `change_criteria`
- **When:** User wants to change search
- **Behavior:**
  - Clear all data
  - Reset to `collecting_criteria` step
- **Response:** "No problem! Let's start fresh. What would you like to search for?"

**Example Conversation:**
```
Bot: "Excellent choice! You've selected the *Toyota Camry* 🎉
      What would you like to do next?
      1️⃣ Book a test drive
      2️⃣ Calculate EMI
      3️⃣ Change search criteria"

User: "test drive"
Bot: "Perfect! Let's get your test drive booked! 🚗💨
      To get started, could you please share your name?"
```

---

### 5. Test Drive Booking Flow

**States:** `test_drive_name` → `test_drive_phone` → `test_drive_dl` → `test_drive_location`

#### STATE: test_drive_name

**Purpose:** Collect user's name

**AI Action:** `collect_info`
- Extract name from message
- Store in `state.data.test_drive_name`
- Transition to `test_drive_phone`

**Response:** "Thanks, {name}! Could you please share your phone number?"

---

#### STATE: test_drive_phone

**Purpose:** Collect user's phone number

**AI Action:** `collect_info`
- Extract phone number from message
- Store in `state.data.test_drive_phone`
- Transition to `test_drive_dl`

**Response:** "Great! Do you have a valid driver's license?"

---

#### STATE: test_drive_dl

**Purpose:** Check if user has driving license

**AI Action:** `collect_info`
- Extract yes/no from message:
  - Yes: "yes", "yep", "yeah", "sure", "i have", "i do"
  - No: "no", "nope", "nah", "i don't", "i don't have"
- Store in `state.data.test_drive_has_dl` (boolean)
- Transition to `test_drive_location`

**Response:** "Perfect! Where would you prefer the test drive?\n\n1️⃣ At our showroom\n2️⃣ Home pickup"

---

#### STATE: test_drive_location

**Purpose:** Collect test drive location preference

**AI Action:** `collect_info` or `validate_and_continue`
- Extract location:
  - "showroom", "1", "at showroom" → `"showroom"`
  - "home", "pickup", "2", "home pickup" → `"home"`
- Store in `state.data.test_drive_location`
- **All information collected** → Create booking

**Booking Creation:**
```python
booking_id = await car_db.create_test_drive_booking(
    user_name=test_drive_name,
    phone_number=test_drive_phone,
    car_id=selected_car["id"],
    has_dl=test_drive_has_dl,
    location_type=test_drive_location  # "showroom" or "home"
)
```

**After Booking:**
- Clear conversation state
- Return confirmation message

**Response:**
```
🎉 *Test Drive Booked Successfully!*

*Car:* Toyota Camry (2020)
*Name:* John Doe
*Phone:* 9876543210
*Location:* at our showroom
*Booking ID:* #12345

Our team will contact you shortly to confirm the details with your 
driving license. We're excited to show you this amazing car! 🚗✨

Is there anything else I can help you with?
```

---

## Special Behaviors

### Exit Keywords
At any point, user can say: "back", "menu", "main menu", "exit", "cancel", "quit", "stop", "done"
- **Action:** Clear state, return to main menu

### "All" Requests
- "all types", "any type" → `car_type = null`
- "all brands", "any brand" → `brand = null`

### Budget Validation
- Budget is stored as `[min, max]` in rupees
- Valid if at least one value is not None
- Budget is REQUIRED before searching
- Once valid, never ask again (safeguard prevents this)

### AI-Driven Decisions
- All decisions are made by Gemini LLM based on system prompts
- AI understands context and conversation history
- AI extracts information from natural language
- AI generates natural, friendly responses

---

## Data Structure

### State Data Structure
```python
{
    "brand": str | None,              # e.g., "Toyota" or None for all
    "budget": [float, float] | None,  # [min, max] in rupees
    "car_type": str | None,           # e.g., "Sedan" or None for all
    "cars": [dict, ...],              # List of car objects (when showing results)
    "total_count": int,               # Total matching cars
    "selected_car": dict,             # Selected car object
    "test_drive_name": str,           # For test drive booking
    "test_drive_phone": str,          # For test drive booking
    "test_drive_has_dl": bool,        # For test drive booking
    "test_drive_location": str        # "showroom" or "home"
}
```

### Car Object Structure
```python
{
    "id": int,
    "brand": str,
    "model": str,
    "variant": str | None,
    "year": int | None,
    "price": float,                  # In rupees
    "type": str,                      # e.g., "Sedan", "SUV"
    "fuel_type": str,                 # e.g., "Petrol", "Diesel"
    "transmission": str,              # e.g., "Automatic", "Manual"
    "mileage": int,                   # In km
    "registration_number": str
}
```

---

## Error Handling

### No Cars Found
- **When:** Search returns 0 cars
- **Response:** "I couldn't find any cars matching your exact criteria. 😔\n\nWould you like to adjust your search?"
- **State:** Remains in `collecting_criteria`

### Invalid Car Selection
- **When:** User selects number outside range
- **Response:** "Please select a number between 1 and {count}. Or type 'change' to modify your search criteria."
- **State:** Remains in `showing_cars`

### Database Errors
- **When:** Database query fails
- **Response:** "I encountered an issue searching for cars. Please try again later. Error: {error}"
- **State:** Remains in current step

### Test Drive Booking Errors
- **When:** Booking creation fails
- **Response:** "I encountered an error booking your test drive. Please try again or contact us directly. Error: {error}"
- **State:** Remains in `test_drive_location`

---

## Flow Switching

### To EMI Flow
- **Trigger:** User says "emi", "loan", "finance" in `car_selected` state
- **Confirmation:** May ask for confirmation if intent is ambiguous
- **Data Passed:** `selected_car` object
- **State Cleared:** Current browse_car state is cleared

### From Other Flows
- If user is in another flow and says "browse cars", the old flow state is cleared
- New browse_car state is initialized fresh

---

## AI System Prompts

The flow uses different system prompts based on current step:

1. **collecting_criteria:** Focuses on extracting brand, budget, car_type
2. **showing_cars:** Focuses on car selection and matching car names to numbers
3. **car_selected:** Focuses on next actions (test drive, EMI, change)
4. **test_drive_***:** Focuses on collecting test drive information

Each prompt includes:
- Current situation (step, collected data)
- Available options (brands, types, cars)
- User's message
- Task instructions
- Expected JSON response format

---

## Example Complete Flow

```
User: "I want to browse cars"
Bot: "I'd be happy to help you find the perfect car! 
      What's your budget range? (e.g., '5 to 10 lakh', 'under 8 lakh', '10 lakh')"

User: "Under 8 lakhs"
Bot: "Okay, I've noted that you're looking for cars under 8 lakh. 
      To help me narrow down the search, is there a specific brand 
      or car type you have in mind?"

User: "Toyota"
Bot: "Perfect! I have your budget. Which type of car are you 
      interested in? (e.g., Sedan, SUV, Hatchback) Or say 'all types' 
      to see everything."

User: "all types"
Bot: "Great! I found 5 car(s) for you:
      *1. Toyota Camry (2020)*
         💰 Price: ₹7.50 Lakh
         ...
      *2. Toyota Innova (2019)*
         ...
      Please select the *serial number* (1, 2, 3, etc.)..."

User: "1"
Bot: "Excellent choice! You've selected the *Toyota Camry* 🎉
      What would you like to do next?
      1️⃣ Book a test drive
      2️⃣ Calculate EMI
      3️⃣ Change search criteria"

User: "test drive"
Bot: "Perfect! Let's get your test drive booked! 🚗💨
      To get started, could you please share your name?"

User: "John Doe"
Bot: "Thanks, John Doe! Could you please share your phone number?"

User: "9876543210"
Bot: "Great! Do you have a valid driver's license?"

User: "yes"
Bot: "Perfect! Where would you prefer the test drive?
      1️⃣ At our showroom
      2️⃣ Home pickup"

User: "showroom"
Bot: "🎉 *Test Drive Booked Successfully!*
      *Car:* Toyota Camry (2020)
      *Name:* John Doe
      *Phone:* 9876543210
      *Location:* at our showroom
      *Booking ID:* #12345
      Our team will contact you shortly to confirm the details 
      with your driving license. We're excited to show you this 
      amazing car! 🚗✨
      Is there anything else I can help you with?"
```

---

## Key Features

1. **AI-Driven:** Uses Gemini LLM for natural language understanding
2. **Context-Aware:** Remembers previous conversation and collected data
3. **Flexible Input:** Accepts budget in multiple formats
4. **Smart Extraction:** Extracts information from natural language
5. **Safeguards:** Prevents asking for already-provided information
6. **Error Handling:** Graceful handling of edge cases
7. **State Management:** Proper state transitions and data persistence
8. **User-Friendly:** Natural, conversational responses

---

## Technical Implementation

### Main Function
```python
async def handle_browse_car_flow(
    user_id: str,
    message: str,
    intent_result: Any
) -> str
```

### AI Analysis Function
```python
async def process_browse_car_message(
    message: str,
    conversation_context: Dict[str, Any],
    available_brands: list,
    available_types: list,
    available_cars: Optional[list] = None
) -> Dict[str, Any]
```

### State Management
- Uses `ConversationManager` for state persistence
- State stored in memory (can be extended to database)
- State includes: `flow_name`, `step`, `data`, `last_updated`

---

## Notes

- Budget is the ONLY required field before searching
- Brand and car_type can be null (shows all)
- AI can extract multiple pieces of information from a single message
- Test drive booking requires all 4 fields: name, phone, has_dl, location
- Flow can be exited at any time with exit keywords
- State is cleared after test drive booking completion

