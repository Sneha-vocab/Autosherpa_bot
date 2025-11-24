# Browse Used Car - Conversation Examples

This document contains a comprehensive set of conversation examples for the "Browse Used Car" functionality. These examples demonstrate different user interaction patterns and edge cases.

---

## Conversation 1: Basic Sequential Flow

**Scenario:** User provides information step by step (brand → budget → type)

```
User: I want to browse used cars
Bot: Great! I'd be happy to help you find the perfect used car! 🚗

Which brand are you interested in?

User: Maruti
Bot: Perfect! I see you're interested in Maruti cars. That's a great choice! 👍

What's your budget range?

User: 5 to 8 lakh
Bot: Excellent! So you're looking for a Maruti car within your budget. 🎯

What type of car are you looking for?

User: Sedan
Bot: Great! I found 3 car(s) for you:

*1. Maruti Swift Dzire VDI (2019)*
   💰 Price: ₹5.50 Lakh
   🚗 Type: Sedan
   ⛽ Fuel: Diesel
   🔧 Transmission: Manual
   📊 Mileage: 45,000 km
   🆔 Reg: MH01AB1234

*2. Maruti Ciaz ZDI Plus (2020)*
   💰 Price: ₹7.20 Lakh
   🚗 Type: Sedan
   ⛽ Fuel: Diesel
   🔧 Transmission: Manual
   📊 Mileage: 38,000 km
   🆔 Reg: MH01CD5678

*3. Maruti Dzire VDI (2018)*
   💰 Price: ₹6.80 Lakh
   🚗 Type: Sedan
   ⛽ Fuel: Diesel
   🔧 Transmission: Manual
   📊 Mileage: 52,000 km
   🆔 Reg: MH01EF9012

Please reply with the *number* of the car you're interested in, or type 'change' to modify your search criteria.

User: 2
Bot: Excellent choice! You've selected the *Maruti Ciaz ZDI Plus* 🎉

What would you like to do next?

1️⃣ Book a test drive
2️⃣ Calculate EMI
3️⃣ Change search criteria

Just reply with '1', '2', or '3'!

User: 1
Bot: Perfect! Let's get your test drive booked! 🚗💨

To get started, could you please share your name?

User: Rajesh Kumar
Bot: Nice to meet you, Rajesh Kumar! 👋

Could you please share your phone number?

User: 9876543210
Bot: Got it! 📱

Do you have a valid driving license? (Yes/No)

User: Yes
Bot: Perfect! ✅

Where would you prefer the test drive?

1️⃣ Showroom visit
2️⃣ Home pickup

Just reply with '1' or '2'!

User: 2
Bot: 🎉 *Test Drive Booked Successfully!*

*Car:* Maruti Ciaz ZDI Plus (2020)
*Name:* Rajesh Kumar
*Phone:* 9876543210
*Location:* with home pickup
*Booking ID:* #12345

Our team will contact you shortly to confirm the details with your driving license. We're excited to show you this amazing car! 🚗✨

Is there anything else I can help you with?
```

---

## Conversation 2: All Information at Once

**Scenario:** User provides brand, budget, and type in a single message

```
User: I'm looking for a Honda SUV under 15 lakh
Bot: Great! I found 2 car(s) for you:

*1. Honda CR-V EX (2019)*
   💰 Price: ₹12.50 Lakh
   🚗 Type: SUV
   ⛽ Fuel: Petrol
   🔧 Transmission: Automatic
   📊 Mileage: 35,000 km
   🆔 Reg: MH01GH3456

*2. Honda City VX (2021)*
   💰 Price: ₹14.20 Lakh
   🚗 Type: SUV
   ⛽ Fuel: Petrol
   🔧 Transmission: CVT
   📊 Mileage: 28,000 km
   🆔 Reg: MH01IJ7890

Please reply with the *number* of the car you're interested in, or type 'change' to modify your search criteria.

User: 1
Bot: Excellent choice! You've selected the *Honda CR-V EX* 🎉

What would you like to do next?

1️⃣ Book a test drive
2️⃣ Calculate EMI
3️⃣ Change search criteria

Just reply with '1', '2', or '3'!

User: 2
[Transitions to EMI flow]
```

---

## Conversation 3: Changing Criteria Mid-Flow

**Scenario:** User wants to modify search criteria after seeing results

```
User: Show me Toyota cars
Bot: Perfect! I see you're interested in Toyota cars. That's a great choice! 👍

What's your budget range?

User: 10 lakh
Bot: Excellent! So you're looking for a Toyota car within your budget. 🎯

What type of car are you looking for?

User: Hatchback
Bot: Great! I found 1 car(s) for you:

*1. Toyota Etios GD (2017)*
   💰 Price: ₹9.80 Lakh
   🚗 Type: Hatchback
   ⛽ Fuel: Diesel
   🔧 Transmission: Manual
   📊 Mileage: 60,000 km
   🆔 Reg: MH01KL1234

Please reply with the *number* of the car you're interested in, or type 'change' to modify your search criteria.

User: change
Bot: No problem! Let's start fresh. 🔄

What would you like to change? Brand, Budget, or Car type?

User: I want to change the budget to 15 lakh
Bot: Perfect! I see you're interested in Toyota cars. That's a great choice! 👍

What's your budget range?

User: 15 lakh
Bot: Excellent! So you're looking for a Toyota car within your budget. 🎯

What type of car are you looking for?

User: Hatchback
Bot: Great! I found 3 car(s) for you:

*1. Toyota Etios GD (2017)*
   💰 Price: ₹9.80 Lakh
   🚗 Type: Hatchback
   ⛽ Fuel: Diesel
   🔧 Transmission: Manual
   📊 Mileage: 60,000 km
   🆔 Reg: MH01KL1234

*2. Toyota Yaris VX (2020)*
   💰 Price: ₹12.50 Lakh
   🚗 Type: Hatchback
   ⛽ Fuel: Petrol
   🔧 Transmission: CVT
   📊 Mileage: 30,000 km
   🆔 Reg: MH01MN5678

*3. Toyota Glanza V (2021)*
   💰 Price: ₹14.20 Lakh
   🚗 Type: Hatchback
   ⛽ Fuel: Petrol
   🔧 Transmission: Manual
   📊 Mileage: 25,000 km
   🆔 Reg: MH01OP9012

Please reply with the *number* of the car you're interested in, or type 'change' to modify your search criteria.
```

---

## Conversation 4: No Results Found

**Scenario:** User's criteria don't match any available cars

```
User: I want a Ferrari under 5 lakh
Bot: Perfect! I see you're interested in Ferrari cars. That's a great choice! 👍

What's your budget range?

User: 5 lakh
Bot: Excellent! So you're looking for a Ferrari car within your budget. 🎯

What type of car are you looking for?

User: Sedan
Bot: I couldn't find any cars matching your exact criteria. 😔

Would you like to:
1. Try a different brand
2. Adjust your budget
3. Change the car type

Just let me know what you'd like to change!

User: Let me try a different brand - Hyundai
Bot: Perfect! I see you're interested in Hyundai cars. That's a great choice! 👍

What's your budget range?

User: 5 lakh
Bot: Excellent! So you're looking for a Hyundai car within your budget. 🎯

What type of car are you looking for?

User: Sedan
Bot: Great! I found 2 car(s) for you:

*1. Hyundai Verna SX (2018)*
   💰 Price: ₹4.80 Lakh
   🚗 Type: Sedan
   ⛽ Fuel: Diesel
   🔧 Transmission: Manual
   📊 Mileage: 55,000 km
   🆔 Reg: MH01QR3456

*2. Hyundai Xcent SX (2017)*
   💰 Price: ₹4.50 Lakh
   🚗 Type: Sedan
   ⛽ Fuel: Petrol
   🔧 Transmission: Manual
   📊 Mileage: 62,000 km
   🆔 Reg: MH01ST7890

Please reply with the *number* of the car you're interested in, or type 'change' to modify your search criteria.
```

---

## Conversation 5: Test Drive Booking - No License

**Scenario:** User doesn't have a driving license but still wants to book test drive

```
User: Browse cars
Bot: Great! I'd be happy to help you find the perfect used car! 🚗

Which brand are you interested in?

User: Tata
Bot: Perfect! I see you're interested in Tata cars. That's a great choice! 👍

What's your budget range?

User: 8 to 12 lakh
Bot: Excellent! So you're looking for a Tata car within your budget. 🎯

What type of car are you looking for?

User: SUV
Bot: Great! I found 2 car(s) for you:

*1. Tata Harrier XZ (2020)*
   💰 Price: ₹10.50 Lakh
   🚗 Type: SUV
   ⛽ Fuel: Diesel
   🔧 Transmission: Manual
   📊 Mileage: 40,000 km
   🆔 Reg: MH01UV1234

*2. Tata Nexon XZ+ (2021)*
   💰 Price: ₹11.20 Lakh
   🚗 Type: SUV
   ⛽ Fuel: Electric
   🔧 Transmission: Automatic
   📊 Mileage: 22,000 km
   🆔 Reg: MH01WX5678

Please reply with the *number* of the car you're interested in, or type 'change' to modify your search criteria.

User: 1
Bot: Excellent choice! You've selected the *Tata Harrier XZ* 🎉

What would you like to do next?

1️⃣ Book a test drive
2️⃣ Calculate EMI
3️⃣ Change search criteria

Just reply with '1', '2', or '3'!

User: 1
Bot: Perfect! Let's get your test drive booked! 🚗💨

To get started, could you please share your name?

User: Priya Sharma
Bot: Nice to meet you, Priya Sharma! 👋

Could you please share your phone number?

User: 9876543211
Bot: Got it! 📱

Do you have a valid driving license? (Yes/No)

User: No
Bot: No worries! You can still book a test drive, but you'll need to bring a valid license on the day. 📝

Where would you prefer the test drive?

1️⃣ Showroom visit
2️⃣ Home pickup

Just reply with '1' or '2'!

User: 1
Bot: 🎉 *Test Drive Booked Successfully!*

*Car:* Tata Harrier XZ (2020)
*Name:* Priya Sharma
*Phone:* 9876543211
*Location:* at our showroom
*Booking ID:* #12346

Our team will contact you shortly to confirm the details and bring a valid driving license. We're excited to show you this amazing car! 🚗✨

Is there anything else I can help you with?
```

---

## Conversation 6: Exit and Return to Main Menu

**Scenario:** User wants to exit the browse flow and return to main menu

```
User: I want to browse cars
Bot: Great! I'd be happy to help you find the perfect used car! 🚗

Which brand are you interested in?

User: back
Bot: Sure! How can I help you today? 😊

You can:
• Browse used cars
• Get car valuation
• Calculate EMI
• Book a service

What would you like to do?

User: I want to browse cars
Bot: Great! I'd be happy to help you find the perfect used car! 🚗

Which brand are you interested in?

User: Mahindra
Bot: Perfect! I see you're interested in Mahindra cars. That's a great choice! 👍

What's your budget range?

User: menu
Bot: Sure! How can I help you today? 😊

You can:
• Browse used cars
• Get car valuation
• Calculate EMI
• Book a service

What would you like to do?
```

---

## Conversation 7: Budget Range Variations

**Scenario:** Different ways users express budget

```
User: Show me cars
Bot: Great! I'd be happy to help you find the perfect used car! 🚗

Which brand are you interested in?

User: Ford
Bot: Perfect! I see you're interested in Ford cars. That's a great choice! 👍

What's your budget range?

User: between 6 and 10 lakh
Bot: Excellent! So you're looking for a Ford car within your budget. 🎯

What type of car are you looking for?

User: Sedan
Bot: [Shows results...]

---

User: Show me cars
Bot: Great! I'd be happy to help you find the perfect used car! 🚗

Which brand are you interested in?

User: Skoda
Bot: Perfect! I see you're interested in Skoda cars. That's a great choice! 👍

What's your budget range?

User: upto 20 lakh
Bot: Excellent! So you're looking for a Skoda car within your budget. 🎯

What type of car are you looking for?

User: Sedan
Bot: [Shows results...]

---

User: Show me cars
Bot: Great! I'd be happy to help you find the perfect used car! 🚗

Which brand are you interested in?

User: Volkswagen
Bot: Perfect! I see you're interested in Volkswagen cars. That's a great choice! 👍

What's your budget range?

User: under 12 lakh
Bot: Excellent! So you're looking for a Volkswagen car within your budget. 🎯

What type of car are you looking for?

User: Hatchback
Bot: [Shows results...]
```

---

## Conversation 8: Invalid Car Selection

**Scenario:** User selects invalid car number

```
User: Browse used cars
Bot: Great! I'd be happy to help you find the perfect used car! 🚗

Which brand are you interested in?

User: Nissan
Bot: Perfect! I see you're interested in Nissan cars. That's a great choice! 👍

What's your budget range?

User: 8 lakh
Bot: Excellent! So you're looking for a Nissan car within your budget. 🎯

What type of car are you looking for?

User: Sedan
Bot: Great! I found 2 car(s) for you:

*1. Nissan Sunny XV (2018)*
   💰 Price: ₹7.50 Lakh
   🚗 Type: Sedan
   ⛽ Fuel: Petrol
   🔧 Transmission: Manual
   📊 Mileage: 48,000 km
   🆔 Reg: MH01YZ1234

*2. Nissan Micra XV (2019)*
   💰 Price: ₹7.80 Lakh
   🚗 Type: Sedan
   ⛽ Fuel: Diesel
   🔧 Transmission: Manual
   📊 Mileage: 42,000 km
   🆔 Reg: MH01AB5678

Please reply with the *number* of the car you're interested in, or type 'change' to modify your search criteria.

User: 5
Bot: Please select a number between 1 and 2. Or type 'change' to modify your search criteria.

User: 1
Bot: Excellent choice! You've selected the *Nissan Sunny XV* 🎉

What would you like to do next?

1️⃣ Book a test drive
2️⃣ Calculate EMI
3️⃣ Change search criteria

Just reply with '1', '2', or '3'!
```

---

## Conversation 9: Multiple Criteria Changes

**Scenario:** User changes multiple criteria before finalizing

```
User: I want to buy a car
Bot: Great! I'd be happy to help you find the perfect used car! 🚗

Which brand are you interested in?

User: Renault
Bot: Perfect! I see you're interested in Renault cars. That's a great choice! 👍

What's your budget range?

User: 6 lakh
Bot: Excellent! So you're looking for a Renault car within your budget. 🎯

What type of car are you looking for?

User: Hatchback
Bot: I couldn't find any cars matching your exact criteria. 😔

Would you like to:
1. Try a different brand
2. Adjust your budget
3. Change the car type

Just let me know what you'd like to change!

User: change
Bot: No problem! Let's start fresh. 🔄

What would you like to change? Brand, Budget, or Car type?

User: I want a different brand - Kia
Bot: Perfect! I see you're interested in Kia cars. That's a great choice! 👍

What's your budget range?

User: 6 lakh
Bot: Excellent! So you're looking for a Kia car within your budget. 🎯

What type of car are you looking for?

User: Hatchback
Bot: Great! I found 1 car(s) for you:

*1. Kia Sonet HTX (2021)*
   💰 Price: ₹5.80 Lakh
   🚗 Type: Hatchback
   ⛽ Fuel: Petrol
   🔧 Transmission: Manual
   📊 Mileage: 30,000 km
   🆔 Reg: MH01CD9012

Please reply with the *number* of the car you're interested in, or type 'change' to modify your search criteria.

User: change
Bot: No problem! Let's start fresh. 🔄

What would you like to change? Brand, Budget, or Car type?

User: I want to increase budget to 10 lakh
Bot: Perfect! I see you're interested in Kia cars. That's a great choice! 👍

What's your budget range?

User: 10 lakh
Bot: Excellent! So you're looking for a Kia car within your budget. 🎯

What type of car are you looking for?

User: Hatchback
Bot: Great! I found 3 car(s) for you:

*1. Kia Sonet HTX (2021)*
   💰 Price: ₹5.80 Lakh
   🚗 Type: Hatchback
   ⛽ Fuel: Petrol
   🔧 Transmission: Manual
   📊 Mileage: 30,000 km
   🆔 Reg: MH01CD9012

*2. Kia Seltos HTX (2020)*
   💰 Price: ₹9.20 Lakh
   🚗 Type: Hatchback
   ⛽ Fuel: Diesel
   🔧 Transmission: Manual
   📊 Mileage: 35,000 km
   🆔 Reg: MH01EF3456

*3. Kia Carens EX (2022)*
   💰 Price: ₹9.80 Lakh
   🚗 Type: Hatchback
   ⛽ Fuel: Petrol
   🔧 Transmission: CVT
   📊 Mileage: 25,000 km
   🆔 Reg: MH01GH7890

Please reply with the *number* of the car you're interested in, or type 'change' to modify your search criteria.
```

---

## Conversation 10: Complete Flow with EMI Calculation

**Scenario:** User browses, selects car, and calculates EMI

```
User: Browse cars
Bot: Great! I'd be happy to help you find the perfect used car! 🚗

Which brand are you interested in?

User: Hyundai
Bot: Perfect! I see you're interested in Hyundai cars. That's a great choice! 👍

What's your budget range?

User: 7 to 10 lakh
Bot: Excellent! So you're looking for a Hyundai car within your budget. 🎯

What type of car are you looking for?

User: SUV
Bot: Great! I found 2 car(s) for you:

*1. Hyundai Creta SX (2020)*
   💰 Price: ₹8.50 Lakh
   🚗 Type: SUV
   ⛽ Fuel: Petrol
   🔧 Transmission: Manual
   📊 Mileage: 38,000 km
   🆔 Reg: MH01IJ1234

*2. Hyundai Venue SX (2021)*
   💰 Price: ₹9.20 Lakh
   🚗 Type: SUV
   ⛽ Fuel: Diesel
   🔧 Transmission: Automatic
   📊 Mileage: 32,000 km
   🆔 Reg: MH01KL5678

Please reply with the *number* of the car you're interested in, or type 'change' to modify your search criteria.

User: 1
Bot: Excellent choice! You've selected the *Hyundai Creta SX* 🎉

What would you like to do next?

1️⃣ Book a test drive
2️⃣ Calculate EMI
3️⃣ Change search criteria

Just reply with '1', '2', or '3'!

User: 2
[Transitions to EMI flow with selected car details]
```

---

## Conversation 11: Ambiguous Input Handling

**Scenario:** User provides unclear or ambiguous responses

```
User: Browse cars
Bot: Great! I'd be happy to help you find the perfect used car! 🚗

Which brand are you interested in?

User: I'm not sure
Bot: Which brand are you interested in? (e.g., Maruti, Hyundai, Honda, Tata, Mahindra)

User: Maybe something reliable
Bot: Which brand are you interested in? (e.g., Maruti, Hyundai, Honda, Tata, Mahindra)

User: Maruti
Bot: Perfect! I see you're interested in Maruti cars. That's a great choice! 👍

What's your budget range?

User: affordable
Bot: What's your budget range?

User: around 5 lakh
Bot: Excellent! So you're looking for a Maruti car within your budget. 🎯

What type of car are you looking for?

User: something comfortable
Bot: What type of car? (e.g., Sedan, SUV, Hatchback)

User: Sedan
Bot: [Shows results...]
```

---

## Conversation 12: Test Drive - Showroom Visit

**Scenario:** User chooses showroom visit for test drive

```
User: Browse used cars
Bot: Great! I'd be happy to help you find the perfect used car! 🚗

Which brand are you interested in?

User: MG
Bot: Perfect! I see you're interested in MG cars. That's a great choice! 👍

What's your budget range?

User: 12 to 18 lakh
Bot: Excellent! So you're looking for a MG car within your budget. 🎯

What type of car are you looking for?

User: SUV
Bot: Great! I found 1 car(s) for you:

*1. MG Hector Plus Sharp (2021)*
   💰 Price: ₹15.50 Lakh
   🚗 Type: SUV
   ⛽ Fuel: Petrol
   🔧 Transmission: Manual
   📊 Mileage: 28,000 km
   🆔 Reg: MH01MN9012

Please reply with the *number* of the car you're interested in, or type 'change' to modify your search criteria.

User: 1
Bot: Excellent choice! You've selected the *MG Hector Plus Sharp* 🎉

What would you like to do next?

1️⃣ Book a test drive
2️⃣ Calculate EMI
3️⃣ Change search criteria

Just reply with '1', '2', or '3'!

User: 1
Bot: Perfect! Let's get your test drive booked! 🚗💨

To get started, could you please share your name?

User: Amit Patel
Bot: Nice to meet you, Amit Patel! 👋

Could you please share your phone number?

User: 9876543212
Bot: Got it! 📱

Do you have a valid driving license? (Yes/No)

User: Yes
Bot: Perfect! ✅

Where would you prefer the test drive?

1️⃣ Showroom visit
2️⃣ Home pickup

Just reply with '1' or '2'!

User: 1
Bot: 🎉 *Test Drive Booked Successfully!*

*Car:* MG Hector Plus Sharp (2021)
*Name:* Amit Patel
*Phone:* 9876543212
*Location:* at our showroom
*Booking ID:* #12347

Our team will contact you shortly to confirm the details with your driving license. We're excited to show you this amazing car! 🚗✨

Is there anything else I can help you with?
```

---

## Notes on Conversation Patterns

### Key Features Demonstrated:

1. **Sequential Information Collection**: Brand → Budget → Type
2. **All-at-Once Input**: User provides all criteria in one message
3. **Criteria Modification**: User can change search parameters
4. **No Results Handling**: Graceful handling when no cars match
5. **Car Selection**: User selects from numbered list
6. **Test Drive Booking**: Complete flow with name, phone, license, location
7. **Exit/Return**: User can exit to main menu anytime
8. **Budget Variations**: Different ways to express budget (range, upto, under, between)
9. **Error Handling**: Invalid selections, ambiguous inputs
10. **Flow Transitions**: Browse → EMI, Browse → Test Drive

### User Intent Keywords:

- **Browse/Buy**: "browse", "buy", "purchase", "looking for", "want to buy", "search", "find car"
- **Exit**: "back", "menu", "main menu", "exit", "cancel", "quit", "stop", "done"
- **Change**: "change", "modify", "different", "new search"

### Budget Patterns Supported:

- "5 lakh" → (None, 500000)
- "5-10 lakh" → (500000, 1000000)
- "5 to 10 lakh" → (500000, 1000000)
- "between 5 and 10 lakh" → (500000, 1000000)
- "under 10 lakh" → (None, 1000000)
- "upto 10 lakh" → (None, 1000000)

### Test Drive Flow Steps:

1. Car selection confirmation
2. Name collection
3. Phone number collection
4. Driving license confirmation (Yes/No)
5. Location preference (Showroom/Home pickup)
6. Booking confirmation with details

---

## Testing Recommendations

1. Test with various brand names (case-insensitive)
2. Test budget expressions in different formats
3. Test car type variations (Sedan, SUV, Hatchback, etc.)
4. Test edge cases: no results, invalid selections
5. Test flow interruptions and resumptions
6. Test exit and return scenarios
7. Test test drive booking with and without license
8. Test both showroom and home pickup options

