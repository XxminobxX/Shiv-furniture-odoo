from flask import Flask, request, jsonify, send_from_directory
import uuid
import hashlib
import base64
import json
import requests

app = Flask(__name__, template_folder='.')

# --- STABLE UAT SANDBOX CREDENTIALS ---
MERCHANT_ID = "PGTESTPAYUAT86"
SALT_KEY = "96434309-7796-489d-8924-ab56988a6076"
SALT_INDEX = 1

# Ensure this URL is exactly as shown
PAY_URL = "https://api-preprod.phonepe.com/apis/pg-sandbox/pg/v1/pay"

@app.route('/')
def billing_page():
    # Matches your filename (make sure it's lowercase 'billing.html' in folder)
    return send_from_directory('.', 'billing.html')

@app.route('/Logo.jpg')
def serve_logo():
    return send_from_directory('.', 'Logo.jpg')

@app.route('/create-phonepe-order', methods=['POST'])
def handle_payment():
    try:
        data = request.get_json()
        amount = int(float(data.get('amount', 0)) * 100) # Amount in Paise
        
        # Unique Transaction & User ID is required for every click
        txn_id = "SHIV" + str(uuid.uuid4().hex)[:12].upper()
        user_id = "USER" + str(uuid.uuid4().hex)[:6].upper()

        payload = {
            "merchantId": MERCHANT_ID,
            "merchantTransactionId": txn_id,
            "merchantUserId": user_id,
            "amount": amount,
            "redirectUrl": f"http://localhost:5000/status?id={txn_id}",
            "redirectMode": "REDIRECT", 
            "paymentInstrument": {"type": "PAY_PAGE"}
        }

        # Encode Payload
        base64_payload = base64.b64encode(json.dumps(payload).encode()).decode()

        # Generate Checksum: SHA256(Base64 + "/pg/v1/pay" + SaltKey) + "###" + Index
        main_string = base64_payload + "/pg/v1/pay" + SALT_KEY
        sha256_val = hashlib.sha256(main_string.encode()).hexdigest()
        x_verify = f"{sha256_val}###{SALT_INDEX}"

        headers = {
            "Content-Type": "application/json",
            "X-VERIFY": x_verify,
            "accept": "application/json"
        }
        
        response = requests.post(PAY_URL, json={"request": base64_payload}, headers=headers)
        res_data = response.json()

        # IMPORTANT: Look at your CMD window for this output
        print(f"\n--- PHONEPE DEBUG ---")
        print(f"Status: {response.status_code}")
        print(f"Response: {res_data}")
        print(f"---------------------\n")

        if res_data.get('success'):
            pay_url = res_data['data']['instrumentResponse']['redirectInfo']['url']
            return jsonify({"payment_url": pay_url})
        else:
            return jsonify({"error": res_data.get('message', 'Init Failed')}), 400

    except Exception as e:
        print(f"Server Error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/status')
def status():
    return """
    <div style="text-align:center; margin-top:50px; font-family:sans-serif;">
        <h1 style="color:#914F1E;">Shiv Furniture</h1>
        <p>Redirected successfully from PhonePe Sandbox.</p>
        <a href="/">Back to Shop</a>
    </div>
    """

if __name__ == '__main__':
    # host='0.0.0.0' allows access from other devices on your Wi-Fi
    app.run(host='0.0.0.0', port=5000, debug=True)