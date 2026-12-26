# Supported languages and UI texts (ar / fr / en)
LANGS = ["ar", "fr", "en"]
NAMES = ["العربية", "Français", "English"]

TEXT = {
    "ar": {
        "subtitle": "معلمك الخصوصي بالذكاء الاصطناعي", "start": "بدء محادثة (حصة خصوصية)",
        "settings": "الإعدادات", "back": "رجوع", "language": "لغة النظام", "theme": "وضع الشاشة",
        "dark": "داكن", "light": "فاتح", "keys": "مفاتيح API", "save": "حفظ", "saved": "تم الحفظ",
        "no_key": "أضف مفتاح API واحداً على الأقل في الإعدادات أولاً.",
        "contact": "تواصل معنا", "kinds": ["إبلاغ", "ملاحظة", "سؤال"], "send": "إرسال",
        "features": "الميزات والصلاحيات", "gmail": "ربط Gmail (التقارير التلقائية)",
        "url": "صلاحية فتح الروابط", "on": "مفعّل", "off": "غير مفعّل",
        "terms_gmail": "عند الربط يرسل المعلم ملخص الحصة وتقريرها تلقائياً إلى البريد المحدد. تُحفظ بيانات الدخول محلياً على جهازك فقط.",
        "terms_url": "يسمح هذا للمعلم بفتح رابط تعليمي خارجي عند الضرورة فقط، ولا يفتح أي رابط ترفيهي.",
        "agree": "قرأت الشروط وأوافق", "confirm": "تأكيد",
        "sender": "البريد المرسل (Gmail)", "password": "كلمة مرور التطبيقات", "fill": "املأ كل الحقول.",
        "setup": "إعداد الحصة", "name": "الاسم الكامل", "teacher_lang": "لغة المعلم", "subject": "المادة",
        "curriculum": "المنهج الدراسي",
        "prompt": "رسالة مبدئية للمعلم", "report_email": "بريد استلام التقرير",
        "gmail_required": "هذه الميزة غير مفتوحة، يجب أن تربط المعلم بـ Gmail أولاً.",
        "attach": "إرفاق مستندات دراسية", "bad_file": "نوع الملف غير مسموح: {name}",
        "cloud": "نماذج سحابية", "local": "نماذج محلية", "not_loaded": "غير محمل",
        "billing": {"free": "مجاني", "paid": "مدفوع", "billing_required": "يتطلب فوترة"},
        "pick_teacher": "اختر معلمك", "begin": "ابدأ الحصة",
        "required": "أكمل الاسم والمادة، ثم اختر النموذج والمعلم.",
        "no_provider_key": "أضف مفتاح {provider} في الإعدادات أولاً.",
        "room": {"listening": "أسمعك...", "attach": "إرفاق ملف", "explain_files": "اشرح لي هذا الملف", "loaded": "ملفات الحصة", "too_many": "5 ملفات كحد أقصى، و50MB لملف PDF و15MB لغيره", "wait": ["جاري فهم سؤالك", "جاري التفكير في الموضوع", "جاري إعداد الشرح", "لحظات ويكون جاهزاً"], "wait_slow": "الاتصال أبطأ من المعتاد، ما زلت أعمل", "wait_board": "جاري إعداد العرض", "wait_voice": "جاري إعداد الصوت", "speaking": "المعلم يتكلم...", "unsupported": "هذا المتصفح لا يدعم التعرف على الصوت. استخدم Chrome أو Edge.", "no_reply": "لم يصل رد من النموذج.", "teacher": "المعلم", "you": "أنت", "mic": "المايكروفون", "camera": "الكاميرا", "pause": "إيقاف مؤقت", "resume": "استئناف", "board": "رؤية مشاركة شاشة المعلم", "call": "المكالمة", "end": "إنهاء", "chat": "المحادثة", "placeholder": "اكتب سؤالك...", "send": "إرسال", "connecting": "جارٍ الاتصال...", "ready": "متصل", "thinking": "المعلم يكتب...", "paused": "الحصة متوقفة", "ended": "انتهت الحصة", "lost": "انقطع الاتصال", "confirm_end": "هل تريد إنهاء الحصة؟", "denied": "تعذر تشغيل الجهاز. تحقق من إذن المتصفح."},
    },
    "fr": {
        "subtitle": "Votre professeur particulier IA", "start": "Démarrer un cours particulier",
        "settings": "Paramètres", "back": "Retour", "language": "Langue du système", "theme": "Mode d'affichage",
        "dark": "Sombre", "light": "Clair", "keys": "Clés API", "save": "Enregistrer", "saved": "Enregistré",
        "no_key": "Ajoutez d'abord au moins une clé API dans les paramètres.",
        "contact": "Nous contacter", "kinds": ["Signalement", "Remarque", "Question"], "send": "Envoyer",
        "features": "Fonctionnalités et autorisations", "gmail": "Lier Gmail (rapports automatiques)",
        "url": "Autorisation d'ouvrir des liens", "on": "Activé", "off": "Désactivé",
        "terms_gmail": "Une fois lié, le professeur envoie automatiquement le résumé et le rapport du cours à l'adresse choisie. Les identifiants restent uniquement sur votre appareil.",
        "terms_url": "Autorise le professeur à ouvrir un lien éducatif externe en cas de nécessité seulement, jamais un lien de divertissement.",
        "agree": "J'ai lu les conditions et j'accepte", "confirm": "Confirmer",
        "sender": "E-mail expéditeur (Gmail)", "password": "Mot de passe d'application", "fill": "Remplissez tous les champs.",
        "setup": "Préparation du cours", "name": "Nom complet", "teacher_lang": "Langue du professeur",
        "subject": "Matière", "curriculum": "Programme",
        "prompt": "Message initial pour le professeur", "report_email": "E-mail de réception du rapport",
        "gmail_required": "Cette fonctionnalité n'est pas activée : liez d'abord le professeur à Gmail.",
        "attach": "Joindre des documents d'étude", "bad_file": "Type de fichier non autorisé : {name}",
        "cloud": "Modèles cloud", "local": "Modèles locaux", "not_loaded": "Non chargé",
        "billing": {"free": "Gratuit", "paid": "Payant", "billing_required": "Facturation requise"},
        "pick_teacher": "Choisissez votre professeur", "begin": "Commencer le cours",
        "required": "Renseignez le nom et la matière, puis choisissez un modèle et un professeur.",
        "no_provider_key": "Ajoutez d'abord la clé {provider} dans les paramètres.",
        "room": {"listening": "Je vous écoute...", "attach": "Joindre un fichier", "explain_files": "Explique-moi ce fichier", "loaded": "Fichiers du cours", "too_many": "5 fichiers maximum, 50 Mo par PDF, 15 Mo pour les autres", "wait": ["Je comprends votre question", "Je réfléchis au sujet", "Je prépare l'explication", "C'est presque prêt"], "wait_slow": "La connexion est plus lente que d'habitude", "wait_board": "Je prépare la présentation", "wait_voice": "Je prépare la voix", "speaking": "Le professeur parle...", "unsupported": "Ce navigateur ne gère pas la reconnaissance vocale. Utilisez Chrome ou Edge.", "no_reply": "Aucune réponse du modèle.", "teacher": "Professeur", "you": "Vous", "mic": "Micro", "camera": "Caméra", "pause": "Pause", "resume": "Reprendre", "board": "Voir l'écran du professeur", "call": "Appel", "end": "Terminer", "chat": "Discussion", "placeholder": "Écrivez votre question...", "send": "Envoyer", "connecting": "Connexion...", "ready": "Connecté", "thinking": "Le professeur écrit...", "paused": "Cours en pause", "ended": "Cours terminé", "lost": "Connexion perdue", "confirm_end": "Terminer le cours ?", "denied": "Impossible d'accéder à l'appareil. Vérifiez l'autorisation du navigateur."},
    },
    "en": {
        "subtitle": "Your private AI teacher", "start": "Start a private lesson",
        "settings": "Settings", "back": "Back", "language": "System language", "theme": "Display mode",
        "dark": "Dark", "light": "Light", "keys": "API keys", "save": "Save", "saved": "Saved",
        "no_key": "Add at least one API key in Settings first.",
        "contact": "Contact us", "kinds": ["Report", "Note", "Question"], "send": "Send",
        "features": "Features and permissions", "gmail": "Link Gmail (automatic reports)",
        "url": "Permission to open links", "on": "Enabled", "off": "Disabled",
        "terms_gmail": "Once linked, the teacher automatically sends the lesson summary and report to the chosen address. Credentials stay on your device only.",
        "terms_url": "Allows the teacher to open an external educational link only when necessary, never an entertainment link.",
        "agree": "I have read the terms and agree", "confirm": "Confirm",
        "sender": "Sender email (Gmail)", "password": "App password", "fill": "Fill in all fields.",
        "setup": "Lesson setup", "name": "Full name", "teacher_lang": "Teacher language", "subject": "Subject",
        "curriculum": "Curriculum",
        "prompt": "Initial message to the teacher", "report_email": "Report recipient email",
        "gmail_required": "This feature is not enabled. Link the teacher to Gmail first.",
        "attach": "Attach study documents", "bad_file": "File type not allowed: {name}",
        "cloud": "Cloud models", "local": "Local models", "not_loaded": "Not loaded",
        "billing": {"free": "Free", "paid": "Paid", "billing_required": "Billing required"},
        "pick_teacher": "Choose your teacher", "begin": "Start the lesson",
        "required": "Fill in the name and subject, then choose a model and a teacher.",
        "no_provider_key": "Add the {provider} key in Settings first.",
        "room": {"listening": "Listening...", "attach": "Attach a file", "explain_files": "Explain this file to me", "loaded": "Lesson files", "too_many": "5 files maximum, 50MB per PDF, 15MB for others", "wait": ["Understanding your question", "Thinking about the topic", "Preparing the explanation", "Almost ready"], "wait_slow": "Slower than usual, still working", "wait_board": "Preparing the presentation", "wait_voice": "Preparing the voice", "speaking": "Teacher is speaking...", "unsupported": "This browser does not support speech recognition. Use Chrome or Edge.", "no_reply": "No reply from the model.", "teacher": "Teacher", "you": "You", "mic": "Microphone", "camera": "Camera", "pause": "Pause", "resume": "Resume", "board": "View teacher's screen", "call": "Call", "end": "End", "chat": "Chat", "placeholder": "Type your question...", "send": "Send", "connecting": "Connecting...", "ready": "Connected", "thinking": "Teacher is typing...", "paused": "Lesson paused", "ended": "Lesson ended", "lost": "Connection lost", "confirm_end": "End the lesson?", "denied": "Could not access the device. Check the browser permission."},
    },
}


# Home page copy
HOME = {
    "ar": {"title": "حصة خصوصية\nمتى احتجت إليها", "intro": "اختر المادة والمعلم، ثم اسأل بصوتك أو بالكتابة. يشرح لك خطوة بخطوة على السبورة.", "head": "ماذا يحدث داخل الحصة؟", "note": "مفاتيحك محفوظة على جهازك.",
           "rows": [("تتكلم", "تطرح سؤالك بالمايكروفون أو تكتبه."), ("يشرح", "يكتب المعادلات ويرسم الأشكال والجداول أمامك."), ("ترفق درسك", "أضف ملفات الدرس ليشرح منها."), ("تراجع", "يصلك تقرير الحصة على بريدك إذا ربطت Gmail.")]},
    "fr": {"title": "Un cours particulier\nquand vous voulez", "intro": "Choisissez la matière et le professeur, puis posez vos questions à voix haute ou par écrit. Il explique pas à pas au tableau.", "head": "Pendant le cours", "note": "Vos clés restent sur votre appareil.",
           "rows": [("Vous parlez", "Posez la question au micro ou écrivez-la."), ("Il explique", "Équations, figures et tableaux dessinés devant vous."), ("Vos documents", "Joignez votre leçon pour qu'il s'en serve."), ("Vous révisez", "Le rapport arrive par e-mail si Gmail est lié.")]},
    "en": {"title": "A private lesson\nwhenever you need it", "intro": "Pick a subject and a teacher, then ask out loud or in writing. You get a step-by-step explanation on the board.", "head": "Inside a lesson", "note": "Your keys stay on your device.",
           "rows": [("You ask", "Speak into the microphone or type."), ("It explains", "Equations, shapes and tables drawn in front of you."), ("Your files", "Attach your lesson so the teacher can use it."), ("You review", "A report reaches your email if Gmail is linked.")]},
}


# Saved lessons page
LESSONS = {
    'ar': {'title': 'استئناف الحصص', 'add': 'حصة جديدة', 'empty': 'لا توجد حصص محفوظة بعد', 'resume': 'إكمال الحصة', 'history': 'السجل', 'files': 'إضافة مرفقات', 'delete': 'حذف', 'confirm': 'هل تريد حذف هذه الحصة؟', 'name': 'اسم الطالب', 'subject': 'المادة', 'teacher': 'المعلم', 'model': 'النموذج', 'curriculum': 'المنهج', 'language': 'لغة المعلم', 'schedule': 'أيام الأسبوع (اتركها فارغة لحصة مفتوحة)', 'start': 'وقت البداية (مثل 17:30)', 'duration': 'المدة بالدقائق', 'save': 'حفظ', 'fill': 'أكمل الحقول المطلوبة', 'bad_time': 'الوقت أو المدة غير صحيحة', 'free': 'متاحة الآن', 'ready': 'باقي {time}، يمكنك الدخول الآن للتهيؤ', 'late': 'لقد تأخرت {time}', 'soon': 'قريباً، باقي {time}', 'day': 'يوم', 'hour': 'ساعة', 'minute': 'دقيقة', 'days': ['الاثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت', 'الأحد']},
    'fr': {'title': 'Reprendre un cours', 'add': 'Nouveau cours', 'empty': 'Aucun cours enregistré', 'resume': 'Continuer le cours', 'history': 'Historique', 'files': 'Ajouter des fichiers', 'delete': 'Supprimer', 'confirm': 'Supprimer ce cours ?', 'name': "Nom de l'élève", 'subject': 'Matière', 'teacher': 'Professeur', 'model': 'Modèle', 'curriculum': 'Programme', 'language': 'Langue du professeur', 'schedule': 'Jours (laisser vide pour un cours libre)', 'start': 'Heure de début (ex. 17:30)', 'duration': 'Durée en minutes', 'save': 'Enregistrer', 'fill': 'Remplissez les champs requis', 'bad_time': 'Heure ou durée invalide', 'free': 'Disponible', 'ready': 'Début dans {time}, vous pouvez entrer', 'late': 'Vous avez {time} de retard', 'soon': 'Bientôt, dans {time}', 'day': 'j', 'hour': 'h', 'minute': 'min', 'days': ['Lun', 'Mar', 'Mer', 'Jeu', 'Ven', 'Sam', 'Dim']},
    'en': {'title': 'Resume lessons', 'add': 'New lesson', 'empty': 'No saved lessons yet', 'resume': 'Continue lesson', 'history': 'History', 'files': 'Add files', 'delete': 'Delete', 'confirm': 'Delete this lesson?', 'name': 'Student name', 'subject': 'Subject', 'teacher': 'Teacher', 'model': 'Model', 'curriculum': 'Curriculum', 'language': 'Teacher language', 'schedule': 'Week days (leave empty for an open lesson)', 'start': 'Start time (e.g. 17:30)', 'duration': 'Duration in minutes', 'save': 'Save', 'fill': 'Fill in the required fields', 'bad_time': 'Invalid time or duration', 'free': 'Available now', 'ready': 'Starts in {time}, you can enter now', 'late': 'You are {time} late', 'soon': 'Coming up in {time}', 'day': 'd', 'hour': 'h', 'minute': 'min', 'days': ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']},
}


# Model tier tags (the optional "tier" column of the models table)
TIERS = {
    "ar": {"fast": "سريع", "balanced": "متوازن", "economy": "اقتصادي", "premium": "الأقوى"},
    "fr": {"fast": "Rapide", "balanced": "Équilibré", "economy": "Économique", "premium": "Premium"},
    "en": {"fast": "Fast", "balanced": "Balanced", "economy": "Economy", "premium": "Premium"},
}

# Direct IELTS test card on the settings page
IELTS = {
    "ar": {"title": "اختبار IELTS التجريبي", "note": "اختر النموذج، ويبدأ المعلم James الاختبار كاملاً مباشرة، ثم تحصل على شهادة.",
           "start": "ابدأ اختبار IELTS", "name": "اكتب اسمك كما تريده في الشهادة"},
    "fr": {"title": "Test blanc IELTS", "note": "Choisissez le modèle : James lance le test complet, puis vous recevez un certificat.",
           "start": "Commencer le test IELTS", "name": "Votre nom pour le certificat"},
    "en": {"title": "IELTS practice test", "note": "Pick a model. James starts the full test, and you get a certificate at the end.",
           "start": "Start IELTS test", "name": "Your name for the certificate"},
}
IELTS['ar'].update({'results': 'نتائجي', 'empty': 'لا توجد نتائج بعد', 'certificate': 'طباعة الشهادة', 'opening': 'جاري فتح الحصة...', 'checking': 'جاري فحص المفتاح...', 'ok': 'تم الحفظ، المفتاح يعمل', 'bad': 'المفتاح مرفوض، تأكد من نسخه كاملاً', 'unknown': 'تم الحفظ، لكن تعذر فحص المفتاح', 'get_key': 'احصل على مفتاح'})
IELTS['fr'].update({'results': 'Mes résultats', 'empty': 'Aucun résultat pour le moment', 'certificate': 'Imprimer le certificat', 'opening': 'Ouverture du cours...', 'checking': 'Vérification de la clé...', 'ok': 'Enregistrée : la clé fonctionne', 'bad': 'Clé refusée, copiez-la en entier', 'unknown': 'Enregistrée, mais impossible de la vérifier', 'get_key': 'Obtenir une clé'})
IELTS['en'].update({'results': 'My results', 'empty': 'No results yet', 'certificate': 'Print certificate', 'opening': 'Opening the lesson...', 'checking': 'Checking the key...', 'ok': 'Saved. The key works', 'bad': 'Key rejected. Check that you copied all of it', 'unknown': 'Saved, but the key could not be checked', 'get_key': 'Get a key'})
