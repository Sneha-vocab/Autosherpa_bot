# Context Switching Analysis and Fixes

## Overview
This document analyzes the context switching, intent extraction, and routing mechanisms in the system and documents the issues found and fixes applied.

## Issues Identified

### 1. **Intent Result Not Passed to Flow Handlers** ✅ FIXED
**Problem:**
- When a user was already in a flow (browse_car, car_valuation, emi, service_booking), the flow handlers were called with `intent_result=None` instead of the actual `intent_result` object.
- This prevented flow handlers from using valuable intent information (entities, summary, confidence) for better context understanding.

**Location:** `main.py` lines 553, 570, 587, 604

**Impact:**
- Flow handlers couldn't leverage extracted entities from the intent result
- Reduced context awareness within flows
- Missed opportunities for better user understanding

**Fix:**
- Changed all flow handler calls to pass `intent_result` instead of `None`
- This allows flow handlers to use intent information for better decision-making

### 2. **Flow Switch Detection Without Confidence Check** ✅ FIXED
**Problem:**
- Flow switching was triggered based solely on intent name matching, without considering confidence levels
- Low-confidence intent detections could trigger incorrect flow switches

**Location:** `main.py` lines 468-471

**Impact:**
- Potential false positives in flow switching
- User could be incorrectly routed to a different flow if AI had low confidence

**Fix:**
- Added confidence threshold check (>= 0.5) before considering flow switches
- Only switches flows if AI is reasonably confident about the intent
- Prevents accidental flow switches due to low-confidence detections

## Current Context Switching Flow

### 1. Intent Extraction (Always First)
```python
intent_result = await extract_intent(text)
```
- Extracts intent, summary, confidence, and entities
- Uses Gemini AI with comprehensive system prompts
- Handles variations, slang, and informal language

### 2. Flow Switch Detection
```python
# Check if user wants to switch flows
if state and state.flow_name:
    detected_intent = intent_result.intent.lower()
    confidence = intent_result.confidence
    
    # Only switch if confidence >= 0.5
    if detected_intent == "browse_car" and confidence >= 0.5:
        # Clear old state and switch
```

**Logic:**
- Compares detected intent with current flow
- Only switches if:
  1. Detected intent differs from current flow
  2. Confidence is >= 0.5 (reasonable confidence)
- Clears old state completely before switching
- Routes to new flow with fresh state

### 3. Flow Routing
**If user is in a flow:**
- Routes to appropriate flow handler
- Passes `intent_result` for context awareness
- Flow handler continues conversation in that flow

**If user is not in a flow:**
- Routes based on detected intent
- Only routes if confidence >= 0.5
- Initializes new flow state

**If intent is "general" or confidence < 0.5:**
- Falls through to generic response generation
- Uses `generate_response()` for car-related or out-of-context queries

## State Management

### State Clearing
- `conversation_manager.clear_state()` completely removes:
  - `flow_name`
  - `step`
  - `data` dictionary (all collected information)
  - `pending_flow_switch`

### Flow Handler State Initialization
Each flow handler checks:
```python
if state is None or state.flow_name != "flow_name":
    # Clear old state if switching from another flow
    if state and state.flow_name != "flow_name":
        conversation_manager.clear_state(user_id)
    # Create fresh state
    conversation_manager.set_state(...)
```

**Note:** Since `main.py` already clears state before routing during flow switches, flow handlers typically receive `state = None` and create fresh state.

## Intent Extraction Quality

### System Prompt Features
- Comprehensive examples for each intent type
- Emphasis on understanding intent, not just keywords
- Handles variations, slang, and informal language
- Context-aware understanding

### Supported Intents
1. `browse_car` - User wants to browse/search for used cars
2. `car_valuation` - User wants to know car value/price
3. `emi` - User wants to calculate EMI/loan/financing
4. `service_booking` - User wants to book service/repair
5. `general` - General car-related or out-of-context queries

## Verification

### Flow Switch Detection
✅ Intent extraction happens first (before state check)
✅ Flow switch detection compares detected intent with current flow
✅ Confidence threshold prevents false switches
✅ State is properly cleared before switching
✅ New state is created correctly after switch

### Intent Result Passing
✅ Intent result is passed to flow handlers during flow switches
✅ Intent result is passed to flow handlers when continuing in flow
✅ Flow handlers can use intent information for better context

### State Management
✅ State is properly cleared during flow switches
✅ Flow handlers correctly initialize state when needed
✅ No double-clearing issues (main.py clears before routing)

## Recommendations

1. **Monitor Confidence Levels**: Track confidence levels in logs to identify cases where intent detection might need improvement
2. **Entity Extraction**: Flow handlers should leverage `intent_result.entities` for pre-filling forms or extracting information
3. **Low Confidence Handling**: Consider asking for clarification when confidence is very low (< 0.3) instead of making assumptions
4. **Flow Switch Confirmation**: For critical flows, consider adding confirmation prompts before switching (already implemented for EMI flow)

## Testing Scenarios

### Test Case 1: Flow Switch with High Confidence
- User in `browse_car` flow
- User says "I want to know my car's value"
- Expected: AI detects `car_valuation` with high confidence
- Expected: System switches to `car_valuation` flow
- Expected: Old state is cleared, new state is created

### Test Case 2: Flow Switch with Low Confidence
- User in `browse_car` flow
- User says ambiguous message
- Expected: AI detects intent with confidence < 0.5
- Expected: System does NOT switch flows
- Expected: Continues in current flow

### Test Case 3: Intent Result Usage
- User in `browse_car` flow
- User says "I want a Honda under 10 lakh"
- Expected: Intent result contains entities (brand: "Honda", budget: 1000000)
- Expected: Flow handler receives intent_result
- Expected: Flow handler uses entities to pre-fill search criteria

## Conclusion

The context switching mechanism is now properly implemented with:
- ✅ Intent extraction happening first
- ✅ Proper flow switch detection with confidence checks
- ✅ Intent result passed to all flow handlers
- ✅ Proper state management during switches
- ✅ Robust error handling

The system should now handle context switching correctly with proper intent extraction and routing.

