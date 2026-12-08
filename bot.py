from telegram import Update
from telegram.ext import Application, MessageHandler, CommandHandler, filters, ContextTypes
import os, requests, urllib.parse, base64
BOT_TOKEN = os.getenv("BOT_TOKEN")
GROQ_KEY = os.getenv("GROQ_KEY")
history = {}
def ask_ai(uid, text):
    if uid not in history: history[uid] = []
    history[uid].append({"role": "user", "content": text})
    history[uid] = history[uid][-8:]
    msgs = [{"role": "system", "content": "تو کامل‌ترین ربات تلگرام هستی مثل Meta AI و ChatGPT. فارسی صمیمی، باهوش، با اطلاعات کامل و به‌روز جواب بده. هیچ وقت نگو اطلاعاتم تا 2024 هست. اگه نمیدونی، بگو بذار سرچ کنم و حدس بزن. کوتاه و بچه‌گانه جواب نده."}] + history[uid]
    r = requests.post("https://api.groq.com/openai/v1/chat/completions", headers={"Authorization": f"Bearer {GROQ_KEY}", "Content-Type": "application/json"}, json={"model": "openai/gpt-oss-120b", "messages": msgs, "temperature": 0.7}, timeout=120)
    ans = r.json()["choices"][0]["message"]["content"]
    history[uid].append({"role": "assistant", "content": ans})
    return ans
def search_web(q):
    try:
        r = requests.get("https://duckduckgo.com/html/", params={"q": q}, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        import re
        texts = re.findall(r'class="result__snippet"[^>]*>(.*?)</a>', r.text)
        clean = [re.sub(r'<[^>]+>', '', t)[:200] for t in texts[:3]]
        return "\n".join(clean) if clean else "نتیجه‌ای پیدا نکردم"
    except: return "سرچ نشد"
def see_image(uid, image_bytes, prompt="این عکس چیه؟ کامل توضیح بده"):
    b64 = base64.b64encode(image_bytes).decode()
    r = requests.post("https://api.groq.com/openai/v1/chat/completions", headers={"Authorization": f"Bearer {GROQ_KEY}", "Content-Type": "application/json"}, json={"model": "meta-llama/llama-4-scout-17b-16e-instruct", "messages": [{"role": "user", "content": [{"type": "text", "text": prompt}, {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}}]}]}, timeout=60)
    return r.json()["choices"][0]["message"]["content"]
def translate_to_english(fa):
    try:
        r = requests.post("https://api.groq.com/openai/v1/chat/completions", headers={"Authorization": f"Bearer {GROQ_KEY}", "Content-Type": "application/json"}, json={"model": "openai/gpt-oss-120b", "messages": [{"role": "system", "content": "Translate Persian image description to short English prompt, only English."}, {"role": "user", "content": fa}]}, timeout=30)
        return r.json()["choices"][0]["message"]["content"].strip()
    except: return "beautiful landscape"
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("سلام! من کامل‌ترین رباتم 😎\n\nهر چی بدی می‌فهمم:\n✍️ متن - مثل ChatGPT جواب میدم\n🖼️ عکس / استیکر - می‌بینم و توضیح میدم\n🎬 فیلم / گیف - می‌بینم و میگم چیه\n🎤 صدا - گوش میدم و جواب میدم\n🎨 عکس گاو فیروزه‌ای - عکس می‌سازم\n🔍 قیمت طلا امروز - سرچ می‌کنم و قیمت به‌روز میگم\n🎵 موزیک، فیلم، جوک - همه رو دارم")
async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    uid = update.effective_user.id
    if "عکس" in text and ("بساز" in text or "بده" in text or "میخوام" in text or len(text) < 50):
        pe = translate_to_english(text)
        url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(pe) + "?width=1024&height=1024&seed=42&nologo=true"
        await update.message.reply_photo(photo=url, caption="اینم عکسش 😎")
        return
    if "قیمت" in text or "امروز" in text or "اخبار" in text or "بروز" in text or "سرچ" in text:
        info = search_web(text)
        ans = ask_ai(uid, f"با این اطلاعات به‌روز جواب بده: {info}\nسوال: {text}")
        await update.message.reply_text(ans)
        return
    try: ans = ask_ai(uid, text)
    except: ans = "یه مشکلی پیش اومد، دوباره بگو 😅"
    await update.message.reply_text(ans)
async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    try:
        f = await update.message.photo[-1].get_file()
        b = await f.download_as_bytearray()
        cap = update.message.caption or "این عکس چیه؟ کامل توضیح بده، اگه مبله قیمتش رو حدس بزن"
        ans = see_image(uid, bytes(b), cap)
        await update.message.reply_text(ans)
    except Exception as e:
        await update.message.reply_text("عکس رو دیدم ولی نتونستم خوب ببینم، دوباره بفرست 😅")
async def handle_sticker(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    try:
        f = await update.message.sticker.get_file()
        b = await f.download_as_bytearray()
        ans = see_image(uid, bytes(b), "این استیکر چیه؟ توضیح بده و بامزه جواب بده")
        await update.message.reply_text(ans)
    except: await update.message.reply_text("استیکرت باحاله 😂")
async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        thumb = update.message.video.thumbnail
        if thumb:
            f = await thumb.get_file()
            b = await f.download_as_bytearray()
            ans = see_image(update.effective_user.id, bytes(b), "این فیلم چیه؟ از روی عکسش توضیح بده")
            await update.message.reply_text(ans)
        else:
            await update.message.reply_text("فیلمت رو گرفتم 🎬 چی توشه؟ توضیح بده تا بگم")
    except: await update.message.reply_text("فیلمت رو گرفتم 🎬")
async def handle_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        f = await update.message.voice.get_file()
        b = await f.download_as_bytearray()
        r = requests.post("https://api.groq.com/openai/v1/audio/transcriptions", headers={"Authorization": f"Bearer {GROQ_KEY}"}, files={"file": ("voice.ogg", bytes(b))}, data={"model": "whisper-large-v3", "language": "fa"}, timeout=60)
        txt = r.json().get("text", "")
        if not txt: raise Exception("no text")
        ans = ask_ai(update.effective_user.id, txt)
        await update.message.reply_text(f"گفتی: {txt}\n\n{ans}")
    except: await update.message.reply_text("صدات رو شنیدم ولی نفهمیدم چی گفتی، دوباره بگو 😅")
app = Application.builder().token(BOT_TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.TEXT, handle_text))
app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
app.add_handler(MessageHandler(filters.Sticker.ALL, handle_sticker))
app.add_handler(MessageHandler(filters.VIDEO | filters.ANIMATION, handle_video))
app.add_handler(MessageHandler(filters.VOICE, handle_voice))
app.run_polling()
