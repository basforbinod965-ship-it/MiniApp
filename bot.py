#!/usr/bin/env python3
# bot/bot.py — CashRoll Telegram Bot

import logging
import mysql.connector
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from config import BOT_TOKEN, DB_CONFIG, MINIAPP_URL, WELCOME_MESSAGE

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)


# ── Database ────────────────────────────────────────
def get_db():
    return mysql.connector.connect(**DB_CONFIG)


def get_setting(key: str, default: str = '') -> str:
    db = get_db()
    cur = db.cursor(dictionary=True)
    cur.execute("SELECT setting_value FROM cr_settings WHERE setting_key = %s", (key,))
    row = cur.fetchone()
    db.close()
    return row['setting_value'] if row else default


# ── /start handler ──────────────────────────────────
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user     = update.effective_user
    ref_code = context.args[0] if context.args else None

    # Build mini app URL with ref code
    miniapp_url = MINIAPP_URL
    if ref_code:
        miniapp_url += f"?ref={ref_code}"

    app_name = get_setting('app_name', 'CashRoll')
    reward   = get_setting('reward_per_refer', '10.00')

    welcome_text = (
        f"👋 *Welcome to {app_name}, {user.first_name}!*\n\n"
        f"💰 *Refer friends & earn ₹{reward} per referral!*\n\n"
        f"📋 *How it works:*\n"
        f"1️⃣ Share your referral link\n"
        f"2️⃣ Friend joins & verifies channels\n"
        f"3️⃣ You earn ₹{reward} instantly!\n\n"
        f"💸 Withdraw anytime to your Saathi Gateway wallet!\n\n"
        f"👇 *Open the app to get started:*"
    )

    keyboard = InlineKeyboardMarkup([[
        InlineKeyboardButton(
            text=f"🚀 Open {app_name}",
            web_app=WebAppInfo(url=miniapp_url)
        )
    ]])

    await update.message.reply_text(
        welcome_text,
        parse_mode='Markdown',
        reply_markup=keyboard
    )


# ── /balance handler ────────────────────────────────
async def balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db   = get_db()
    cur  = db.cursor(dictionary=True)
    cur.execute(
        "SELECT balance, refer_code, "
        "(SELECT COUNT(*) FROM cr_referrals WHERE referrer_id = cr_users.id AND status='credited') as refer_count "
        "FROM cr_users WHERE telegram_id = %s",
        (user.id,)
    )
    row = cur.fetchone()
    db.close()

    if not row:
        await update.message.reply_text("⚠️ Account nahi mila. /start se register karein.")
        return

    await update.message.reply_text(
        f"💰 *Your Balance*\n\n"
        f"Balance: *₹{row['balance']}*\n"
        f"Total Refers: *{row['refer_count']}*\n"
        f"Refer Code: `{row['refer_code']}`",
        parse_mode='Markdown'
    )


# ── /refer handler ──────────────────────────────────
async def refer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db   = get_db()
    cur  = db.cursor(dictionary=True)
    cur.execute("SELECT refer_code FROM cr_users WHERE telegram_id = %s", (user.id,))
    row = cur.fetchone()
    db.close()

    if not row:
        await update.message.reply_text("⚠️ Pehle /start karein.")
        return

    from config import BOT_USERNAME
    ref_link = f"https://t.me/{BOT_USERNAME}?start={row['refer_code']}"
    reward   = get_setting('reward_per_refer', '10.00')

    await update.message.reply_text(
        f"🔗 *Your Referral Link*\n\n"
        f"`{ref_link}`\n\n"
        f"💰 Har successful refer pe: *₹{reward}*\n\n"
        f"Apne dosto ko share karo! 🚀",
        parse_mode='Markdown'
    )


# ── /help handler ───────────────────────────────────
async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📋 *CashRoll Commands*\n\n"
        "/start — App open karo\n"
        "/balance — Balance check karo\n"
        "/refer — Referral link lo\n"
        "/help — Yeh message\n\n"
        "🆘 Support ke liye admin se contact karein.",
        parse_mode='Markdown'
    )


# ── Unknown messages ─────────────────────────────────
async def unknown(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = InlineKeyboardMarkup([[
        InlineKeyboardButton("🚀 Open App", web_app=WebAppInfo(url=MINIAPP_URL))
    ]])
    await update.message.reply_text(
        "App kholne ke liye neeche button dabao 👇",
        reply_markup=keyboard
    )


# ── Main ─────────────────────────────────────────────
def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start",   start))
    app.add_handler(CommandHandler("balance", balance))
    app.add_handler(CommandHandler("refer",   refer))
    app.add_handler(CommandHandler("help",    help_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, unknown))

    logger.info("🤖 CashRoll Bot starting...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()
