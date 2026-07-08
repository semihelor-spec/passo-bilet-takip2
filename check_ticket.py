import os
import smtplib
from email.mime.text import MIMEText
from playwright.sync_api import sync_playwright

URL = "https://www.passo.com.tr/tr/kombine/besiktas-2026-2027-kombine-mac-biletleri/648746"
STATE_FILE = "state.txt"

# ÖNEMLİ: Bu anahtar kelimeler tahminidir. Satışa yakın bir zamanda sayfayı
# elle açıp gerçek metinleri (örn. "Tükendi", "Sepete Ekle" vb.) kontrol edin
# ve aşağıdaki listeleri gerçek metne göre güncelleyin.
SOLD_OUT_KEYWORDS = ["tükendi", "satışa kapalı", "stokta yok", "satış başlamadı", "yakında"]
AVAILABLE_KEYWORDS = ["sepete ekle", "bilet al", "satın al"]


def get_page_text(url: str) -> str:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(url, wait_until="networkidle", timeout=60000)
        text = page.inner_text("body")
        browser.close()
    return text.lower()


def is_available(text: str) -> bool:
    if any(k in text for k in SOLD_OUT_KEYWORDS):
        return False
    return any(k in text for k in AVAILABLE_KEYWORDS)


def read_last_state() -> str:
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, encoding="utf-8") as f:
            return f.read().strip()
    return "unknown"


def write_state(state: str):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        f.write(state)


def send_email(subject: str, body: str):
    sender = os.environ["EMAIL_ADDRESS"]
    password = os.environ["EMAIL_APP_PASSWORD"]
    recipient = os.environ["TO_EMAIL"]

    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = recipient

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(sender, password)
        server.sendmail(sender, [recipient], msg.as_string())


def main():
    text = get_page_text(URL)
    available = is_available(text)
    last_state = read_last_state()
    current_state = "available" if available else "sold_out"

    print(f"Durum: {current_state} (onceki: {last_state})")

    if current_state == "available" and last_state != "available":
        send_email(
            subject="Besiktas kombine bileti satista olabilir!",
            body=f"Sayfada bilet satin alma secenegi tespit edildi.\n\n{URL}\n\nHemen manuel olarak kontrol edin!"
        )
        print("E-posta gonderildi.")

    write_state(current_state)


if __name__ == "__main__":
    main()
