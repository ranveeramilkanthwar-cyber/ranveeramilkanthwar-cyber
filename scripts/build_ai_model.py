import json
import os
import subprocess
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from automate_github_pages import verify_live_page
except ImportError:
    def verify_live_page(url: str) -> tuple[bool, str]:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 RanveerSync"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                body = resp.read(32768).decode("utf-8", errors="ignore")
                if "/src/main." in body or "/src/index." in body or "./index.tsx" in body:
                    return False, "UNBUILT_SRC"
                return 200 <= resp.status < 400, f"HTTP {resp.status}"
        except Exception:
            return False, "ERR"

USERNAME = os.environ.get("GITHUB_ACTOR", "ranveeramilkanthwar-cyber")
ROOT = Path(__file__).resolve().parent.parent
OUT_FILES = []
if (ROOT / "docs" / "index.html").exists():
    OUT_FILES.append(ROOT / "docs" / "knowledge_model.json")
if (ROOT / "src" / "data").exists():
    OUT_FILES.append(ROOT / "src" / "data" / "knowledge_model.json")
PORTFOLIO_DATA = ROOT.parent / "RanveerPortfolio GD" / "src" / "data" / "knowledge_model.json"
if PORTFOLIO_DATA.parent.exists() and PORTFOLIO_DATA not in OUT_FILES:
    OUT_FILES.append(PORTFOLIO_DATA)

LANGUAGES_36 = [
    {"code": "en", "bcp47": "en-IN", "name": "English", "native": "English",
     "greeting": "Hi! I'm Ranveer's Bunny assistant. I answer questions specifically about Ranveer Amilkanthwar and his projects.",
     "refusal": "Sorry, I only answer specific questions about Ranveer, his GitHub repositories, skills, and projects — not general world topics.",
     "placeholder": "Type a question about Ranveer or a project..."},
    {"code": "hi", "bcp47": "hi-IN", "name": "Hindi", "native": "हिन्दी",
     "greeting": "नमस्ते! मैं रणवीर का बनी असिस्टेंट हूँ! मुझसे रणवीर, उनके 60+ GitHub प्रोजेक्ट्स, AI ऐप्स, 3D गेम्स या Arduino हार्डवेयर के बारे में कुछ भी पूछें।",
     "refusal": "माफ़ कीजिए! मैं सिर्फ रणवीर, उनके GitHub प्रोजेक्ट्स, स्किल्स और काम से जुड़े सवालों के जवाब देता हूँ — दुनिया भर की सामान्य जानकारी नहीं।",
     "placeholder": "रणवीर या उनके प्रोजेक्ट्स के बारे में पूछें..."},
    {"code": "mr", "bcp47": "mr-IN", "name": "Marathi", "native": "मराठी",
     "greeting": "नमस्कार! मी रणवीरचा बनी असिस्टंट आहे! रणवीर, त्याचे 60+ GitHub प्रोजेक्ट्स, AI अ‍ॅप्स, 3D गेम्स किंवा Arduino प्रोजेक्ट्सबद्दल काहीही विचारा.",
     "refusal": "माफ करा! मी फक्त रणवीर, त्याचे GitHub प्रोजेक्ट्स आणि तांत्रिक कामाबद्दल माहिती देतो — इतर सामान्य जगाची माहिती नाही.",
     "placeholder": "रणवीर किंवा त्याच्या प्रोजेक्ट्सबद्दल विचारा..."},
    {"code": "es", "bcp47": "es-ES", "name": "Spanish", "native": "Español",
     "greeting": "¡Hola! Soy el conejito asistente de Ranveer. Pregúntame sobre Ranveer, sus más de 60 repositorios en GitHub, apps de IA, juegos 3D o proyectos Arduino.",
     "refusal": "¡Lo siento! Solo respondo preguntas sobre Ranveer, sus proyectos de GitHub y su trabajo técnico, no información general del mundo.",
     "placeholder": "Pregunta sobre Ranveer o sus proyectos..."},
    {"code": "fr", "bcp47": "fr-FR", "name": "French", "native": "Français",
     "greeting": "Bonjour ! Je suis le lapin assistant de Ranveer. Posez-moi vos questions sur Ranveer, ses 60+ dépôts GitHub, ses apps IA, jeux 3D ou projets Arduino.",
     "refusal": "Désolé ! Je réponds uniquement aux questions concernant Ranveer, ses dépôts GitHub et ses projets techniques.",
     "placeholder": "Posez une question sur Ranveer ou ses projets..."},
    {"code": "de", "bcp47": "de-DE", "name": "German", "native": "Deutsch",
     "greeting": "Hallo! Ich bin Ranveers Hasen-Assistent. Frag mich alles über Ranveer, seine über 60 GitHub-Repos, KI-Apps, 3D-Spiele oder Arduino-Hardware.",
     "refusal": "Tut mir leid! Ich beantworte nur Fragen über Ranveer, seine GitHub-Projekte und seine Arbeit.",
     "placeholder": "Frag etwas über Ranveer oder seine Projekte..."},
    {"code": "ja", "bcp47": "ja-JP", "name": "Japanese", "native": "日本語",
     "greeting": "こんにちは！ランヴィールのうさぎアシスタントです。ランヴィールや60以上のGitHubリポジトリ、AIアプリ、3Dゲーム、Arduino作品について何でも聞いてください！",
     "refusal": "ごめんなさい！私はランヴィールと彼のGitHubプロジェクトに関する質問にのみお答えします。",
     "placeholder": "ランヴィールやプロジェクトについて質問..."},
    {"code": "ko", "bcp47": "ko-KR", "name": "Korean", "native": "한국어",
     "greeting": "안녕하세요! 랜비르의 토끼 어시스턴트입니다. 랜비르와 60개 이상의 GitHub 프로젝트, AI 앱, 3D 게임, 아두이노에 대해 무엇이든 물어보세요!",
     "refusal": "죄송해요! 저는 랜비르와 그의 GitHub 프로젝트에 관한 질문에만 답변할 수 있어요.",
     "placeholder": "랜비르 또는 프로젝트에 대해 질문하세요..."},
    {"code": "zh-CN", "bcp47": "zh-CN", "name": "Chinese (Simplified)", "native": "简体中文",
     "greeting": "你好！我是 Ranveer 的兔子助手！你可以问我任何关于 Ranveer、他的 60 多个 GitHub 项目、AI 应用、3D 游戏或 Arduino 硬件的问题。",
     "refusal": "抱歉！我只回答与 Ranveer 本人及其 GitHub 项目相关的问题，不回答一般世界知识。",
     "placeholder": "询问关于 Ranveer 或他的项目..."},
    {"code": "ar", "bcp47": "ar-SA", "name": "Arabic", "native": "العربية",
     "greeting": "مرحباً! أنا الأرنب المساعد لرانفير. اسألني أي شيء عن رانفير ومشاريعه على GitHub وتطبيقات الذكاء الاصطناعي وألعاب 3D ومشاريع Arduino.",
     "refusal": "عذراً! أجيب فقط عن الأسئلة المتعلقة برانفير ومشاريعه على GitHub وليس عن المعلومات العامة.",
     "placeholder": "اسأل عن رانفير أو مشاريعه..."},
    {"code": "pt", "bcp47": "pt-BR", "name": "Portuguese", "native": "Português",
     "greeting": "Olá! Sou o coelhinho assistente do Ranveer. Pergunte sobre o Ranveer, seus mais de 60 repositórios no GitHub, apps de IA, jogos 3D ou Arduino.",
     "refusal": "Desculpe! Só respondo perguntas sobre o Ranveer, seus repositórios e projetos.",
     "placeholder": "Pergunte sobre Ranveer ou seus projetos..."},
    {"code": "ru", "bcp47": "ru-RU", "name": "Russian", "native": "Русский",
     "greeting": "Привет! Я кролик-ассистент Ранвира. Спрашивайте меня о Ранвире, его 60+ проектах на GitHub, ИИ-приложениях, 3D-играх и Arduino.",
     "refusal": "Извините! Я отвечаю только на вопросы о Ранвире, его репозиториях и проектах.",
     "placeholder": "Спросите о Ранвире или его проектах..."},
    {"code": "it", "bcp47": "it-IT", "name": "Italian", "native": "Italiano",
     "greeting": "Ciao! Sono il coniglietto assistente di Ranveer. Chiedimi tutto su Ranveer, i suoi oltre 60 repo GitHub, app AI, giochi 3D o progetti Arduino.",
     "refusal": "Scusa! Rispondo solo a domande su Ranveer, i suoi repository GitHub e i suoi progetti.",
     "placeholder": "Chiedi di Ranveer o dei suoi progetti..."},
    {"code": "nl", "bcp47": "nl-NL", "name": "Dutch", "native": "Nederlands",
     "greeting": "Hoi! Ik ben Ranveers konijn-assistent. Vraag me alles over Ranveer, zijn 60+ GitHub-projecten, AI-apps, 3D-games of Arduino.",
     "refusal": "Sorry! Ik beantwoord alleen vragen over Ranveer en zijn GitHub-projecten.",
     "placeholder": "Vraag over Ranveer of zijn projecten..."},
    {"code": "tr", "bcp47": "tr-TR", "name": "Turkish", "native": "Türkçe",
     "greeting": "Merhaba! Ben Ranveer'in tavşan asistanıyım. Bana Ranveer, 60+ GitHub projesi, yapay zeka uygulamaları, 3D oyunlar veya Arduino hakkında her şeyi sorabilirsin.",
     "refusal": "Üzgünüm! Sadece Ranveer ve GitHub projeleri hakkındaki soruları yanıtlıyorum.",
     "placeholder": "Ranveer veya projeleri hakkında sor..."},
    {"code": "pl", "bcp47": "pl-PL", "name": "Polish", "native": "Polski",
     "greeting": "Cześć! Jestem króliczkiem-asystentem Ranveera. Zapytaj mnie o Ranveera, jego ponad 60 projektów GitHub, aplikacje AI, gry 3D lub Arduino.",
     "refusal": "Przepraszam! Odpowiadam wyłącznie na pytania dotyczące Ranveera i jego projektów.",
     "placeholder": "Zapytaj o Ranveera lub jego projekty..."},
    {"code": "id", "bcp47": "id-ID", "name": "Indonesian", "native": "Bahasa Indonesia",
     "greeting": "Halo! Aku kelinci asisten Ranveer. Tanyakan apa saja tentang Ranveer, 60+ proyek GitHub-nya, aplikasi AI, game 3D, atau Arduino.",
     "refusal": "Maaf! Aku hanya menjawab pertanyaan seputar Ranveer dan proyek GitHub miliknya.",
     "placeholder": "Tanya tentang Ranveer atau proyeknya..."},
    {"code": "vi", "bcp47": "vi-VN", "name": "Vietnamese", "native": "Tiếng Việt",
     "greeting": "Xin chào! Mình là thỏ trợ lý của Ranveer. Hãy hỏi mình về Ranveer, hơn 60 dự án GitHub, ứng dụng AI, game 3D hoặc Arduino nhé!",
     "refusal": "Xin lỗi! Mình chỉ trả lời các câu hỏi liên quan đến Ranveer và các dự án của anh ấy.",
     "placeholder": "Hỏi về Ranveer hoặc các dự án..."},
    {"code": "th", "bcp47": "th-TH", "name": "Thai", "native": "ไทย",
     "greeting": "สวัสดี! ฉันคือกระต่ายผู้ช่วยของ Ranveer ถามฉันได้เลยเกี่ยวกับ Ranveer โปรเจกต์ GitHub กว่า 60 โปรเจกต์ AI เกม 3D หรือ Arduino!",
     "refusal": "ขอโทษนะ! ฉันตอบได้เฉพาะคำถามที่เกี่ยวกับ Ranveer และโปรเจกต์ของเขาเท่านั้น",
     "placeholder": "ถามเกี่ยวกับ Ranveer หรือโปรเจกต์..."},
    {"code": "bn", "bcp47": "bn-IN", "name": "Bengali", "native": "বাংলা",
     "greeting": "নমস্কার! আমি রণবীরের বানি অ্যাসিস্ট্যান্ট! রণবীর, তাঁর ৬০+ GitHub প্রজেক্ট, AI অ্যাপ বা Arduino সম্পর্কে যা খুশি জিজ্ঞাসা করুন।",
     "refusal": "দুঃখিত! আমি শুধুমাত্র রণবীর এবং তাঁর GitHub প্রজেক্ট সম্পর্কিত প্রশ্নের উত্তর দিই।",
     "placeholder": "রণবীর বা তাঁর প্রজেক্ট সম্পর্কে জিজ্ঞাসা করুন..."},
    {"code": "ta", "bcp47": "ta-IN", "name": "Tamil", "native": "தமிழ்",
     "greeting": "வணக்கம்! நான் ரன்வீரின் முயல் உதவியாளர்! ரன்வீர் மற்றும் அவரது 60+ GitHub திட்டங்கள், AI, 3D கேம்கள் பற்றி கேளுங்கள்.",
     "refusal": "மன்னிக்கவும்! நான் ரன்வீர் மற்றும் அவரது GitHub திட்டங்களைப் பற்றிய கேள்விகளுக்கு மட்டுமே பதிலளிப்பேன்.",
     "placeholder": "ரன்வீர் அல்லது அவரது திட்டங்களைப் பற்றி கேளுங்கள்..."},
    {"code": "te", "bcp47": "te-IN", "name": "Telugu", "native": "తెలుగు",
     "greeting": "నమస్కారం! నేను రణ్‌వీర్ బన్నీ అసిస్టెంట్‌ను! రణ్‌వీర్ మరియు ఆయన 60+ GitHub ప్రాజెక్టులు, AI, 3D గేమ్‌ల గురించి అడగండి.",
     "refusal": "క్షమించండి! నేను రణ్‌వీర్ మరియు ఆయన GitHub ప్రాజెక్టుల గురించి మాత్రమే సమాధానం ఇస్తాను.",
     "placeholder": "రణ్‌వీర్ లేదా ప్రాజెక్టుల గురించి అడగండి..."},
    {"code": "gu", "bcp47": "gu-IN", "name": "Gujarati", "native": "ગુજરાતી",
     "greeting": "નમસ્તે! હું રણવીરનો બની આસિસ્ટન્ટ છું! રણવીર અને તેમના 60+ GitHub પ્રોજેક્ટ્સ, AI અને Arduino વિશે કંઈપણ પૂછો.",
     "refusal": "માફ કરશો! હું ફક્ત રણવીર અને તેમના GitHub પ્રોજેક્ટ્સ વિશેના પ્રશ્નોના જ જવાબ આપું છું.",
     "placeholder": "રણવીર અથવા પ્રોજેક્ટ્સ વિશે પૂછો..."},
    {"code": "kn", "bcp47": "kn-IN", "name": "Kannada", "native": "ಕನ್ನಡ",
     "greeting": "ನಮಸ್ಕಾರ! ನಾನು ರಣವೀರ್ ಅವರ ಬನ್ನಿ ಅಸಿಸ್ಟೆಂಟ್! ರಣವೀರ್ ಮತ್ತು ಅವರ 60+ GitHub ಪ್ರಾಜೆಕ್ಟ್‌ಗಳ ಬಗ್ಗೆ ಏನು ಬೇಕಾದರೂ ಕೇಳಿ.",
     "refusal": "ಕ್ಷಮಿಸಿ! ನಾನು ರಣವೀರ್ ಮತ್ತು ಅವರ GitHub ಪ್ರಾಜೆಕ್ಟ್‌ಗಳ ಬಗ್ಗೆ ಮಾತ್ರ ಉತ್ತರಿಸುತ್ತೇನೆ.",
     "placeholder": "ರಣವೀರ್ ಅಥವಾ ಪ್ರಾಜೆಕ್ಟ್‌ಗಳ ಬಗ್ಗೆ ಕೇಳಿ..."},
    {"code": "ml", "bcp47": "ml-IN", "name": "Malayalam", "native": "മലയാളം",
     "greeting": "നമസ്കാരം! ഞാൻ രൺവീറിന്റെ ബണ്ണി അസിസ്റ്റന്റാണ്! രൺവീറിനെയും അദ്ദേഹത്തിന്റെ 60+ GitHub പ്രോജക്ടുകളെയും കുറിച്ച് ചോദിക്കൂ.",
     "refusal": "ക്ഷമിക്കണം! ഞാൻ രൺവീറിനെയും അദ്ദേഹത്തിന്റെ പ്രോജക്ടുകളെയും കുറിച്ചുള്ള ചോദ്യങ്ങൾക്ക് മാത്രമേ മറുപടി നൽകൂ.",
     "placeholder": "രൺവീറിനെക്കുറിച്ചോ പ്രോജക്ടുകളെക്കുറിച്ചോ ചോദിക്കൂ..."},
    {"code": "pa", "bcp47": "pa-IN", "name": "Punjabi", "native": "ਪੰਜਾਬੀ",
     "greeting": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ! ਮੈਂ ਰਣਵੀਰ ਦਾ ਬਨੀ ਅਸਿਸਟੈਂਟ ਹਾਂ! ਰਣਵੀਰ ਅਤੇ ਉਹਨਾਂ ਦੇ 60+ GitHub ਪ੍ਰੋਜੈਕਟਾਂ ਬਾਰੇ ਕੁਝ ਵੀ ਪੁੱਛੋ।",
     "refusal": "ਮਾਫ਼ ਕਰਨਾ! ਮੈਂ ਸਿਰਫ਼ ਰਣਵੀਰ ਅਤੇ ਉਹਨਾਂ ਦੇ GitHub ਪ੍ਰੋਜੈਕਟਾਂ ਬਾਰੇ ਹੀ ਜਵਾਬ ਦਿੰਦਾ ਹਾਂ।",
     "placeholder": "ਰਣਵੀਰ ਜਾਂ ਪ੍ਰੋਜੈਕਟਾਂ ਬਾਰੇ ਪੁੱਛੋ..."},
    {"code": "ur", "bcp47": "ur-PK", "name": "Urdu", "native": "اردو",
     "greeting": "السلام علیکم! میں رنویر کا بنی اسسٹنٹ ہوں! رنویر، ان کے 60+ GitHub پروجیکٹس، AI اور Arduino کے بارے میں کچھ بھی پوچھیں۔",
     "refusal": "معذرت! میں صرف رنویر اور ان کے GitHub پروجیکٹس سے متعلق سوالات کا جواب دیتا ہوں۔",
     "placeholder": "رنویر یا ان کے پروجیکٹس کے بارے میں پوچھیں..."},
    {"code": "sv", "bcp47": "sv-SE", "name": "Swedish", "native": "Svenska",
     "greeting": "Hej! Jag är Ranveers kaninassistent. Fråga mig vad som helst om Ranveer, hans 60+ GitHub-repos, AI-appar, 3D-spel eller Arduino.",
     "refusal": "Förlåt! Jag svarar bara på frågor om Ranveer och hans GitHub-projekt.",
     "placeholder": "Fråga om Ranveer eller hans projekt..."},
    {"code": "no", "bcp47": "nb-NO", "name": "Norwegian", "native": "Norsk",
     "greeting": "Hei! Jeg er Ranveers kaninassistent. Spør meg om Ranveer, hans 60+ GitHub-prosjekter, AI-apper, 3D-spill eller Arduino.",
     "refusal": "Beklager! Jeg svarer bare på spørsmål om Ranveer og hans GitHub-prosjekter.",
     "placeholder": "Spør om Ranveer eller prosjektene hans..."},
    {"code": "da", "bcp47": "da-DK", "name": "Danish", "native": "Dansk",
     "greeting": "Hej! Jeg er Ranveers kaninassistent. Spørg mig om Ranveer, hans 60+ GitHub-projekter, AI-apps, 3D-spil eller Arduino.",
     "refusal": "Beklager! Jeg svarer kun på spørgsmål om Ranveer og hans GitHub-projekter.",
     "placeholder": "Spørg om Ranveer eller hans projekter..."},
    {"code": "fi", "bcp47": "fi-FI", "name": "Finnish", "native": "Suomi",
     "greeting": "Hei! Olen Ranveerin pupuassistentti. Kysy minulta mitä vain Ranveerista, hänen yli 60 GitHub-projektistaan, AI-sovelluksista tai Arduinosta!",
     "refusal": "Anteeksi! Vastaan vain Ranveeriin ja hänen GitHub-projekteihinsa liittyviin kysymyksiin.",
     "placeholder": "Kysy Ranveerista tai projekteista..."},
    {"code": "el", "bcp47": "el-GR", "name": "Greek", "native": "Ελληνικά",
     "greeting": "Γεια σου! Είμαι το κουνελάκι βοηθός του Ranveer. Ρώτησέ με ό,τι θέλεις για τον Ranveer και τα 60+ έργα του στο GitHub!",
     "refusal": "Συγγνώμη! Απαντώ μόνο σε ερωτήσεις που αφορούν τον Ranveer και τα έργα του στο GitHub.",
     "placeholder": "Ρώτησε για τον Ranveer ή τα έργα του..."},
    {"code": "he", "bcp47": "he-IL", "name": "Hebrew", "native": "עברית",
     "greeting": "שלום! אני הארנב העוזר של Ranveer. שאל אותי כל דבר על Ranveer, הפרויקטים שלו ב-GitHub, אפליקציות AI, משחקי תלת-ממד ו-Arduino!",
     "refusal": "סליחה! אני עונה רק על שאלות הקשורות ל-Ranveer ולפרויקטים שלו ב-GitHub.",
     "placeholder": "שאל על Ranveer או הפרויקטים שלו..."},
    {"code": "cs", "bcp47": "cs-CZ", "name": "Czech", "native": "Čeština",
     "greeting": "Ahoj! Jsem Ranveerův králičí asistent. Zeptej se mě na Ranveera, jeho více než 60 projektů na GitHubu, AI aplikace, 3D hry nebo Arduino.",
     "refusal": "Promiň! Odpovídám pouze na otázky týkající se Ranveera a jeho projektů na GitHubu.",
     "placeholder": "Zeptej se na Ranveera nebo jeho projekty..."},
    {"code": "ro", "bcp47": "ro-RO", "name": "Romanian", "native": "Română",
     "greeting": "Salut! Sunt iepurașul asistent al lui Ranveer. Întreabă-mă orice despre Ranveer, cele peste 60 de proiecte GitHub, aplicații AI, jocuri 3D sau Arduino.",
     "refusal": "Îmi pare rău! Răspund doar la întrebări legate de Ranveer și proiectele lui de pe GitHub.",
     "placeholder": "Întreabă despre Ranveer sau proiecte..."},
    {"code": "uk", "bcp47": "uk-UA", "name": "Ukrainian", "native": "Українська",
     "greeting": "Привіт! Я кролик-помічник Ранвіра. Запитуйте мене про Ранвіра, його понад 60 проєктів на GitHub, ШІ-застосунки, 3D-ігри або Arduino!",
     "refusal": "Вибачте! Я відповідаю лише на запитання про Ранвіра та його проєкти на GitHub.",
     "placeholder": "Запитайте про Ранвіра або його проєкти..."},
]

CURATED_IMPORTANT_REPOS = {
    "brinkpad-windows-touchpad",
    "photo-to-word-full-stencil-image",
    "arduino-street-automatic-light",
    "ppl-tracker-iot",
    "arduino-traffic-light",
    "invisible-meeting-cam",
    "kinetic-drop-camera-game",
    "3d-battel-game",
    "CyberRun-Game",
    "sheetflow-pro",
    "Foody-5",
    "india-km-guess-game",
    "Trio-ai",
    "wealthosco",
    "travel-suggest",
    "air-write",
    "air-mouse",
    "installow-bunny-guard",
    "smart-night-light-iiot",
}

DETAILED_FACTS = {
    "brinkpad-windows-touchpad": {
        "highlights": "Windows 10/11 Precision Touchpad edge and corner gesture controller built in C# 12 (.NET 8) and WPF, turning trackpad edges and corners into volume, brightness, keyboard backlight, relative media seek/track skip, and custom shortcut controls with glowing overlays.",
        "keywords": ["brinkpad", "touchpad", "windows", "wpf", "csharp", "dotnet", "gestures", "precision", "hud"],
    },
    "arduino-traffic-light": {
        "highlights": "5-phase ATmega328P Arduino Uno controller (Pins D8 Red, D10 Yellow, D12 Green with 220-330 ohm resistors), zero dark-gap transitions, 11.5s cycle, 9600 baud Web Serial telemetry dashboard, wiring schematic, and timing waveform.",
        "keywords": ["traffic", "light", "arduino", "uno", "led", "signal", "d8", "d10", "d12", "serial", "wiring", "latest", "newest"],
    },
    "installow-bunny-guard": {
        "highlights": "Cute original animated fluffy bunny companion across Chrome extension, Windows desktop overlay (bunny_overlay.py), and Android Kotlin APK that tracks daily Instagram time/Reels/Posts and reminds you to take healthy breaks.",
        "keywords": ["installow", "bunny", "instagram", "kotlin", "chrome", "extension", "android", "break", "guardian", "mascot"],
    },
    "invisible-meeting-cam": {
        "highlights": "DirectML GPU/NPU real-time pinch-to-vanish Virtual Camera for Zoom, Google Meet, Microsoft Teams, and Windows Camera.",
        "keywords": ["invisible", "meeting", "cam", "camera", "zoom", "meet", "teams", "directml", "virtual", "pinch", "vanish"],
    },
    "air-mouse": {
        "highlights": "Real-time webcam Air Mouse with two-hand whole-palm gestures, 120 Hz spring physics cursor smoothing, and Intel OpenVINO GPU acceleration.",
        "keywords": ["air", "mouse", "gesture", "hand", "palm", "openvino", "cursor", "webcam", "120hz"],
    },
    "kinetic-drop-camera-game": {
        "highlights": "Real-time webcam pinch-line physics arcade game built with JavaScript and MediaPipe HandLandmarker.",
        "keywords": ["kinetic", "drop", "mediapipe", "handlandmarker", "pinch", "arcade", "game"],
    },
    "smart-night-light-iiot": {
        "highlights": "Modular Arduino Uno Smart Night Light using a 3-leg LDR light sensor, HC-SR501 PIR motion sensor, and safe 3V dual LEDs without external resistors.",
        "keywords": ["night", "light", "iiot", "ldr", "pir", "hc-sr501", "motion", "sensor", "arduino"],
    },
    "passkeys": {
        "highlights": "Offline fast AI USB hardware passkey assistant and mobile vault companion generating unique 4-digit security codes.",
        "keywords": ["passkey", "passkeys", "usb", "hardware", "vault", "security", "auth", "4-digit"],
    },
    "cyber-hub-iot-person-tracker": {
        "highlights": "100% offline AI person tracker with autonomous pan servo control and an IoT room telemetry HUD.",
        "keywords": ["cyber", "hub", "person", "tracker", "servo", "iot", "hud", "offline"],
    },
    "india-km-guess-game": {
        "highlights": "India Atlas minimalist cartographic distance estimation & kilometer guessing game in TypeScript.",
        "keywords": ["india", "km", "guess", "atlas", "map", "distance", "quiz"],
    },
    "NewNivaran": {
        "highlights": "6-agent AI civic grievance officer supporting Marathi, Hindi, English, and more — enforces policy, groups duplicates, predicts delays, and keeps humans in control.",
        "keywords": ["newnivaran", "nivaran", "grievance", "marathi", "hindi", "agents", "civic"],
    },
    "sheetflow-pro": {
        "highlights": "Production-grade offline-first personal finance web & mobile PWA with spreadsheet sync.",
        "keywords": ["sheetflow", "finance", "spreadsheet", "budget", "money", "pwa"],
    },
    "CyberRun-Game": {
        "highlights": "Fall Guys-style 3D physics obstacle course browser game built with Three.js & Cannon physics.",
        "keywords": ["cyberrun", "3d", "fall guys", "obstacle", "three.js", "game"],
    },
    "3d-battel-game": {
        "highlights": "Live 3D browser battle game hosted on Vercel using Three.js.",
        "keywords": ["battel", "battle", "3d", "arena", "vercel", "game"],
    },
    "RanveerPortfolio": {
        "highlights": "Ranveer's live Glassmorphism & Claymorphism developer portfolio deployed on Vercel with auto-synced GitHub projects, embedded interactive dashboards, small popup app previews, and the 36-language Bunny AI assistant.",
        "keywords": ["portfolio", "website", "vercel", "ranveerportfolio", "site"],
    },
    "ranveeramilkanthwar-cyber": {
        "highlights": "Ranveer's GitHub profile repository with Python-generated creamy-cyan Contribution Brick Breaker SVG, auto-sync GitHub Actions, and interactive GitHub Pages profile arcade.",
        "keywords": ["profile", "readme", "brick", "breaker", "streak", "game", "github"],
    },
}


def github_graphql(query: str, variables: dict) -> dict:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=json.dumps({"query": query, "variables": variables}).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": "ranveer-ai-model-builder",
            },
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    out = subprocess.check_output(
        ["gh", "api", "graphql", "-f", f"query={query}", "-F", f"login={variables['login']}"],
        text=True,
        encoding="utf-8",
    )
    return json.loads(out)


def build_knowledge_model() -> dict:
    query = """
    query($login: String!) {
      user(login: $login) {
        name
        login
        location
        url
        repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, orderBy: {field: CREATED_AT, direction: DESC}) {
          totalCount
          nodes {
            name
            description
            url
            homepageUrl
            createdAt
            pushedAt
            isFork
            stargazerCount
            primaryLanguage { name }
            repositoryTopics(first: 8) { nodes { topic { name } } }
            defaultBranchRef {
              target {
                ... on Commit {
                  history(first: 1) { totalCount }
                }
              }
            }
          }
        }
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                contributionCount
                date
                contributionLevel
              }
            }
          }
        }
      }
    }
    """
    user = github_graphql(query, {"login": USERNAME})["data"]["user"]
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    best = max(days, key=lambda d: d["contributionCount"])
    longest = cur = 0
    for d in days:
        if d["contributionCount"] > 0:
            cur += 1
            longest = max(longest, cur)
        else:
            cur = 0
    rev = list(reversed(days))
    if rev and rev[0]["contributionCount"] == 0:
        rev = rev[1:]
    curr_streak = 0
    for d in rev:
        if d["contributionCount"] > 0:
            curr_streak += 1
        else:
            break

    lang_counts: dict[str, int] = {}
    repo_records = []
    # Map known verified bundled interactive dashboards and live GitHub Pages URLs
    BUNDLED_DASHBOARDS = {
        "arduino-traffic-light": "dashboards/arduino-traffic-light/index.html",
        "installow-bunny-guard": "dashboards/installow-bunny-guard/index.html",
        "invisible-meeting-cam": "dashboards/invisible-meeting-cam/index.html",
        "passkeys": "dashboards/passkeys/index.html",
    }
    PREVIEWS_DIR = ROOT / "docs" / "previews"
    PORTFOLIO_PREVIEWS = ROOT / "public" / "previews"

    # Query REST repos once & verify Pages URLs in parallel
    pages_enabled = set()
    try:
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        if token:
            req = urllib.request.Request(
                f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner",
                headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "User-Agent": "ranveer-ai-model-builder"},
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                rest_repos = json.loads(resp.read().decode("utf-8"))
        else:
            raw_rest = subprocess.check_output(["gh", "api", f"users/{USERNAME}/repos?per_page=100&type=owner"], text=True, encoding="utf-8")
            rest_repos = json.loads(raw_rest)
        cands = [rr["name"] for rr in rest_repos if rr.get("has_pages") and not rr.get("private")]
        with ThreadPoolExecutor(max_workers=8) as ex:
            checks = ex.map(
                lambda n: n if (n == USERNAME or verify_live_page(f"https://{USERNAME}.github.io/{n}/")[0]) else None,
                cands,
            )
            pages_enabled = {n for n in checks if n}
    except Exception:
        pass

    total_commits = 0
    for r in user["repositories"]["nodes"]:
        if r.get("isFork"):
            continue
        name = r["name"]
        if name not in CURATED_IMPORTANT_REPOS:
            continue
        lang = r["primaryLanguage"]["name"] if r.get("primaryLanguage") else "Web"
        if r.get("primaryLanguage"):
            lang_counts[lang] = lang_counts.get(lang, 0) + 1
        topics = [t["topic"]["name"] for t in r.get("repositoryTopics", {}).get("nodes", [])]
        fact = DETAILED_FACTS.get(name, {})
        desc = (r.get("description") or "").strip()
        highlights = fact.get("highlights") or desc or f"{name} built with {lang}."
        tokens = list({
            *name.lower().replace("-", " ").replace("_", " ").replace(".", " ").split(),
            lang.lower(),
            *[t.lower() for t in topics],
            *fact.get("keywords", []),
        })
        hp = (r.get("homepageUrl") or "").strip()
        if not hp and name in pages_enabled:
            hp = f"https://{USERNAME}.github.io/{name}/"
        if hp and "github.io" in hp and name != USERNAME and name not in pages_enabled:
            hp = ""
        if name == USERNAME:
            hp = f"https://{USERNAME}.github.io/{USERNAME}/"

        dash_url = BUNDLED_DASHBOARDS.get(name, "")
        has_preview_img = (PREVIEWS_DIR / f"{name}.png").exists() or (PORTFOLIO_PREVIEWS / f"{name}.png").exists()
        preview_img = f"previews/{name}.png" if has_preview_img else ""
        repo_commits = int((((r.get("defaultBranchRef") or {}).get("target") or {}).get("history") or {}).get("totalCount") or 0)
        total_commits += repo_commits

        repo_records.append({
            "name": name,
            "url": r["url"],
            "homepage": hp,
            "dashboardUrl": dash_url,
            "previewImage": preview_img,
            "language": lang,
            "createdAt": r["createdAt"][:10],
            "pushedAt": r["pushedAt"][:10],
            "stars": r.get("stargazerCount", 0),
            "commits": repo_commits,
            "description": desc or highlights,
            "highlights": highlights,
            "topics": topics,
            "keywords": tokens,
        })

    model = {
        "version": "2.0",
        "owner": {
            "name": user.get("name") or "Ranveer Amilkanthwar",
            "username": USERNAME,
            "role": "B.Tech / B.E. Information Technology (IT) Student",
            "location": user.get("location") or "India",
            "email": "ranveeramilkanthwar@gmail.com",
            "githubUrl": user.get("url") or f"https://github.com/{USERNAME}",
            "portfolioUrl": "https://ranveer-portfolio-mocha.vercel.app",
            "resumeUrl": "https://ranveer-portfolio-mocha.vercel.app/resume",
            "brickBreakerUrl": f"https://{USERNAME}.github.io/{USERNAME}/",
            "bio": (
                "Ranveer Amilkanthwar is an Information Technology (B.Tech / B.E. IT) Student and Software Developer from India building "
                "Windows desktop utilities (C#/WPF), AI & computer-vision tools, Three.js 3D browser games, full-stack React/Next.js apps, "
                "mobile Kotlin apps, and Arduino/IIoT hardware with live web telemetry dashboards."
            ),
            "skills": [
                "C#", ".NET 8 / WPF", "JavaScript", "TypeScript", "Python", "C++", "Kotlin", "HTML/CSS",
                "React", "Next.js", "Three.js", "Tailwind CSS", "Vite", "Node.js",
                "Arduino Uno (ATmega328P)", "Web Serial API", "OpenVINO", "DirectML", "MediaPipe"
            ],
        },
        "stats": {
            "totalRepos": len(repo_records),
            "totalCommits": total_commits,
            "totalContributions": cal["totalContributions"],
            "activeDays": sum(1 for d in days if d["contributionCount"] > 0),
            "currentStreak": curr_streak,
            "longestStreak": longest,
            "peakDay": best,
            "newestRepo": repo_records[0]["name"] if repo_records else "",
            "topLanguages": [{"name": k, "count": v} for k, v in sorted(lang_counts.items(), key=lambda x: x[1], reverse=True)],
        },
        "languages": LANGUAGES_36,
        "repos": repo_records,
    }
    return model


def main() -> None:
    model = build_knowledge_model()
    text = json.dumps(model, indent=2, ensure_ascii=False)
    for out in OUT_FILES:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        print(f"Wrote verified AI model -> {out} ({len(model['repos'])} repos, {len(model['languages'])} languages)")


if __name__ == "__main__":
    main()
