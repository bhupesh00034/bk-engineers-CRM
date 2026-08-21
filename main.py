import os
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

# Environment Variables se keys load hongi
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN", "bk_engineers_secret_123")
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID", "1251269401409049")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

@app.route('/webhook', methods=['GET'])
def verify_webhook():
    mode = request.args.get('hub.mode')
    token = request.args.get('hub.verify_token')
    challenge = request.args.get('hub.challenge')

    if mode == 'subscribe' and token == VERIFY_TOKEN:
        return challenge, 200
    return 'Verification failed', 403

@app.route('/webhook', methods=['POST'])
def webhook():
    data = request.get_json()
    
    try:
        if data.get('object') == 'whatsapp_business_account':
            for entry in data.get('entry', []):
                for change in entry.get('changes', []):
                    value = change.get('value', {})
                    messages = value.get('messages', [])
                    
                    if messages:
                        msg = messages[0]
                        sender_id = msg.get('from') # Sender ka phone number
                        
                        if msg.get('type') == 'text':
                            user_text = msg['text']['body']
                            
                            # 1. Gemini AI se response generate karein
                            ai_reply = get_gemini_reply(user_text)
                            
                            # 2. WhatsApp par auto-reply bhejein
                            send_whatsapp_message(sender_id, ai_reply)
                            
    except Exception as e:
        print(f"Error processing webhook: {e}")
        
    return jsonify({"status": "success"}), 200

def get_gemini_reply(prompt):
    if not GEMINI_API_KEY:
        return "System Error: Gemini API key set nahi hai."
    
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GEMINI_API_KEY}"
    headers = {"Content-Type": "application/json"}
    payload = {
        "contents": [{"parts": [{"text": prompt}]}]
    }
    
    try:
        res = requests.post(url, json=payload, headers=headers)
        res_data = res.json()
        return res_data['candidates'][0]['content']['parts'][0]['text']
    except Exception as e:
        print(f"Gemini API Error: {e}")
        return "Namaste! Main abhi aapke sawal ka jawab dene mein asamarth hu."

def send_whatsapp_message(to_phone, message_text):
    if not WHATSAPP_TOKEN or not PHONE_NUMBER_ID:
        print("Error: WhatsApp Token ya Phone Number ID missing hai.")
        return
        
    url = f"https://graph.facebook.com/v20.0/{PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": to_phone,
        "type": "text",
        "text": {"body": message_text}
    }
    
    res = requests.post(url, json=payload, headers=headers)
    print(f"WhatsApp Send Status: {res.status_code}, Response: {res.text}")

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=10000)
