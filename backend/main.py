import random
import resend
import mysql.connector
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI()

# Allow frontend to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Configuration ---

# MySQL Database Connection details
def get_db_connection():
    try:
        connection = mysql.connector.connect(
            host="127.0.0.1",      # or "localhost"
            user="root",           # Replace with your MySQL username if it's not root
            password="1234",           # Replace with your MySQL password if you have one
            database="group2"
        )
        return connection
    except mysql.connector.Error as err:
        print(f"Database Error: '{err}'")
        return None

# Resend API Key (Replace with your actual key from resend.com)
resend.api_key = "re_FnDzLXnR_GH8qF6atyy5PWuSB1STZLpJR" 

# In-memory storage for OTPs
otp_storage = {}

# --- Models ---
class LoginRequest(BaseModel):
    email: str
    password: str

class VerifyRequest(BaseModel):
    email: str
    otp_code: str

# --- Endpoints ---
@app.get("/")
async def root():
    return {
        "status": "Server is running", 
        "documentation": "Visit http://127.0.0.1:8000/docs to test the API"
    }

@app.post("/login")
async def login(request: LoginRequest):
    # 1. Connect to MySQL and search for the user
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")

    cursor = conn.cursor(dictionary=True)
    
    # Query checking the 'users' table you created
    query = "SELECT * FROM users WHERE email = %s AND password = %s"
    cursor.execute(query, (request.email, request.password))
    user = cursor.fetchone()
    
    cursor.close()
    conn.close()

    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    # 2. If user exists, generate a 6-digit OTP
    otp = str(random.randint(100000, 999999))
    otp_storage[request.email] = otp

    # 3. Send OTP via Resend to the user's email
    try:
        resend.Emails.send({
            "from": "onboarding@resend.dev",
            "to": request.email,
            "subject": "Your Login OTP",
            "html": f"<strong>Hello, your OTP is: {otp}</strong>"
        })
    except Exception as e:
        print(f"Error sending email: {e}")

    # Print to your terminal so you can see it even if the email fails
    print(f"DEBUG OTP for {request.email}: {otp}")
    return {"message": "User found. OTP sent to your email (Check console if email fails)."}

@app.post("/verify-otp")
async def verify_otp(request: VerifyRequest):
    stored_otp = otp_storage.get(request.email)

    if stored_otp and stored_otp == request.otp_code:
        # Clear the OTP after successful login
        del otp_storage[request.email]
        return {"message": "Login Successful!", "status": "success"}

    raise HTTPException(status_code=400, detail="Invalid or expired OTP")