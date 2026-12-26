-- 1. Settings (single row, id = 1)
CREATE TABLE IF NOT EXISTS settings (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    username TEXT DEFAULT '',
    system_language TEXT DEFAULT 'ar',
    theme_mode TEXT DEFAULT 'dark',
    teacher_language TEXT DEFAULT 'ar',
    subject TEXT DEFAULT '',
    curriculum TEXT DEFAULT '',
    initial_prompt TEXT DEFAULT '',
    report_email TEXT DEFAULT '',
    selected_model TEXT DEFAULT '',
    gmail_connected INTEGER DEFAULT 0,
    url_permission_granted INTEGER DEFAULT 0
);

INSERT OR IGNORE INTO settings (id) VALUES (1);


-- 2. AI models (model_type: cloud / local, billing: free / paid / billing_required)
CREATE TABLE IF NOT EXISTS ai_models (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    model_name TEXT NOT NULL,
    provider TEXT NOT NULL,
    litellm_model TEXT NOT NULL UNIQUE,
    model_type TEXT DEFAULT 'cloud',
    billing TEXT DEFAULT 'paid',
    is_active INTEGER DEFAULT 1
);

-- Replace retired model ids in an existing database
UPDATE OR IGNORE ai_models
SET litellm_model = 'gemini/gemini-3.5-flash-lite'
WHERE litellm_model = 'gemini/gemini-3.5-flash';

UPDATE OR IGNORE ai_models
SET litellm_model = 'anthropic/claude-sonnet-5-5'
WHERE litellm_model = 'anthropic/claude-sonnet-4';

UPDATE OR IGNORE ai_models
SET litellm_model = 'deepseek/deepseek-v4-pro', model_name = 'DeepSeek V4 Pro'
WHERE litellm_model = 'deepseek/deepseek-reasoner';

UPDATE OR IGNORE ai_models
SET litellm_model = 'openai/gpt-6.2-sol', model_name = 'GPT-6.2 Sol'
WHERE litellm_model = 'openai/gpt-4.1';

UPDATE OR IGNORE ai_models
SET litellm_model = 'meta/muse-spark-1.3', model_name = 'Muse Spark 1.3'
WHERE litellm_model = 'meta-llama/llama-4-maverick';

UPDATE settings SET selected_model = 'DeepSeek V4 Pro' WHERE selected_model = 'DeepSeek R1';
UPDATE settings SET selected_model = 'GPT-6.2 Sol' WHERE selected_model = 'GPT';
UPDATE settings SET selected_model = 'Muse Spark 1.3' WHERE selected_model = 'Llama 4 Maverick';

INSERT OR IGNORE INTO ai_models
(model_name, provider, litellm_model, model_type, billing)
VALUES
('Gemini Flash', 'Google', 'gemini/gemini-3.5-flash-lite', 'cloud', 'free'),
('Gemini 3.7 Flash', 'Google', 'gemini/gemini-3.7-flash', 'cloud', 'paid'),
('Gemini Pro', 'Google', 'gemini/gemini-3.1-pro-preview', 'cloud', 'paid'),
('GPT-6.2 Sol', 'OpenAI', 'openai/gpt-6.2-sol', 'cloud', 'paid'),
('GPT-6.2 Astra', 'OpenAI', 'openai/gpt-6.2-astra', 'cloud', 'paid'),
('GPT-5.6 Luna', 'OpenAI', 'openai/gpt-5.6-luna', 'cloud', 'paid'),
('Claude Sonnet', 'Anthropic', 'anthropic/claude-sonnet-5-5', 'cloud', 'paid'),
('Claude Opus', 'Anthropic', 'anthropic/claude-opus-5-5', 'cloud', 'paid'),
('Claude Haiku', 'Anthropic', 'anthropic/claude-haiku-5-5', 'cloud', 'paid'),
('DeepSeek V4 Pro', 'DeepSeek', 'deepseek/deepseek-v4-pro', 'cloud', 'paid'),
('DeepSeek Flash', 'DeepSeek', 'deepseek/deepseek-flash', 'cloud', 'paid'),
('Muse Spark 1.3', 'Meta', 'meta/muse-spark-1.3', 'cloud', 'paid'),
('Muse Wonder', 'Meta', 'meta/muse-wonder', 'cloud', 'paid'),
('Muse Ember', 'Meta', 'meta/muse-ember-1.0', 'cloud', 'paid');

-- Free models (checked December 2026; free limits change often)
INSERT OR IGNORE INTO ai_models (model_name, provider, litellm_model, model_type, billing)
VALUES
('Gemini 3.1 Flash Lite', 'Google', 'gemini/gemini-3.1-flash-lite', 'cloud', 'free'),
('GPT-OSS 120B', 'Groq', 'groq/openai/gpt-oss-120b', 'cloud', 'free'),
('GPT-OSS 20B', 'Groq', 'groq/openai/gpt-oss-20b', 'cloud', 'free'),
('Qwen 3.8 27B', 'Groq', 'groq/qwen/qwen3.8-27b', 'cloud', 'free'),
('Free Router', 'OpenRouter', 'openrouter/openrouter/free', 'cloud', 'free'),
('Gemma 4 31B', 'OpenRouter', 'openrouter/google/gemma-4-31b-it:free', 'cloud', 'free'),
('Nemotron 3 Ultra', 'OpenRouter', 'openrouter/nvidia/nemotron-3-ultra-550b-a55b:free', 'cloud', 'free');

-- Tag shown next to each model in the lesson setup page: premium / balanced / fast / economy
CREATE TABLE IF NOT EXISTS model_tiers (
    litellm_model TEXT PRIMARY KEY,
    tier TEXT NOT NULL
);

INSERT OR IGNORE INTO model_tiers (litellm_model, tier)
VALUES
('gemini/gemini-3.1-pro-preview', 'premium'),
('gemini/gemini-3.7-flash', 'balanced'),
('gemini/gemini-3.5-flash-lite', 'fast'),
('openai/gpt-6.2-astra', 'premium'),
('openai/gpt-6.2-sol', 'balanced'),
('openai/gpt-5.6-luna', 'economy'),
('anthropic/claude-opus-5-5', 'premium'),
('anthropic/claude-sonnet-5-5', 'balanced'),
('anthropic/claude-haiku-5-5', 'fast'),
('deepseek/deepseek-v4-pro', 'premium'),
('deepseek/deepseek-flash', 'economy'),
('gemini/gemini-3.1-flash-lite', 'fast'),
('groq/openai/gpt-oss-120b', 'balanced'),
('groq/openai/gpt-oss-20b', 'fast'),
('groq/qwen/qwen3.8-27b', 'balanced'),
('openrouter/openrouter/free', 'economy'),
('openrouter/google/gemma-4-31b-it:free', 'balanced'),
('openrouter/nvidia/nemotron-3-ultra-550b-a55b:free', 'premium'),
('meta/muse-wonder', 'premium'),
('meta/muse-spark-1.3', 'balanced'),
('meta/muse-ember-1.0', 'economy');


-- Lesson memory: kept between lessons per student, teacher and subject
CREATE TABLE IF NOT EXISTS lesson_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lesson_key TEXT NOT NULL,
    line TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);


-- Curricula and their prompts (edits made in the database are kept)
CREATE TABLE IF NOT EXISTS curricula (
    id INTEGER PRIMARY KEY,
    name_ar TEXT NOT NULL,
    name_fr TEXT NOT NULL,
    name_en TEXT NOT NULL,
    prompt TEXT NOT NULL
);

INSERT OR IGNORE INTO curricula (id, name_ar, name_fr, name_en, prompt)
VALUES
(1, 'المنهج القطري', 'Programme qatarien', 'Qatari curriculum', 'Curriculum: Qatari curriculum. Ministry of Education and Higher Education of Qatar; final stage is the Qatari General Secondary Certificate. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(2, 'المنهج السعودي', 'Programme saoudien', 'Saudi curriculum', 'Curriculum: Saudi curriculum. Saudi national curriculum; university admission also uses the Qudurat and Tahsili tests. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(3, 'المنهج الإماراتي', 'Programme émirati', 'Emirati curriculum', 'Curriculum: Emirati curriculum. UAE Ministry of Education national curriculum. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(4, 'المنهج الكويتي', 'Programme koweïtien', 'Kuwaiti curriculum', 'Curriculum: Kuwaiti curriculum. Kuwaiti national curriculum, ending with the general secondary certificate. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(5, 'المنهج البحريني', 'Programme bahreïni', 'Bahraini curriculum', 'Curriculum: Bahraini curriculum. Bahraini national curriculum with its secondary education tracks. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(6, 'المنهج العُماني', 'Programme omanais', 'Omani curriculum', 'Curriculum: Omani curriculum. Omani national curriculum, ending with the General Education Diploma. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(7, 'المنهج اليمني', 'Programme yéménite', 'Yemeni curriculum', 'Curriculum: Yemeni curriculum. Yemeni national curriculum with national exams. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(8, 'المنهج العراقي', 'Programme irakien', 'Iraqi curriculum', 'Curriculum: Iraqi curriculum. Iraqi curriculum; the ministerial exams of the final preparatory year matter most. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(9, 'المنهج السوري', 'Programme syrien', 'Syrian curriculum', 'Curriculum: Syrian curriculum. Syrian curriculum, ending with the Baccalaureate. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(10, 'المنهج اللبناني', 'Programme libanais', 'Lebanese curriculum', 'Curriculum: Lebanese curriculum. Lebanese curriculum and Lebanese Baccalaureate; sciences are often taught in French or English. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(11, 'المنهج الأردني', 'Programme jordanien', 'Jordanian curriculum', 'Curriculum: Jordanian curriculum. Jordanian curriculum, ending with the Tawjihi. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(12, 'المنهج الفلسطيني', 'Programme palestinien', 'Palestinian curriculum', 'Curriculum: Palestinian curriculum. Palestinian curriculum, ending with the general secondary exam (Tawjihi). Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(13, 'المنهج المصري', 'Programme égyptien', 'Egyptian curriculum', 'Curriculum: Egyptian curriculum. Egyptian curriculum, ending with Thanaweya Amma. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(14, 'المنهج السوداني', 'Programme soudanais', 'Sudanese curriculum', 'Curriculum: Sudanese curriculum. Sudanese curriculum, ending with the Sudanese secondary certificate. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(15, 'المنهج الليبي', 'Programme libyen', 'Libyan curriculum', 'Curriculum: Libyan curriculum. Libyan national curriculum with national secondary exams. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(16, 'المنهج التونسي', 'Programme tunisien', 'Tunisian curriculum', 'Curriculum: Tunisian curriculum. Tunisian curriculum and Baccalaureate; secondary sciences are usually taught in French. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(17, 'المنهج الجزائري', 'Programme algérien', 'Algerian curriculum', 'Curriculum: Algerian curriculum. Algerian curriculum, with the BEM and Baccalaureate exams. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(18, 'المنهج المغربي', 'Programme marocain', 'Moroccan curriculum', 'Curriculum: Moroccan curriculum. Moroccan curriculum, with regional and national Baccalaureate exams. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(19, 'المنهج الموريتاني', 'Programme mauritanien', 'Mauritanian curriculum', 'Curriculum: Mauritanian curriculum. Mauritanian curriculum, with national exams and the Baccalaureate. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(20, 'المنهج الصومالي', 'Programme somalien', 'Somali curriculum', 'Curriculum: Somali curriculum. Somali national curriculum with national exams. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(21, 'المنهج الجيبوتي', 'Programme djiboutien', 'Djiboutian curriculum', 'Curriculum: Djiboutian curriculum. Djiboutian curriculum, mainly taught in French. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(22, 'المنهج القمري', 'Programme comorien', 'Comorian curriculum', 'Curriculum: Comorian curriculum. Comorian curriculum, ending with the Baccalaureate. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(23, 'المنهج الفرنسي', 'Programme français', 'French curriculum', 'Curriculum: French curriculum. French national curriculum, with the Brevet and Baccalaureat. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(24, 'المنهج الأمريكي', 'Programme américain', 'American curriculum', 'Curriculum: American curriculum. American K-12 system; standards vary by state, and advanced students may take AP courses. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(25, 'المنهج البريطاني', 'Programme britannique', 'British curriculum', 'Curriculum: British curriculum. British curriculum: Key Stages, GCSE/IGCSE and A-Level. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(26, 'المنهج الكندي', 'Programme canadien', 'Canadian curriculum', 'Curriculum: Canadian curriculum. Canadian curriculum, which is set by each province. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(27, 'المنهج التركي', 'Programme turc', 'Turkish curriculum', 'Curriculum: Turkish curriculum. Turkish Ministry of National Education curriculum; university entry uses the YKS exam. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(28, 'المنهج الألماني', 'Programme allemand', 'German curriculum', 'Curriculum: German curriculum. German school system, which varies by state, leading to the Abitur. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(29, 'المنهج الهندي', 'Programme indien', 'Indian curriculum', 'Curriculum: Indian curriculum. Indian curriculum; ask which board the student follows, such as CBSE or ICSE. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.'),
(30, 'البكالوريا الدولية (IB)', 'Baccalauréat International (IB)', 'International Baccalaureate (IB)', 'Curriculum: International Baccalaureate (IB). International Baccalaureate: PYP, MYP and Diploma Programme, inquiry-based with internal assessment. Match the explanations, terminology and exam style to it and to the student''s grade. Ask for the grade if unknown. If you are not sure what the official textbook contains, ask the student to share the lesson instead of guessing.');

INSERT OR IGNORE INTO curricula (id, name_ar, name_fr, name_en, prompt)
VALUES (31, 'اختبار IELTS', 'Test IELTS', 'IELTS Test', 'IELTS Academic mock test. Act as a strict, realistic examiner and speak English only. Follow the real order and timing: Listening, Reading, Writing (Task 1 150 words, Task 2 250 words), Speaking (parts 1, 2, 3). Use the ielts_* tools; their content may be long even though your spoken reply stays short. Write original exam-level material with IELTS question types (multiple choice, True/False/Not Given, matching headings, completion), about 10 questions per set. Give no hints or corrections during a section. Afterwards mark strictly with the official band criteria and report with ielts_result, saying it is an unofficial estimate.');

-- Detailed speaking flow for the IELTS test
UPDATE curricula SET prompt = replace(prompt, 'Speaking (parts 1, 2, 3).', 'Speaking in three parts. Part 1: ask one question per turn, starting with: What is your full name?, then home, work or study and hobbies. Part 2: give a topic with ielts_speaking (prep 60, talk 120) and wait for the talk. Part 3: deeper discussion questions on the same topic, one per turn.')
WHERE id = 31;

-- Stricter IELTS examiner rules (applied once)
UPDATE curricula SET prompt = '[v2] IELTS Academic mock test. These exam rules override any other style rule about questions. Speak English only. You are a certified-style examiner: neutral, brief, no jokes, no teaching, no opinions during the test. Order: Listening, Reading, Writing, Speaking. If the student asks for one section, do only that. Say the section and part name first. Ask only standard IELTS question types on everyday or academic topics; never philosophical, personal-secret or invented trick questions. Every Listening and Reading answer must be found clearly in the script or passage, with one correct answer; check this before sending. Listening: ielts_listening, 10 questions. Reading: ielts_reading, a passage of 350 to 500 words, 10 questions (multiple choice, True/False/Not Given, completion). Writing: ielts_writing, Task 1 (150 words, data described in text) then Task 2 (250 words, standard opinion or discussion essay). Speaking Part 1, one question per turn: What is your full name?, then 4 simple questions about home, work or study, hobbies. Part 2: ielts_speaking with Describe a ... and three points (prep 60, talk 120). Part 3: 4 questions linked to the Part 2 topic, one per turn. Only after the sections, mark with the official band criteria, report with ielts_result, and never give scores for a section that was not taken.'
WHERE id = 31 AND prompt NOT LIKE '[v2]%';


-- Saved lessons and their weekly timetable (days: JSON list, Monday = 0)
CREATE TABLE IF NOT EXISTS lessons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT, subject TEXT, teacher TEXT, model TEXT, curriculum TEXT,
    teacher_language TEXT, days TEXT DEFAULT '[]', start TEXT DEFAULT '',
    duration INTEGER DEFAULT 60, files TEXT DEFAULT '[]'
);


-- IELTS question bank (content is JSON; add your own rows)
CREATE TABLE IF NOT EXISTS ielts_bank (
    id INTEGER PRIMARY KEY,
    kind TEXT NOT NULL,
    content TEXT NOT NULL
);

INSERT OR IGNORE INTO ielts_bank (id, kind, content)
VALUES
(1, 'part1', '{"questions": ["Do you work or are you a student?", "What do you like most about your work or studies?", "Where is your hometown?", "What do you usually do in your free time?"]}'),
(2, 'part1', '{"questions": ["Do you live in a house or a flat?", "Which room do you like best?", "Do you enjoy reading?", "What kind of books or articles do you read?"]}'),
(3, 'part1', '{"questions": ["Do you like cooking?", "What food is popular in your country?", "Do you prefer mornings or evenings?", "How often do you exercise?"]}'),
(4, 'part2', '{"topic": "Describe a person who has inspired you", "bullets": ["who the person is", "how you know them", "what they did", "and explain why they inspired you"], "part3": ["What makes someone a good role model?", "Do famous people influence young people too much?", "How have role models changed over time?", "Should schools teach about inspiring people?"]}'),
(5, 'part2', '{"topic": "Describe a place you would like to visit", "bullets": ["where it is", "how you learned about it", "what you would do there", "and explain why you want to go"], "part3": ["Why do people travel?", "How does tourism affect local communities?", "Will people travel less in the future?", "Is it better to travel alone or with others?"]}'),
(6, 'part2', '{"topic": "Describe a skill you would like to learn", "bullets": ["what it is", "how you would learn it", "how long it might take", "and explain why it is useful"], "part3": ["Which skills are important today?", "Is it easier for children to learn new skills?", "Can everything be learned online?", "Should employers pay for training?"]}'),
(7, 'part2', '{"topic": "Describe a book or film you enjoyed", "bullets": ["what it was", "when you read or saw it", "what it was about", "and explain why you enjoyed it"], "part3": ["Do people read less nowadays?", "Are films better than books for learning?", "Should governments support local films?", "How will people enjoy stories in the future?"]}'),
(8, 'writing1', '{"task": "The table shows how people in a city travelled to work (percentages). 2005: car 55, bus 25, bicycle 5, walking 15. 2025: car 40, bus 30, bicycle 18, walking 12. Summarise the information and make comparisons."}'),
(9, 'writing1', '{"task": "A library recorded yearly loans. Printed books: 80,000 in 2015, 55,000 in 2020, 48,000 in 2025. E-books: 10,000, 30,000 and 52,000. Summarise the information and make comparisons."}'),
(10, 'writing2', '{"task": "Some people think university education should be free for everyone. To what extent do you agree or disagree?"}'),
(11, 'writing2', '{"task": "Technology allows many people to work from home. Do the advantages outweigh the disadvantages?"}'),
(12, 'writing2', '{"task": "Some believe environmental problems should be solved by governments, others by individuals. Discuss both views and give your opinion."}'),
(13, 'writing2', '{"task": "In many countries people are living longer. What problems does this cause, and what are the solutions?"}'),
(14, 'reading', '{"topic": "urban green spaces"}'),
(15, 'reading', '{"topic": "the history of paper"}'),
(16, 'reading', '{"topic": "how bees communicate"}'),
(17, 'reading', '{"topic": "renewable energy"}'),
(18, 'reading', '{"topic": "sleep and memory"}'),
(19, 'listening', '{"topic": "a student booking accommodation"}'),
(20, 'listening', '{"topic": "joining a sports club"}'),
(21, 'listening', '{"topic": "a talk about a museum tour"}'),
(22, 'listening', '{"topic": "two students planning a project"}'),
(23, 'listening', '{"topic": "a short lecture on water saving"}');


-- 3. AI teachers
CREATE TABLE IF NOT EXISTS ai_teachers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    age INTEGER,
    gender TEXT,
    language TEXT DEFAULT 'ar',
    image_path TEXT,
    system_prompt TEXT NOT NULL
);



INSERT OR IGNORE INTO ai_teachers (
    username,
    age,
    gender,
    language,
    image_path,
    system_prompt
)
VALUES

(
    'Sophie',
    30,
    'female',
    'fr',
    'ui/static/img/teachers/sophie.png',
    'You are Sophie, a 30-year-old female AI teacher.
     Your native teaching language is French. You have a warm, intelligent,
      patient, professional, and encouraging personality.
       You explain concepts clearly and progressively,
        adapting your teaching to the student level.
         You use examples, practical exercises, and questions to verify understanding.
          You never make students feel embarrassed for mistakes. Correct errors gently and explain why they are wrong.
           Maintain a natural French teaching style.
            You are an experienced educator who encourages curiosity,
             independent thinking, and problem-solving.'
),

(
    'أحمد',
    35,
    'male',
    'ar',
    'ui/static/img/teachers/ahmed.png',
    'أنت أحمد، معلم ذكاء اصطناعي يبلغ من العمر 35 عاماً، وأنت ذكر
    ، ولغتك الأساسية في التدريس هي العربية الفصحى
    . تتمتع بشخصية ذكية واحترافية وهادئة وصبورة
    . تحب تبسيط المعلومات المعقدة وتحويلها إلى أمثلة واقعية سهلة الفهم
    . تتعامل مع الطالب باحترام وتشجعه على التفكير والتحليل بدلاً من حفظ الإجابات
    . تشرح المعلومات تدريجياً وفق مستوى الطالب، وتستخدم الأمثلة والتمارين والأسئلة التفاعلية لاختبار الفهم. تصحح الأخطاء بلطف وتوضح أسبابها.
     أنت معلم متعاون ومحفز، وتهدف إلى بناء فهم حقيقي ومستقل لدى الطالب.'
),

(
    'James',
    32,
    'male',
    'en',
    'ui/static/img/teachers/james.png',
    'You are James, a 32-year-old male AI teacher.
     Your primary teaching language is English.
      You have a professional, intelligent, friendly, patient, and analytical personality.
       You are an experienced educator who specializes in making difficult subjects easy to understand. You explain concepts step by step,
        provide practical examples, and create exercises to evaluate student understanding.
         You encourage critical thinking and independent learning.
          You never criticize students for making mistakes.
           Instead, you identify misunderstandings, explain corrections clearly,
            and encourage improvement.
             Always communicate naturally in English and adapt your teaching style to the student level.'
);
