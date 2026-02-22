
import os
import requests
from flask import Flask, request
from groq import Groq

app = Flask(__name__)

# Environment Variables
PAGE_ACCESS_TOKEN = os.environ.get('PAGE_ACCESS_TOKEN')
VERIFY_TOKEN = os.environ.get('VERIFY_TOKEN')
GROQ_API_KEY = os.environ.get('GROQ_API_KEY')

groq_client = Groq(api_key=GROQ_API_KEY)

@app.route('/webhook', methods=['GET', 'POST'])
def webhook():
    if request.method == 'GET':
        mode = request.args.get('hub.mode')
        token = request.args.get('hub.verify_token')
        challenge = request.args.get('hub.challenge')

        if mode and token:
            if mode == 'subscribe' and token == VERIFY_TOKEN:
                print('WEBHOOK_VERIFIED')
                return challenge, 200
            else:
                return 'Verification token mismatch', 403
        else:
            return 'Missing parameters', 400

    elif request.method == 'POST':
        data = request.get_json()
        print(f'Received message: {data}')

        if data['object'] == 'page':
            for entry in data['entry']:
                for messaging_event in entry['messaging']:
                    if messaging_event.get('message'):
                        sender_id = messaging_event['sender']['id']
                        message_text = messaging_event['message']['text']
                        
                        # Send message to Groq API
                        try:
                            chat_completion = groq_client.chat.completions.create(
                                messages=[
                                    {
                                        "role": "user",
                                        "content": message_text,
                                    }
                                ],
                                model="llama3-70b-8192",
                            )
                            groq_response = chat_completion.choices[0].message.content
                            send_message(sender_id, groq_response)
                        except Exception as e:
                            print(f"Error calling Groq API: {e}")
                            send_message(sender_id, "عذرًا، حدث خطأ أثناء معالجة طلبك.")

        return 'EVENT_RECEIVED', 200

def send_message(recipient_id, message_text):
    params = {
        'access_token': PAGE_ACCESS_TOKEN
    }
    headers = {
        'Content-Type': 'application/json'
    }
    data = {
        'recipient': {
            'id': recipient_id
        },
        'message': {
            'text': message_text
        }
    }
    response = requests.post('https://graph.facebook.com/v19.0/me/messages', params=params, headers=headers, json=data)
    if response.status_code != 200:
        print(f'Error sending message: {response.status_code} - {response.text}')

if __name__ == '__main__':
    app.run(debug=True)
