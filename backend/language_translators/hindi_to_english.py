from telegram import Update
from telegram.ext import (
    Application , 
    CommandHandler ,
    ContextTypes ,
    MessageHandler , 
    filters,
    ConversationHandler)

import os 
from dotenv import load_dotenv
import google.generativeai as genai
import logging 
import sys 

sys.path.insert(0,os.path.abspath(os.path.join(os.path.dirname(__file__),'..')))

logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

load_dotenv()

GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
genai.configure(api_key=GEMINI_API_KEY)

generation_config = genai.GenerationConfig(
    temperature=0.2,
    max_output_tokens=2000,
    top_p=0.9,
)

model = genai.GenerativeModel(                       
                            'gemini-2.5-flash-lite',
                            system_instruction="You are a professional multi language translator that translates input language to  English translations . Do not explain.",
                            generation_config=generation_config
)


HINDI_INPUT = 4

async def hindi_to_english(update:Update, context:ContextTypes.DEFAULT_TYPE):
    
    await update.message.reply_text("Please enter the text in Hindi ( for exit from this conversation use '\hindi_cancel') : ")
    
    return HINDI_INPUT
    

async def handle_hindi_input(update:Update, context:ContextTypes.DEFAULT_TYPE):
    hindi_text = update.message.text
    prompt = f'''Translate only Hindi language to English minimum words as much possible ,(Note:- dont translate  
        other then Hindi Language) , if you recieve  other language then Russian 
        just respone as 'Invalid input Language ':\n\n{hindi_text}'''
    response =  model.generate_content(prompt)
    english_translation = f"English Translated: {response.text}"
    await update.message.reply_text(english_translation)
    
    
async def hindi_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancels and ends the conversation."""
    user = update.message.from_user
    logger.info("User %s canceled the conversation.", user.first_name)
    await update.message.reply_text(
        "Bye! form the '/hindi_to_english' channel for more option use '/info' .")
    return ConversationHandler.END