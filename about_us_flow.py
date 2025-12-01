"""About Us Flow Handler."""

from typing import Optional, Any
from conversation_state import conversation_manager, ConversationState
from about_us_analyzer import (
    process_about_us_message,
    AboutUsAnalysisError,
)


def format_about_us_menu() -> str:
    """Format About Us main menu."""
    return (
        "Welcome to Sherpa Hyundai! I'm here to help you learn about us. "
        "You can ask me about:\n\n"
        "📖 Our Company Story\n"
        "⭐ Why Choose Us\n"
        "📍 Our Locations\n"
        "🛠️ Our Services\n"
        "🏆 Achievements & Awards\n"
        "📞 Contact Our Team\n\n"
        "What would you like to know?"
    )


def format_company_story() -> str:
    """Format company story content."""
    return (
        "Here's our journey and what makes Sherpa Hyundai special: ✨\n\n"
        "📖 *Where It All Began:*\n"
        "Sherpa Hyundai started with a simple mission — to make car buying and ownership a "
        "smooth, honest, and enjoyable experience for every customer.\n\n"
        "🌱 *Our Roots:*\n"
        "With over 15 years in the automotive industry, we've grown from a single dealership to a "
        "trusted name in Bangalore for Hyundai cars — both new and certified pre-owned.\n\n"
        "👥 *Customer First Approach:*\n"
        "We've proudly served 10,000+ happy customers, thanks to our commitment to "
        "transparency, value, and after-sales care.\n\n"
        "🚗 *What Drives Us:*\n"
        "Our passion is to help families and individuals find the right vehicle that fits their needs, "
        "lifestyle, and budget — while delivering 5-star service at every step.\n\n"
        "🌟 *Our Vision:*\n"
        "To be the most loved and recommended Hyundai dealership in South India — trusted for "
        "both our people and our processes.\n\n"
        "*Want to explore more?*\n"
        "Just ask me about our locations, services, achievements, or anything else you'd like to know!"
    )


def format_why_choose_us() -> str:
    """Format Why Choose Us content."""
    return (
        "Here's why thousands of customers trust Sherpa Hyundai:\n\n"
        "*⭐ WHY CHOOSE SHERPA HYUNDAI:*\n\n"
        "✅ *Quality Assurance:*\n"
        "• 200+ point inspection on every car\n"
        "• Only certified pre-owned vehicles\n"
        "• Complete service history verification\n\n"
        "💰 *Best Value:*\n"
        "• Competitive pricing\n"
        "• Fair trade-in values\n"
        "• Transparent pricing - no hidden costs\n\n"
        "🗺️ *Trust & Reliability:*\n"
        "• 15+ years in automotive industry\n"
        "• 10,000+ happy customers\n"
        "• Extended warranty options\n\n"
        "🛠️ *Complete Service:*\n"
        "• End-to-end car buying support\n"
        "• Financing assistance\n"
        "• Insurance & documentation help\n\n"
        "🔧 *After-Sales Support:*\n"
        "• Dedicated service team\n"
        "• Genuine spare parts\n"
        "• Regular maintenance reminders\n\n"
        "*Want to know more?*\n"
        "Feel free to ask about our locations, browse cars, or contact our team!"
    )


def format_locations() -> str:
    """Format locations content."""
    return (
        "We'd love to welcome you! Here are our locations:\n\n"
        "*📍 SHERPA HYUNDAI LOCATIONS:*\n\n"
        "*🏢 Main Showroom - Bangalore:*\n"
        "📍 Address: 123 MG Road, Bangalore - 560001\n"
        "📞 Phone: +91-9876543210\n"
        "🕐 Timings: Mon-Sat: 9:00 AM - 8:00 PM, Sun: 10:00 AM - 6:00 PM\n"
        "✅ Facilities: Free parking, Test drive facility, Customer lounge\n\n"
        "*🏢 Branch - Electronic City:*\n"
        "📍 Address: 456 Hosur Road, Electronic City - 560100\n"
        "📞 Phone: +91-9876543211\n"
        "🕐 Timings: Mon-Sat: 9:00 AM - 8:00 PM\n\n"
        "*🗺️ How to Reach:*\n"
        "🚇 Metro: MG Road Metro Station (2 min walk)\n"
        "🚌 Bus: Multiple bus routes available\n"
        "🚗 Car: Easy access from Ring Road\n\n"
        "*📋 Before You Visit:*\n"
        "✅ Call ahead to ensure car availability\n"
        "✅ Bring valid ID for test drives\n"
        "✅ Our team will be ready to assist you\n\n"
        "*Ready to visit?*\n"
        "Just let me know if you'd like to call us, browse cars online, or need any other information!"
    )


def format_services() -> str:
    """Format services content."""
    return (
        "At Sherpa Hyundai, we offer everything you need — from car buying to "
        "servicing — all under one roof! 🚗✨\n\n"
        "*🛠️ OUR SERVICES INCLUDE:*\n\n"
        "*🚗 New Car Sales*\n"
        "✅ Full range of Hyundai models\n"
        "✅ Expert sales consultation\n"
        "✅ Test drive at your convenience\n\n"
        "*🔍 Certified Pre-Owned Cars*\n"
        "✅ Thoroughly inspected & certified\n"
        "✅ Transparent pricing & service history\n"
        "✅ Finance & exchange options\n\n"
        "*🔧 Vehicle Servicing & Repairs*\n"
        "✅ Hyundai-certified technicians\n"
        "✅ Genuine spare parts\n"
        "✅ Quick turnaround & pickup-drop facility\n\n"
        "*🚑 Bodyshop & Insurance Claims*\n"
        "✅ Accident repairs & dent-paint services\n"
        "✅ Hassle-free insurance claim assistance\n"
        "✅ Cashless facility with major insurers\n\n"
        "*💰 Finance & Loan Assistance*\n"
        "✅ Tie-ups with top banks & NBFCs\n"
        "✅ Best interest rates & fast approvals\n"
        "✅ On-road pricing breakdown\n\n"
        "*🛡️ Car Insurance & Renewals*\n"
        "✅ Instant insurance quotes\n"
        "✅ Renewal reminders\n"
        "✅ Claim support from start to finish\n\n"
        "*📄 RC Transfer & Documentation*\n"
        "✅ Ownership transfer assistance\n"
        "✅ RTO support\n"
        "✅ Documentation help for resale or exchange\n\n"
        "*Want to explore a service in detail?*\n"
        "Just ask me to book a service, browse cars, or connect with our team!"
    )


def format_achievements() -> str:
    """Format achievements content."""
    return (
        "We're proud to be recognized for our commitment to excellence! 🏆✨\n\n"
        "Here are some milestones that make us stand out:\n\n"
        "*🏆 Sherpa Hyundai Achievements:*\n\n"
        "• Best Customer Experience Dealer – South India (2023)\n"
        "• Top Performer in Certified Pre-Owned Sales (2022)\n"
        "• Highest Customer Satisfaction Score – Hyundai India (2021)\n"
        "• Hyundai Elite Partner Recognition – 3 Years in a Row\n\n"
        "*💡 What These Awards Mean for You:*\n"
        "✅ Transparent & customer-friendly processes\n"
        "✅ Consistent service excellence\n"
        "✅ Trusted by thousands of happy customers\n\n"
        "*❤️ Our real achievement?*\n"
        "Your trust, referrals, and repeat visits — that's what drives us every day! 💪"
    )


def format_call_numbers() -> str:
    """Format call numbers content."""
    return (
        "Perfect! Here are our direct contact numbers for immediate assistance:\n\n"
        "*📞 CALL US DIRECTLY:*\n\n"
        "*🏢 Main Showroom - Bangalore:*\n"
        "📞 Sales: +91-9876543210\n"
        "🔧 Service: +91-9876543211\n"
        "🕐 Available: Mon-Sat: 9 AM - 8 PM, Sun: 10 AM - 6 PM\n\n"
        "*🏢 Branch - Electronic City:*\n"
        "📞 Sales: +91-9876543212\n"
        "🕐 Available: Mon-Sat: 9 AM - 8 PM\n\n"
        "*🚨 Emergency Support:*\n"
        "📞 24/7 Helpline: +91-9876543213\n\n"
        "*💡 Pro Tip:* Mention you contacted us via WhatsApp for priority assistance!"
    )


def format_callback_time_options() -> str:
    """Format callback time slot options."""
    return (
        "Perfect! Our team will call you back. What's the best time to reach you?\n\n"
        "You can choose:\n"
        "🌅 Morning (9 AM - 12 PM)\n"
        "☀️ Afternoon (12 PM - 4 PM)\n"
        "🌆 Evening (4 PM - 8 PM)\n\n"
        "Just let me know your preferred time!"
    )


def format_callback_details_prompt() -> str:
    """Format callback details collection prompt."""
    return (
        "Great! Please share your details:\n\n"
        "• Your Name\n"
        "• Phone Number\n"
        "• What do you need help with?\n\n"
        "You can share all at once or one at a time!"
    )


def format_callback_confirmation(callback_data: dict) -> str:
    """Format callback confirmation message."""
    name = callback_data.get("callback_name", "Customer")
    phone = callback_data.get("callback_phone", "N/A")
    time_slot = callback_data.get("callback_time", "N/A")
    query = callback_data.get("callback_query", "General inquiry")
    
    return (
        f"Perfect {name}! Your callback is scheduled:\n\n"
        "*📞 CALLBACK SCHEDULED:*\n\n"
        f"👤 *Name:* {name}\n"
        f"📱 *Phone:* {phone}\n"
        f"🕐 *Preferred Time:* {time_slot}\n"
        f"❓ *Query:* {query}\n\n"
        "*📋 What to Expect:*\n"
        "✅ Call within 2 hours if during business hours\n"
        f"✅ Our expert will discuss on \"{query}\"\n"
        "✅ Personalized assistance for your needs\n\n"
        "*🕐 Business Hours:* Mon-Sat: 9 AM - 8 PM\n\n"
        "*Need immediate help?*\n"
        "📞 Call: +91-9876543210\n"
        "📍 Visit: 123 MG Road, Bangalore\n\n"
        "Thank you! 🙏"
    )


async def handle_about_us_flow(
    user_id: str,
    message: str,
    intent_result: Any
) -> str:
    """Handle About Us flow messages."""
    state = conversation_manager.get_state(user_id)
    
    # Initialize state if needed
    if not state or state.flow_name != "about_us":
        conversation_manager.set_state(
            user_id,
            ConversationState(
                user_id=user_id,
                flow_name="about_us",
                step="showing_menu",
                data={}
            )
        )
        state = conversation_manager.get_state(user_id)
    
    try:
        # Process message with AI
        ai_result = await process_about_us_message(
            message,
            {
                "step": state.step,
                "data": state.data
            }
        )
        
        action = ai_result.get("action", "show_menu")
        next_step = ai_result.get("next_step")
        ai_response = ai_result.get("response")
        update_state = ai_result.get("update_state", {})
        extracted_data = ai_result.get("extracted_data", {})
        
        print(f"🤖 [about_us_flow] AI Decision - Action: {action}, Next Step: {next_step}")
        if ai_result.get("reasoning"):
            print(f"🤖 [about_us_flow] Reasoning: {ai_result.get('reasoning')}")
        
        # Update state with extracted data
        if update_state:
            conversation_manager.update_data(user_id, **update_state)
        
        # Handle different actions - check specific actions first, then fallback to menu
        if action == "show_company_story":
            conversation_manager.update_state(user_id, step="showing_company_story")
            return format_company_story()
        
        elif action == "show_why_choose_us":
            conversation_manager.update_state(user_id, step="showing_why_choose_us")
            return format_why_choose_us()
        
        elif action == "show_locations":
            conversation_manager.update_state(user_id, step="showing_locations")
            return format_locations()
        
        elif action == "show_services":
            conversation_manager.update_state(user_id, step="showing_services")
            return format_services()
        
        elif action == "show_achievements":
            conversation_manager.update_state(user_id, step="showing_achievements")
            return format_achievements()
        
        elif action == "contact_team":
            conversation_manager.update_state(user_id, step="contacting_team")
            return (
                "I'd be happy to connect you with our team! How would you like to get in touch?\n\n"
                "You can:\n"
                "📞 Call us directly\n"
                "📲 Request a callback\n"
                "📍 Visit our showroom\n\n"
                "Just let me know what you prefer!"
            )
        
        elif action == "show_call_numbers":
            conversation_manager.update_state(user_id, step="showing_call_numbers")
            return format_call_numbers()
        
        elif action == "request_callback":
            conversation_manager.update_state(user_id, step="collecting_callback_time")
            return format_callback_time_options()
        
        elif action == "collect_callback_info":
            # Check if we have all callback details
            callback_data = conversation_manager.get_state(user_id).data
            has_name = callback_data.get("callback_name")
            has_phone = callback_data.get("callback_phone")
            has_query = callback_data.get("callback_query")
            has_time = callback_data.get("callback_time")
            
            if has_name and has_phone and has_query and has_time:
                # All details collected, confirm callback
                conversation_manager.update_state(user_id, step="confirming_callback")
                confirmation = format_callback_confirmation(callback_data)
                conversation_manager.clear_state(user_id)
                return confirmation
            else:
                # Still collecting details
                conversation_manager.update_state(user_id, step="collecting_callback_details")
                if not has_name and not has_phone and not has_query:
                    return format_callback_details_prompt()
                elif not has_name:
                    return "Please provide your name:"
                elif not has_phone:
                    return "Please provide your phone number:"
                elif not has_query:
                    return "What do you need help with?"
                else:
                    return ai_response if ai_response else format_callback_details_prompt()
        
        elif action == "book_service":
            conversation_manager.clear_state(user_id)
            return "Perfect! One of our executives will call back shortly. Thanks 🙏"
        
        elif action == "browse_cars":
            # Switch to browse car flow
            conversation_manager.clear_state(user_id)
            from browse_car_flow import handle_browse_car_flow
            return await handle_browse_car_flow(user_id, "I want to browse cars", None)
        
        elif action == "stay":
            # Stay in current step, return AI response
            return ai_response if ai_response else "How can I help you further?"
        
        elif action == "show_menu":
            # Explicitly show menu
            conversation_manager.update_state(user_id, step="showing_menu")
            return format_about_us_menu()
        
        else:
            # Default: return AI response or show menu
            if next_step:
                conversation_manager.update_state(user_id, step=next_step)
            return ai_response if ai_response else format_about_us_menu()
    
    except AboutUsAnalysisError as e:
        print(f"Error in About Us analysis: {e}")
        return "I'm having trouble understanding. Would you like to see our About Us menu again?"
    except Exception as e:
        print(f"Error in About Us flow: {e}")
        import traceback
        traceback.print_exc()
        return "I encountered an error. Let me show you our About Us menu:\n\n" + format_about_us_menu()

