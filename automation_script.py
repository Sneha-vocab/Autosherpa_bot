import os
import pandas as pd
import requests

API_URL = "http://localhost:8003/route-message"   # Updated to use route-message endpoint
INPUT_EXCEL = "questions.xlsx"
OUTPUT_EXCEL = "questions_output.xlsx"   # Will be created if missing


def call_intent_api(message_text, user_id="automation_user"):
    """Call the route-message endpoint with proper payload structure."""
    payload = {
        "user_id": user_id,
        "message_text": message_text,
    }

    try:
        response = requests.post(API_URL, json=payload)
        response.raise_for_status()
        return response.json()

    except Exception as e:
        return {"error": str(e)}


def ensure_output_file():
    """Create output file if it doesn't exist."""
    if not os.path.exists(OUTPUT_EXCEL):
        print("📄 Output file not found. Creating new one...")
        df = pd.DataFrame(columns=["message_text", "api_response"])
        df.to_excel(OUTPUT_EXCEL, index=False)
    else:
        print("📄 Output file already exists. Appending to it.")


def process_excel():
    ensure_output_file()

    print("📘 Loading input Excel...")
    input_df = pd.read_excel(INPUT_EXCEL)

    if "message_text" not in input_df.columns:
        raise ValueError("Input Excel must contain column: message_text")

    print("🚀 Calling API for each question...")

    output_df = pd.read_excel(OUTPUT_EXCEL)

    for idx, row in input_df.iterrows():
        message = str(row["message_text"]).strip()
        print(f"➡️ Sending: {message}")

        api_response = call_intent_api(message)

        # Format response as a simple text string in one column
        if "error" in api_response or "detail" in api_response:
            error_msg = api_response.get("error") or api_response.get("detail") or "Unknown error"
            response_text = f"ERROR: {error_msg}"
        else:
            # The route-message endpoint returns response_from_flow
            response_text = api_response.get("response_from_flow") or api_response.get("intent", "No response")

        # Append new row
        new_row = {
            "message_text": message,
            "api_response": response_text
        }
        output_df = pd.concat([output_df, pd.DataFrame([new_row])], ignore_index=True)

    print("💾 Saving updated output file...")
    output_df.to_excel(OUTPUT_EXCEL, index=False)

    print(f"✅ Done! Results saved to {OUTPUT_EXCEL}")


if __name__ == "__main__":
    process_excel()
