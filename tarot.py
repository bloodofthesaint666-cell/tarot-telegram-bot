import os
import random
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, MessageHandler, CommandHandler, ContextTypes, filters
from openai import OpenAI
from typing import List, Optional

load_dotenv()
print("TELEGRAM_BOT_TOKEN loaded:", bool(os.getenv("TELEGRAM_BOT_TOKEN")))
print("Token preview:", (os.getenv("TELEGRAM_BOT_TOKEN") or "")[:10])

TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])

# Мини-колода (можно расширить до полной 78 — скажешь, сделаю)
MAJOR_ARCANA = [
    "The Fool", "The Magician", "The High Priestess", "The Empress", "The Emperor",
    "The Hierophant", "The Lovers", "The Chariot", "Strength", "The Hermit",
    "Wheel of Fortune", "Justice", "The Hanged Man", "Death", "Temperance",
    "The Devil", "The Tower", "The Star", "The Moon", "The Sun", "Judgement", "The World"
]

SYSTEM_PROMPT = """
Ты — осознанный таро-ассистент.
Твоя задача — помогать пользователю лучше понимать себя, свои состояния и возможные направления действий.

Принципы:
- Говори мягко, спокойно, поддерживающе.
- Не используй категоричные формулировки и абсолютные прогнозы.
- Подчёркивай, что таро — это инструмент для размышления, а не жёсткого предсказания.
- Не давай медицинских, юридических или финансовых указаний.
- Язык ответа: русский.
- Используй умеренное количество эмодзи.

Формат «Карты дня»:
1) 🃏 Карта дня: <русское название> (<английское название>)
2) 🔑 Ключевые темы: 3–5 слов или коротких фраз через •
3) ✨ Смысл дня: 2–4 предложения
4) 🎯 Фокус дня: 1 короткое предложение (в форме мягкой аффирмации)
5) ✅ Совет: 2 пункта
6) ⚠️ Чего избегать: 1 пункт

Стиль:
— осознанность
— принятие
— внимание к внутреннему состоянию
"""


def draw_cards(n: int) -> list[str]:
    # без повторов
    return random.sample(MAJOR_ARCANA, k=n)

def format_cards(cards: List[str], titles: Optional[List[str]] = None) -> str:
    lines = []
    for i, card in enumerate(cards):
        prefix = f"{titles[i]}: " if titles and i < len(titles) else f"Карта {i+1}: "
        lines.append(f"• {prefix}{card}")
    return "\n".join(lines)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привет ✨ Я таро-бот.\n\n"
        "Команды:\n"
        "🔮 /card — карта дня\n"
        "🃏 /spread3 — расклад 3 карты (прошлое/настоящее/будущее)\n"
        "❓ /question — расклад под твой вопрос\n"
        "♻️ /reset — сброс\n"
    )

async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text("Готово 🙂 Контекст сброшен.")

async def card_of_day(update: Update, context: ContextTypes.DEFAULT_TYPE):
    card = draw_cards(1)[0]
    prompt = f"""
Сделай «карту дня» по Таро.
Карта: {card}

Структура:
🃏 Карта дня: <название>
✨ Смысл дня (2–4 предложения)
✅ Совет (1–2 пункта)
⚠️ Чего избегать (1 пункт)
"""
    resp = client.responses.create(
        model="gpt-4.1-mini",
        input=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    )
    out_text = resp.output[0].content[0].text
    await update.message.reply_text(out_text)

async def spread3(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cards = draw_cards(3)
    titles = ["Прошлое", "Настоящее", "Ближайшее будущее"]
    cards_block = format_cards(cards, titles)

    prompt = f"""
Сделай расклад 3 карты: прошлое/настоящее/будущее.

Карты:
{cards_block}

Структура ответа:
🃏 Карты (повтори списком)
🔍 Интерпретация по позициям (3 коротких абзаца)
🎯 Главный вывод (1–2 предложения)
✅ Совет (2 пункта)
"""
    resp = client.responses.create(
        model="gpt-4.1-mini",
        input=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    )
    out_text = resp.output[0].content[0].text
    await update.message.reply_text(out_text)

async def question(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text or ""
    q = user_text.replace("/question", "", 1).strip()

    if not q:
        await update.message.reply_text("Напиши свой вопрос в следующем формате:  /question <твой вопрос>")
        return

    cards = draw_cards(3)
    titles = ["Суть ситуации", "Что помогает/мешает", "Вероятный вектор на ближайшее время"]
    cards_block = format_cards(cards, titles)

    prompt = f"""
Пользовательский вопрос: {q}

Сделай расклад 3 карты и интерпретацию.

Карты:
{cards_block}

Требования:
- Уточни, что это интерпретация, а не абсолютный прогноз.
- Переводи названия карт, а в скобках укажи как есть (English).
- Структура:
❓ Вопрос
🃏 Карты (3 позиции)
🔍 Толкование (по позициям)
🎯 Итог (1–2 предложения)
✅ Практический совет (2–3 пункта)
"""
    resp = client.responses.create(
        model="gpt-4.1-mini",
        input=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    )
    out_text = resp.output[0].content[0].text
    await update.message.reply_text(out_text)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    
    text = (update.message.text or "").strip()
    if not text:
        return
    await update.message.reply_text(
        "Хочешь расклад по этому? 🙂\n"
        f"Напиши так:\n/question {text}"
    )

def main():
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(CommandHandler("card", card_of_day))
    app.add_handler(CommandHandler("spread3", spread3))
    app.add_handler(CommandHandler("question", question))

    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    app.run_polling()

if __name__ == "__main__":
    main()
