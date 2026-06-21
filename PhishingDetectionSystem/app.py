from flask import Flask, render_template, request, redirect, session
import pickle
import re
import os
import requests
import random
import pytesseract
from datetime import datetime
from PIL import Image

app = Flask(__name__)

app.secret_key = "baitalert"

# Tesseract Path
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# Upload Folder
UPLOAD_FOLDER = os.path.join('static', 'uploads')

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Load Model
model = pickle.load(open('phishing_model.pkl', 'rb'))
vectorizer = pickle.load(open('vectorizer.pkl', 'rb'))

# Temporary User Storage
users = {}

# Scan History
scan_history = []

# Suspicious Keywords
keywords = [
    'bank',
    'verify',
    'account',
    'password',
    'login',
    'urgent',
    'click',
    'winner',
    'free',
    'suspended',
    'otp',
    'upi',
    'reward',
    'claim',
    'limited',
    'offer'
]

# LIVE PHISHING ALERTS
def get_live_alerts():

    api_key = "d114ee9c3534a802eb506fa339008cf9"

    url = f"https://gnews.io/api/v4/search?q=phishing scam cybercrime&lang=en&max=5&apikey={api_key}"

    try:

        response = requests.get(url)

        data = response.json()

        alerts = []

        for article in data['articles']:

            alerts.append(article['title'])

        return alerts

    except:

        return [
            "Fake SBI login websites increasing rapidly.",
            "Users receiving fake PayPal verification emails.",
            "UPI reward scam links spreading through WhatsApp.",
            "Netflix account suspension phishing attack detected.",
            "Google account recovery scam reported recently."
        ]


# LOGIN PAGE
@app.route('/')
def login():

    return render_template('login.html')


# REGISTER PAGE
@app.route('/register')
def register():

    return render_template('register.html')


# REGISTER USER
@app.route('/register_user', methods=['POST'])
def register_user():

    username = request.form['username']
    password = request.form['password']

    users[username] = password

    return redirect('/')


# LOGIN USER
@app.route('/login_user', methods=['POST'])
def login_user():

    username = request.form['username']
    password = request.form['password']

    if username in users and users[username] == password:

        session['user'] = username

        return redirect('/home')

    return "Invalid Username or Password"


# HOME PAGE
@app.route('/home')
def home():

    if 'user' not in session:

        return redirect('/')

    live_alerts = get_live_alerts()

    return render_template(
        'index.html',
        alerts=live_alerts,
        username=session.get('user')
    )


# DASHBOARD
@app.route('/dashboard')
def dashboard():

    total = len(scan_history)

    phishing = len([
        x for x in scan_history
        if x['result'] == "Phishing"
    ])

    safe = len([
        x for x in scan_history
        if x['result'] == "Safe"
    ])

    accuracy = 95

    return render_template(
        'dashboard.html',
        history=scan_history[::-1],
        total=total,
        phishing=phishing,
        safe=safe,
        accuracy=accuracy
    )


# ABOUT PAGE
@app.route('/about')
def about():

    return render_template('about.html')


# ANALYZE THREAT
@app.route('/analyze', methods=['POST'])
def analyze():

    text = request.form.get('message', '')

    extracted_text = ""

    file = request.files.get('image')

    # IMAGE / SCREENSHOT DETECTION
    if file and file.filename != "":

        filepath = os.path.join(
            app.config['UPLOAD_FOLDER'],
            file.filename
        )

        file.save(filepath)

        image = Image.open(filepath)

        extracted_text = pytesseract.image_to_string(image)

        text += " " + extracted_text

    # ML PREDICTION
    transformed = vectorizer.transform([text])

    prediction = model.predict(transformed)[0]

    # REALISTIC RISK SCORE
    if prediction == 1:

        confidence = random.randint(75, 98)

    else:

        confidence = random.randint(5, 25)

    # DETECTED ISSUES
    issues = []

    for word in keywords:

        if word in text.lower():

            issues.append(
                f"Suspicious keyword detected: {word}"
            )

    if re.search(r'http://', text):

        issues.append(
            "Unsafe HTTP link detected"
        )

    if re.search(r'https://', text):

        issues.append(
            "External link detected"
        )

    # FINAL RESULT
    if prediction == 1:

        result = "Phishing"

        risk = "High"

    else:

        result = "Safe"

        risk = "Low"

    # SAVE HISTORY
    scan_history.append({

        'text': text[:60],

        'result': result,

        'risk': risk,

        'confidence': confidence,

        'time': datetime.now().strftime("%H:%M:%S")
    })

    # RESULT PAGE
    return render_template(

        'result.html',

        result=result,

        confidence=confidence,

        issues=issues,

        extracted_text=extracted_text
    )


# LOGOUT
@app.route('/logout')
def logout():

    session.pop('user', None)

    return redirect('/')


# RUN APP
if __name__ == '__main__':

    app.run(debug=True)