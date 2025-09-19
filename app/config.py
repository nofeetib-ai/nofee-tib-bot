from dataclasses import dataclass
from dotenv import load_dotenv
import os
load_dotenv()

@dataclass
class Settings:
    bot_token: str
    admin_chat_id: int
    default_lang: str
    card_text: str
    admin_password: str
    db_path: str
    web_host: str
    web_port: int
    web_url: str
    flask_secret: str
    log_path: str

def get_settings() -> Settings:
    base_dir = os.path.dirname(os.path.dirname(__file__))
    return Settings(
        bot_token=os.getenv("BOT_TOKEN","").strip(),
        admin_chat_id=int(os.getenv("ADMIN_CHAT_ID","0")),
        default_lang=os.getenv("DEFAULT_LANG","uz").strip().lower(),
        card_text=os.getenv("CARD_TEXT","").strip(),
        admin_password=os.getenv("ADMIN_PASSWORD","").strip(),
        db_path=os.path.join(base_dir, "data", "bot.db"),
        web_host=os.getenv("WEB_ADMIN_HOST","0.0.0.0").strip(),
        web_port=int(os.getenv("WEB_ADMIN_PORT","8000")),
        web_url=os.getenv("WEB_ADMIN_URL","http://127.0.0.1:8000").strip(),
        flask_secret=os.getenv("FLASK_SECRET","secret"),
        log_path=os.path.join(base_dir, "logs", "bot.log"),
    )
