"""Send a message when a job fails."""

import os

import requests


def send_alert(message):
    token, chat = os.getenv("TELEGRAM_BOT_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    print(f"ALERT: {message}")
    if not (token and chat):
        print("(Telegram is not set up, so the alert is only shown here)")
        return
    try:
        answer = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                               json={"chat_id": chat, "text": message}, timeout=15)
        sent = answer.status_code == 200
    except requests.RequestException:
        sent = False  # the error text would contain the token, so it is not printed
    if not sent:
        print("(Telegram did not accept the alert)")
