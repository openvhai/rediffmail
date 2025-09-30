#!/usr/bin/env python3
# main.py - Rediff login -> Netscape cookies, CMD + Telegram (open use, replies only in same chat)

import requests
import telebot
import time

# ---------- CONFIG ----------
BOT_TOKEN = "6291261550:AAHG_PEtSom8cYQvlXRPbpgZKEX6kOccwuI"
SAVE_PATH = "cookies.txt"
# ----------------------------

bot = telebot.TeleBot(BOT_TOKEN)

LOGIN_URL = "https://api.rediff.com/login/dologin"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/80.0.3987.149 Safari/537.36",
    "Pragma": "no-cache",
    "Accept": "*/*",
    "Content-Type": "application/x-www-form-urlencoded"
}
SUCCESS_MARK = "Logon succesfull."  # exact phrase you showed


def make_netscape_from_cookiejar(cookiejar):
    """Produce Netscape-format string from requests' cookiejar."""
    lines = ["# Netscape HTTP Cookie File"]
    for c in cookiejar:
        dom = c.domain if c.domain else ".rediff.com"
        if not dom.startswith("."):
            dom = "." + dom
        secure = "TRUE" if getattr(c, "secure", False) else "FALSE"
        lines.append(f"{dom}\tTRUE\t{c.path or '/'}\t{secure}\t0\t{c.name}\t{c.value}")
    return "\n".join(lines)


def do_login_and_get_cookies(email, password):
    """Login and return response + cookies."""
    body = f"mm_mail={requests.utils.quote(email)}&tps_vle={requests.utils.quote(password)}&goto="
    sess = requests.Session()
    resp = sess.post(LOGIN_URL, headers=HEADERS, data=body, timeout=20)
    return resp, sess.cookies


@bot.message_handler(commands=['c', 's'])
def on_cmd(message):
    chat_id = message.chat.id
    user = message.from_user
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Received from {user.id} ({getattr(user,'username',None)}): {message.text}")

    # parse input
    try:
        _, rest = message.text.split(" ", 1)
        if ":" not in rest:
            raise ValueError("missing ':'")
        email, password = rest.split(":", 1)
        email = email.strip()
        password = password.strip()
    except Exception as e:
        bot.reply_to(message, "⚠️ Usage: /c email:pass   (no spaces around colon)")
        print("Parse error:", e)
        return

    bot.reply_to(message, "🔁 Attempting login...")

    try:
        resp, cookiejar = do_login_and_get_cookies(email, password)
    except Exception as e:
        bot.send_message(chat_id, f"❌ HTTP error during login: {e}")
        print("HTTP error:", e)
        return

    status = resp.status_code
    body = resp.text or ""

    netscape_text = make_netscape_from_cookiejar(cookiejar)

    # Print exact netscape format to CMD
    print("\n" + netscape_text + "\n")

    # Save to file
    try:
        with open(SAVE_PATH, "w", encoding="utf-8") as f:
            f.write(netscape_text)
        saved_msg = f"Saved cookies to {SAVE_PATH}\n"
    except Exception as e:
        saved_msg = f"Failed to save cookies: {e}\n"

    # Prepare status message
    if SUCCESS_MARK in body:
        status_msg = f"✅ Login success (HTTP {status}).\n"
    else:
        status_msg = f"⚠️ Login may have failed (HTTP {status}).\n"

    status_msg += saved_msg + "\nNetscape cookies:\n"

    # Send to the same chat (group/private) where command came from
    try:
        bot.send_message(chat_id, status_msg + "<pre>See attached cookies.txt</pre>", parse_mode="HTML")
        bot.send_document(chat_id, (SAVE_PATH, open(SAVE_PATH, "rb")))
    except Exception as e:
        print("Failed to send to chat:", e)

    # Also send a short snippet of body for debugging
    snippet = body[:800].strip()
    try:
        bot.send_message(chat_id, f"Response snippet (first 800 chars):\n<pre>{snippet}</pre>", parse_mode="HTML")
    except Exception:
        pass

    print("Done. HTTP:", status, "Success mark in body:", SUCCESS_MARK in body)


if __name__ == "__main__":
    print("🤖 Bot starting... send /c email:pass or /s email:pass")
    bot.polling(non_stop=True)
