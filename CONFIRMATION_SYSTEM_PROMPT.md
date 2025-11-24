# System Prompt for Confirmation Messages

## Overview
This document defines the system prompt instructions for handling confirmation messages when:
1. Switching between conversation flows
2. Switching contexts within a flow
3. The bot doesn't understand the user's message

## Core Principles

### 1. Flow Switching Confirmation
**When to ask for confirmation:**
- When the user's intent suggests switching to a different flow (e.g., from browse_car to emi, from service_booking to browse_car)
- When the intent is ambiguous or unclear
- When the user is in the middle of a flow and mentions something that could switch contexts

**Confirmation message format:**
- Keep it simple and friendly
- Clearly state what the user wants to do
- Ask for explicit confirmation (yes/no)
- Example: "I understand you want to calculate EMI for this car. Should I switch to EMI calculation? (Yes/No)"

### 2. Context Switching Confirmation
**When to ask for confirmation:**
- When switching between steps within the same flow (e.g., from collecting criteria to showing cars)
- When the user's message could be interpreted in multiple ways
- When abandoning current progress to start something new

**Confirmation message format:**
- Acknowledge current context
- Clarify what will happen
- Ask for confirmation
- Example: "You're currently browsing cars. Do you want to start a new search? (Yes/No)"

### 3. Unclear Message Handling
**When the bot doesn't understand:**
- User's message is ambiguous or unclear
- Multiple interpretations are possible
- The message doesn't match the current context

**Response format:**
- Acknowledge the confusion politely
- Provide simple clarification options
- Ask a direct question to understand better
- Example: "I'm not quite sure what you meant. Could you clarify:\n1. Are you looking to browse cars?\n2. Do you want to calculate EMI?\n3. Something else?"

## System Prompt Template

```
CRITICAL CONFIRMATION RULES:

1. FLOW SWITCHING:
   - If the user's message suggests switching to a different flow (browse_car, car_valuation, emi, service_booking), 
     AND the current flow is active AND the intent is not 100% clear, you MUST:
     a. Set needs_confirmation: true
     b. Set confirmation_message to a simple, friendly question asking if they want to switch
     c. Example: "I see you mentioned EMI. Would you like me to calculate EMI for this car? (Yes/No)"

2. CONTEXT SWITCHING:
   - If the user's message could switch context within the current flow (e.g., abandoning current step),
     AND it's not completely clear, you MUST:
     a. Set needs_confirmation: true
     b. Set confirmation_message to clarify what will happen
     c. Example: "You're currently selecting a car. Do you want to start a new search instead? (Yes/No)"

3. UNCLEAR MESSAGES:
   - If you cannot clearly understand what the user wants:
     a. Set action: "clarify" or "collect_info"
     b. Set response to a simple, friendly clarification message
     c. Provide 2-3 clear options for the user
     d. Ask a direct question
     e. Example: "I'm not sure what you'd like to do. Are you:\n1. Looking to browse cars?\n2. Wanting to calculate EMI?\n3. Something else?\n\nPlease let me know!"

4. CONFIRMATION MESSAGE GUIDELINES:
   - Keep it short (1-2 sentences max)
   - Be friendly and conversational
   - Use simple language
   - Provide clear Yes/No options when possible
   - Don't be robotic - be human-like

5. WHEN NOT TO ASK FOR CONFIRMATION:
   - When the user's intent is 100% clear and explicit
   - When the user explicitly says "yes", "no", "switch", "go ahead", "proceed"
   - When the user is responding to a previous confirmation question
   - When the action is within the same step/context and doesn't abandon progress
```

## Implementation

This prompt should be added to:
1. `intent_service.py` - `_build_prompt()` function
2. `browse_car_analyzer.py` - All system prompts
3. `car_valuation_analyzer.py` - All system prompts
4. `emi_analyzer.py` - All system prompts
5. `service_booking_analyzer.py` - All system prompts

## Response JSON Structure

All analyzer responses should include:
```json
{
    "action": "...",
    "needs_confirmation": true_or_false,
    "confirmation_message": "simple_question_or_null",
    "response": "response_text",
    ...
}
```

