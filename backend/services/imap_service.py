import imaplib
import email
from email.header import decode_header
import datetime
import json

IMAP_SERVER = "imap.gmail.com"

def verify_imap_credentials(email_address: str, password: str) -> bool:
    try:
        # Create an IMAP4 class with SSL 
        imap = imaplib.IMAP4_SSL(IMAP_SERVER)
        # Authenticate
        imap.login(email_address, password)
        imap.logout()
        return True
    except Exception as e:
        print(f"IMAP Verification failed: {e}")
        return False

class ImapService:
    def __init__(self, email_address, password):
        self.email_address = email_address
        self.password = password
        self.imap = None

    def connect(self):
        self.imap = imaplib.IMAP4_SSL(IMAP_SERVER)
        self.imap.login(self.email_address, self.password)
        self.imap.select("INBOX")

    def disconnect(self):
        if self.imap:
            try:
                self.imap.close()
            except:
                pass
            self.imap.logout()

    def search_emails(self, start_date: datetime.date, end_date: datetime.date):
        if not self.imap:
            self.connect()
        
        # IMAP search format: SINCE 01-Nov-2025 BEFORE 30-Nov-2025
        # Note: IMAP 'BEFORE' is exclusive, similar to 'before:' in Gmail API? 
        # Actually IMAP 'BEFORE' date is messages *before* that date (strictly).
        # 'SINCE' is on or after.
        
        since_str = start_date.strftime("%d-%b-%Y")
        # For end date, we want inclusive, so we usually use BEFORE next_day or specify just the range.
        # Let's use SINCE and BEFORE (end_date + 1 day)
        before_date = end_date + datetime.timedelta(days=1)
        before_str = before_date.strftime("%d-%b-%Y")

        search_criteria = f'(SINCE "{since_str}" BEFORE "{before_str}")'
        
        status, messages = self.imap.search(None, search_criteria)
        if status != "OK":
            print("No messages found or search failed.")
            return []

        # messages[0] is a space separated string of IDs
        email_ids = messages[0].split()
        
        # Return list of dicts to match Gmail API structure somewhat: [{"id": "123"}, ...]
        # But wait, IMAP IDs are sequential integers (1, 2, 3). Gmail API uses persistent alphanumeric IDs.
        # We need to be careful. Ideally we fetch the 'Message-ID' header or 'X-GM-MSGID' if possible.
        # X-GM-MSGID is specific to Gmail IMAP and matches the API ID.
        
        # Let's try to fetch X-GM-MSGID.
        results = []
        if not email_ids:
            return []
            
        # Fetch extensions
        # Doing it one by one is slow. We can fetch in batches if needed, but for now let's iterate.
        # Or we can assume we just use the IMAP ID for now? No, persistent IDs are better.
        # Let's try to fetch UID and optionally X-GM-MSGID.
        
        # Faster: Fetch all at once.
        id_list = b",".join(email_ids)
        if not id_list:
            return []
            
        # Fetch X-GM-MSGID
        typ, data = self.imap.fetch(id_list, "(X-GM-MSGID)")
        
        # data is a list of (id_str, data_str) tuples and closing paren strings
        for response_part in data:
            if isinstance(response_part, tuple):
                # response_part[0] is like b'1 (X-GM-MSGID 123456789)'
                msg_info = response_part[0].decode()
                # Parse out the X-GM-MSGID
                try:
                    # Basic parsing
                    import re
                    match = re.search(r'X-GM-MSGID\s+(\d+)', msg_info)
                    if match:
                        gm_msg_id = match.group(1)
                        # Using the IMAP sequence ID as a temporary handle if needed, but mainly returning the persistent ID
                        # logic in sync_emails_task expects 'id' key.
                        results.append({"id": gm_msg_id, "imap_seq_id": msg_info.split()[0]})
                except Exception as e:
                    print(f"Error parsing msg info: {msg_info} - {e}")
                    
        return results

    def get_email_content(self, msg_id_obj):
        # msg_id_obj contains {"id": "gm_id", "imap_seq_id": "123"}
        # We need to fetch by the Sequence ID we got earlier, OR search by X-GM-MSGID if we lost context.
        # Since we are in the same session, we can use the sequence ID if valid.
        # However, to be safe/stateless, searching by X-GM-MSGID is robust.
        
        if not self.imap:
            self.connect()

        if "imap_seq_id" in msg_id_obj:
             # Try fetching by sequence ID first
             # Verify it matches? No, just fetch.
             typ, data = self.imap.fetch(msg_id_obj["imap_seq_id"], "(RFC822)")
             if typ == 'OK':
                 raw_email = data[0][1]
                 return self.parse_email_to_dict(raw_email, msg_id_obj["id"])

        # Fallback: Search by X-GM-MSGID
        typ, data = self.imap.search(None, f'X-GM-MSGID {msg_id_obj["id"]}')
        if typ == 'OK':
             ids = data[0].split()
             if ids:
                 typ, data = self.imap.fetch(ids[0], "(RFC822)")
                 if typ == 'OK':
                     raw_email = data[0][1]
                     return self.parse_email_to_dict(raw_email, msg_id_obj["id"])
        
        return None

    def parse_email_to_dict(self, raw_email_bytes, gmail_id):
        try:
            import base64
            msg = email.message_from_bytes(raw_email_bytes)
            
            body_content = ""
            if msg.is_multipart():
                for part in msg.walk():
                    ctype = part.get_content_type()
                    cdispo = str(part.get('Content-Disposition'))
                    # skip any text/plain (txt) attachments
                    if ctype == 'text/plain' and 'attachment' not in cdispo:
                        try:
                            body_content = part.get_payload(decode=True).decode()
                        except:
                            pass # fallback
                        break
            else:
                try:
                    body_content = msg.get_payload(decode=True).decode()
                except:
                    pass

            body_data_b64 = base64.urlsafe_b64encode(body_content.encode()).decode() if body_content else ""

            return {
                "id": gmail_id,
                "snippet": msg.get("Subject", ""),
                "payload": {
                    "headers": [{"name": k, "value": v} for k, v in msg.items()],
                    "body": {"data": body_data_b64}
                },
                "raw_rfc822": raw_email_bytes.decode('latin-1', errors='ignore')
            }
        except Exception as e:
            print(f"Error parsing email bytes: {e}")
            return None
