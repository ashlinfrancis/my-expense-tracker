import json
import re
import datetime
from sqlalchemy.orm import Session
from .. import models

def get_header_value(headers, name):
    for header in headers:
        if header.get("name", "").lower() == name.lower():
            return header.get("value", "")
    return ""

def clean_merchant(merchant_raw):
    # Remove email address <...>
    merchant = re.sub(r'\s*<.*?>', '', merchant_raw)
    # Remove quotes
    merchant = merchant.replace('"', '').replace("'", "")
    return merchant.strip()

def guess_category(merchant, text):
    text = text.lower()
    merchant = merchant.lower()
    
    keywords = {
        "Food & Drink": ["coffee", "starbucks", "mcdonalds", "burger", "pizza", "restaurant", "cafe", "dining", "eats", "doordash", "ubereats", "grubhub"],
        "Transport": ["uber", "lyft", "taxi", "subway", "train", "bus", "airline", "flight", "parking", "gas", "fuel", "shell", "chevron", "bp"],
        "Shopping": ["amazon", "walmart", "target", "best buy", "clothing", "shoes", "store", "shop", "market"],
        "Entertainment": ["netflix", "spotify", "hulu", "movie", "cinema", "theater", "ticket", "game", "steam", "nintendo"],
        "Utilities": ["electric", "water", "gas", "utility", "internet", "comcast", "verizon", "at&t", "t-mobile"],
        "Housing": ["rent", "mortgage", "apartment", "housing"],
    }

    for category, keys in keywords.items():
        for key in keys:
            if key in merchant or key in text:
                return category
    
    return "Uncategorized"

def parse_and_create_transaction(db: Session, message: models.Message, user_id: int):
    """
    Parses the message content and creates a transaction if a pattern matches.
    """
    if message.parsed:
        return

    try:
        content_data = json.loads(message.raw_content)
    except json.JSONDecodeError:
        print(f"Failed to parse JSON for message {message.id}")
        return

    # Extract text body
    body = ""
    snippet = content_data.get("snippet", "")
    print(f"\n=== Processing Message {message.id} ===")
    print(f"Snippet: {snippet[:100]}...")
    
    payload = content_data.get("payload", {})
    headers = payload.get("headers", [])
    parts = payload.get("parts", [])
    
    # Recursive function to get text from parts
    def get_text(parts):
        text = ""
        for part in parts:
            if part.get("mimeType") == "text/plain":
                if "data" in part.get("body", {}):
                    import base64
                    try:
                        text += base64.urlsafe_b64decode(part["body"]["data"]).decode()
                    except:
                        pass
            elif "parts" in part:
                text += get_text(part["parts"])
        return text

    if parts:
        body = get_text(parts)
    elif "body" in payload and "data" in payload["body"]:
        import base64
        try:
            body = base64.urlsafe_b64decode(payload["body"]["data"]).decode()
        except:
            pass
    
    full_text = (snippet + " " + body).lower()
    print(f"Full text: {full_text[:200]}...")

    # Regex for amount (e.g., $10.00, ₹10,000, ₹1,234.56)
    amount_match = re.search(r'[\$₹]\s?([0-9,]+(\.[0-9]{2})?)', full_text)
    currency = "USD"  # Default currency
    print(f"Amount match result: {amount_match}")
    if amount_match:
        print(f"Found amount: {amount_match.group(0)}")
    else:
        print("No amount found in email - skipping transaction creation")

    if amount_match:
        # Detect currency based on symbol
        currency_symbol = full_text[amount_match.start()]
        if currency_symbol == '₹':
            currency = "INR"
        elif currency_symbol == '$':
            currency = "USD"
        amount_str = amount_match.group(1).replace(',', '')
        try:
            amount = float(amount_str)
            
            # Get Merchant from "From" header
            from_header = get_header_value(headers, "From")
            merchant = clean_merchant(from_header)
            
            if not merchant:
                merchant = snippet.split(':')[0] if ':' in snippet else snippet[:20]

            # Date
            timestamp = int(content_data.get("internalDate", 0)) / 1000
            if timestamp > 0:
                date = datetime.datetime.fromtimestamp(timestamp, datetime.timezone.utc)
            else:
                # Try Date header
                date_header = get_header_value(headers, "Date")
                if date_header:
                    import email.utils
                    try:
                        date = email.utils.parsedate_to_datetime(date_header)
                        # Ensure timezone aware
                        if date.tzinfo is None:
                            date = date.replace(tzinfo=datetime.timezone.utc)
                    except:
                         date = datetime.datetime.now(datetime.timezone.utc)
                else:
                    date = datetime.datetime.now(datetime.timezone.utc)

            # Categorize
            category = guess_category(merchant, full_text)

            transaction = models.Transaction(
                amount=amount,
                currency=currency,
                merchant=merchant,
                transaction_date=date,
                message_id=message.id,
                user_id=user_id,
                category=category
            )
            db.add(transaction)
            
            message.parsed = True
            db.add(message)
            db.commit()
        except Exception as e:
            print(f"Error creating transaction: {e}")