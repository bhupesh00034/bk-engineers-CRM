import os
import requests
from flask import Flask, request, jsonify
import google.generativeai as genai

app = Flask(__name__)

# Environment variables from Render
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN", "bk_engineers_secret_123")
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-1.5-flash')

@app.route('/', methods=['GET'])
def home():
    return "BK Engineers CRM Bot is Live!"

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
        if 'entry' in data and data['entry'][0]['changes'][0]['value'].get('messages'):
            message_obj = data['entry'][0]['changes'][0]['value']['messages'][0]
            from_number = message_obj['from']
            msg_body = message_obj.get('text', {}).get('body', '')

            if msg_body:
                prompt = f"You are a polite AI customer executive for BK Engineers (engineering and repair services). Answer briefly in simple Hinglish: {msg_body}"
                response = model.generate_content(prompt)
                reply_text = response.text

                # Send reply to customer on WhatsApp
                url = f"https://graph.facebook.com/v20.0/{PHONE_NUMBER_ID}/messages"
                headers = {
                    "Authorization": f"Bearer {WHATSAPP_TOKEN}",
                    "Content-Type": "application/json"
                }
                payload = {
                    "messaging_product": "whatsapp",
                    "to": from_number,
                    "type": "text",
                    "text": {"body": reply_text}
                }
                requests.post(url, json=payload, headers=headers)
    except Exception as e:
        print(f"Error: {e}")
        
    return jsonify({"status": "success"}), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
