import sys, os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))


import mysql.connector
from datetime import datetime, timedelta
import os 
from dotenv import load_dotenv
import dotenv

load_dotenv()

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_USER = os.getenv("DB_USER", "root")
DB_PASS = os.getenv("DB_PASS", "faizan@21")
DB_NAME = os.getenv("DB_NAME", "translation_bot_Subscriptions")



def get_db_connection():
    return mysql.connector.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASS,
        database=DB_NAME
    )

#-------------------------
# Save payment transaction 
#-------------------------
def save_payment(user_id, txn_id , amount , status):
    db = get_db_connection()
    cursor = db.cursor()
    
    query = '''
        INSERT INTO tb_payments(user_id , txn_id , amount , status)
        VALUES (%s,%s,%s,%s)
    '''
    cursor.execute(query , (user_id, txn_id, amount, status))
    db.commit()
    cursor.close()
    db.close()



#----------------------------
# ADD and Renew Subscription
#---------------------------- 
    
def activate_subscription(user_id, username, days=30):
    db = get_db_connection()
    cursor = db.cursor()

    query ='''
        INSERT INTO tb_users(user_id , username , is_active, sub_start , sub_end)
        VALUES (%s, %s, 1 , NOW(), DATE_ADD(NOW(), INTERVAL %s DAY))
        ON DUPLICATE KEY UPDATE 
        is_active = 1,
        sub_start = NOW(),
        sub_end =  DATE_ADD(NOW() , INTERVAL %s DAY)
    '''
    cursor.execute(query, (user_id, username , days , days))
    db.commit()
    cursor.close()
    db.close()
    
#---------------------------
# check Active Subscription  
#---------------------------
    
def is_user_active(user_id):
    db = get_db_connection()
    cursor = db.cursor()
    
    query = '''
        SELECT is_active , sub_end
        FROM tb_users
        WHERE USER_ID = %s
    '''

    cursor.execute(query, (user_id,))
    result = cursor.fetchone()
    cursor.close()
    db.close()
    
    if not result:
        return   False
    
    is_active , sub_end = result
    return is_active == 1 and sub_end > datetime.now()
  