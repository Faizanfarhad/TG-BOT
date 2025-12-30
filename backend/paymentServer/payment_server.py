import sys, os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))


import requests
from fastapi import FastAPI, Query,Request, Header, HTTPException
from backend.db_connection.db import activate_subscription, save_payment
from datetime import datetime
import hmac, hashlib, base64
from dotenv import load_dotenv
load_dotenv()
app = FastAPI()

RAZOR_KEY = os.getenv("RAZORPAY_KEY_ID")
RAZOR_SECRET = os.getenv("RAZORPAY_KEY_SECRET")

AMOUNT_USD = 500.00
CURRENCY = "INR"

'''
# Razorpay expects amount in smallest currency unit only for some APIs; ,
Payment Links accept amount (in PR: they accept amount in INR paise)

# For test, we'll send amount as USD in 'amount',
field if account supports USD. If not, convert to INR.

# For simplicity we will send the amount value as 5.00 and currency USD in the payload below.'''


def razorpay_auth():
    return (RAZOR_KEY,RAZOR_SECRET)

@app.post("/create_link")
async def create_link(payload: dict):
    """
    Expects payload: {"telegram_id": 12345, "username": "faizan"}
    Returns razorpay short_url
    """
    
    data = payload 
    telegram_id = data.get("telegram_id")
    username = data.get("username", "")
    if not telegram_id:
        raise HTTPException(status_code=400, detail="telegram_id_required")
    
    
    # Create payment link via Razorpay Payment Links API (test mode)
    # Docs: https://razorpay.com/docs/api/payment-links/
    url = "https://api.razorpay.com/v1/payment_links"
    
    body = {
        "amount": int(AMOUNT_USD * 100), # amount in cents for USD (Razorpay expects integer amount in smallest unit)
        "currency" : CURRENCY,
        "accept_partial": False,
        "reference_id": str(telegram_id),
        "first_min_partial_amount": 0,
        "description": "Subscription: ₹500/month for Translation Bot",
        "customer":{
            "name": username or f"user_{telegram_id}",
            "email": f"{telegram_id}@example.com"
        },
        "notify":{
            "sms":False,
            "email":False
        },
        "callback_url": "", # we will rely on webhooks; leave blank or provide a confirmation page
        "callback_method": "get"
    }
    
    resp = requests.post(url, json=body, auth=razorpay_auth())
    if resp.status_code not in (200, 201):
        raise HTTPException(status_code=500, detail=f"razorpay error: {resp.text}")
    
    r = resp.json()
    
    #save a pending payment record 
    link_id = r.get("id")
    short_url = r.get("short_url") or r.get("short_link") or r.get("short_url")
    
    #use txn_id = link_id for refrence 
    save_payment(telegram_id,link_id,AMOUNT_USD,"pending")
    
    return {"short_url":short_url, "link_id":link_id, "razorpay_response":r}


@app.post("/webhook")
async def razorpay_webhook(request:Request, x_razorpay_signature: str = Header(None)):
    """
    Razorpay webhook verification:
    - use body raw bytes and RAZOR_SECRET to compute HMAC SHA256 and compare header
    """
    body_bytes = await request.body()
    recieved_sig = x_razorpay_signature
    if not recieved_sig:
        raise HTTPException(status_code=400 , detail="Missing Signature header")
    
    # Verify signature: HMAC_SHA256(body, RAZOR_SECRET) -> hex digest, base64? Razorpay spec: header contains HMAC SHA256 hex string
    # Razorpay gives signature as hex (they typically use HMAC SHA256 hex). We'll verify using hexdigest.
    
    computed = hmac.new(RAZOR_SECRET.encode(), body_bytes , hashlib.sha256).hexdigest()
    if not hmac.compare_digest(computed, recieved_sig):
        #some Razorpay configs use base64; try base64 too
        
        computed_b64 = base64.b64encode(hmac.new(RAZOR_SECRET.encode(), body_bytes , hashlib.sha256).digest()).decode()
        if not hmac.compare_digest(computed_b64, recieved_sig):
            raise HTTPException(status_code=400, detail="INvalid Signature")
        
    payload = await request.json()
    event = payload.get("event")
    data = payload.get("payload", {})
    
    #handle payment_link.paid event
    
    if event == "payment_link.paid":
        payment_entity = data.get("payment", {}).get("entity", {})
        link_entity = data.get("payment_link", {}).get("entity", {})
        
        #Extract  useful feilds 
        
        razorpay_payment_id = payment_entity.get("id") #actual_payemnt id 
        link_id = link_entity.get("id") # the payment link id (we used it as txn_id )
        amount = (payment_entity.get("amount") or 0) / 100.0 # convert to USD/INR based on currency
        
        # Try to find telegram_id from notes or from customer email we set above
        # We used fake email telegramid@example.com earlier, so parse it
        
        customer = link_entity.get("customer", {})
        email  = customer.get("email", "")
        telegram_id = None 
        try:
            if email and "@" in email:
                telegram_id = int(email.split("@")[0])
        except:
            telegram_id = None
        
        # Mark  payment sucess in DB and activate subscription
        
        if telegram_id:
            save_payment(telegram_id, razorpay_payment_id or link_id,amount, "success")
            
            # Activate 30 days Subscription 
            activate_subscription(telegram_id, customer.get("name", f"user_{telegram_id}", days=30))
        return {"status":"ok"}

    #for otjer events , you can log or ignore 
    return {"status":"ignored"}


@app.get("/verify_payment")
def verify_payment(telegram_id:int = Query(...)):
    # 1️⃣ Fetch all payment links for this account
    url = "https://api.razorpay.com/v1/payment_links"
    auth = (RAZOR_KEY, RAZOR_SECRET)
    
    resp = requests.get(url=url, auth=auth, timeout=10)
    resp.raise_for_status()
    
    data = resp.json()
    for link in data.get("items", []):
        if str(link.get("reference_id")) == str(telegram_id):
            if link.get("status") == "paid":
                activate_subscription(telegram_id, f"user_{telegram_id}", days=30)
                return {"status": "paid"}
    return {"status": "not_paid"}
