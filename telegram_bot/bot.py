import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto, LabeledPrice
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters, \
    PreCheckoutQueryHandler
import json
import os
import re
from datetime import datetime

# Enable logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# Store user choices temporarily
user_sessions = {}

# Subscription options (Amharic)
SUBSCRIPTION_TYPES = {
    "monthly": {"name": "ተደጋጋሚ ክፍያ", "fee": "500 ETB", "stars": 250},
    "onetime": {"name": "የአንድ ጊዜ መዳረሻ", "fee": "1000 ETB", "stars": 500}
}

PAYMENT_METHODS = {
    "crypto": "Crypto (USDT)",
    "telegram_star": "Telegram star",
    "cbe": "CBE",
    "telebirr": "Telebirr",
    "mpesa": "MPesa",
}

# Admin username
ADMIN_USERNAME = "@jobenale"

# Payment instructions for Crypto and Mobile Banking only
PAYMENT_INSTRUCTIONS = {
    "crypto": (
            "🪙 **USDT ክፍያ መመሪያ**\n\n"
            "እባክዎ ከታች ካሉት አማራጮች አንዱን በመጠቀም ክፍያ ይፈጽሙ።\n\n"
            "──────────────────\n"
            "**1️⃣ TRON (TRC20)**\n"
            "• Coin: USDT\n"
            "• Network: TRON (TRC20)\n"
            "• Address: `TH7pzVS51MAmm3XwRbvzHGVHnoYQ1YavVv`\n"
            "• ⚠️ Send USDT using TRON (TRC20) network only\n\n"
            "──────────────────\n"
            "**2️⃣ Ethereum (ERC20)**\n"
            "• Coin: USDT\n"
            "• Network: Ethereum (ERC20)\n"
            "• Address: `0x4E6a4054BB8Fd7F235a2EBF81790f5da36141a92`\n"
            "• ⚠️ Send USDT using Ethereum (ERC20) network only\n\n"
            "──────────────────\n"
            "**3️⃣ BSC (BEP20)**\n"
            "• Coin: USDT\n"
            "• Network: BSC (BEP20)\n"
            "• Address: `0x4E6a4054BB8Fd7F235a2EBF81790f5da36141a92`\n"
            "• ⚠️ Send USDT using BSC (BEP20) network only\n\n"
            "──────────────────\n"
            "💰 **Amount:** $3.2 USDT(ተደጋጋሚ) or $6.5 USDT(የአንድ ጊዜ) \n\n"
            "📸 **After payment, send screenshot**\n\n"
            "⚠️ **IMPORTANT:**\n"
            "• Sending on wrong network = permanent loss\n"
            "• Use only the 3 networks above"
        ),
    "cbe": (
        "🏦 **CBE ክፍያ**\n\n"
        "1️⃣ ከታች ባለው **'Get Account'** ቁልፍ ይጫኑ\n"
        "2️⃣ የአካውንት ዝርዝሮችን ይቀበሉ\n"
        "3️⃣ ወደ አካውንቱ ይክፈሉ\n"
        "4️⃣ የክፍያ ማረጋገጫ screenshot ይላኩ\n\n"
        "💰 **የክፍያ መጠን:**\n"
        "• ተደጋጋሚ: 500 ETB\n"
        "• የአንድ ጊዜ: 1000 ETB\n\n"
        "📸 **ከክፍያ በኋላ screenshot ይላኩ**"
    ),
    "telebirr": (
        "📱 **ቴሌብር ክፍያ**\n\n"
        "1️⃣ ከታች ባለው **'Get Account'** ቁልፍ ይጫኑ\n"
        "2️⃣ የአካውንት ዝርዝሮችን ይቀበሉ\n"
        "3️⃣ ወደ አካውንቱ ይክፈሉ\n"
        "4️⃣ የክፍያ ማረጋገጫ screenshot ይላኩ\n\n"
        "💰 **የክፍያ መጠን:**\n"
        "• ተደጋጋሚ: 500 ETB\n"
        "• የአንድ ጊዜ: 1000 ETB\n\n"
        "📸 **ከክፍያ በኋላ screenshot ይላኩ**"
    ),
    "mpesa": (
            "🏦 **MPesa ክፍያ መመሪያ**\n\n"
            "1️⃣ ታች ባለው account ይክፈሉ:\n"
            "📋 አካውንት ቁጥር: 0709564092\n"
            "👤 ስም: Zebenay Zeleke\n\n"
            "2️⃣ የክፍያ መጠን: ተመጣጣኝ ብር (500 ETB(ተደጋጋሚ) or 1000 ETB)(አንድ ጊዘ)\n\n"
            "3️⃣ ከከፈሉ በኋላ screenshot ይላኩ\n\n"
            "⚠️ *ማሳሰቢያ*:** የክፍያ ማረጋገጫ screenshot ይላኩ"
        ),
}

# ============================================
# PREVIEW IMAGE FILE IDs (3 images)
# ============================================
PREVIEW_IMAGE_FILE_IDS = [
    "AgACAgQAAxkBAAMEamjPo0lQyXn8Ii5FtwIosG7m05sAAowMaxtbdThTQMJ_u-uAEt0BAAMCAAN3AAM9BA",
    "AgACAgQAAxkBAAMGamjPwQowOXJzhjb2ZeWqrxSy8SAAAvUMaxsmg0lTtbX21DHk5AkBAAMCAAN3AAM9BA",
    "AgACAgQAAxkBAAMIamjPxnBqoFv06A9VXomZyjGjK4gAAosMaxtbdThTD7vI7G7ZpmEBAAMCAAN3AAM9BA"
]

IMAGE_CAPTIONS = [
    "📸 ቅድመ-እይታ 1: እነዚን ሁሉ",
    "📸 ቅድመ-እይታ 2: ልዩ community እና ድጋፍ",
    "📸 ቅድመ-እይታ 3: የላቀ service እና ተጨማሪ ነገሮች"
]

# Admin chat ID - UPDATE THIS WITH CORRECT ID
ADMIN_CHAT_ID = "7977261364"


# ============================================
# START COMMAND WITH PREVIEW ALBUM
# ============================================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send welcome message with preview album and subscription options."""
    user = update.effective_user
    
    # IMPORTANT: Store the admin's chat ID if they start the bot
    user_id = str(user.id)
    if user_id == ADMIN_CHAT_ID:
        # Admin started the bot - we can now send messages to admin
        await update.message.reply_text(
            "✅ Admin chat initialized! I can now send you notifications."
        )
        return

    # Send preview album using file IDs
    await send_preview_album(update, user)

    # Send subscription buttons
    keyboard = [
        [
            InlineKeyboardButton(
                f"📅 ተደጋጋሚ - {SUBSCRIPTION_TYPES['monthly']['fee']}",
                callback_data="sub_monthly"
            ),
            InlineKeyboardButton(
                f"🎫 የአንድ ጊዜ - {SUBSCRIPTION_TYPES['onetime']['fee']}",
                callback_data="sub_onetime"
            )
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        "👇 ለመመዝገብ ከታች ካሉት ምርጫዎች ይምረጡ:",
        reply_markup=reply_markup
    )


# ============================================
# SEND PREVIEW ALBUM FUNCTION
# ============================================
async def send_preview_album(update: Update, user) -> None:
    """Send the 3 preview images as an album using Telegram file IDs."""
    try:
        if not PREVIEW_IMAGE_FILE_IDS or "REPLACE_WITH_FILE_ID" in PREVIEW_IMAGE_FILE_IDS[0]:
            await update.message.reply_text(
                "⚠️ preview እየተዘጋጀ ነው። እባክዎ ትንሽ ይጠብቁ።"
            )
            await send_text_only_welcome(update, user)
            return

        media_group = []

        welcome_caption = (
            f"👋 እንኳን ደህና መጡ {user.first_name}!\n\n"
            f"📱 **የpremium አገልግሎት ምዝገባ**\n\n"
            f"ብዛት ያላቸው Special ይዘቶችን፣ high quality እና ቅድሚያ የሚሰጠውን Library ያግኙ።\n\n"
            f"📸 የአገልግሎታችንን preview ይመልከቱ:"
        )

        for i, file_id in enumerate(PREVIEW_IMAGE_FILE_IDS):
            if i == 0:
                media_group.append(
                    InputMediaPhoto(
                        media=file_id,
                        caption=welcome_caption,
                        parse_mode='Markdown'
                    )
                )
            else:
                media_group.append(
                    InputMediaPhoto(
                        media=file_id,
                        caption=f"{IMAGE_CAPTIONS[i]} ({i + 1}/3)"
                    )
                )

        await update.message.reply_media_group(media=media_group)

    except Exception as e:
        logger.error(f"Error sending preview album: {e}")
        await send_text_only_welcome(update, user)


# ============================================
# FALLBACK WELCOME (Text Only)
# ============================================
async def send_text_only_welcome(update: Update, user) -> None:
    """Fallback welcome message without images."""
    welcome_text = (
         f"👋 እንኳን ደህና መጡ {user.first_name}!\n\n"
        "📱 **የPremium አገልግሎት ምዝገባ**\n\n"
        "ብዛት ያላቸው Special ይዘቶችን፣ high quality እና ቅድሚያ የሚሰጠውን Library ያግኙ።\n\n"
        "**የምዝገባ እቅድዎን ይምረጡ:**"
    )

    keyboard = [
        [
            InlineKeyboardButton(
                f"📅 ተደጋጋሚ - {SUBSCRIPTION_TYPES['monthly']['fee']}",
                callback_data="sub_monthly"
            ),
            InlineKeyboardButton(
                f"🎫 የአንድ ጊዜ - {SUBSCRIPTION_TYPES['onetime']['fee']}",
                callback_data="sub_onetime"
            )
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(welcome_text, reply_markup=reply_markup, parse_mode='Markdown')


# ============================================
# SUBSCRIPTION SELECTION
# ============================================
async def subscription_selection(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle subscription type selection."""
    query = update.callback_query
    await query.answer()

    user_id = str(query.from_user.id)
    choice = query.data.replace("sub_", "")

    # Store user's subscription choice
    if user_id not in user_sessions:
        user_sessions[user_id] = {}
    user_sessions[user_id]['subscription'] = choice

    # Show payment methods
    payment_text = (
        f"✅ የመረጡት: **{SUBSCRIPTION_TYPES[choice]['name']}**\n"
        f"💰 ዋጋ: {SUBSCRIPTION_TYPES[choice]['fee']}\n\n"
        "💳 **የክፍያ መንገድ ይምረጡ:**"
    )

    keyboard = [
        [InlineKeyboardButton("🪙 Crypto", callback_data="pay_crypto")],
        [InlineKeyboardButton("⭐ ቴሌግራም ስታር", callback_data="pay_telegram_star")],
        [InlineKeyboardButton("🏦 CBE", callback_data="pay_cbe")],
        [InlineKeyboardButton("📱 ቴሌብር", callback_data="pay_telebirr")],
        [InlineKeyboardButton("🏦 MPesa", callback_data="pay_mpesa")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.edit_message_text(payment_text, reply_markup=reply_markup, parse_mode='Markdown')


# ============================================
# PAYMENT SELECTION - HYBRID APPROACH
# ============================================
async def payment_selection(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle payment method selection - Stars uses invoice, others use manual."""
    query = update.callback_query
    await query.answer()

    user_id = str(query.from_user.id)
    payment_method = query.data.replace("pay_", "")

    # Store payment method
    user_sessions[user_id]['payment_method'] = payment_method

    # Get subscription details
    subscription = user_sessions[user_id].get('subscription', 'Unknown')
    sub_name = SUBSCRIPTION_TYPES.get(subscription, {}).get('name', 'Unknown')
    sub_fee = SUBSCRIPTION_TYPES.get(subscription, {}).get('fee', 'Unknown')
    stars_price = SUBSCRIPTION_TYPES.get(subscription, {}).get('stars', 200)

    # ============================================
    # CASE 1: Telegram Stars - Send Invoice (AUTOMATED)
    # ============================================
    if payment_method == "telegram_star":
        try:
            # Create price for Stars
            prices = [LabeledPrice(label=sub_name, amount=stars_price)]

            # Send invoice with "Pay" button
            await context.bot.send_invoice(
                chat_id=query.message.chat_id,
                title=f"⭐ {sub_name}",
                description=(
                    f"የ{sub_name} ምዝገባ በTelegram star ለመግዛት ከታች ያለውን ቁልፍ ይጫኑ።\n\n"
                    f"💰 ዋጋ: {stars_price} ⭐ ስታር"
                ),
                payload=f"subscription_{subscription}_{user_id}",
                provider_token="",  # Required: empty string for Stars
                currency="XTR",
                prices=prices,
                start_parameter=f"sub_{subscription}"
            )

            # Store that user is in star payment flow
            user_sessions[user_id]['awaiting_star_payment'] = True

        except Exception as e:
            logger.error(f"Error sending invoice: {e}")
            await query.edit_message_text(
                "⚠️ የክፍያ ሂደት ላይ ችግር ተፈጥሯል። እባክዎ ደግመው ይሞክሩ።"
            )

    # ============================================
    # CASE 2: Crypto or Mobile Banking - Manual Payment (SCREENSHOT)
    # ============================================
    else:
        # Show manual payment instructions
        instructions = PAYMENT_INSTRUCTIONS.get(payment_method, "እባክዎ በቀጣይ ክፍያ ይፈጽሙ")
        payment_name = PAYMENT_METHODS.get(payment_method, 'Unknown')

        instruction_text = (
            f"✅ የመረጡት: **{sub_name}**\n"
            f"💰 ዋጋ: {sub_fee}\n"
            f"💳 ክፍያ: {payment_name}\n\n"
            f"{instructions}\n\n"
            "📸 **ከክፍያ በኋላ screenshot ይላኩ**\n"
            "ፎቶውን ከታች ባለው የፎቶ አዝራር ይላኩ"
        )

        # ============================================
        # SPECIAL: For CBE and Telebirr - "Get Account" button
        # ============================================
        if payment_method in ["cbe", "telebirr"]:
            keyboard = [
                [InlineKeyboardButton("📋 አካውንት አግኝ", callback_data=f"get_account_{payment_method}")],  # Now a callback
                [InlineKeyboardButton("❌ ሰርዝ", callback_data="cancel_order")]
            ]
        else:
            keyboard = [
                [InlineKeyboardButton("❌ ሰርዝ", callback_data="cancel_order")]
            ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.edit_message_text(
            instruction_text,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )

        # Store that user is waiting to send payment screenshot
        user_sessions[user_id]['awaiting_payment_screenshot'] = True


# ============================================
# GET ACCOUNT HANDLER - FIXED WITH ESCAPE
# ============================================
async def get_account(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle 'Get Account' button - request account details from admin."""
    query = update.callback_query
    await query.answer()

    user_id = str(query.from_user.id)
    payment_method = query.data.replace("get_account_", "")

    # Get user details
    user = query.from_user
    subscription = user_sessions.get(user_id, {}).get('subscription', 'Unknown')
    sub_name = SUBSCRIPTION_TYPES.get(subscription, {}).get('name', 'Unknown')
    sub_fee = SUBSCRIPTION_TYPES.get(subscription, {}).get('fee', 'Unknown')
    payment_name = PAYMENT_METHODS.get(payment_method, 'Unknown')

    # ═══════════════════════════════════════════════════════════
    # FIX: Escape user-provided text to prevent Markdown errors
    # ═══════════════════════════════════════════════════════════
    safe_full_name = escape_markdown(user.full_name or 'User')
    safe_username = user.username or 'N/A'
    if safe_username != 'N/A':
        safe_username = f'@{safe_username}'

    # Tell user we're requesting the account
    await query.edit_message_text(
        f"⏳ **እባክዎ ይጠብቁ...**\n\n"
        f"የ{payment_name} አካውንት ዝርዝሮችን ከአስተዳዳሪ እየጠየቅን ነው።\n"
        f"በቅርቡ ይደርስዎታል።\n\n"
        f"📅 እቅድ: {sub_name}\n"
        f"💰 ዋጋ: {sub_fee}"
    )

    # Store that user is waiting for account details
    user_sessions[user_id]['awaiting_account'] = True
    user_sessions[user_id]['account_request_payment'] = payment_method

    # ═══════════════════════════════════════════════════════════
    # FIX: Use HTML parse mode instead of Markdown
    # ═══════════════════════════════════════════════════════════
    admin_message_html = (
        f"📋 <b>የአካውንት ዝርዝር ጥያቄ</b>\n\n"
        f"👤 ተጠቃሚ: {safe_full_name}\n"
        f"🆔 መለያ: <code>{user.id}</code>\n"
        f"📱 የተጠቃሚ ስም: {safe_username}\n"
        f"📅 እቅድ: {sub_name}\n"
        f"💰 ዋጋ: {sub_fee}\n"
        f"💳 ክፍያ: {payment_name}\n\n"
        f"<b>Action:</b> Reply to this message with the account details to send to the user.\n"
        f"Example reply: <code>Account: 1000130939547 | Name: Ermiyas Fasil</code>"
    )

    try:
        # Send with HTML parse mode (more reliable)
        await context.bot.send_message(
            chat_id=ADMIN_CHAT_ID,
            text=admin_message_html,
            parse_mode='HTML'
        )
        logger.info(f"Account request sent to admin for user {user_id}")
        
    except Exception as e:
        error_msg = str(e)
        logger.error(f"Failed to send account request to admin: {error_msg}")
        
        # Try fallback with plain text
        try:
            plain_text = admin_message_html.replace('<b>', '').replace('</b>', '').replace('<code>', '').replace('</code>', '')
            await context.bot.send_message(
                chat_id=ADMIN_CHAT_ID,
                text=plain_text
            )
            logger.info(f"Account request sent to admin (plain text) for user {user_id}")
            
        except Exception as e2:
            logger.error(f"All methods failed: {e2}")
            await query.edit_message_text(
                f"⚠️ **ችግር ተፈጥሯል**\n\n"
                f"የአካውንት ጥያቄዎ ለአስተዳዳሪ መላክ አልተቻለም።\n"
                f"እባክዎ በቀጥታ ያግኙን: @jobenale\n\n"
                f"🔹 **Order ID:** `{user_id}`"
            )

# ============================================
# ADMIN SEND ACCOUNT DETAILS - FIXED WITH HTML
# ============================================
async def admin_send_account(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Admin replies to account request to send account details to user."""
    if str(update.effective_user.id) != ADMIN_CHAT_ID:
        return  # Silently ignore non-admin replies

    if update.message.reply_to_message:
        reply_text = update.message.reply_to_message.text or update.message.reply_to_message.caption or ""
        
        # Check if this is an account request (supports both HTML and Markdown)
        if "📋 የአካውንት ዝርዝር ጥያቄ" in reply_text or "📋 **የአካውንት ዝርዝር ጥያቄ**" in reply_text:
            # Extract user ID from the replied message (supports both formats)
            user_id_match = re.search(r'🆔 መለያ: <code>(\d+)</code>', reply_text)  # HTML
            if not user_id_match:
                user_id_match = re.search(r'🆔 መለያ: `(\d+)`', reply_text)  # Markdown
            
            if user_id_match:
                user_id = user_id_match.group(1)
                
                # Check if user is still waiting for account
                if user_id in user_sessions and user_sessions[user_id].get('awaiting_account', False):
                    # Get payment method
                    payment_method = user_sessions[user_id].get('account_request_payment', 'Unknown')
                    payment_name = PAYMENT_METHODS.get(payment_method, 'Unknown')
                    
                    # Get subscription details
                    subscription = user_sessions[user_id].get('subscription', 'Unknown')
                    sub_name = SUBSCRIPTION_TYPES.get(subscription, {}).get('name', 'Unknown')
                    sub_fee = SUBSCRIPTION_TYPES.get(subscription, {}).get('fee', 'Unknown')
                    
                    # Send account details to user
                    account_message = (
                        f"📋 **የ{payment_name} አካውንት ዝርዝሮች**\n\n"
                        f"{update.message.text}\n\n"
                        f"📅 እቅድ: {sub_name}\n"
                        f"💰 ዋጋ: {sub_fee}\n\n"
                        f"✅ ከክፍያ በኋላ ስክሪን ሾቱን ይላኩ"
                    )
                    
                    try:
                        await context.bot.send_message(
                            chat_id=user_id,
                            text=account_message,
                            parse_mode='Markdown'
                        )
                        
                        await update.message.reply_text(
                            f"✅ Account details sent to user {user_id}"
                        )
                        
                        # Clear awaiting account state
                        user_sessions[user_id]['awaiting_account'] = False
                        # Now user can send screenshot
                        user_sessions[user_id]['awaiting_payment_screenshot'] = True
                        
                    except Exception as e:
                        await update.message.reply_text(f"❌ Failed to send account details: {str(e)}")
                else:
                    await update.message.reply_text(
                        "⚠️ User is no longer waiting for account details or session expired."
                    )
            else:
                await update.message.reply_text(
                    "⚠️ Could not find user ID in the replied message."
                )
        else:
            # Not an account request, maybe it's for access
            await admin_send_access(update, context)
    else:
        await update.message.reply_text(
            "ℹ️ Please reply to the account request message with the account details."
        )


# ============================================
# PRE-CHECKOUT QUERY HANDLER (For Stars)
# ============================================
async def pre_checkout_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle the pre-checkout query for Star payments."""
    query = update.pre_checkout_query
    user_id = str(query.from_user.id)

    # Check if the user has a valid session
    if user_id in user_sessions and user_sessions[user_id].get('awaiting_star_payment', False):
        # Accept the payment
        await query.answer(ok=True)
        logger.info(f"Pre-checkout accepted for user {user_id}")
    else:
        # Reject if no valid session
        await query.answer(ok=False, error_message="እባክዎ ሂደቱን ከ /start ይጀምሩ።")


# ============================================
# SUCCESSFUL PAYMENT HANDLER (For Stars)
# ============================================
async def successful_payment_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle successful Star payment."""
    user = update.effective_user
    user_id = str(user.id)
    payment = update.message.successful_payment

    # Get subscription details
    subscription = user_sessions.get(user_id, {}).get('subscription', 'Unknown')
    sub_name = SUBSCRIPTION_TYPES.get(subscription, {}).get('name', 'ምዝገባ')
    stars_price = SUBSCRIPTION_TYPES.get(subscription, {}).get('stars', 0)

    # Send confirmation to user
    await update.message.reply_text(
        f"✅ **ክፍያዎ ተረጋግጧል!**\n\n"
        f"⭐ {stars_price} ስታር በተሳካ ሁኔታ ተከፍሏል።\n"
        f"📅 እቅድ: {sub_name}\n\n"
        f"🎉 አገልግሎቱን ለማግኘት እባክዎ ይጠብቁ።\n"
        f"admin የመዳረሻ ዝርዝሮችን በቅርቡ ይልክልዎታል።"
    )

    # Notify admin about successful payment
    admin_message = (
        f"⭐ **የስታር ክፍያ ተረጋግጧል!**\n\n"
        f"👤 ተጠቃሚ: {user.full_name}\n"
        f"🆔 መለያ: `{user.id}`\n"
        f"📱 የተጠቃሚ ስም: @{user.username or 'N/A'}\n"
        f"📅 እቅድ: {sub_name}\n"
        f"⭐ ተከፍሏል: {stars_price} ስታር\n"
        f"🆔 የግብይት መለያ: `{payment.telegram_payment_charge_id}`\n\n"
        f"**ለመዳረሻ መላክ:**\n"
        f"• Reply ያድርጉ ለዚህ መልእክት እና ይዘቱን ይላኩ\n"
        f"• ወይም `/approve {user.id}` ይጠቀሙ"
    )

    try:
        await context.bot.send_message(
            chat_id=ADMIN_CHAT_ID,
            text=admin_message,
            parse_mode='Markdown'
        )
        logger.info(f"Star payment notification sent to admin for user {user_id}")

        # Clear the session
        if user_id in user_sessions:
            user_sessions[user_id]['awaiting_star_payment'] = False

    except Exception as e:
        logger.error(f"Failed to send admin notification: {e}")


# ============================================
# ESCAPE MARKDOWN HELPER
# ============================================
def escape_markdown(text):
    """Escape special characters that break Markdown parsing."""
    if not text:
        return ""
    # Characters that need escaping in Markdown
    escape_chars = r'_*[]()~`>#+-=|{}.!'
    result = []
    for char in str(text):
        if char in escape_chars:
            result.append(f'\\{char}')
        else:
            result.append(char)
    return ''.join(result)


# ============================================
# HANDLE PAYMENT SCREENSHOT (For Crypto/Mobile) - FIXED
# ============================================
async def handle_payment_screenshot(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle payment confirmation screenshot from user (Crypto/Mobile)."""
    user = update.effective_user
    user_id = str(user.id)

    # Check if user is in the right state
    if user_id not in user_sessions or not user_sessions[user_id].get('awaiting_payment_screenshot', False):
        await update.message.reply_text(
            "ℹ️ ይህ የክፍያ ማረጋገጫ ስክሪን ሾት ካልሆነ እባክዎ /start ይጫኑ\n\n"
            "If this isn't a payment screenshot, please use /start"
        )
        return

    if not update.message.photo:
        await update.message.reply_text(
            "⚠️ እባክዎ የክፍያ ማረጋገጫ screenshot ይላኩ (ፎቶ)።"
        )
        return

    # Get the highest quality photo
    photo = update.message.photo[-1]
    file_id = photo.file_id
    
    # Get caption (user might not have entered one)
    caption = update.message.caption or "ምንም መግለጫ የለም"

    # Escape ALL user-provided text to prevent Markdown errors
    safe_full_name = escape_markdown(user.full_name or 'User')
    safe_username = user.username or 'N/A'
    if safe_username != 'N/A':
        safe_username = f'@{safe_username}'
    
    # Get subscription details
    subscription = user_sessions[user_id].get('subscription', 'Unknown')
    sub_name = SUBSCRIPTION_TYPES.get(subscription, {}).get('name', 'Unknown')
    sub_fee = SUBSCRIPTION_TYPES.get(subscription, {}).get('fee', 'Unknown')
    payment_method = user_sessions[user_id].get('payment_method', 'Unknown')
    payment_name = PAYMENT_METHODS.get(payment_method, 'Unknown')
    
    # Escape the caption
    safe_caption = escape_markdown(caption[:100])
    if len(caption) > 100:
        safe_caption += '...'

    # Confirm to user that we received the screenshot
    await update.message.reply_text(
        f"✅ **የክፍያ ማረጋገጫ ተቀብለናል!**\n\n"
        f"📸 Screenshot ተቀብለናል።\n"
        f"⏳ እባክዎ admin እስኪያረጋግጡ ይጠብቁ። (max 24 hours)\n\n"
        f"የትዕዛዝ ማጠቃለያ:\n"
        f"📅 እቅድ: {sub_name}\n"
        f"💰 ዋጋ: {sub_fee}\n"
        f"💳 ክፍያ: {payment_name}"
    )

    # Forward to admin with HTML format (most reliable)
    admin_message_html = (
        f"📸 <b>አዲስ የክፍያ ማረጋገጫ</b>\n\n"
        f"👤 ተጠቃሚ: {safe_full_name}\n"
        f"🆔 መለያ: <code>{user.id}</code>\n"
        f"📱 የተጠቃሚ ስም: {safe_username}\n"
        f"📅 እቅድ: {sub_name}\n"
        f"💰 ዋጋ: {sub_fee}\n"
        f"💳 ክፍያ: {payment_name}\n"
        f"📝 መግለጫ: {safe_caption}\n"
        f"🕐 ሰዓት: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        f"<b>Action:</b> Reply to this message with /approve {user.id} or /reject {user.id}"
    )

    try:
        await context.bot.send_photo(
            chat_id=ADMIN_CHAT_ID,
            photo=photo.file_id,
            caption=admin_message_html,
            parse_mode='HTML'
        )
        
        logger.info(f"✅ Payment screenshot sent to admin (HTML) for user {user_id}")
        user_sessions[user_id]['awaiting_payment_screenshot'] = False
        user_sessions[user_id]['screenshot_sent'] = True

    except Exception as e:
        error_msg = str(e)
        logger.error(f"❌ Failed to send admin notification: {error_msg}")
        
        # Try fallback with plain text
        try:
            plain_text = admin_message_html.replace('<b>', '').replace('</b>', '').replace('<code>', '').replace('</code>', '')
            await context.bot.send_photo(
                chat_id=ADMIN_CHAT_ID,
                photo=photo.file_id,
                caption=plain_text
            )
            logger.info(f"✅ Payment screenshot sent to admin (plain text) for user {user_id}")
            user_sessions[user_id]['awaiting_payment_screenshot'] = False
            
        except Exception as e2:
            logger.error(f"❌ All methods failed: {e2}")
            
            if "chat not found" in str(e2).lower() or "bot can't initiate" in str(e2).lower():
                await update.message.reply_text(
                    "⚠️ **Admin notification error!**\n\n"
                    "The admin hasn't started the bot yet. Please contact support directly.\n\n"
                    "🔹 **Order ID:** `" + user_id + "`"
                )
                user_sessions[user_id]['pending_screenshot'] = photo.file_id
            else:
                await update.message.reply_text(
                    f"⚠️ **ለadmin ማሳወቂያ በመላክ ላይ ችግር ተፈጥሯል**\n\n"
                    f"Error: `{str(e2)[:100]}`\n\n"
                    f"📌 እባክዎ በቀጥታ ያግኙን።\n"
                    f"🔹 **Order ID:** `{user_id}`"
                )


# ============================================
# CANCEL ORDER
# ============================================
async def cancel_order(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Cancel order from any stage."""
    query = update.callback_query
    await query.answer()

    user_id = str(query.from_user.id)

    if user_id in user_sessions:
        del user_sessions[user_id]
        await query.edit_message_text(
            "❌ ትዕዛዝዎ ተሰርዟል።\n\n"
            "አዲስ ትዕዛዝ ለማስጀመር /start ይጫኑ"
        )
    else:
        await query.edit_message_text(
            "⚠️ ምንም active ትዕዛዝ አልተገኘም።\n\n"
            "/start ይጫኑ"
        )


# ============================================
# CHECK STATUS
# ============================================
async def check_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Let user check their order status."""
    query = update.callback_query
    await query.answer()

    user_id = str(query.from_user.id)

    if user_id in user_sessions:
        status_text = (
            "📊 **የትዕዛዝዎ ሁኔታ**\n\n"
            "⏳ ጥያቄዎ በadmin ማረጋገጫ ላይ ነው።\n"
            "ሲጠናቀቅ ማሳወቂያ ይደርስዎታል።"
        )
    else:
        status_text = "❌ ምንም active ትዕዛዝ አልተገኘም። እባክዎ በ /start ይጀምሩ"

    await query.edit_message_text(status_text, parse_mode='Markdown')


# ============================================
# ADMIN COMMANDS
# ============================================
async def admin_approve(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Admin command to approve a user after payment."""
    if str(update.effective_user.id) != ADMIN_CHAT_ID:
        await update.message.reply_text("⛔ ያልተፈቀደ መዳረሻ።")
        return

    try:
        parts = context.args
        if not parts:
            await update.message.reply_text(
                "⚠️ እባክዎ user id ያቅርቡ: `/approve USER_ID`\n"
                "ምሳሌ: `/approve 123456789`"
            )
            return

        user_id = parts[0]

        try:
            user_data = user_sessions.get(user_id, {})
            sub_name = SUBSCRIPTION_TYPES.get(user_data.get('subscription', ''), {}).get('name', 'ምዝገባዎ')

            await context.bot.send_message(
                chat_id=user_id,
                text=(
                    f"✅ **ክፍያዎ ተረጋግጧል!**\n\n"
                    f"🎉 የ{sub_name} እቅድዎ active ሆኗል።\n"
                    f"እባክዎ admin የመዳረሻ ዝርዝሮችን እስኪልኩ ይጠብቁ።\n\n"
                    f"📩 በቅርቡ ይደርስዎታል።"
                ),
                parse_mode='Markdown'
            )

            await update.message.reply_text(f"✅ የማረጋገጫ ማሳወቂያ ለተጠቃሚ {user_id} ተልኳል")

            # Clear session if done
            if user_id in user_sessions:
                del user_sessions[user_id]

        except Exception as e:
            await update.message.reply_text(f"❌ ለተጠቃሚው ማሳወቅ አልተቻለም: {str(e)}")

    except Exception as e:
        await update.message.reply_text(f"❌ ስህተት: {str(e)}")


async def admin_reject(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Admin command to reject a user."""
    if str(update.effective_user.id) != ADMIN_CHAT_ID:
        await update.message.reply_text("⛔ ያልተፈቀደ መዳረሻ።")
        return

    try:
        parts = context.args
        if not parts:
            await update.message.reply_text(
                "⚠️ እባክዎ የተጠቃሚ መለያ ያቅርቡ: `/reject USER_ID`\n"
                "ምሳሌ: `/reject 123456789`"
            )
            return

        user_id = parts[0]

        try:
            await context.bot.send_message(
                chat_id=user_id,
                text=(
                    "❌ **ክፍያዎ አልተረጋገጠም።**\n\n"
                    "በሚያሳዝን ሁኔታ፣ የክፍያ ማረጋገጫዎ ሊረጋገጥ አልቻለም።\n"
                    "እባክዎ ድጋፍን ያግኙ ወይም እንደገና ይሞክሩ።"
                ),
                parse_mode='Markdown'
            )

            if user_id in user_sessions:
                del user_sessions[user_id]

            await update.message.reply_text(f"✅ የውድቅ ማሳወቂያ ለተጠቃሚ {user_id} ተልኳል")

        except Exception as e:
            await update.message.reply_text(f"❌ ለተጠቃሚው ማሳወቅ አልተቻለም: {str(e)}")

    except Exception as e:
        await update.message.reply_text(f"❌ ስህተት: {str(e)}")


# ============================================
# ADMIN SEND ACCESS
# ============================================
async def admin_send_access(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Admin can reply directly to send access content."""
    if str(update.effective_user.id) != ADMIN_CHAT_ID:
        return  # Silently ignore non-admin replies

    if update.message.reply_to_message:
        reply_text = update.message.reply_to_message.text or update.message.reply_to_message.caption or ""
        user_id_match = re.search(r'🆔 መለያ: <code>(\d+)</code>', reply_text)  # HTML version
        
        if not user_id_match:
            user_id_match = re.search(r'🆔 መለያ: `(\d+)`', reply_text)  # Markdown version
        
        if not user_id_match:
            user_id_match = re.search(r'🆔 User ID: `(\d+)`', reply_text)

        if user_id_match:
            user_id = user_id_match.group(1)

            try:
                if update.message.photo:
                    await context.bot.send_photo(
                        chat_id=user_id,
                        photo=update.message.photo[-1].file_id,
                        caption=update.message.caption or "📩 የመዳረሻ ይዘትዎ እነሆ!"
                    )
                elif update.message.document:
                    await context.bot.send_document(
                        chat_id=user_id,
                        document=update.message.document.file_id,
                        caption=update.message.caption or "📩 የመዳረሻ ይዘትዎ እነሆ!"
                    )
                else:
                    await context.bot.send_message(
                        chat_id=user_id,
                        text=(
                            f"📩 **የመዳረሻ ይዘትዎ**\n\n"
                            f"{update.message.text}\n\n"
                            f"ለመመዝገብዎ እናመሰግናለን! 🎉"
                        ),
                        parse_mode='Markdown'
                    )

                await update.message.reply_text(f"✅ የመዳረሻ ይዘት ለተጠቃሚ {user_id} ተልኳል")

                if user_id in user_sessions:
                    del user_sessions[user_id]

            except Exception as e:
                await update.message.reply_text(f"❌ መላክ አልተቻለም: {str(e)}")
        else:
            await update.message.reply_text(
                "⚠️ በተመለሰው መልእክት ውስጥ የተጠቃሚ መለያ አልተገኘም።"
            )
    else:
        await update.message.reply_text(
            "ℹ️ የመዳረሻ ይዘት ለመላክ ለአስተዳዳሪ ማሳወቂያ ይመልሱ።"
        )


# ============================================
# CANCEL COMMAND
# ============================================
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Cancel the current session."""
    user_id = str(update.effective_user.id)
    if user_id in user_sessions:
        del user_sessions[user_id]
        await update.message.reply_text(
            "❌ ትዕዛዝዎ ተሰርዟል።\n"
            "ሲዘጋጁ ከ /start ጀምረው እንደገና ይሞክሩ።"
        )
    else:
        await update.message.reply_text("ለመሰረዝ ምንም active ክፍለ ጊዜ የለም።")


# ============================================
# HELPER: GET FILE ID FROM IMAGES
# ============================================
async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle photos sent to the bot."""
    user_id = str(update.effective_user.id)

    # If user is admin, help get file IDs
    if user_id == ADMIN_CHAT_ID:
        if update.message.photo:
            photo = update.message.photo[-1]
            file_id = photo.file_id

            await update.message.reply_text(
                f"📎 **File ID:**\n`{file_id}`\n\n"
                f"Copy this to your PREVIEW_IMAGE_FILE_IDS list"
            )
        return

    # If not admin, check if it's a payment screenshot
    await handle_payment_screenshot(update, context)


# ============================================
# MAIN FUNCTION
# ============================================
def main() -> None:
    """Start the bot."""
    TOKEN = os.environ.get('BOT_TOKEN', '8916889419:AAEdx8c3e-9UHWmZ2oPv6tNdA4rbHj8AQvM')

    # Create Application
    application = Application.builder().token(TOKEN).build()

    # Commands
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("cancel", cancel))
    application.add_handler(CommandHandler("approve", admin_approve))
    application.add_handler(CommandHandler("reject", admin_reject))

    # Photo handler (handles both admin file IDs and user screenshots)
    application.add_handler(MessageHandler(filters.PHOTO, handle_photo))

    # Payment handlers (for Stars)
    application.add_handler(PreCheckoutQueryHandler(pre_checkout_callback))
    application.add_handler(MessageHandler(
        filters.SUCCESSFUL_PAYMENT,
        successful_payment_callback
    ))

    # Callback handlers
    application.add_handler(CallbackQueryHandler(subscription_selection, pattern="^sub_"))
    application.add_handler(CallbackQueryHandler(payment_selection, pattern="^pay_"))
    application.add_handler(CallbackQueryHandler(get_account, pattern="^get_account_"))  # NEW: Get Account handler
    application.add_handler(CallbackQueryHandler(check_status, pattern="^check_status"))
    application.add_handler(CallbackQueryHandler(cancel_order, pattern="^cancel_order"))

    # Admin message forwarding - account details first, then access
    application.add_handler(MessageHandler(filters.TEXT & filters.REPLY, admin_send_account))
    application.add_handler(MessageHandler(filters.PHOTO & filters.REPLY, admin_send_access))
    application.add_handler(MessageHandler(filters.Document.ALL & filters.REPLY, admin_send_access))

    # Start the Bot
    print("🤖 Bot is running with hybrid payment system...")
    print("⭐ Star payments: Automated with invoice button")
    print("🪙 Crypto & 🏦 Mobile: Manual with screenshot verification")
    print("📱 Telebirr & CBE: Admin provides account details on request")
    print(f"👑 Admin Chat ID: {ADMIN_CHAT_ID}")
    print("⚠️ Make sure the admin has started the bot!")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
