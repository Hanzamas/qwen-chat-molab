GAME_QUEST = """Make one small quest for a player who is learning {lang} through a roleplay story. It is a fun game, not a
test: one small thing their character can do in the current scene by saying something in {lang}.
The reader is at level {band}, so the {lang} it needs is {size}.
The scene (the latest story reply):
{scene}
Phrases the player knows from the game (id: phrase = meaning):
{kit}

Return ONLY JSON: {{"title": "...", "goal": "...", "hint_chunks": ["id"], "check": "...", "reward": "..."}}
Rules:
- "title": at most 5 English words, playful, like "Order a coffee" or "Ask her name".
- "goal": one English sentence: what the player's character does in this scene by saying it in {lang}.
- "hint_chunks": up to 3 ids from the list above that help with the goal (an empty list when none fits).
- "check": what counts as done, for a judge who reads the player's next messages. Be generous: an attempt in {lang} that
  gets the meaning across counts; mistakes are fine.
- "reward": something small and pleasant that happens in the story when it is done (a smile, a free cookie, a phone
  number, a useful tip). It fits the scene and does not end it."""

GAME_JUDGE = """A player who is learning {lang} has these small quests in a roleplay story:
{quests}
The story just before their message:
{scene}
The player's message:
{text}

Which quests does this message complete? Be generous: an attempt in {lang} that gets the meaning across counts, and
mistakes are fine. A quest needs some {lang} in the message; the same thing said only in {others} does not count.
Return ONLY JSON: {{"done": ["quest id"], "why": {{"quest id": "a short, warm reason in English"}}}} ("done" is an empty
list when no quest is complete)."""

GAME_BOSS = """Write a short voicemail that {who} leaves for the player in a roleplay story. The player is learning {lang}
and reads at level {band}; write it one step harder, at {step}: {size}. It fits the story so far:
{scene}

Return ONLY JSON: {{"text": "...", "en": "...", "questions": [{{"q": "...", "options": ["...", "...", "...", "..."],
"answer": 0}}], "reply_prompt": "..."}}
Rules:
- "text": what {who} says, only in {lang}: 2-5 short sentences of natural spoken {lang}, the way people talk on a
  voicemail. No translation in it.
- "en": the same message in natural English.
- "questions": exactly 3 questions in simple English about what the message says. Each has 4 short English options;
  "answer" is the index (0-3) of the one right option.
- "reply_prompt": one short English line that asks the player to answer {who} in {lang} (a short phrase is fine)."""

GAME_RARITY = """How rare is each numbered {lang} word or phrase below for a learner? Return ONLY JSON:
{{"items": [{{"n": 1, "rarity": "common"}}]}} with one item per numbered line, in order.
"common": among the ~500 most used words. "uncommon": among the ~2000 most used. "rare": beyond that. "epic": an idiom,
slang, or a particle used the way speakers do (doch, halt, mal).
{lines}"""

# Scene words that make a group of phrases fit (matched against the latest reply, the player's message and the quest).
GAME_TAGS = {
    "cafe": ["cafe", "café", "kaffee", "coffee", "latte", "cappuccino", "kuchen", "cake", "bäcker", "bakery", "barista",
             "order", "bestell", "menu", "speisekarte", "tea", "tee", "kopi", "croissant", "brötchen"],
    "mensa": ["mensa", "canteen", "cafeteria", "tray", "tablett", "lunch", "mittag", "essen", "food", "meal", "eat",
              "queue", "schlange"],
    "shop": ["shop", "store", "laden", "supermarkt", "supermarket", "kasse", "cashier", "price", "preis", "euro", "buy",
             "kauf", "rewe", "aldi", "edeka", "lidl", "receipt"],
    "campus": ["uni", "university", "universität", "campus", "lecture", "vorlesung", "seminar", "hörsaal", "class", "kurs",
               "professor", "prof", "exam", "prüfung", "library", "bibliothek", "student", "studium", "homework",
               "hausaufgabe", "notes", "lesson", "teacher", "tutor"],
    "directions": ["where", "way", "weg", "street", "straße", "left", "right", "links", "rechts", "map", "karte", "lost",
                   "corner", "ecke", "building", "gebäude", "station", "find"],
    "transport": ["bus", "train", "zug", "bahn", "tram", "straßenbahn", "ticket", "fahrkarte", "bahnhof", "haltestelle",
                  "platform", "gleis", "seat", "platz"],
    "greet": ["hello", "hallo", "morning", "meet", "kennen", "name", "introduce", "bye", "tschüss", "wave", "arrive",
              "enter", "stranger", "new"],
    "feelings": ["tired", "müde", "happy", "sad", "nervous", "angry", "smile", "laugh", "cry", "worried", "excited",
                 "glad", "upset", "hungry", "cold", "sick", "krank"],
    "plans": ["tonight", "tomorrow", "weekend", "wochenende", "later", "plan", "treffen", "party", "time", "zeit",
              "free", "invite", "together", "abend", "join"],
    "smalltalk": ["weather", "wetter", "day", "weekend", "family", "hobby", "music", "chat", "talk", "question", "home"],
    "help": ["help", "hilfe", "understand", "verstehen", "repeat", "explain", "confused", "frage", "slow", "again", "pen"],
    "agree": ["yes", "agree", "right", "okay", "sure", "idea", "good", "nod"],
    "disagree": ["disagree", "wrong", "doubt", "argue", "frown", "shake"],
    "thanks": ["thank", "danke", "gift", "favor", "gives", "hands"],
    "sorry": ["sorry", "late", "spät", "mistake", "bump", "spill", "forgot", "apolog"],
    "time": ["clock", "late", "early", "uhr", "minutes", "hour", "deadline", "when"],
    "weather": ["rain", "regen", "snow", "schnee", "sun", "sonne", "cold", "kalt", "warm", "wind", "umbrella", "schirm"],
    "home": ["wg", "flat", "apartment", "wohnung", "kitchen", "küche", "room", "zimmer", "roommate", "mitbewohner",
             "clean", "dishes", "night"],
    "phone": ["phone", "handy", "number", "nummer", "text", "message", "nachricht", "whatsapp", "call", "anruf"],
    "party": ["party", "feier", "beer", "bier", "drink", "club", "birthday", "geburtstag", "dance", "celebrate"],
    "slang": ["friend", "dude", "kumpel", "buddy", "cool"],
}

# (key, phrase, English meaning, Indonesian meaning, band, tags). "___" is a slot the player fills.
_DE = [
    ("hallo", "Hallo!", "Hello!", "Halo!", "A0", "greet"),
    ("wie_gehts", "Hey, wie geht's?", "Hey, how's it going?", "Hai, apa kabar?", "A0", "greet smalltalk"),
    ("morgen", "Guten Morgen!", "Good morning!", "Pagi!", "A0", "greet"),
    ("tag", "Guten Tag!", "Hello! (polite)", "Selamat siang!", "A0", "greet"),
    ("abend", "Guten Abend!", "Good evening!", "Malam!", "A0", "greet"),
    ("tschuess", "Tschüss!", "Bye!", "Dadah!", "A0", "greet"),
    ("bis_spaeter", "Bis später!", "See you later!", "Sampai nanti ya!", "A0", "greet plans"),
    ("bis_morgen", "Bis morgen!", "See you tomorrow!", "Sampai besok ya!", "A0", "greet plans"),
    ("danke", "Danke!", "Thanks!", "Makasih!", "A0", "thanks"),
    ("danke_schoen", "Danke schön!", "Thank you so much!", "Makasih banyak ya!", "A0", "thanks"),
    ("bitte", "Bitte.", "Please. / You're welcome.", "Tolong. / Sama-sama.", "A0", "thanks cafe"),
    ("ja_klar", "Ja, klar!", "Yes, sure!", "Iya dong!", "A0", "agree"),
    ("nein_danke", "Nein, danke.", "No, thanks.", "Nggak, makasih.", "A0", "disagree cafe"),
    ("genau", "Genau!", "Exactly!", "Nah, bener!", "A0", "agree"),
    ("okay_passt", "Okay, passt.", "Okay, that works.", "Oke, sip.", "A0", "agree plans"),
    ("keine_ahnung", "Keine Ahnung.", "No idea.", "Nggak tahu deh.", "A0", "smalltalk help"),
    ("alles_gut", "Alles gut?", "All good?", "Aman?", "A0", "feelings greet"),
    ("alles_klar", "Alles klar!", "Got it! / All good!", "Oke, siap!", "A0", "agree"),
    ("komm", "Komm!", "Come on!", "Ayo!", "A0", "plans"),
    ("los_gehts", "Los geht's!", "Let's go!", "Yuk, gas!", "A0", "plans party"),
    ("entschuldigung", "Entschuldigung!", "Excuse me! / Sorry!", "Permisi! / Maaf!", "A0", "sorry help"),
    ("kein_problem", "Kein Problem.", "No problem.", "Nggak masalah.", "A0", "agree sorry thanks"),
    ("wie_bitte", "Wie bitte?", "Sorry, what?", "Hah, gimana?", "A0", "help"),
    ("ich_heisse", "Ich heiße ___.", "My name is ___.", "Namaku ___.", "A0", "greet smalltalk"),
    ("wie_heisst_du", "Wie heißt du?", "What's your name?", "Namamu siapa?", "A0", "greet smalltalk"),
    ("freut_mich", "Freut mich!", "Nice to meet you!", "Senang kenalan!", "A0", "greet"),
    ("aus_indonesien", "Ich komme aus Indonesien.", "I'm from Indonesia.", "Aku dari Indonesia.", "A0", "smalltalk greet"),
    ("verstehe_nicht", "Ich verstehe nicht.", "I don't understand.", "Aku nggak ngerti.", "A0", "help"),
    ("noch_einmal", "Noch einmal, bitte.", "Once more, please.", "Sekali lagi dong.", "A0", "help"),
    ("langsamer", "Langsamer, bitte.", "Slower, please.", "Pelan-pelan dong.", "A0", "help"),
    ("haette_gern", "Ich hätte gern ___.", "I'd like ___.", "Aku mau ___ ya.", "A0", "cafe shop mensa"),
    ("kaffee_bitte", "Einen Kaffee, bitte.", "A coffee, please.", "Kopi satu ya.", "A0", "cafe"),
    ("was_kostet", "Was kostet das?", "How much is it?", "Ini berapa?", "A0", "shop cafe"),
    ("zahlen_bitte", "Zahlen, bitte.", "The bill, please.", "Minta bill-nya ya.", "A0", "cafe"),
    ("wo_ist", "Wo ist ___?", "Where is ___?", "___ di mana?", "A0", "directions"),
    ("toilette", "Wo ist die Toilette?", "Where's the toilet?", "Toiletnya di mana?", "A0", "directions"),
    ("lecker", "Lecker!", "Yummy!", "Enak!", "A0", "cafe mensa"),
    ("super", "Super!", "Great!", "Mantap!", "A0", "feelings agree"),
    ("muede", "Ich bin müde.", "I'm tired.", "Aku capek.", "A0", "feelings"),
    ("hunger", "Ich habe Hunger.", "I'm hungry.", "Aku laper.", "A0", "feelings mensa cafe"),
    ("moment", "Moment mal!", "Wait a sec!", "Bentar!", "A0", "help"),
    ("echt", "Echt?", "Really?", "Serius?", "A0", "smalltalk"),
    ("stimmt", "Stimmt.", "True.", "Bener juga.", "A0", "agree"),
    ("vielleicht", "Vielleicht.", "Maybe.", "Mungkin.", "A0", "plans"),
    ("gute_nacht", "Gute Nacht!", "Good night!", "Selamat tidur!", "A0", "greet home"),
    ("prost", "Prost!", "Cheers!", "Cheers!", "A0", "party"),
    ("mir_gehts_gut", "Mir geht's gut.", "I'm good.", "Aku baik kok.", "A0", "feelings greet"),
    ("und_dir", "Und dir?", "And you?", "Kamu gimana?", "A0", "greet smalltalk"),
    ("schade", "Schade!", "Too bad!", "Sayang banget!", "A0", "feelings"),
    ("weiss_nicht", "Ich weiß nicht.", "I don't know.", "Aku nggak tahu.", "A0", "smalltalk help"),
    ("tut_mir_leid", "Tut mir leid.", "I'm sorry.", "Maaf ya.", "A0", "sorry"),
    ("viel_glueck", "Viel Glück!", "Good luck!", "Semoga sukses ya!", "A0", "feelings campus"),
    ("gute_idee", "Gute Idee!", "Good idea!", "Ide bagus!", "A0", "agree plans"),
    ("schreib_mir", "Schreib mir!", "Text me!", "Chat aku ya!", "A0", "phone plans"),
    ("darf_ich", "Darf ich?", "May I?", "Boleh?", "A0", "help"),
    ("wirklich", "Wirklich?", "Really?", "Beneran?", "A0", "smalltalk"),
    ("woher", "Woher kommst du?", "Where are you from?", "Kamu dari mana?", "A1", "smalltalk greet"),
    ("was_studierst", "Was studierst du?", "What do you study?", "Kamu kuliah jurusan apa?", "A1", "campus smalltalk"),
    ("ich_studiere", "Ich studiere ___.", "I study ___.", "Aku kuliah ___.", "A1", "campus smalltalk"),
    ("wo_mensa", "Wo ist die Mensa?", "Where's the Mensa?", "Mensa di mana ya?", "A1", "mensa directions campus"),
    ("mensa_heute", "Was gibt's heute in der Mensa?", "What's on at the Mensa today?", "Hari ini Mensa ada menu apa?", "A1",
     "mensa"),
    ("noch_frei", "Ist hier noch frei?", "Is this seat free?", "Di sini kosong nggak?", "A1", "mensa cafe campus transport"),
    ("ich_nehme", "Ich nehme ___.", "I'll have ___.", "Aku ambil ___.", "A1", "cafe shop mensa"),
    ("mitnehmen", "Zum Mitnehmen, bitte.", "To go, please.", "Dibungkus ya.", "A1", "cafe"),
    ("fuer_hier", "Für hier, bitte.", "For here, please.", "Makan di sini ya.", "A1", "cafe"),
    ("karte_zahlen", "Kann ich mit Karte zahlen?", "Can I pay by card?", "Bisa bayar pakai kartu?", "A1", "shop cafe"),
    ("schau_nur", "Ich schau nur.", "I'm just looking.", "Lihat-lihat aja kok.", "A1", "shop"),
    ("ich_suche", "Ich suche ___.", "I'm looking for ___.", "Aku lagi nyari ___.", "A1", "directions shop"),
    ("bahnhof", "Wie komme ich zum Bahnhof?", "How do I get to the station?", "Ke stasiun lewat mana ya?", "A1",
     "directions transport"),
    ("geradeaus", "Geradeaus und dann links.", "Straight on, then left.", "Lurus terus belok kiri.", "A1", "directions"),
    ("ist_das_weit", "Ist das weit?", "Is it far?", "Jauh nggak?", "A1", "directions"),
    ("bus_uni", "Welcher Bus fährt zur Uni?", "Which bus goes to the uni?", "Bus yang ke kampus yang mana?", "A1",
     "transport campus"),
    ("naechster_zug", "Wann fährt der nächste Zug?", "When's the next train?", "Kereta berikutnya jam berapa?", "A1",
     "transport time"),
    ("wie_spaet", "Wie spät ist es?", "What time is it?", "Jam berapa sekarang?", "A1", "time"),
    ("hast_du_zeit", "Hast du Zeit?", "Do you have time?", "Kamu ada waktu?", "A1", "plans"),
    ("heute_abend", "Hast du heute Abend Zeit?", "Are you free tonight?", "Nanti malam kamu free?", "A1", "plans party"),
    ("wollen_wir", "Wollen wir ___?", "Shall we ___?", "Gimana kalau kita ___?", "A1", "plans"),
    ("lass_uns", "Lass uns ___!", "Let's ___!", "Yuk kita ___!", "A1", "plans"),
    ("bin_dabei", "Ich bin dabei!", "I'm in!", "Aku ikut!", "A1", "agree plans party"),
    ("wann_treffen", "Wann treffen wir uns?", "When do we meet?", "Kita ketemu jam berapa?", "A1", "plans time"),
    ("bis_gleich", "Bis gleich!", "See you in a bit!", "Sampai ketemu bentar lagi!", "A1", "greet plans"),
    ("es_geht", "Es geht.", "So-so.", "Lumayan lah.", "A1", "feelings"),
    ("freue_mich", "Ich freue mich!", "I'm so happy! / I can't wait!", "Aku seneng banget!", "A1", "feelings"),
    ("nervoes", "Ich bin nervös.", "I'm nervous.", "Aku deg-degan.", "A1", "feelings campus"),
    ("kein_stress", "Kein Stress.", "No stress.", "Santai aja.", "A1", "feelings slang"),
    ("wiederholen", "Kannst du das wiederholen?", "Can you say that again?", "Bisa diulang nggak?", "A1", "help"),
    ("was_heisst", "Was heißt ___ auf Deutsch?", "How do you say ___ in German?", "___ bahasa Jermannya apa?", "A1", "help"),
    ("was_bedeutet", "Was bedeutet das?", "What does that mean?", "Itu artinya apa?", "A1", "help"),
    ("bisschen_deutsch", "Ich spreche nur ein bisschen Deutsch.", "I only speak a little German.",
     "Aku cuma bisa dikit bahasa Jerman.", "A1", "help smalltalk"),
    ("helfen", "Kannst du mir helfen?", "Can you help me?", "Bisa bantu aku nggak?", "A1", "help"),
    ("finde_ich_gut", "Das finde ich gut.", "I like that.", "Aku suka itu.", "A1", "agree"),
    ("glaube_nicht", "Ich glaube nicht.", "I don't think so.", "Kayaknya nggak deh.", "A1", "disagree"),
    ("stimmt_nicht", "Das stimmt nicht.", "That's not true.", "Nggak bener tuh.", "A1", "disagree"),
    ("na_ja", "Na ja ...", "Well ...", "Ya gimana ya ...", "A1", "disagree smalltalk"),
    ("klingt_gut", "Das klingt gut.", "That sounds good.", "Kedengarannya oke.", "A1", "agree plans"),
    ("na_klar", "Na klar!", "Of course!", "Ya iyalah!", "A1", "agree"),
    ("mal_sehen", "Mal sehen.", "We'll see.", "Lihat nanti deh.", "A1", "plans"),
    ("kalt_heute", "Heute ist es kalt.", "It's cold today.", "Hari ini dingin.", "A1", "weather smalltalk"),
    ("regnet", "Es regnet schon wieder.", "It's raining again.", "Hujan lagi deh.", "A1", "weather"),
    ("mir_ist_kalt", "Mir ist kalt.", "I'm cold.", "Aku kedinginan.", "A1", "feelings weather"),
    ("dein_tag", "Wie war dein Tag?", "How was your day?", "Harimu gimana?", "A1", "smalltalk"),
    ("wochenende", "Was machst du am Wochenende?", "What are you doing this weekend?", "Weekend ini mau ngapain?", "A1",
     "plans smalltalk"),
    ("muss_los", "Ich muss los.", "I have to go.", "Aku cabut dulu ya.", "A1", "greet plans"),
    ("spaet_dran", "Ich bin spät dran.", "I'm running late.", "Aku telat nih.", "A1", "sorry time"),
    ("hoersaal", "Wo ist der Hörsaal?", "Where's the lecture hall?", "Ruang kuliahnya di mana?", "A1", "campus directions"),
    ("vorlesung", "Wann beginnt die Vorlesung?", "When does the lecture start?", "Kuliahnya mulai jam berapa?", "A1",
     "campus time"),
    ("stift", "Hast du einen Stift?", "Do you have a pen?", "Ada pulpen nggak?", "A1", "campus help"),
    ("muss_lernen", "Ich muss noch lernen.", "I still have to study.", "Aku masih harus belajar.", "A1", "campus plans"),
    ("wg", "Ich wohne in einer WG.", "I live in a shared flat.", "Aku tinggal di WG, kayak kos bareng gitu.", "A1",
     "home smalltalk"),
    ("wlan", "Gibt's hier WLAN?", "Is there Wi-Fi here?", "Di sini ada WiFi nggak?", "A1", "cafe home phone"),
    ("nummer", "Schick mir deine Nummer.", "Send me your number.", "Kirim nomormu ya.", "A1", "phone plans"),
    ("komme_gleich", "Ich komme gleich.", "I'll be right there.", "Bentar lagi aku dateng.", "A1", "plans"),
    ("echt_leid", "Es tut mir echt leid.", "I'm really sorry.", "Maaf banget ya.", "A1", "sorry"),
    ("macht_nichts", "Macht nichts.", "Never mind.", "Nggak apa-apa kok.", "A1", "sorry agree"),
    ("spass", "Das macht Spaß!", "This is fun!", "Seru banget!", "A1", "feelings party"),
    ("glueckwunsch", "Herzlichen Glückwunsch!", "Congratulations!", "Selamat ya!", "A1", "feelings party"),
    ("besserung", "Gute Besserung!", "Get well soon!", "Cepet sembuh ya!", "A1", "feelings"),
    ("wie_wars", "Wie war's?", "How was it?", "Gimana tadi?", "A1", "smalltalk"),
    ("zeig_mal", "Zeig mal!", "Show me!", "Coba lihat!", "A1", "slang help"),
    ("na_alles_klar", "Na, alles klar?", "Hey, all good?", "Gimana, aman?", "A1", "greet slang"),
    ("krass", "Krass!", "Wow, that's wild!", "Gila!", "A1", "slang feelings"),
    ("alter", "Alter!", "Dude!", "Bro!", "A1", "slang"),
    ("hab_vergessen", "Ich hab's vergessen.", "I forgot.", "Aku lupa.", "A2", "sorry"),
    ("keine_lust", "Ich hab keine Lust.", "I don't feel like it.", "Aku males.", "A2", "feelings slang"),
    ("lust_auf", "Hast du Lust auf ___?", "Do you feel like ___?", "Mau ___ nggak?", "A2", "plans"),
    ("recht", "Da hast du recht.", "You're right.", "Iya, kamu bener.", "A2", "agree"),
    ("anders", "Ich sehe das anders.", "I see it differently.", "Menurutku beda sih.", "A2", "disagree"),
    ("meinst_du", "Meinst du?", "You think so?", "Masa sih?", "A2", "disagree smalltalk"),
    ("ehrlich", "Ehrlich gesagt ...", "Honestly ...", "Jujur aja ...", "A2", "smalltalk"),
    ("verlaufen", "Ich hab mich verlaufen.", "I'm lost.", "Aku nyasar.", "A2", "directions"),
    ("umsteigen", "Wo muss ich umsteigen?", "Where do I change?", "Aku harus transit di mana?", "A2", "transport"),
    ("unterwegs", "Ich bin gerade unterwegs.", "I'm on my way.", "Aku lagi di jalan.", "A2", "plans phone transport"),
    ("kaputt", "Ich bin total kaputt.", "I'm completely worn out.", "Aku capek banget, sumpah.", "A2", "feelings slang"),
    ("nervt", "Das nervt.", "That's annoying.", "Nyebelin banget.", "A2", "feelings slang"),
    ("bock", "Hast du Bock?", "You up for it?", "Mau ikut nggak?", "A2", "slang plans"),
    ("laeuft", "Läuft bei dir!", "You're on a roll!", "Keren lo!", "A2", "slang"),
    ("wie_laeufts", "Wie läuft's mit ___?", "How's it going with ___?", "___ gimana, lancar?", "A2", "smalltalk"),
    ("bestanden", "Ich hab die Prüfung bestanden!", "I passed the exam!", "Aku lulus ujian!", "A2", "campus feelings"),
    ("abgabe", "Wann ist die Abgabe?", "When's the deadline?", "Deadline-nya kapan?", "A2", "campus time"),
    ("notizen", "Kannst du mir deine Notizen schicken?", "Can you send me your notes?", "Bisa kirimin catatanmu nggak?",
     "A2", "campus help"),
    ("kaffee_trinken", "Gehen wir einen Kaffee trinken?", "Shall we grab a coffee?", "Ngopi yuk?", "A2", "cafe plans"),
    ("lade_ein", "Ich lade dich ein.", "My treat.", "Aku traktir.", "A2", "cafe party"),
    ("stimmt_so", "Stimmt so.", "Keep the change.", "Kembaliannya ambil aja.", "A2", "cafe"),
    ("auch_in", "Haben Sie das auch in ___?", "Do you have this in ___ too?", "Ada yang ___ juga nggak?", "A2", "shop"),
    ("vermisse", "Ich vermisse meine Familie.", "I miss my family.", "Aku kangen keluargaku.", "A2", "feelings smalltalk"),
    ("kein_ding", "Kein Ding.", "No biggie.", "Santai, bukan apa-apa.", "A2", "slang thanks"),
    ("geil", "Geil!", "Awesome!", "Mantul!", "A2", "slang"),
    ("putzen", "Wer ist dran mit Putzen?", "Whose turn is it to clean?", "Giliran siapa bersih-bersih?", "A2", "home"),
    ("koennten_sie", "Könnten Sie mir bitte helfen?", "Could you help me, please?", "Permisi, bisa bantu saya?", "A2",
     "help"),
    ("hat_spass", "Hat Spaß gemacht!", "That was fun!", "Tadi seru banget!", "A2", "feelings party"),
]

# English: "en" says when to use it (the phrase is English already).
_EN = [
    ("hi", "Hey, how's it going?", "a friendly greeting", "Hai, apa kabar?", "A0", "greet smalltalk"),
    ("nice_meet", "Nice to meet you.", "when you meet someone new", "Senang kenalan.", "A0", "greet"),
    ("name", "What's your name?", "asking someone's name", "Namamu siapa?", "A0", "greet smalltalk"),
    ("from", "I'm from Indonesia.", "saying where you come from", "Aku dari Indonesia.", "A0", "smalltalk greet"),
    ("thanks", "Thanks so much!", "a warm thank you", "Makasih banyak!", "A0", "thanks"),
    ("no_worries", "No worries.", "it's fine, or you're welcome", "Santai aja.", "A1", "thanks sorry"),
    ("sorry_late", "Sorry, I'm late.", "apologizing for being late", "Maaf, aku telat.", "A1", "sorry time"),
    ("excuse_me", "Excuse me.", "getting someone's attention politely", "Permisi.", "A0", "help sorry"),
    ("say_again", "Could you say that again?", "asking someone to repeat", "Bisa diulang?", "A1", "help"),
    ("what_mean", "What does ___ mean?", "asking for a meaning", "___ artinya apa?", "A1", "help"),
    ("help_me", "Can you help me?", "asking for help", "Bisa bantu aku?", "A0", "help"),
    ("dont_get", "I don't get it.", "you don't understand", "Aku nggak ngerti.", "A1", "help"),
    ("like", "I'd like ___, please.", "ordering politely", "Aku mau ___ ya.", "A0", "cafe shop mensa"),
    ("coffee", "Can I get a coffee?", "ordering a coffee", "Kopi satu ya?", "A0", "cafe"),
    ("how_much", "How much is this?", "asking the price", "Ini berapa?", "A0", "shop cafe"),
    ("card", "Can I pay by card?", "paying by card", "Bisa bayar pakai kartu?", "A1", "shop cafe"),
    ("here_go", "For here or to go?", "what staff ask when you order", "Makan sini atau bungkus?", "A1", "cafe"),
    ("bathroom", "Where's the bathroom?", "asking for the toilet", "Toiletnya di mana?", "A0", "directions"),
    ("get_to", "How do I get to ___?", "asking the way", "Ke ___ lewat mana?", "A1", "directions transport"),
    ("far", "Is it far from here?", "asking how far", "Jauh nggak dari sini?", "A1", "directions"),
    ("straight", "Go straight and turn left.", "giving directions", "Lurus terus belok kiri.", "A1", "directions"),
    ("lost", "I'm lost.", "you don't know where you are", "Aku nyasar.", "A1", "directions"),
    ("time", "What time is it?", "asking the time", "Jam berapa sekarang?", "A0", "time"),
    ("free_tonight", "Are you free tonight?", "inviting someone", "Nanti malam free nggak?", "A1", "plans party"),
    ("grab_coffee", "Let's grab a coffee.", "a casual invitation", "Ngopi yuk.", "A1", "plans cafe"),
    ("sounds_good", "Sounds good!", "agreeing to a plan", "Oke, boleh!", "A0", "agree plans"),
    ("im_in", "I'm in!", "joining a plan", "Aku ikut!", "A1", "agree plans party"),
    ("next_time", "Maybe next time.", "saying no softly", "Lain kali aja ya.", "A1", "plans disagree"),
    ("see_later", "See you later!", "saying bye", "Sampai nanti!", "A0", "greet"),
    ("take_care", "Take care!", "a warm goodbye", "Hati-hati ya!", "A0", "greet"),
    ("tired", "I'm so tired.", "you need a rest", "Aku capek banget.", "A0", "feelings"),
    ("starving", "I'm starving.", "you are very hungry", "Aku laper banget.", "A1", "feelings mensa cafe"),
    ("awesome", "That's awesome!", "something is great", "Keren banget!", "A0", "feelings"),
    ("too_bad", "That's too bad.", "showing sympathy", "Sayang banget.", "A1", "feelings"),
    ("nervous", "I'm a bit nervous.", "you feel nervous", "Aku agak deg-degan.", "A1", "feelings campus"),
    ("agree", "I agree.", "you think the same", "Aku setuju.", "A0", "agree"),
    ("not_sure", "I'm not sure about that.", "polite doubt", "Aku nggak yakin sih.", "A2", "disagree"),
    ("fair_enough", "Fair enough.", "accepting a point", "Oke, masuk akal.", "A2", "agree"),
    ("no_way", "No way!", "surprise or disbelief", "Masa sih!", "A1", "smalltalk slang"),
    ("study", "What do you study?", "asking someone's major", "Kamu kuliah jurusan apa?", "A1", "campus smalltalk"),
    ("deadline", "When's the deadline?", "asking when work is due", "Deadline-nya kapan?", "A2", "campus time"),
    ("notes", "Can you send me the notes?", "asking for class notes", "Bisa kirim catatannya?", "A2", "campus help"),
    ("weekend", "How was your weekend?", "small talk on a Monday", "Weekend kemarin gimana?", "A1", "smalltalk"),
    ("freezing", "It's freezing today.", "very cold weather", "Dingin banget hari ini.", "A1", "weather"),
    ("text_me", "Text me!", "keeping in touch", "Chat aku ya!", "A0", "phone plans"),
    ("have_to_go", "I have to go.", "leaving", "Aku harus pergi.", "A0", "greet plans"),
    ("good_luck", "Good luck!", "wishing someone well", "Semoga sukses!", "A0", "feelings campus"),
    ("congrats", "Congrats!", "celebrating someone", "Selamat ya!", "A0", "feelings party"),
    ("my_bad", "My bad.", "a casual sorry", "Salahku.", "A2", "sorry slang"),
    ("never_mind", "Never mind.", "forget it", "Nggak jadi deh.", "A1", "sorry"),
    ("hang_on", "Hang on a sec.", "wait a moment", "Bentar ya.", "A1", "help slang"),
    ("whats_up", "What's up?", "a casual hello", "Gimana, ada apa?", "A1", "greet slang"),
]

GAME_CHUNKS = {lang: [{"id": f"{lang}_{k}", "text": t, "en": en, "id_": idn, "band": b, "tags": tags.split()}
                      for k, t, en, idn, b, tags in rows]
               for lang, rows in (("de", _DE), ("en", _EN))}

GAME_BADGES = [
    ("first_sentence", "First sentence", "You wrote a whole sentence yourself."),
    ("first_quest", "First quest", "You finished your first quest."),
    ("quests_10", "Quest hero", "Ten quests done."),
    ("words_50", "50 words", "50 words in your collection."),
    ("words_100", "100 words", "100 words in your collection."),
    ("words_250", "250 words", "250 words in your collection."),
    ("first_rare", "Rare find", "Your first rare word."),
    ("first_epic", "Epic find", "Your first epic word."),
    ("first_boss", "Boss beaten", "You beat your first boss."),
    ("days_7", "Seven days", "You played on seven different days."),
    ("band_A1", "Reached A1", "Your level reached A1."),
    ("band_A2", "Reached A2", "Your level reached A2."),
    ("band_B1", "Reached B1", "Your level reached B1."),
    ("band_B2", "Reached B2", "Your level reached B2."),
    ("band_C1", "Reached C1", "Your level reached C1."),
]


class GameMixin:
    """Game mode of the learning pack (chat setting learn_game): the reader's own level (Reader), a phrase kit, quests
    the story offers, words collected with a rarity, a daily five, a weekly boss and badges. Never a penalty and never
    a lost streak. Celebrations go to game_listeners as fn(chat_id, event) (the widget subscribes); game_state() is the
    whole picture for the page. Mixed into Learner, which provides the model calls, corrections and the store."""

    WORD_XP, WORD_XP_MAX, OK_XP = 0.05, 0.5, 0.2   # own words in a player message, and a correction that says ok
    QUEST_XP, DAILY_XP, BOSS_XP, ADJUST = 1.5, 0.5, 5.0, 3.0
    QUEST_TURNS = 4      # player turns since the last offer before the story offers a new quest
    MAX_QUESTS = 2
    MASTERED = 5         # uses of a phrase that make it mastered
    BOSS_DAYS, BOSS_RETRY_DAYS, BOSS_POINTS, BOSS_PASS = 7, 2, 5.0, 70
    RARITIES = ("common", "uncommon", "rare", "epic")
    QUEST_SIZE = {"A0": "one short phrase of 1-4 words", "A1": "one short sentence of 3-6 words",
                  "A2": "one or two short sentences", "B1": "a few sentences", "B2": "a few sentences",
                  "C1": "a few sentences"}
    BOSS_SIZE = {"A1": "sentences of 3-6 words, present tense, everyday words",
                 "A2": "sentences of 5-10 words, everyday words, the Perfekt allowed",
                 "B1": "sentences of 8-15 words that may join two ideas", "B2": "natural speed with some idioms",
                 "C1": "like a native speaker, slang allowed"}
    INTERNATIONAL = {"okay", "ok", "super", "hi", "cool", "wifi", "wlan", "bro", "deadline", "party"}

    def _game_init(self):
        self.game_listeners = []  # fn(chat_id, event) for small celebrations (the widget's game_event)
        self._judged = set()      # player messages whose quests were judged
        self._rarity_tries = {}   # card id -> failed rarity answers (given up after two)
        self._rarity_rev = None
        self.prompt.game_hooks.append(self._game_note)

    def _game_retire(self):
        if self._game_note in self.prompt.game_hooks:
            self.prompt.game_hooks.remove(self._game_note)

    # ---------- basics ----------

    def game_on(self, chat_id, c=None):
        """Game mode in this chat (setting learn_game; on by default in stories with a target language)."""
        try:
            if not chat_id or not self.store.chat(chat_id):
                return False
            return Reader.game_on(c or self.prompt.ctx(chat_id))
        except Exception:
            return False

    def game_set(self, chat_id, on):
        """Switch game mode for a chat; the frozen prompt follows on the next turn. Returns game_state."""
        if not self.store.chat(chat_id):
            raise self.Error("That chat is no longer there.")
        self.store.chat_settings(chat_id, learn_game=bool(on))
        return self.game_state(chat_id)

    @staticmethod
    def _lang_code(lang):
        lang = str(lang or "").strip().lower()
        if not re.fullmatch(r"[a-z]{2}", lang):
            raise ValueError(f"Unknown language: {lang}")
        return lang

    def _game_lang(self, chat_id, c=None):
        """The language this chat's game is about (the story's target language), or ""."""
        try:
            c = c or self._ctx(chat_id)
            return Lang.code(c["cards"]) or ""
        except Exception:
            return ""

    def _event(self, chat_id, ev):
        for fn in list(self.game_listeners):
            try:
                fn(chat_id, ev)
            except Exception:
                pass

    def _today(self):
        return time.strftime("%Y-%m-%d")

    @staticmethod
    def norm(text):
        """Lowercase words separated by single spaces (punctuation and quote marks gone): how phrases are matched."""
        return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", str(text or "").casefold())).strip()

    # ---------- the reader's level ----------

    def reader(self, lang):
        """{"lang", "value", "band", "next_band", "progress" (0..1 within the band), "label"}."""
        return Reader.get(self.store, self._lang_code(lang))

    def reader_set(self, lang, value):
        """The reader sets their own level (0-100). No celebration: it is a setting, not a gain."""
        lang = self._lang_code(lang)
        v = max(0.0, min(100.0, float(value)))
        with self.store.lock:
            raw = Reader.raw(self.store)
            row = dict(raw.get(lang)) if isinstance(raw.get(lang), dict) else {}
            now = round(time.time(), 1)
            row.update(value=round(v, 3), set_at=now)
            row["history"] = ((row.get("history") or []) + [[now, row["value"], "set"]])[-50:]
            raw[lang] = row
            self.store.meta_set(Reader.KEY, raw)
        return self.reader(lang)

    def reader_adjust(self, lang, direction, chat_id=None):
        """The reader says the story's {lang} is too easy ("harder": +3) or too hard ("easier": -3). The next turn's
        note tells the story at once."""
        lang = self._lang_code(lang)
        if direction not in ("harder", "easier"):
            raise ValueError(f"Unknown direction: {direction}")
        harder = direction == "harder"
        self._gain(chat_id, lang, self.ADJUST if harder else -self.ADJUST, "too easy" if harder else "too hard",
                   earned=False, quiet=True)
        label = Lang.LABEL.get(lang, lang)
        sid = self._story_chat(chat_id)
        if sid:
            self._add_note(sid, f"The reader said the {label} feels too easy: from this turn on, a little more {label} and "
                                f"slightly longer lines." if harder else
                           f"The reader said the {label} feels too hard: from this turn on, fewer and shorter {label} "
                           f"lines with the most common words only.")
        return self.reader(lang)

    def _gain(self, chat_id, lang, points, reason, floor=None, earned=True, quiet=False):
        """Change the reader's value (0-100). Points earned in play also count toward the boss. A band reached is
        celebrated (level_up and its badge) unless quiet. Returns the change."""
        with self.store.lock:
            raw = Reader.raw(self.store)
            row = dict(raw.get(lang)) if isinstance(raw.get(lang), dict) else {}
            before = Reader.value(self.store, lang)
            val = max(0.0, min(100.0, before + float(points)))
            if floor is not None:
                val = max(val, float(floor))
            row["value"] = round(val, 3)
            if earned and val > before:
                row["earned"] = round(float(row.get("earned") or 0) + val - before, 3)
            row["history"] = ((row.get("history") or []) + [[round(time.time(), 1), row["value"], reason]])[-50:]
            raw[lang] = row
            self.store.meta_set(Reader.KEY, raw)
        b0, b1 = Reader.band(before), Reader.band(val)
        if not quiet:
            self._event(chat_id, {"type": "xp", "lang": lang, "gain": round(val - before, 3), "reason": reason,
                                  "reader": Reader.info(lang, val)})
            if b1[1] > b0[1]:
                self._event(chat_id, {"type": "level_up", "lang": lang, "band": b1[0]})
                for i in range(b0[1] + 1, b1[1] + 1):
                    self._badge(chat_id, "band_" + Reader.BANDS[i][1])
        return val - before

    def _earned(self, lang):
        row = Reader.raw(self.store).get(lang)
        try:
            return float(row.get("earned") or 0) if isinstance(row, dict) else 0.0
        except (TypeError, ValueError):
            return 0.0

    # ---------- notes for the next turn ----------

    def _add_note(self, chat_id, text, after=None):
        """A line for the note of the first player message after message `after` (default: anything there now)."""
        if after is None:
            row = self.store.one("SELECT MAX(id) AS m FROM messages")
            after = int((row or {}).get("m") or 0)
        with self.store.lock:
            notes = list(((self.store.chat(chat_id) or {}).get("settings") or {}).get("game_notes") or [])
            notes.append({"text": text, "after": int(after), "at": round(time.time(), 1)})
            self.store.chat_settings(chat_id, game_notes=notes[-8:])

    def _pending_notes(self, chat_id, path):
        """Notes waiting for this turn: the current player message is the first one on the path after their message
        (a reroll of that reply gets them again; later turns do not)."""
        if not path or path[-1]["role"] != "user":
            return []
        notes = ((self.store.chat(chat_id) or {}).get("settings") or {}).get("game_notes") or []
        users = [m["id"] for m in path if m["role"] == "user"]
        out = []
        for n in notes:
            later = [u for u in users if u > int(n.get("after") or 0)]
            if later and later[0] == path[-1]["id"] and n.get("text"):
                out.append(str(n["text"]))
        return out

    def _game_note(self, chat_id, c, path):
        """Prompt hook: what game mode adds to the note of a turn (the phrases to recycle, active quests, rewards)."""
        if self.dead or self.engine.dead:
            return []
        lang = Lang.code(c["cards"])
        if not lang:
            return []
        label = Lang.LABEL.get(lang, lang)
        out = []
        phrases = self.recycle(chat_id, lang)
        if phrases:
            out.append(f"{label} the reader is learning right now (let characters reuse one or two of these naturally "
                       f"where they fit; never force them): " + " · ".join(f'"{p}"' for p in phrases))
        for q in self._quests(chat_id)["active"]:
            out.append(f"The player has a small goal in this scene: {q['goal']} Give them a natural chance to do it "
                       f"(a character asks, or the situation invites it); never mention goals or quests.")
        return out + self._pending_notes(chat_id, path)

    def recycle(self, chat_id, lang, n=6):
        """Up to n phrases the reader is learning now: the active quests' phrases, due or newly met words, then the
        phrases that fit the scene and are not mastered yet."""
        kit = {ch["id"]: ch for ch in GAME_CHUNKS.get(lang, [])}
        out = []
        for q in self._quests(chat_id)["active"]:
            out += [kit[h]["text"] for h in q.get("hint_chunks") or [] if h in kit]
        now = time.time()
        out += [r["term"] for r in self.store.q(
            "SELECT term FROM vocab WHERE kind = 'word' AND lang = ? AND (due <= ? OR created >= ?) ORDER BY due LIMIT 3",
            (lang, now, now - 3 * 86400))]
        out += [ch["text"] for ch in self.chunks(chat_id, n) if not ch["mastered"]]
        seen, uniq = set(), []
        for p in out:
            if p and p.casefold() not in seen:
                seen.add(p.casefold())
                uniq.append(p)
        return uniq[:n]

    # ---------- phrases ----------

    @classmethod
    def _chunk_rx(cls, text):
        """A phrase as a pattern over normalized text: "___" is a slot, filled (up to 4 words) or not."""
        parts = [cls.norm(p) for p in str(text).split("___")]
        segs = []
        for i, p in enumerate(parts):
            if p:
                segs.append(re.escape(p))
            if i < len(parts) - 1:
                segs.append(r"(?:\s*\S+){0,4}?")
        return re.compile(r"(?<!\w)" + r"\s*".join(segs) + r"(?!\w)")

    def _chunk_patterns(self, lang):
        cache = getattr(type(self), "_rx_cache", None)
        if cache is None:
            cache = type(self)._rx_cache = {}
        if lang not in cache:
            cache[lang] = [(ch["id"], self._chunk_rx(ch["text"])) for ch in GAME_CHUNKS.get(lang, [])
                           if self.norm(ch["text"].replace("___", ""))]
        return cache[lang]

    def chunk_uses(self, lang):
        data = self.store.meta_get("learn_chunks") or {}
        row = data.get(lang) if isinstance(data, dict) else None
        return row if isinstance(row, dict) else {}

    def _count_chunks(self, lang, text):
        """Phrases of the kit in a player message: each counts one use (5 = mastered). Returns their ids."""
        t = self.norm(text)
        hit = [cid for cid, rx in self._chunk_patterns(lang) if rx.search(t)]
        if hit:
            with self.store.lock:
                data = self.store.meta_get("learn_chunks") or {}
                row = dict(data.get(lang) or {})
                for cid in hit:
                    row[cid] = int(row.get(cid) or 0) + 1
                data[lang] = row
                self.store.meta_set("learn_chunks", data)
        return hit

    def _scene_text(self, chat_id, n=3):
        """The newest messages of the story (its latest reply and the player's message), for matching phrases."""
        try:
            path = self.store.path(chat_id)
        except Exception:
            return ""
        msgs = [m for m in path if m["role"] in ("user", "assistant") and (m.get("content") or "").strip()][-n:]
        return "\n".join(m["content"] for m in msgs)[-4000:]

    def _last_reply(self, chat_id, before=None):
        try:
            path = self.store.path(chat_id)
        except Exception:
            return ""
        if before is not None:
            ids = [m["id"] for m in path]
            path = path[:ids.index(before)] if before in ids else path
        for m in reversed(path):
            if m["role"] == "assistant" and (m.get("content") or "").strip() and not m.get("ooc"):
                return m["content"]
        return ""

    def chunks(self, chat_id, n=6):
        """Phrases for this scene and the reader's band, no model call: the active quests' phrases first, then those
        whose tags match the latest messages, near the reader's band, not mastered yet (rotating daily). Each with
        "uses" and "mastered"."""
        lang = self._game_lang(chat_id)
        kit = GAME_CHUNKS.get(lang) or []
        if not kit:
            return []
        rb = Reader.order(self.reader(lang)["band"])
        uses = self.chunk_uses(lang)
        active = self._quests(chat_id)["active"] if chat_id and self.store.chat(chat_id) else []
        hints = {h for q in active for h in q.get("hint_chunks") or []}
        words = set(TXT.words(self._scene_text(chat_id) + " " + " ".join(q.get("goal", "") for q in active)))
        blob = " " + " ".join(words) + " "  # a key matches a whole word, or the start of one when it has 4+ letters
        tag_hits = {tag: sum(1 for k in keys if (" " + k + ("" if len(k) >= 4 else " ")) in blob)
                    for tag, keys in GAME_TAGS.items()}
        day = self._today()
        scored = []
        for ch in kit:
            bi = Reader.order(ch["band"])
            if bi > rb + 1 and ch["id"] not in hints:
                continue
            s = 10.0 if ch["id"] in hints else 0.0
            s += 1.5 * min(3, sum(tag_hits.get(t, 0) for t in ch["tags"]))
            s += 2.0 if bi == rb else 1.0 if bi < rb else 0.5
            if int(uses.get(ch["id"]) or 0) >= self.MASTERED:
                s -= 2.5
            s += int(hashlib.md5((day + ch["id"]).encode()).hexdigest()[:4], 16) / 65535 * 0.9
            scored.append((s, ch))
        scored.sort(key=lambda x: -x[0])
        return [self._chunk_out(ch, uses) for _, ch in scored[:max(0, int(n))]]

    def _chunk_out(self, ch, uses):
        u = int(uses.get(ch["id"]) or 0)
        return {**ch, "tags": list(ch["tags"]), "uses": u, "mastered": u >= self.MASTERED}

    # ---------- the reader's own words ----------

    @classmethod
    def _lexicon(cls, lang):
        cache = getattr(cls, "_lex_cache", None)
        if cache is None:
            cache = cls._lex_cache = {}
        if lang not in cache:
            mine = {w for ch in GAME_CHUNKS.get(lang, []) for w in TXT.words(ch["text"].replace("___", " "))}
            others = {w for code, rows in GAME_CHUNKS.items() if code != lang
                      for ch in rows for w in TXT.words(ch["text"].replace("___", " "))}
            cache[lang] = ((mine - others) | TXT.STOP.get(lang, set())) - cls.INTERNATIONAL
        return cache[lang]

    @classmethod
    def own_words(cls, text, lang, inserted=()):
        """How many words of `lang` the reader typed themselves in a message: text they inserted from suggestions or
        phrase chips does not count, translations in parentheses do not count, Indonesian never counts. A sentence
        in `lang` counts its words; elsewhere only known words of `lang` count ("Aku bilang danke")."""
        t = str(text or "")
        for s in inserted or ():
            s = str(s or "").strip()
            if not s:
                continue
            for cand in (s, s.strip("\"'“”„«»"), re.sub(r"\s*\([^()]*\)\s*$", "", s).strip("\"'“”„«» ")):
                i = t.find(cand) if cand else -1
                if i >= 0:
                    t = t[:i] + " " + t[i + len(cand):]
                    break
        t = re.sub(r"\([^()]*\)", " ", t)
        lex = cls._lexicon(lang)
        other = set().union(*(v for k, v in TXT.STOP.items() if k != lang))
        segs = [m.group(1) for m in TXT.QUOTE.finditer(t)]
        segs += TXT.sentences(TXT.QUOTE.sub(" ", t))
        n = 0
        for seg in segs:
            is_lang = TXT.lang_of(seg) == lang
            for w in TXT.words(seg):
                if w.isdigit() or w in cls.INTERNATIONAL:
                    continue
                if (is_lang and (w not in other or w in lex)) or (not is_lang and w in lex and w not in other):
                    n += 1
        return n

    # ---------- after a player message ----------

    def _game_player(self, chat_id, uid):
        """Engine hook part for game mode (no model call, in the turn's thread): XP for the reader's own words, phrase
        uses, the day played, the quest turn counter; quests are judged and offered in a thread after the reply."""
        c = self.prompt.ctx(chat_id)
        if not Reader.game_on(c):
            return False
        lang = Lang.code(c["cards"])
        m = self.store.msg(uid)
        if not lang or not m or m["role"] != "user" or m["chat_id"] != chat_id:
            return False
        typed = self._typed(m)
        n = self.own_words(typed, lang, (m.get("meta") or {}).get("inserted") or [])
        if n:
            self._gain(chat_id, lang, min(self.WORD_XP_MAX, self.WORD_XP * n), "own words")
            if n >= 3:
                self._badge(chat_id, "first_sentence")
        self._count_chunks(lang, typed)
        self._played_today(chat_id)
        with self.store.lock:
            q = self._quests(chat_id)
            q["turns"] += 1
            self._save_quests(chat_id, q)
        if q["active"] or self._offer_due(q):
            threading.Thread(target=self._game_quietly, args=(chat_id, uid), daemon=True).start()
        return True

    def _offer_due(self, q):
        return not q["active"] and q["turns"] >= self.QUEST_TURNS and time.time() >= float(q.get("next_at") or 0)

    def _game_quietly(self, chat_id, uid, delay=0.3):
        """Quests after the reply, in the background slot like corrections: a new turn cancels it (it runs again
        after that turn), loading a database waits for it."""
        e = self.engine
        end = time.time() + self.WAIT_LIMIT
        time.sleep(delay)
        while not self.dead and not e.dead and time.time() < end:
            if e.busy or e.importing or not e.try_bg():
                time.sleep(0.5)
                continue
            stop = AnyEvent(e.bg_cancel, self.halt)
            try:
                self.game_after(chat_id, uid, stop=stop)
                if not stop.is_set():
                    return
            except Exception:
                if not stop.is_set():
                    return  # failed softly: the next player message tries again
            finally:
                e.end_bg()
            time.sleep(0.5)

    def game_after(self, chat_id, uid, stop=None):
        """After the reply to a player message: judge the active quests (one request), then offer a new quest when
        none is active and enough turns passed. {"judged": result or None, "offered": quest or None}."""
        stop = stop or self.halt
        out = {"judged": None, "offered": None}
        if not self.store.chat(chat_id):
            return out
        if self._quests(chat_id)["active"] and uid not in self._judged:
            with LLM_CLIENT.lane(LLM.ASKED):
                out["judged"] = self.quest_judge(chat_id, uid, stop=stop)
            if stop.is_set():
                return out
            self._judged.add(uid)
        q = self._quests(chat_id)
        if self._offer_due(q) and not self.engine.busy and not stop.is_set():
            out["offered"] = self.quest_new(chat_id, stop=stop, auto=True)
        return out

    def _played_today(self, chat_id):
        day = self._today()
        with self.store.lock:
            stats = self.store.meta_get("learn_stats") or {}
            days = list(stats.get("days") or [])
            if day in days:
                return
            stats["days"] = (days + [day])[-60:]
            self.store.meta_set("learn_stats", stats)
        if len(stats["days"]) >= 7:
            self._badge(chat_id, "days_7")

    # ---------- quests ----------

    def _quests(self, chat_id):
        q = ((self.store.chat(chat_id) or {}).get("settings") or {}).get("quests") or {}
        return {"active": [x for x in q.get("active") or [] if isinstance(x, dict)],
                "done": [x for x in q.get("done") or [] if isinstance(x, dict)],
                "next_at": q.get("next_at"), "turns": int(q.get("turns") or 0)}

    def _save_quests(self, chat_id, q):
        self.store.chat_settings(chat_id, quests={"active": q["active"][-self.MAX_QUESTS:], "done": q["done"][-30:],
                                                  "next_at": q.get("next_at"), "turns": int(q.get("turns") or 0)})

    def quests(self, chat_id):
        """{"active": [quest], "done": [quest, newest first, up to 10], "next_at", "turns"}."""
        q = self._quests(chat_id)
        return {**q, "done": list(reversed(q["done"]))[:10]}

    def quest_new(self, chat_id, stop=None, auto=False):
        """A small quest for the current scene at the reader's band (one model request, JSON). auto: offered by the
        story after a reply (background lane; nothing when one is active by then). Returns the quest, or None when the
        model gave nothing usable or it was cancelled."""
        stop = stop or self.halt
        chat = self.store.chat(chat_id)
        if not chat or chat["kind"] not in ("rp", "group"):
            raise self.Error("Quests happen in a story chat.")
        c = self.prompt.ctx(chat_id)
        lang = Lang.code(c["cards"])
        if not lang:
            raise self.Error("This story has no language to learn (Style: target language).")
        q = self._quests(chat_id)
        if len(q["active"]) >= self.MAX_QUESTS or (auto and q["active"]):
            if auto:
                return None
            raise self.Error("Two quests are running already. Finish or skip one first.")
        label = Lang.LABEL.get(lang, lang)
        rd = self.reader(lang)
        kit = self.chunks(chat_id, 12)
        scene = self._last_reply(chat_id)[-1500:] or "(the story is just starting)"
        prompt = GAME_QUEST.format(lang=label, band=rd["band"], size=self.QUEST_SIZE.get(rd["band"], "a few sentences"),
                                   scene=scene, kit="\n".join(f"{ch['id']}: {ch['text']} = {ch['en']}" for ch in kit) or "-")
        with LLM_CLIENT.lane(LLM.BACKGROUND if auto else LLM.ASKED):
            got = self._ask_json(c, prompt, 700, stop, temperature=0.7)
        if self.dead or stop.is_set():
            return None
        title = re.sub(r"\s+", " ", str(got.get("title") or "")).strip()[:60]
        goal = re.sub(r"\s+", " ", str(got.get("goal") or "")).strip()[:300]
        if not title or not goal:
            return None
        ids = {ch["id"] for ch in GAME_CHUNKS.get(lang, [])}
        hints = [str(h).strip() for h in (got.get("hint_chunks") or []) if str(h).strip() in ids] \
            if isinstance(got.get("hint_chunks"), list) else []
        quest = {"id": "q" + secrets.token_hex(4), "lang": lang, "title": title, "goal": goal,
                 "hint_chunks": list(dict.fromkeys(hints))[:3],
                 "check": re.sub(r"\s+", " ", str(got.get("check") or "")).strip()[:300] or goal,
                 "reward": re.sub(r"\s+", " ", str(got.get("reward") or "")).strip()[:300],
                 "xp": self.QUEST_XP, "created": round(time.time(), 1), "turn": chat.get("head_id"), "done_at": None}
        with self.store.lock:  # read again: a quest may have started meanwhile
            q = self._quests(chat_id)
            if len(q["active"]) >= self.MAX_QUESTS or (auto and q["active"]):
                return None
            q["active"].append(quest)
            q["turns"], q["next_at"] = 0, None
            self._save_quests(chat_id, q)
        self._event(chat_id, {"type": "quest_new", "quest": quest})
        return quest

    def quest_skip(self, chat_id, qid):
        """Drop an active quest, no penalty. The next one comes after a few turns. Returns quests()."""
        with self.store.lock:
            q = self._quests(chat_id)
            if not any(x.get("id") == qid for x in q["active"]):
                raise self.Error("That quest is no longer there.")
            q["active"] = [x for x in q["active"] if x.get("id") != qid]
            q["turns"] = 0
            self._save_quests(chat_id, q)
        return self.quests(chat_id)

    def quest_judge(self, chat_id, uid, stop=None):
        """Did this player message complete active quests? One request for all of them. Done quests give XP, a
        quest_done event, and their reward goes into the next turn's note. {"done": [ids], "why": {id: str}}, or None
        when cancelled. No request when the message has no word of the quests' language."""
        stop = stop or self.halt
        m = self.store.msg(uid)
        if not m or m["role"] != "user" or m["chat_id"] != chat_id:
            return {"done": [], "why": {}}
        typed = self._typed(m)
        active = self._quests(chat_id)["active"]
        lang = (active[0].get("lang") if active else "") or self._game_lang(chat_id)
        active = [x for x in active if (x.get("lang") or lang) == lang]
        if not active or not self.own_words(typed, lang):
            return {"done": [], "why": {}}
        label = Lang.LABEL.get(lang, lang)
        others = "Indonesian" if lang == "en" else "Indonesian or English"
        prompt = GAME_JUDGE.format(lang=label, others=others, text=typed[:1500],
                                   scene=self._last_reply(chat_id, before=uid)[-1200:] or "-",
                                   quests="\n".join(f"- id {x['id']}: {x['goal']} Counts when: {x.get('check') or x['goal']}"
                                                    for x in active))
        got = self._ask_json(self._ctx(chat_id), prompt, 400, stop, temperature=0.2)
        if self.dead or stop.is_set():
            return None
        ids = {x["id"] for x in active}
        done = [str(i) for i in (got.get("done") or []) if str(i) in ids] if isinstance(got.get("done"), list) else []
        why_raw = got.get("why") if isinstance(got.get("why"), dict) else {}
        why = {i: re.sub(r"\s+", " ", str(why_raw.get(i) or "")).strip()[:200] for i in done}
        for i in dict.fromkeys(done):
            self._quest_done(chat_id, i, why.get(i, ""), uid)
        return {"done": list(dict.fromkeys(done)), "why": why}

    def _quest_done(self, chat_id, qid, why, uid):
        with self.store.lock:
            q = self._quests(chat_id)
            quest = next((x for x in q["active"] if x.get("id") == qid), None)
            if not quest:
                return None
            q["active"] = [x for x in q["active"] if x.get("id") != qid]
            quest = {**quest, "done_at": round(time.time(), 1), "why": why, "done_by": uid}
            q["done"].append(quest)
            self._save_quests(chat_id, q)
            stats = self.store.meta_get("learn_stats") or {}
            stats["quests"] = int(stats.get("quests") or 0) + 1
            self.store.meta_set("learn_stats", stats)
        if quest.get("reward"):
            self._add_note(chat_id, f"The player just reached a small goal ({quest['title']}). Let this happen in the story "
                                    f"now, naturally: {quest['reward']}", after=uid)
        self._gain(chat_id, quest.get("lang") or self._game_lang(chat_id), float(quest.get("xp") or self.QUEST_XP),
                   "quest")
        self._event(chat_id, {"type": "quest_done", "quest": quest, "why": why})
        self._badge(chat_id, "first_quest")
        if stats["quests"] >= 10:
            self._badge(chat_id, "quests_10")
        return quest

    # ---------- collection ----------

    def _new_word(self, chat_id, term, rarity):
        """A word card made from the story: rare and epic ones are celebrated; badges for the collection's size."""
        if rarity in ("rare", "epic"):
            self._event(chat_id, {"type": "new_word", "term": term, "rarity": rarity})
            self._badge(chat_id, "first_" + rarity)
        n = (self.store.one("SELECT COUNT(*) AS n FROM vocab WHERE kind = 'word'") or {}).get("n") or 0
        for k in (50, 100, 250):
            if n >= k:
                self._badge(chat_id, f"words_{k}")

    def collection(self, lang):
        """Word cards met in the story: {"total", "mastered" (interval of 21 days or more), "by_rarity", "words":
        [{"id", "term", "translation", "rarity", "reps", "interval", "met"}] newest first, up to 500}."""
        lang = self._lang_code(lang)
        rows = self.store.q("SELECT rarity, COUNT(*) AS n, SUM(CASE WHEN interval >= 21 THEN 1 ELSE 0 END) AS m "
                            "FROM vocab WHERE kind = 'word' AND lang = ? GROUP BY rarity", (lang,))
        by = {r: 0 for r in self.RARITIES + ("unknown",)}
        for r in rows:
            key = r["rarity"] if r["rarity"] in self.RARITIES else "unknown"
            by[key] += int(r["n"] or 0)
        words = [{"id": r["id"], "term": r["term"], "translation": r["translation"], "rarity": r["rarity"],
                  "reps": r["reps"], "interval": r["interval"], "met": r["created"]}
                 for r in self.store.q("SELECT * FROM vocab WHERE kind = 'word' AND lang = ? ORDER BY created DESC, id DESC "
                                       "LIMIT 500", (lang,))]
        return {"lang": lang, "total": sum(int(r["n"] or 0) for r in rows),
                "mastered": sum(int(r["m"] or 0) for r in rows), "by_rarity": by, "words": words}

    def _rarity_due(self):
        """Old word cards without a rarity, while a game-mode story is open (checked again only after a change)."""
        rev = getattr(self.store, "rev", None)
        if rev == self._rarity_rev:
            return False
        self._rarity_rev = rev
        if not self.game_on(self.engine.active_chat):
            return False
        return bool(self.store.one("SELECT id FROM vocab WHERE kind = 'word' AND rarity = '' LIMIT 1"))

    def fill_rarity(self, stop=None, limit=20):
        """Rarity for old word cards that have none (background, one request for up to `limit` cards of one language).
        A card the model leaves out twice is given up. Returns how many got one."""
        stop = stop or self.halt
        rows = [r for r in self.store.q("SELECT id, term, lang FROM vocab WHERE kind = 'word' AND rarity = '' "
                                        "ORDER BY id DESC LIMIT 200") if self._rarity_tries.get(r["id"], 0) < 2]
        if not rows:
            return 0
        lang = rows[0]["lang"] or "de"
        rows = [r for r in rows if (r["lang"] or "de") == lang][:limit]
        got = self._ask_json(self._ctx(None), GAME_RARITY.format(lang=Lang.LABEL.get(lang, lang), lines="\n".join(
            f"{k + 1}. {r['term']}" for k, r in enumerate(rows))), 150 + 25 * len(rows), stop, temperature=0.2)
        if self.dead or stop.is_set():
            return 0
        items = [x for x in (got.get("items") or []) if isinstance(x, dict)] if isinstance(got.get("items"), list) else []
        n = 0
        for k, r in enumerate(rows):
            it = next((x for x in items if str(x.get("n")) == str(k + 1)), None)
            if it is None and len(items) == len(rows):
                it = items[k]
            rar = str((it or {}).get("rarity") or "").strip().lower()
            if rar in self.RARITIES:
                self.store.x("UPDATE vocab SET rarity = ? WHERE id = ? AND rarity = ''", (rar, r["id"]))
                n += 1
            else:
                self._rarity_tries[r["id"]] = self._rarity_tries.get(r["id"], 0) + 1
        return n

    # ---------- the daily five ----------

    def daily(self, chat_id=None):
        """Up to 5 cards for today: due ones first, then the newest never reviewed. {"cards", "done_today"}."""
        rows = list(self.engine.vocab_due(5))
        if len(rows) < 5:
            have = {r["id"] for r in rows}
            more = self.store.q("SELECT * FROM vocab WHERE reps = 0 ORDER BY created DESC, id DESC LIMIT 10")
            rows += [r for r in more if r["id"] not in have][:5 - len(rows)]
        return {"cards": rows, "done_today": self._daily_done_today()}

    def _daily_done_today(self):
        return (self.store.meta_get("learn_daily") or {}).get("day") == self._today()

    def daily_done(self, chat_id=None, lang=None):
        """The daily five is done: +0.5 once a day. {"bonus": bool (given now), "done_today": True, "reader"}."""
        lang = self._lang_code(lang) if lang else (self._game_lang(self._story_chat(chat_id)) or "de")
        day = self._today()
        with self.store.lock:
            if (self.store.meta_get("learn_daily") or {}).get("day") == day:
                return {"bonus": False, "done_today": True, "reader": self.reader(lang)}
            self.store.meta_set("learn_daily", {"day": day})
        self._gain(chat_id, lang, self.DAILY_XP, "daily five")
        return {"bonus": True, "done_today": True, "reader": self.reader(lang)}

    # ---------- the weekly boss ----------

    def boss_status(self, lang, now=None):
        """{"ready", "next_at" (when time allows it; None: no boss yet), "points" earned since the last boss,
        "points_needed"}. Ready: 7 days after the last passed boss (2 after a failed try) and 5 points earned since."""
        lang = self._lang_code(lang)
        now = time.time() if now is None else now
        b = (self.store.meta_get("learn_boss") or {}).get(lang) or {}
        at = max(float(b["last"]) + self.BOSS_DAYS * 86400 if b.get("last") else 0.0, float(b.get("retry_at") or 0))
        points = self._earned(lang) - float(b.get("points_at_last") or 0)
        return {"ready": now >= at and points >= self.BOSS_POINTS, "next_at": at or None, "points": round(points, 2),
                "points_needed": self.BOSS_POINTS}

    def _boss_from(self, chat_id, c):
        chars = c["cards"].get("character") or []
        if not chars:
            return "a friend"
        try:
            st = self.engine.world.state(chat_id, self.store.path_ids(chat_id))
            here = self.prompt.present_characters(c, self._scene_text(chat_id), st["status"])
        except Exception:
            here = []
        return (here or chars)[0]["name"]

    def boss(self, chat_id, stop=None, force=False):
        """A short voicemail from a character of the story, one step above the reader's band, with 3 questions and a
        reply to write. The answers are checked by boss_check. None when the model gave nothing usable."""
        stop = stop or self.halt
        sid = self._story_chat(chat_id)
        if not sid:
            raise self.Error("The boss needs a story to come from.")
        c = self.prompt.ctx(sid)
        lang = Lang.code(c["cards"]) or "de"
        if not force and not self.boss_status(lang)["ready"]:
            raise self.Error("The boss isn't ready yet. Keep playing!")
        label = Lang.LABEL.get(lang, lang)
        rd = self.reader(lang)
        step = rd["next_band"] or rd["band"]
        who = self._boss_from(sid, c)
        prompt = GAME_BOSS.format(who=who, lang=label, band=rd["band"], step=step,
                                  size=self.BOSS_SIZE.get(step, "sentences of 3-6 words"),
                                  scene=self._last_reply(sid)[-1200:] or "(the story is just starting)")
        data = None
        with LLM_CLIENT.lane(LLM.ASKED):
            for attempt in range(2):
                got = self._ask_json(c, prompt + ("" if not attempt else "\nExactly 3 questions, 4 options each."),
                                     1500, stop, temperature=0.7)
                if self.dead or stop.is_set():
                    return None
                data = self._boss_parse(got)
                if data:
                    break
        if not data:
            return None
        boss = {"id": "b" + secrets.token_hex(4), "lang": lang, "kind": "voicemail", "from": who, **data}
        with self.store.lock:
            open_ = self.store.meta_get("learn_boss_open") or {}
            open_[boss["id"]] = {**boss, "chat_id": sid, "band": rd["band"], "created": round(time.time(), 1)}
            keep = sorted(open_, key=lambda k: open_[k].get("created") or 0)[-3:]
            self.store.meta_set("learn_boss_open", {k: open_[k] for k in keep})
        return boss

    @staticmethod
    def _boss_parse(got):
        text = re.sub(r"\s+", " ", str(got.get("text") or "")).strip()
        if not text:
            return None
        questions = []
        for x in got.get("questions") or [] if isinstance(got.get("questions"), list) else []:
            if not isinstance(x, dict):
                continue
            opts = [re.sub(r"\s+", " ", str(o)).strip() for o in (x.get("options") or [])] \
                if isinstance(x.get("options"), list) else []
            try:
                ans = int(x.get("answer"))
            except (TypeError, ValueError):
                continue
            q = re.sub(r"\s+", " ", str(x.get("q") or "")).strip()
            if not q or len(opts) != 4 or not all(opts) or not 0 <= ans < 4:
                continue
            order = list(range(4))
            random.shuffle(order)  # the model tends to put the right one first
            questions.append({"q": q, "options": [opts[i] for i in order], "answer": order.index(ans)})
        if len(questions) < 3:
            return None
        return {"text": text, "en": re.sub(r"\s+", " ", str(got.get("en") or "")).strip(), "questions": questions[:3],
                "reply_prompt": re.sub(r"\s+", " ", str(got.get("reply_prompt") or "")).strip()
                or "Answer in a few words (a short phrase is fine)."}

    def boss_check(self, boss_id, answers, reply="", chat_id=None, stop=None):
        """Score a boss: the questions here (70 points), the reply through the correction (30: right 30, an attempt
        in the language 20, anything else 5). {"score", "passed" (70 or more), "right": [bool], "reply_fix": the
        correction shape or None, "band_before", "band_after"}. Passed: +5 and at least the next band; failed: no
        penalty, ready again in 2 days. None when cancelled."""
        stop = stop or self.halt
        b = (self.store.meta_get("learn_boss_open") or {}).get(str(boss_id))
        if not b:
            raise self.Error("That boss fight is over. Start a new one when it is ready.")
        lang = b["lang"]
        qs = b["questions"]
        answers = list(answers or [])
        right = []
        for i, q in enumerate(qs):
            try:
                right.append(int(answers[i]) == int(q["answer"]))
            except (IndexError, TypeError, ValueError):
                right.append(False)
        reply = str(reply or "").strip()[:500]
        fix, pts = None, 0.0
        if reply:
            with LLM_CLIENT.lane(LLM.ASKED):
                fix = self._check_text(b.get("chat_id") or chat_id, lang, reply, stop=stop)
            if self.dead or stop.is_set():
                return None
            in_lang = self.own_words(reply, lang) > 0
            pts = 30.0 if in_lang and fix and fix["ok"] else 20.0 if in_lang else 5.0
        score = int(round(70.0 * sum(right) / max(1, len(qs)) + pts))
        passed = score >= self.BOSS_PASS
        before = self.reader(lang)
        cid = chat_id or b.get("chat_id")
        with self.store.lock:
            open_ = self.store.meta_get("learn_boss_open") or {}
            if str(boss_id) not in open_:
                raise self.Error("That boss fight is over. Start a new one when it is ready.")
            open_.pop(str(boss_id))
            self.store.meta_set("learn_boss_open", open_)
            data = self.store.meta_get("learn_boss") or {}
            row = dict(data.get(lang) or {})
            row["history"] = ((row.get("history") or []) + [{"at": round(time.time(), 1), "score": score,
                                                             "passed": passed}])[-20:]
            if passed:
                row.update(last=round(time.time(), 1), retry_at=None)
            else:
                row["retry_at"] = round(time.time() + self.BOSS_RETRY_DAYS * 86400, 1)
            data[lang] = row
            self.store.meta_set("learn_boss", data)
        if passed:
            nxt = before["next_band"]
            self._gain(cid, lang, self.BOSS_XP, "boss", floor=Reader.start_of(nxt) if nxt else None)
            with self.store.lock:  # the boss's own points do not count toward the next one
                data = self.store.meta_get("learn_boss") or {}
                data.setdefault(lang, {})["points_at_last"] = self._earned(lang)
                self.store.meta_set("learn_boss", data)
            after = self.reader(lang)
            self._event(cid, {"type": "boss_passed", "lang": lang, "score": score, "band": after["band"]})
            self._badge(cid, "first_boss")
        return {"score": score, "passed": passed, "right": right, "reply_fix": fix, "band_before": before["band"],
                "band_after": self.reader(lang)["band"]}

    # ---------- badges and the whole picture ----------

    def _badge(self, chat_id, bid):
        """Award a badge once (badge event). False when it was there already."""
        row = next((b for b in GAME_BADGES if b[0] == bid), None)
        if not row:
            return False
        with self.store.lock:
            got = self.store.meta_get("learn_badges") or {}
            if bid in got:
                return False
            got[bid] = round(time.time(), 1)
            self.store.meta_set("learn_badges", got)
        self._event(chat_id, {"type": "badge", "id": bid, "title": row[1], "desc": row[2]})
        return True

    def badges(self):
        """Every badge in order: [{"id", "title", "desc", "at": ts or None (not earned yet)}]."""
        got = self.store.meta_get("learn_badges") or {}
        return [{"id": b, "title": t, "desc": d, "at": got.get(b)} for b, t, d in GAME_BADGES]

    def game_state(self, chat_id):
        """The page's game panel: {"chat_id", "on", "lang", "reader", "quests", "chunks", "boss": {"ready", "next_at",
        ...}, "badges", "daily": {"done_today", "due"}, "collection": {"total", "mastered"}}."""
        chat = self.store.chat(chat_id) if chat_id else None
        c = self.prompt.ctx(chat_id) if chat else None
        on = bool(c) and Reader.game_on(c)
        lang = (Lang.code(c["cards"]) if c else "") or "de"
        col = self.collection(lang)
        due = len(self.daily(chat_id)["cards"])
        return {"chat_id": chat_id, "on": on, "lang": lang, "reader": self.reader(lang),
                "quests": self.quests(chat_id) if chat else {"active": [], "done": [], "next_at": None, "turns": 0},
                "chunks": self.chunks(chat_id) if on else [], "boss": self.boss_status(lang), "badges": self.badges(),
                "daily": {"done_today": self._daily_done_today(), "due": due},
                "collection": {"total": col["total"], "mastered": col["mastered"]}}
