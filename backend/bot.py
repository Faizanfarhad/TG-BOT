import sys, os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))


import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application , 
    CommandHandler ,
    ContextTypes ,
    MessageHandler , 
    filters,
    ConversationHandler)

from dotenv import load_dotenv
import google.generativeai as genai
import asyncio
import requests

from language_translators.russian_to_english import russian_to_english,handle_russian_input,russian_cancel, RUSSIAN_INPUT
from language_translators.japanese_to_english import japanese_to_english,handle_japanese_input,japanese_cancel , JAPANESE_INPUT
from language_translators.arabic_to_english import arabic_to_english,handle_arabic_input,arabic_cancel , ARABIC_INPUT
from language_translators.hindi_to_english import hindi_to_english , handle_hindi_input, hindi_cancel , HINDI_INPUT
from language_translators.chinese_to_english import chinese_to_english,handle_chinese_input,chinese_cancel,CHINESE_INPUT  
from language_translators.korean_to_english import korean_to_english,handle_korean_input,korean_cancel,KOREAN_INPUT  

load_dotenv()

#db connection
from db_connection.db import is_user_active



# model configuration 
API_TOKEN = os.getenv('API_TOKEN')
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
PAYMENT_SERVER_URL = os.getenv("PAYMENT_SERVER_URL", "http://localhost:8000")  # FastAPI server


if not API_TOKEN or not GEMINI_API_KEY or not PAYMENT_SERVER_URL:
    raise ValueError("Missing API_TOKEN or GEMINI_API_KEY . Please export them first.")

# Model Congif
genai.configure(api_key=GEMINI_API_KEY)
generation_config = genai.GenerationConfig(
    temperature=0.2,
    max_output_tokens=5000,
    top_p=0.9,
)
model = genai.GenerativeModel(                       
                            'gemini-2.5-flash-lite',
                            system_instruction="You are a professional multi language translator that translates input language to  English translations . Do not explain.",
                            generation_config=generation_config
)


# fetching user information 

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
    


#start command 
async def start(update: Update , context:ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    tid = user.id
    username = user.username or user.full_name
    
    if is_user_active(tid):
        await update.message.reply_text("Welcome back — your subscription is active. Use the bot freely.")
        await update.message.reply_text(f"Hello 🫡, I am a Multi Language Translation bot")
        return 
    
    #Not active -> offer payment 
    text = "this bot requires a $5/month Subscription. Click below to pay and activate your trail."
    keyboard =[
        [InlineKeyboardButton("Pay $5 to activate", callback_data="pay_now")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(text, reply_markup=reply_markup) 
    

async def check_cmd(update:Update, context:ContextTypes.DEFAULT_TYPE):
    tid = update.effective_user.id
    try:
        res = requests.get(f"http://127.0.0.1:8000/verify_payment", params={"telegram_id":tid}, timeout=10)
        data = res.json()
        if data.get("status") == 'paid':
            await update.message.reply_text("✅ Subscription active.")
        else:
            await update.message.reply_text("❌ Not active. Use /start to get payment link.")
    except Exception as e:
        await update.message.reply_text(f"⚠️ Error: {e}")

from telegram.ext import CallbackQueryHandler

async def callback_handler(update:Update, context:ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.data == 'pay_now':
        tid = query.from_user.id
        username = query.from_user.username or query.from_user.full_name
        print(username)
        #Create payment link via payment server 
        
        payload = {"telegram_id":tid, "username":username}
        try:
            resp = requests.post(f"{PAYMENT_SERVER_URL}/create_link", json=payload, timeout=10)
            resp.raise_for_status()
            data = resp.json()
            short_url = data.get("short_url")
            if not short_url:
                await query.message.reply_text("Failed to Create payment link , try again ")
                return 
            await query.message.reply_text(f"Open this link to pay : {short_url}\n\nAfter payment, wait a minute and then send /check to refresh. ")
        except Exception as e:
            logger.exception("Create link Error")
            await query.message.reply_text(f"Error creating payment link : {e}")


# for taking command 
async def handle_message(update:Update,context:ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text('Invalid Commands, see \info for knowing about me')
    

# giving information about bot 
async def info(update:Update, context:ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("'/russian_to_english'  use for translating Russian to English")
    await update.message.reply_text(" '/hindi_to_english' use for translating Hindi to English")
    await update.message.reply_text(" '/arabic_to_english' use for translating Arabic to English")
    await update.message.reply_text(" '/japanese_to_english' use for translating Japanese to English")
    await update.message.reply_text(" '/chinese_to_english' use for translating Chinese  to English")
    await update.message.reply_text(" '/korean_to_english' use for translating Korean to English")
    


def main(): 
    
    russian_conv_handler = ConversationHandler(
        entry_points=[CommandHandler("russian_to_english" , russian_to_english)],
        states={RUSSIAN_INPUT :[MessageHandler(filters.TEXT & (~filters.COMMAND), handle_russian_input)]
    },
        fallbacks=[CommandHandler("russian_cancel",russian_cancel)],
    )

    japanese_conv_handler = ConversationHandler(
        entry_points=[CommandHandler("japanese_to_english" , japanese_to_english)],
        states={JAPANESE_INPUT :[MessageHandler(filters.TEXT & (~filters.COMMAND), handle_japanese_input)]
    },
        fallbacks=[CommandHandler("japanese_cancel",japanese_cancel)],
    )

    arabic_conv_handler = ConversationHandler(
        entry_points=[CommandHandler("arabic_to_english" , arabic_to_english)],
        states={ARABIC_INPUT :[MessageHandler(filters.TEXT & (~filters.COMMAND), handle_arabic_input)]
    },
        fallbacks=[CommandHandler("arabic_cancel",arabic_cancel)],
    )

    hindi_conv_handler = ConversationHandler(
        entry_points=[CommandHandler("hindi_to_english" , hindi_to_english)],
        states={HINDI_INPUT :[MessageHandler(filters.TEXT & (~filters.COMMAND), handle_hindi_input)]
    },
        fallbacks=[CommandHandler("hindi_cancel",hindi_cancel)],
    )

    chinese_conv_handler = ConversationHandler(
        entry_points=[CommandHandler("chinese_to_english" , chinese_to_english)],
        states={CHINESE_INPUT :[MessageHandler(filters.TEXT & (~filters.COMMAND), handle_chinese_input)]
    },
        fallbacks=[CommandHandler("chinese_cancel",chinese_cancel)],
    )

    korean_conv_handler = ConversationHandler(
        entry_points=[CommandHandler("korean_to_english" ,korean_to_english)],
        states={KOREAN_INPUT :[MessageHandler(filters.TEXT & (~filters.COMMAND), handle_korean_input)]
    },
        fallbacks=[CommandHandler("korean_cancel",korean_cancel)],
    )

    app = Application.builder().token(API_TOKEN).connect_timeout(30).read_timeout(30).write_timeout(30).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("info", info))
    app.add_handler(CommandHandler("check", check_cmd))
    app.add_handler(CallbackQueryHandler(callback=callback_handler))
    app.add_handler(russian_conv_handler)
    app.add_handler(japanese_conv_handler)
    app.add_handler(arabic_conv_handler)
    app.add_handler(hindi_conv_handler)
    app.add_handler(chinese_conv_handler)
    app.add_handler(korean_conv_handler)
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_message))

    
    app.run_polling(allowed_updates=Update.ALL_TYPES)
    # await app.updater.start_polling()
    
    

if __name__ == '__main__':
    asyncio.run(main())
    