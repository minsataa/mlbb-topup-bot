import html
import re
import os
from datetime import datetime
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    ForceReply,
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)
from telegram.error import BadRequest

# ==========================================
# CONFIGURATION
# ==========================================
BOT_TOKEN = "9080446825:AAFP0ap1PE3MOMU539QfFkvnD1vOsMTbDGw"
CHANNEL_USERNAME = "@minsatnnaruto"
CHANNEL_LINK = "https://t.me/minsatnnaruto"
ADMIN_ID =7233111332
DB_PATH = "mlbb_bot.db"

PAYMENT_INFO = (
    "• KBZPay / WavePay: 09779399175\n"
    "• အမည်: DAWLWINLWINOO"
)

# ==========================================
# MLBB PRICES (MMK)
# ==========================================
DIAMONDS = {
    "14": ("14 Diamonds", 1500),
    "28": ("28 Diamonds", 3000),
    "42": ("42 Diamonds", 4200),
    "86": ("86 Diamonds (78+8)", 6750),
    "110": ("110 Diamonds (55+55)", 9000),
    "172": ("172 Diamonds (156+16)", 13500),
    "257": ("257 Diamonds (234+23)", 20250),
    "258": ("258 Diamonds (86+172)", 20250),
    "343": ("343 Diamonds (86+257)", 27000),
    "344": ("344 Diamonds (172+172)", 27000),
    "429": ("429 Diamonds (257+172)", 33750),
    "430": ("430 Diamonds (86+172+172)", 33750),
    "514": ("514 Diamonds (257+257)", 40500),
    "600": ("600 Diamonds (514+86)", 47250),
    "706": ("706 Diamonds (625+81)", 54000),
    "792": ("792 Diamonds (706+86)", 60750),
    "878": ("878 Diamonds (706+172)", 67500),
    "963": ("963 Diamonds (706+257)", 74250),
    "1049": ("1049 Diamonds (706+257+86)", 81000),
    "1050": ("1050 Diamonds (706+172+172)", 81000),
    "1135": ("1135 Diamonds (706+257+172)", 87750),
    "1220": ("1220 Diamonds (706+514)", 94500),
    "1412": ("1412 Diamonds (706×2)", 108000),
    "1584": ("1584 Diamonds (1412+172)", 121500),
    "1669": ("1669 Diamonds (706+706+257)", 128250),
    "1755": ("1755 Diamonds (1412+343)", 135000),
    "1756": ("1756 Diamonds (878+878)", 135000),
    "1841": ("1841 Diamonds (706+706+172+257)", 141750),
    "2195": ("2195 Diamonds", 162000),
    "2538": ("2538 Diamonds (2195+343)", 189000),
    "2901": ("2901 Diamonds (2195+706)", 216000),
    "3244": ("3244 Diamonds (2195+1049)", 243000),
    "3688": ("3688 Diamonds", 270000),
    "4031": ("4031 Diamonds (3688+343)", 297000),
    "4394": ("4394 Diamonds (3688+706)", 324000),
    "4737": ("4737 Diamonds (3688+1049)", 351000),
    "5100": ("5100 Diamonds (3688+1412)", 378000),
    "5532": ("5532 Diamonds", 405000),
    "6238": ("6238 Diamonds (5532+706)", 459000),
    "7727": ("7727 Diamonds (5532+2195)", 567000),
    "9288": ("9288 Diamonds", 675000),
}

DOUBLE_DIAMONDS = {
    "55": ("55 Double Diamonds", 4500),
    "165": ("165 Double Diamonds", 13200),
    "275": ("275 Double Diamonds", 21200),
    "565": ("565 Double Diamonds", 43300),
}

PASSES = {
    "elite": ("Weekly Elite Bundle", 4500),
    "wp": ("Weekly Diamond Pass", 8500),
    "epic": ("Monthly Epic Bundle", 22500),
    "twilight": ("Twilight Pass", 42500),
}

# ==========================================
# DATABASE (SQLite)
# ==========================================
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            balance INTEGER DEFAULT 0
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            player_id TEXT,
            server_id TEXT,
            item_name TEXT,
            price INTEGER,
            status TEXT,
            created_at TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            tx_type TEXT,
            detail TEXT,
            amount INTEGER,
            created_at TEXT
        )
    """)
    conn.commit()
    conn.close()

def get_or_create_user(user_id: int, username: str = "") -> int:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT balance FROM users WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    if not row:
        c.execute(
            "INSERT INTO users (user_id, username, balance) VALUES (?, ?, 0)",
            (user_id, username),
        )
        conn.commit()
        balance = 0
    else:
        balance = row[0]
    conn.close()
    return balance

def update_balance(user_id: int, delta: int, tx_type: str, detail: str):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (delta, user_id))
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    c.execute(
        "INSERT INTO history (user_id, tx_type, detail, amount, created_at) VALUES (?, ?, ?, ?, ?)",
        (user_id, tx_type, detail, delta, now),
    )
    conn.commit()
    conn.close()

def create_order(user_id: int, player_id: str, server_id: str, item_name: str, price: int) -> int:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    c.execute(
        "INSERT INTO orders (user_id, player_id, server_id, item_name, price, status, created_at) "
        "VALUES (?, ?, ?, ?, ?, 'PENDING', ?)",
        (user_id, player_id, server_id, item_name, price, now),
    )
    order_id = c.lastrowid
    conn.commit()
    conn.close()
    return order_id

def get_history(user_id: int, limit: int = 10):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        "SELECT tx_type, detail, amount, created_at FROM history WHERE user_id = ? ORDER BY id DESC LIMIT ?",
        (user_id, limit),
    )
    rows = c.fetchall()
    conn.close()
    return rows

# ==========================================
# KEYBOARDS & TEXT BUILDERS
# ==========================================
def main_menu_kb():
    return ReplyKeyboardMarkup(
        [
            ["🏪 ဈေးဝယ်ရန်", "🔄 လက်ကျန်"],
            ["➕ ငွေဖြည့်ရန်", "🧾 မှတ်တမ်း"],
            ["🚨 Tutorial"],
        ],
        resize_keyboard=True,
    )

def join_channel_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔔 Join Channel", url=CHANNEL_LINK)],
        [InlineKeyboardButton("✅ Join ပြီးပြီ - ပြန်စစ်မယ်", callback_data="check_join")],
    ])

def build_price_text() -> str:
    lines = ["🎮 <b>Mobile Legends Top-up</b>\n"]
    lines.append("<b>Diamonds</b>")
    for name, price in DIAMONDS.values():
        lines.append(f"💎 {name} | {price:,} MMK")
    lines.append("\n<b>Double Diamonds</b>")
    for name, price in DOUBLE_DIAMONDS.values():
        lines.append(f"💎 {name} | {price:,} MMK")
    lines.append("\n<b>Bundles / Passes</b>")
    for name, price in PASSES.values():
        lines.append(f"🎫 {name} | {price:,} MMK")
    lines.append(
        "\n⚡ <b>အမြန် Order:</b> <code>.t GameID Server Diamonds</code>\n"
        "ဥပမာ: <code>.t 599483037(8387) 514</code>\n"
        "Pass: <code>.t 933283730 12700 wp 5</code> (သို့) wp3 / elite / epic / twilight"
    )
    return "\n".join(lines)

# ==========================================
# CHANNEL JOIN CHECK
# ==========================================
async def is_joined(user_id: int, context: ContextTypes.DEFAULT_TYPE) -> bool:
    try:
        member = await context.bot.get_chat_member(CHANNEL_USERNAME, user_id)
        return member.status in ("member", "administrator", "creator")
    except Exception:
        return False

# ==========================================
# .t ORDER PARSER
# ==========================================
ORDER_RE = re.compile(
    r"^\.t\s+(\d+)\s*\(?(\d+)\)?\s+([a-zA-Z0-9]+)(?:\s+(\d+))?$"
)

def parse_dot_t(text: str):
    m = ORDER_RE.match(text.strip())
    if not m:
        return None, "ပုံစံမမှန်ပါ။ ဥပမာ: .t 599483037(8387) 514 သို့ .t 933283730 12700 wp 5"

    player_id, server_id, item_raw, qty_str = m.groups()
    item_key = item_raw.lower()
    qty = int(qty_str) if qty_str else 1

    wp_m = re.match(r"^wp(\d+)$", item_key)
    if wp_m:
        item_key = "wp"
        qty = int(wp_m.group(1))

    if qty < 1 or qty > 50:
        return None, "အရည်အတွက်သည် ၁ မှ ၅၀ အတွင်း ဖြစ်ရပါမည်။"

    if item_key in DIAMONDS:
        name, unit_price = DIAMONDS[item_key]
        return {
            "player_id": player_id,
            "server_id": server_id,
            "item_name": name,
            "price": unit_price,
            "qty": 1,
        }, None

    if item_key in DOUBLE_DIAMONDS:
        name, unit_price = DOUBLE_DIAMONDS[item_key]
        return {
            "player_id": player_id,
            "server_id": server_id,
            "item_name": name,
            "price": unit_price,
            "qty": 1,
        }, None

    if item_key in PASSES:
        name, unit_price = PASSES[item_key]
        total = unit_price * qty
        label = f"{name} ×{qty}" if qty > 1 else name
        return {
            "player_id": player_id,
            "server_id": server_id,
            "item_name": label,
            "price": total,
            "qty": qty,
        }, None

    return None, f"'{item_raw}' Package မတွေ့ပါ။ ဈေးနှုန်းစာရင်းကို 🏪 ဈေးဝယ်ရန် တွင် ကြည့်ပါ။"

# ==========================================
# HANDLERS
# ==========================================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    safe_name = html.escape(user.first_name or "")
    balance = get_or_create_user(user.id, user.username or user.first_name or "")

    if not await is_joined(user.id, context):
        await update.message.reply_text(
            "🔔 Channel join ပြီးမှ သုံးလို့ရပါမယ်\n\nအသုံးပြုနည်းကြည့်ရန် /tutorial ကို နှိပ်ပါ။",
            reply_markup=join_channel_kb(),
        )
        return

    await update.message.reply_text(
        f"✓ Channel join ထားတာ အတည်ပြုပြီးပါပြီ။\n\n"
        f"🧧 မင်္ဂလာပါ {safe_name}\n"
        f"🔄 လက်ကျန်ငွေ: {balance:,} MMK\n\n"
        f"⚡ MLBB မှာရန်: <code>.t GameID Server Diamonds</code>",
        parse_mode="HTML",
        reply_markup=main_menu_kb(),
    )

async def tutorial_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🚨 <b>အသုံးပြုနည်း (Tutorial)</b>\n\n"
        "1. Diamonds မှာရန်:\n"
        "<code>.t 599483037(8387) 514</code>\n"
        "<code>.t 599483037 8387 514</code>\n"
        "(Zone ID ကို ကွင်းစ/ကွင်းပိတ် ပါလည်းရ၊ မပါလည်းရပါတယ်)\n\n"
        "2. Pass / Bundle မှာရန်:\n"
        "<code>.t 933283730 12700 wp 5</code>\n"
        "<code>.t 933283730 12700 wp3</code>\n"
        "<code>.t 933283730 12700 elite</code>\n"
        "<code>.t 933283730 12700 epic</code>\n"
        "<code>.t 933283730 12700 twilight</code>\n\n"
        "Confirm နှိပ်မှ ဝယ်ယူမှု အတည်ပြုပြီး လက်ကျန်ငွေ နှုတ်ပါမယ်။",
        parse_mode="HTML",
    )

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    photo_file = update.message.photo[-1].file_id

    caption_text = (
        f"🚨 <b>ငွေလွှဲပြေစာ အတည်ပြုရန်</b>\n"
        f"User: {html.escape(user.first_name)} (<code>{user.id}</code>)\n"
        f"<i>မှတ်ချက်: Approve & Set Amount ကို နှိပ်ပြီး ငွေပမာဏ ရိုက်ထည့်ပါ။</i>"
    )

    kb = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Approve & Set Amount", callback_data=f"approve_{user.id}"),
            InlineKeyboardButton("❌ Reject", callback_data=f"reject_{user.id}"),
        ]
    ])

    try:
        await context.bot.send_photo(
            chat_id=ADMIN_ID,
            photo=photo_file,
            caption=caption_text,
            parse_mode="HTML",
            reply_markup=kb,
        )
    except BadRequest:
        pass
        
    await update.message.reply_text("✅ သင့်ငွေလွှဲပြေစာကို Admin ထံ ပေးပို့ပြီးပါပြီ။ Admin စစ်ဆေးပြီးသည်အထိ ခေတ္တစောင့်ပေးပါ။")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    text = (update.message.text or "").strip()

    # Check if admin is replying with the amount to add
    if user.id == ADMIN_ID and update.message.reply_to_message and "approving_user_id" in context.chat_data:
        try:
            target_id = context.chat_data["approving_user_id"]
            amount = int(re.sub(r"[^\d]", "", text))
            
            update_balance(target_id, amount, "ငွေဖြည့်မှု", "Admin အတည်ပြုခြင်း")
            
            # Update admin's message confirmation safely
            try:
                await update.message.reply_to_message.edit_reply_markup(reply_markup=None)
            except BadRequest:
                pass
                
            await update.message.reply_to_message.reply_text(f"✅ အတည်ပြုပြီး။ User ထံ {amount:,} MMK ထည့်ပေးလိုက်ပါပြီ။")
            
            # Notify user
            await context.bot.send_message(
                chat_id=target_id,
                text=f"🎉 သင့်ငွေလွှဲပြေစာကို Admin မှ အတည်ပြုပေးလိုက်ပါပြီ။ လက်ကျန်ငွေ <b>{amount:,} MMK</b> တိုးသွားပါပြီ！",
                parse_mode="HTML"
            )
            
            context.chat_data.pop("approving_user_id", None)
        except (ValueError, IndexError):
            await update.message.reply_text("⚠️ ကျေးဇူးပြု၍ ဂဏန်းအတိအကျ ပြန်လည်ရိုက်ထည့်ပေးပါ။")
        return

    if not await is_joined(user.id, context):
        await update.message.reply_text(
            "🔔 Channel join ပြီးမှ သုံးလို့ရပါမယ်",
            reply_markup=join_channel_kb(),
        )
        return

    balance = get_or_create_user(user.id, user.username or user.first_name or "")

    if text.startswith(".t "):
        order, err = parse_dot_t(text)
        if err:
            await update.message.reply_text(f"⚠️ {err}")
            return

        context.user_data["pending_order"] = order
        kb = InlineKeyboardMarkup([
            [
                InlineKeyboardButton("✅ Confirm", callback_data="confirm_order"),
                InlineKeyboardButton("❌ Cancel", callback_data="cancel_order"),
            ]
        ])
        await update.message.reply_text(
            f"📝 <b>Order အတည်ပြုပါ</b>\n\n"
            f"• Game ID: <code>{order['player_id']}</code>\n"
            f"• Server/Zone ID: <code>{order['server_id']}</code>\n"
            f"• Package: {order['item_name']}\n"
            f"• ကျသင့်ငွေ: <b>{order['price']:,} MMK</b>\n"
            f"• လက်ကျန်ငွေ: {balance:,} MMK\n\n"
            f"Confirm နှိပ်မှ ဝယ်ယူပါမယ်။",
            parse_mode="HTML",
            reply_markup=kb,
        )
        return

    if text == "🏪 ဈေးဝယ်ရန်":
        await update.message.reply_text(build_price_text(), parse_mode="HTML")
    elif text == "🔄 လက်ကျန်":
        await update.message.reply_text(
            f"🔄 သင့်လက်ရှိ လက်ကျန်ငွေ: <b>{balance:,} MMK</b>",
            parse_mode="HTML",
        )
    elif text == "➕ ငွေဖြည့်ရန်":
        await update.message.reply_text(
            f"➕ <b>ငွေဖြည့်ရန်</b>\n\n{PAYMENT_INFO}\n\n"
            f"ငွေလွှဲပြီးပါက လွှဲပြေစာနှင့် သင့် User ID (<code>{user.id}</code>) ကို Admin ထံ ပေးပို့ပါ။",
            parse_mode="HTML",
        )
    elif text == "🧾 မှတ်တမ်း":
        rows = get_history(user.id)
        if not rows:
            await update.message.reply_text("လုပ်ဆောင်မှု မှတ်တမ်း မရှိသေးပါ။")
            return
        lines = ["<b>🧾 နောက်ဆုံး မှတ်တမ်းများ</b>\n"]
        for tx_type, detail, amount, created_at in rows:
            sign = "+" if amount > 0 else ""
            lines.append(f"• [{created_at}] {tx_type} - {detail}: {sign}{amount:,} MMK")
        await update.message.reply_text("\n".join(lines), parse_mode="HTML")
    elif text == "🚨 Tutorial":
        await tutorial_cmd(update, context)

async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    try:
        await query.answer()
    except BadRequest:
        return
    user = query.from_user

    if query.data == "check_join":
        if await is_joined(user.id, context):
            balance = get_or_create_user(user.id, user.username or user.first_name or "")
            await query.message.reply_text(
                f"✓ Channel join ထားတာ အတည်ပြုပြီးပါပြီ။\n\n"
                f"🧧 မင်္ဂလာပါ {user.first_name}\n"
                f"🔄 လက်ကျန်ငွေ: {balance:,} MMK",
                reply_markup=main_menu_kb(),
            )
        else:
            await query.message.reply_text(
                "Channel ကို မ Join ရသေးပါဘူးခင်ဗျာ။",
                reply_markup=join_channel_kb(),
            )
        return

    if query.data.startswith("approve_"):
        target_id = int(query.data.split("_")[1])
        context.chat_data["approving_user_id"] = target_id
        
        await query.message.reply_text(
            "💰 ကျေးဇူးပြု၍ User ထံ ထည့်ပေးမည့် ငွေပမာဏ (MMK) ကို ရိုက်ထည့်ပေးပါ။ (Reply နှိပ်၍ ဖြေကြားပါ)",
            reply_markup=ForceReply(selective=True)
        )
        return

    if query.data.startswith("reject_"):
        target_id = int(query.data.split("_")[1])
        await query.edit_message_caption(caption=query.message.caption_html + "\n\n❌ <b>Rejected ဖြစ်သွားပါသည်။</b>", parse_mode="HTML")
        await context.bot.send_message(chat_id=target_id, text="⚠️ သင်၏ ငွေလွှဲပြေစာအား ပယ်ချလိုက်ပါသည်။ အသေးစိတ်ကို Admin ထံ ဆက်သွယ်မေးမြန်းနိုင်ပါသည်။")
        return

    if query.data == "cancel_order":
        context.user_data.pop("pending_order", None)
        await query.edit_message_text("❌ Order ကို ပယ်ဖျက်လိုက်ပါပြီ။")
        return

    if query.data == "confirm_order":
        order = context.user_data.pop("pending_order", None)
        if not order:
            await query.edit_message_text("⚠️ Order အချက်အလက် မရှိတော့ပါ။ ထပ်မံ ရိုက်ထည့်ပါ။")
            return

        balance = get_or_create_user(user.id, user.username or user.first_name or "")
        price = order["price"]
        if balance < price:
            await query.edit_message_text(
                f"⚠️ လက်ကျန်ငွေ မလုံလောက်ပါ။\n"
                f"လိုအပ်ငွေ: {price:,} MMK\n"
                f"လက်ရှိလက်ကျန်: {balance:,} MMK"
            )
            return

        update_balance(
            user.id,
            -price,
            "MLBB Order",
            f"{order['item_name']} ({order['player_id']}|{order['server_id']})",
        )
        order_id = create_order(
            user.id, order["player_id"], order["server_id"], order["item_name"], price
        )
        new_balance = balance - price

        await query.edit_message_text(
            f"✅ <b>Order အောင်မြင်စွာ လက်ခံပြီးပါပြီ!</b>\n\n"
            f"• Order ID: <code>#{order_id}</code>\n"
            f"• Game ID: <code>{order['player_id']}({order['server_id']})</code>\n"
            f"• Package: {order['item_name']}\n"
            f"• ကျသင့်ငွေ: {price:,} MMK\n"
            f"• လက်ကျန်ငွေ: {new_balance:,} MMK",
            parse_mode="HTML",
        )

        safe_name = html.escape(user.first_name or "")
        try:
            await context.bot.send_message(
                chat_id=ADMIN_ID,
                text=(
                    f"🆕 <b>MLBB Order #{order_id}</b>\n"
                    f"User: {safe_name} (<code>{user.id}</code>)\n"
                    f"ID: <code>{order['player_id']}({order['server_id']})</code>\n"
                    f"Item: {order['item_name']}\n"
                    f"Price: {price:,} MMK"
                ),
                parse_mode="HTML",
            )
        except BadRequest:
            pass

# Admin command: /addbalance <user_id> <amount>
async def add_balance_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    try:
        target_id = int(context.args[0])
        amount = int(context.args[1])
        get_or_create_user(target_id, "")
        update_balance(target_id, amount, "ငွေဖြည့်မှု", "Admin မှ ထည့်ပေးခြင်း")
        await update.message.reply_text(
            f"✅ User {target_id} ထံ {amount:,} MMK ထည့်ပေးပြီးပါပြီ။"
        )
    except (IndexError, ValueError):
        await update.message.reply_text("အသုံးပြုပုံ: /addbalance <user_id> <amount>")

def main():
    init_db()
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("tutorial", tutorial_cmd))
    app.add_handler(CommandHandler("addbalance", add_balance_cmd))
    app.add_handler(CallbackQueryHandler(callback_handler))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("MLBB Top-up Bot running...")
    app.run_polling(bootstrap_retries=-1)

if __name__ == "__main__":
    main()
