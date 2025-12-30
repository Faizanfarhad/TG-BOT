import sys, os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))


from backend.db_connection.db import activate_subscription, is_user_active , save_payment

user_id = 123456
username = '@Faizan_Farhad'

activate_subscription(user_id,username)
save_payment(user_id, 'TXN12345', 5.00, 'success')


print(is_user_active(user_id))