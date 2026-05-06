from flask import Flask, jsonify, send_from_directory, request
from flask_cors import CORS
import requests
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__)
CORS(app)

CEIPAL_SUBDOMAIN = os.environ.get('CEIPAL_SUBDOMAIN', 'talenthirecls8')
CEIPAL_API_KEY   = os.environ.get('CEIPAL_API_KEY', 'f10390a9b03e7a58669692d8e0993899d15f57f5984d1de7e1')
CEIPAL_USERNAME  = os.environ.get('CEIPAL_USERNAME', 'it@inteliblue.com')
CEIPAL_PASSWORD  = os.environ.get('CEIPAL_PASSWORD', '')

ceipal_token = None

def get_ceipal_token():
    global ceipal_token
    url = f"https://{CEIPAL_SUBDOMAIN}.ceipal.com/index.php/APIController/v1/auth"
    payload = {
        'api_key': CEIPAL_API_KEY,
        'username': CEIPAL_USERNAME,
        'password': CEIPAL_PASSWORD
    }
    res = requests.post(url, json=payload, timeout=15)
    print(f"AUTH STATUS: {res.status_code}")
    print(f"AUTH BODY: {res.text[:500]}")
    if res.status_code == 200 and res.text.strip():
        data = res.json()
        ceipal_token = data.get('access_token') or data.get('token')
        print(f"TOKEN: {ceipal_token[:20] if ceipal_token else 'NONE'}")
        return ceipal_token
    return None

def ceipal_get(endpoint, params=None):
    global ceipal_token
    if not ceipal_token:
        get_ceipal_token()
    url = f"https://{CEIPAL_SUBDOMAIN}.ceipal.com/index.php/APIController/v1/{endpoint}"
    headers = {'Authorization': f'Bearer {ceipal_token}'}
    res = requests.get(url, headers=headers, params=params, timeout=15)
    print(f"GET {endpoint} STATUS: {res.status_code}")
    print(f"GET {endpoint} BODY: {res.text[:500]}")
    if res.status_code == 401:
        get_ceipal_token()
        headers = {'Authorization': f'Bearer {ceipal_token}'}
        res = requests.get(url, headers=headers, params=params, timeout=15)
    if res.text.strip():
        return res.json()
    return {}

@app.route('/')
def index():
    return send_from_directory(BASE_DIR, 'index.html')

@app.route('/api/debug')
def debug():
    try:
        token = get_ceipal_token()
        return jsonify({
            'token_ok': bool(token),
            'token_preview': token[:20] if token else None,
            'subdomain': CEIPAL_SUBDOMAIN,
            'username': CEIPAL_USERNAME,
            'api_key_preview': CEIPAL_API_KEY[:10],
            'password_set': bool(CEIPAL_PASSWORD),
            'password_length': len(CEIPAL_PASSWORD)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/candidates')
def get_candidates():
    try:
        data = ceipal_get('applicants')
        candidates = data.get('data') or data.get('applicants') or (data if isinstance(data, list) else [])
        return jsonify({'success': True, 'candidates': candidates, 'total': len(candidates), 'raw_keys': list(data.keys()) if isinstance(data, dict) else 'list'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/requisitions')
def get_requisitions():
    try:
        data = ceipal_get('jobpostings')
        jobs = data.get('data') or data.get('jobs') or []
        return jsonify({'success': True, 'requisitions': jobs})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/health')
def health():
    return jsonify({'status': 'ok', 'service': 'Inteliblue Approval Dashboard'})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
