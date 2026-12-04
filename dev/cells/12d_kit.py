# The phrase kit of game mode (a data cell: the game, the reader's level and the story's checks all use it).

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

# Builder quests (English, no model call): sentence patterns from A2 to C1. A quest is done when an English sentence
# the reader wrote matches "re" (case-insensitive, after en_fix_keywords; one sentence at a time, so "^" is its start).
# A try with a grammar mistake counts ("If I would have went...", "He have been"): the correction judges the grammar. A
# fragment, a question about the same words or the keyword in another meaning ("so tired", "be used to") does not.
# tests/data/en_patterns_eval.json measures them (python dev/eval_patterns.py).
_PART = (r"(?:\w{2,}ed|been|done|seen|gone|had|made|got|gotten|eaten|written|taken|given|known|met|found|left|lost|heard|"
         r"told|said|bought|brought|thought|forgotten|chosen|spoken|broken|driven|fallen|flown|grown|begun|drunk|come|"
         r"become|kept|slept|felt|sent|spent|built|read|won|understood|stood|paid|put|cut|hit|let|shut|set|caught|taught|"
         r"fought|sold|held|worn|torn|woken|ridden|hidden|shown|thrown|drawn|stolen|hurt|born|beaten|frozen|run|led|fed|"
         r"sat)")
_PASSIVE_PART = "(?:" + "|".join(w for w in _PART[3:-1].split("|")
                                 if w not in ("gone", "been", "had", "come", "become", "sat")) + ")"
# A past tense where the participle belongs ("I have went"): a try that counts.
_ERR_PART = (r"(?:went|ate|saw|came|took|gave|wrote|did|ran|spoke|broke|drove|flew|swam|sang|drank|began|forgot|knew|"
             r"chose|stole)")
_PPART = "(?:" + _PART + "|" + _ERR_PART + ")"
# A base form where the participle belongs ("should have tell", "seems to have forget").
_BASE = (r"(?:tell|say|go|come|ask|call|do|see|know|take|bring|wait|listen|help|try|think|check|stay|leave|study|eat|"
         r"buy|give|make|send|forget|lose|find|meet|win|write|speak|break|pay|finish|sleep|answer|wake|stop|close|open|"
         r"clean|cook|learn|watch|look|use)")
# Base forms after a subject and have/had ("I have finish", "she had listen"): verbs only, no noun reading ("I had
# help", "we had break").
_BASE_VERB = (r"(?:tell|say|go|ask|do|see|know|take|bring|listen|think|eat|buy|give|make|send|forget|lose|find|meet|"
              r"win|write|speak|finish|wake|fall|begin|choose|steal|understand|hear|arrive|decide|forgive|sell|teach|"
              r"catch|throw|feel|spend|happen|realize|realise)")
# Words ending in -ed that are no participle.
_NOT_PART = (r"(?:talented|skilled|qualified|crooked|naked|wicked|sacred|beloved|indeed|need|speed|seed|bleed|feed|"
             r"breed|red|bed|wed|shed)")
_ADJ_ED = (r"(?:tired|excited|interested|bored|worried|scared|married|surprised|pleased|confused|annoyed|frightened|"
           r"embarrassed|relaxed|disappointed|amazed|satisfied|shocked|supposed|used|tied|indeed|naked|wicked|sacred|"
           r"crowded|beloved|ashamed|talented|skilled|qualified|determined|exhausted|stressed|delighted|thrilled|"
           r"terrified|convinced|involved|need|speed|seed|bleed|feed|breed)")
# Base or past forms where the passive participle belongs ("was eat by", "were wrote by").
_PASSIVE_ERR = (r"(?:eat|write|make|take|give|break|steal|build|see|do|speak|drive|sell|buy|cook|clean|open|close|paint|"
                r"wash|fix|kill|bite|choose|find|send|teach|catch|throw|draw|wear|ride|forget|bring|pay|ate|wrote|took|"
                r"gave|broke|stole|saw|did|spoke|drove|bit|chose|threw|drew|forgot)")
_WOULD = r"(?:would|could|might|['’]d)"
_IF_PAST = (r"(?:were|was|had|knew|could|did|went|lived|won|lost|got|came|saw|took|gave|found|felt|ate|ran|met|left|"
            r"bought|spoke|wrote|would|\w{2,}ed)")
_PAST = (r"(?:\w{2,}ed|was|were|went|saw|ate|came|took|got|made|said|told|found|met|left|bought|gave|had|did|knew|"
         r"thought|heard|felt|ran|sat|stood|wrote|spoke|drank|slept|lost|brought|paid|sold|won|began|broke|drove|flew|"
         r"fell|rode|sang|swam|threw|woke|wore|chose|forgot|hid|held|kept|led|meant|rang|sent|shook|spent|stole|taught|"
         r"understood|bit|built|caught|fought|grew|could|couldn['’]t|didn['’]t|wasn['’]t|weren['’]t|hadn['’]t)")
_AGO = (r"(?:yesterday|(?:\w+|a\s+few|a\s+couple\s+of)\s+(?:seconds?|minutes?|hours?|days?|weeks?|months?|years?|time|"
        r"while)\s+ago|last\s+(?:night|week|year|month|time|summer|winter|spring|autumn|weekend|morning|evening|monday|"
        r"tuesday|wednesday|thursday|friday|saturday|sunday))")
_MORE = (r"(?:more|less|fewer|better|worse|\w+ier|faster|bigger|smaller|harder|longer|sooner|later|higher|lower|older|"
         r"stronger|louder|closer|further|richer|smarter|younger|farther|fatter|thinner|darker|colder|warmer|hotter|"
         r"cheaper|deeper|greater|quicker|slower|nearer|wider)")
# Verbs and words before "if", "when", "who"... that ask a question rather than join a clause ("I don't know if...").
_ASK_IN = (r"know|knows|knew|wonder|wondered|wondering|ask|asks|asked|tell\s+me|told\s+me|sure|idea|remember|"
           r"understand|explain|guess|check|see|doubt")
# Words ending in -er before "than" that are no comparison.
_NO_COMP = (r"(?:rather|other|either|whether|neither|ever|never|over|under|after|order|water|corner|number|teacher|"
            r"mother|father|brother|sister|daughter|dinner|summer|winter|letter|matter|answer|paper|weather|together|"
            r"remember|whatever|however|whenever|wherever|whoever)")
_DET_PRON = r"(?:the|a|an|it|this|that|my|your|his|her|our|their|me|him|them|us)"

_PATTERNS_EN = [
    # A2
    ("because", "A2", "A reason with because",
     "Write your next action as one English sentence that says why, with 'because'.",
     "I open the window because it is hot.",
     r"^(?!\W*(?:because|cause|coz|cuz|cos|bcoz|bcuz|bcs|becoz|becuz|becos|bcos|bcz)\s+of\s+(?:[\w'’]+\W*){1,4}$).*?"
     r"(?:\bbecause\b|\bcause\s+(?:i|you|he|she|we|they|it|my|the|there|this)\b"
     r"|\b(?:coz|cuz|cos|bcoz|bcuz|bcs|becoz|becuz|becos|bcos|bcz)\s+\w+)"),
    ("so", "A2", "A result with so",
     "Write one English sentence that joins a fact and its result with 'so'.",
     "It was late, so we took a taxi.",
     r"\bso\s+(?:i|you|he|she|we|they|it|there|the|my|our|his|her|their)\s+\w+"
     # An order or a "let's" as the result, after a clause of two words or more ("It's late, so let's go").
     r"|\b\w+\s+[\w'’]+[,;]\s*so\s+(?:let['’]?s|let|please|just|don['’]t|go|come|leave|tell|take|give|call|wait|stop|"
     r"help|bring)\b"),
    ("but", "A2", "A contrast with but",
     "Write one English sentence that joins two different ideas with 'but'.",
     "I like coffee, but I don't like tea.",
     # "Everyone came but Dina": "but" is "except" (one word after it, an "everyone" before it).
     r"^(?!.*\bnot\s+only\b)(?!.*\b(?:everyone|everybody|everything|anyone|anybody|anything|nobody|nothing|no\s+one|"
     r"none|all)\b[^,;]*\bbut\s+[\w'’]+\W*$)"
     r".*?\b(?!(?:everyone|everybody|everything|anyone|anybody|anything|nobody|nothing|none|all|"
     r"last|help|nowhere|anywhere)\b)\w+[,;]?\s+but\s+(?!also\b)\w+"),
    ("when", "A2", "A time clause with when",
     "Write one English sentence that says what happens when something else happens, with 'when'.",
     "When I see her, I always smile.",
     r"^(?!.*\b(?:" + _ASK_IN + r"|since|say|said)\s+wh?en\b)(?!\W*wh?en\b.*\?\W*$).*?\bwh?en\s+"
     r"(?!(?:is|are|was|were|do|does|did|will|would|can|could|should|shall|may|might|must|have|has|had|not|to)\b)"
     r"\w+\s+\w+"),
    ("there_is", "A2", "There is, there are",
     "Describe something in this scene with 'there is' or 'there are'.",
     "There are two cups on the table.",
     r"(?:^\W*|\b(?!(?:sit|sits|sat|sitting|stand|stands|stood|standing|live|lives|lived|wait|waits|waiting|stay|stays|"
     r"stayed|over|out|up|down|back|in|from|right|go|goes|went|get|got|is|are|was|were|be|been|here)\b)\w+\W+)there"
     r"(?:\s+(?:is|are|was|were|isn['’]t|aren['’]t|wasn['’]t|weren['’]t|will\s+be|might\s+be|won['’]t\s+be|has\s+been|"
     r"have\s+been)\b|['’](?:s|re)\b)"
     r"|\b(?:is|are|was|were|isn['’]t|aren['’]t)\s+there\s+(?:a|an|any|some|no|many|much|enough|two|three|\w+s)\b"
     r"|\btheir\s+(?:is|are|was|were)\b"),
    ("would_like", "A2", "Would like to",
     "Say what you would like to do or have, with 'I'd like' or 'I want to'.",
     "I'd like to order a coffee, please.",
     r"\b(?:['’]d|would)\s+(?:really\s+|so\s+)?(?:like|love)\s+(?:to\s+)?\w+"
     r"|\bwould\s+(?:you|he|she|they|we)\s+(?:like|love)\s+\w+|\bwant(?:s|ed)?\s+to\s+\w+|\bwanna\s+\w+"),
    ("have_to", "A2", "Have to",
     "Say something you or someone has to do, with 'have to' or 'must'.",
     "I have to go to class now.",
     r"\b(?:have|hav|has|had|['’]ve)\s+(?:got\s+)?to\s+\w+|\b(?:gotta|hafta)\s+\w+|\bneed(?:s|ed)?\s+to\s+\w+"
     r"|\bmust(?:n['’]t|\s+not)?\s+(?!have\s+(?:not\s+|never\s+|already\s+|just\s+)?" + _PPART + r"\b|['’]ve\b"
     r"|be\s+(?:so\s+|very\s+|really\s+)?(?:tired|exhausted|hungry|starving|thirsty|sleepy|joking|kidding|crazy|mad|"
     r"new|mistaken|lost|lonely|sad|upset|worried|nervous|scared|cold|freezing|sick|bored|confused|the|a|an|my|your|"
     r"his|her|their|our)\b)\w+"),
    ("past_time", "A2", "The past with a time word",
     "Tell something that happened, with 'yesterday', 'ago' or 'last ...'.",
     "I met him two days ago.",
     r"\b" + _PAST + r"\b[^.!?]*?\b" + _AGO + r"\b|\b" + _AGO + r"\b[^.!?]*?\b" + _PAST + r"\b"
     r"|^\W*" + _AGO + r"\W+(?:i|you|he|she|we|they|it|my\s+\w+|the\s+\w+|\w+)\s+\w+"),
    ("polite", "A2", "A polite request",
     "Ask someone in this scene for something politely, with 'Could you' or 'Can you'.",
     "Could you help me with my bag, please?",
     r"(?:^\W*|[,;:]\s*|\b(?:please|pls|plz|so|and|but|then|now|also|maybe|hey|sorry|excuse\s+me|hi|hello)\s+)"
     r"(?:could|cud|can|would|will)\s+(?:you|u)\s+(?:please\s+|pls\s+|maybe\s+|possibly\s+)?"
     r"(?!(?:be|believe|imagine|like|love|not)\b)\w+"
     r"|\b(?:would|do)\s+(?:you|u)\s+mind\b"
     r"|(?:^\W*|[,;:]\s*|\b(?:please|so|and|but|then|now|hey|sorry|excuse\s+me|hi|hello)\s+)(?:could|can|may)\s+i\s+"
     r"(?:please\s+)?(?:have|get|ask|borrow|sit|use|try|see|come|take|order|pay|leave|join|speak|talk)\b"),
    ("too_enough", "A2", "Too and enough",
     "Write one English sentence with 'too ... to' or '... enough to'.",
     "The bag is too heavy to carry.",
     r"\btoo+\s+(?:\w+\s+)?\w+\s+(?:to|for)\s+\w+|\b\w+\s+enough\s+(?:to|for)\s+\w+|\benough\s+\w+\s+(?:to|for)\s+\w+"),
    # B1
    ("first_cond", "B1", "First conditional",
     "Write one English sentence with 'if' and 'will': what happens if something comes true.",
     "If it rains, we'll stay inside.",
     r"^(?!.*\b(?:" + _ASK_IN + r")\s+(?:if|whether)\b)(?:.*?\bif\s[^.!?]*?(?:\bwill|['’]ll|\bwon['’]t)\b"
     r"|.*?\b(?:will|won['’]t)\b[^.!?]*?\bif\s|.*?['’]ll\b[^.!?]*?\bif\s)"),
    ("comparative", "B1", "A comparison",
     "Compare two things or people in one English sentence, with '...er than' or 'more ... than'.",
     "This café is cheaper than the one on the corner.",
     r"\b(?!" + _NO_COMP + r"\b)(?:\w+er|more\s+\w+|less\s+\w+|better|worse)\s+than\b"
     r"|\b(?!" + _NO_COMP + r"\b)(?:\w+er|more\s+\w+|less\s+\w+|better|worse)\s+then\s+(?:me|you|him|her|us|them|mine|"
     r"yours|his|hers|ours|theirs|the|my|your|our|their|before|yesterday|\w+['’]s)\b"
     r"|\b(?:more|less)\s+than\b(?!\s+(?:\d+|one|two|three|four|five|ten|a\s+(?:hundred|thousand|million))\b)"
     r"|\bas\s+(?!(?:well|soon|long|far|much|many|usual|always|if|though|for)\b)\w+\s+as\b"),
    ("going_to", "B1", "Going to",
     "Say what you are going to do next, with 'going to'.",
     "I'm going to ask her about the exam.",
     r"\b(?:(?:am|is|are|['’]m|['’]s|['’]re|was|were)\s+(?:not\s+|just\s+|really\s+|never\s+|also\s+|still\s+)?"
     r"|(?:i|you|he|she|we|they)\s+)go(?:ing|in['’]?)\s+to\s+"
     r"(?!(?:the|a|an|my|your|his|her|its|our|their|this|that|these|those|school|work|bed|church|town|class)\b)"
     r"(?-i:[a-z])\w*|\bgonna\s+\w+"),
    ("present_perfect", "B1", "Present perfect",
     "Write one English sentence with 'have' + a past participle (I have seen, she has never been...).",
     "I have never seen this place before.",
     r"(?<!\bwould\s)(?<!\bcould\s)(?<!\bshould\s)(?<!\bmight\s)(?<!\bmust\s)(?<!\bmay\s)(?<!\bto\s)(?<!\bnot\s)"
     r"(?<!n['’]t\s)(?<!would)(?<!could)(?<!should)(?<!might)(?<!must)"
     r"\b(?:have|has|['’]ve|haven['’]t|hasn['’]t)\s+(?:never\s+|already\s+|just\s+|ever\s+|not\s+|always\s+|"
     r"finally\s+|recently\s+|really\s+|also\s+)?(?!(?:got|" + _NOT_PART[3:-1] + r")\b)" + _PPART + r"\b"
     r"|['’]s\s+(?:never\s+|already\s+|just\s+)?(?:been|gone|done|had)\b"
     r"|\b(?:have|has|haven['’]t|hasn['’]t)\s+(?:i|you|he|she|it|we|they)\s+(?:ever\s+|never\s+|already\s+|just\s+|"
     r"really\s+)?(?!(?:got|" + _NOT_PART[3:-1] + r")\b)" + _PPART + r"\b"
     r"|\b(?:i|you|he|she|it|we|they)\s+(?:have|has|['’]ve)\s+(?:never\s+|already\s+|just\s+|ever\s+|not\s+)?"
     + _BASE_VERB + r"\b"
     r"|\b(?:have|has)\s+(?:i|you|he|she|it|we|they)\s+(?:ever\s+|never\s+|already\s+|just\s+)?" + _BASE_VERB + r"\b"),
    ("used_to", "B1", "Used to",
     "Tell something that was true before but is not now, with 'used to'.",
     "I used to live in Jakarta.",
     r"(?<!['’])\b(?!(?:am|is|are|was|were|be|been|being|get|gets|got|getting|not)\b)\w+\s+used\s+to\s+"
     r"(?!" + _DET_PRON + r"\b)(?!\w{3,}ing\b)\w+"
     r"|\b(?:i|you|he|she|we|they)\s+use\s+to\s+(?!" + _DET_PRON + r"\b)(?!\w{3,}ing\b)\w+"
     r"|\bdid\s+(?:i|you|he|she|we|they)\s+used?\s+to\s+\w+"
     r"|\b(?:didn['’]t|did\s+not|never)\s+use\s+to\b"),
    ("relative", "B1", "A relative clause",
     "Describe a person or thing with 'who', 'which' or 'that'.",
     "That's the woman who sold me the ticket.",
     r"\b(?!(?:" + _ASK_IN + r"|tell|told|matter|forgot|forget|saw|show|care|mind|and|or|but|so)\b)\w+,?\s+"
     r"(?:who|which|whom)\s+(?!(?:is|are|was|were|do|does|did)\s+(?:it|this|that|you|he|she|they)\b)\w+"
     r"|(?<!\btold\s)(?<!\btell\s)(?<!\btells\s)(?<!\bshow\s)(?<!\bshowed\s)(?<!\bask\s)(?<!\basked\s)"
     r"(?<!\bremind\s)(?<!\breminded\s)(?<!\bteach\s)(?<!\btaught\s)(?<!\bwarn\s)(?<!\bwarned\s)(?<!\bpromise\s)"
     r"(?<!\bpromised\s)(?<!\bsuch\s)"
     r"\b(?:the|a|an|this|that|my|your|his|her|our|their|some|every|any)\s+\w+\s+that\s+"
     r"(?:i|you|he|she|we|they|is|are|was|were|has|have|had|can|could|will|would|\w+s|\w+ed)\b"
     r"|\b(?:something|anything|everything|nothing|someone|anyone|everyone|somebody|anybody|everybody|nobody|people|"
     r"one|thing|place|person)\s+that\s+(?:i|you|he|she|we|they|is|are|was|were|has|have|had|can|could|will|would|"
     r"makes|made)\b"
     r"|\bit(?:\s+is|\s+was|['’]s)\s+(?:not\s+)?(?:only\s+)?(?-i:[A-Z])\w+\s+that\s+\w+"),
    ("although", "B1", "Although",
     "Write one English sentence with 'although' or 'even though'.",
     "Although I was tired, I went to the party.",
     r"\balthough\b|\balt(?:ho|hou)\s+\w+|\beven\s*(?:though|tho|thou)\b"
     r"|(?<!\bas\s)\b(?:though|tho)\s+(?:i|you|he|she|we|they|it|the|my|there|his|her|our|their|this|that)\s+\w+"),
    ("unless", "B1", "Unless",
     "Write one English sentence with 'unless'.",
     "I won't go unless you come with me.",
     r"\bunless\s+\w+"),
    ("second_cond", "B1", "Second conditional",
     "Imagine something that is not true now, with 'if' and 'would' (If I were..., I would...).",
     "If I were rich, I would buy this whole café.",
     r"\bif\s+[^.!?]*?\b" + _IF_PAST + r"\b[^.!?]*?" + _WOULD + r"(?:n['’]t|\s+not)?\s+(?!(?:have|not)\b|['’]ve\b)\w+"
     r"|" + _WOULD + r"(?:n['’]t|\s+not)?\s+(?!(?:have|not)\b|['’]ve\b)\w+[^.!?]*?\bif\s+[^.!?]*?\b" + _IF_PAST
     + r"\b"),
    ("passive", "B1", "The passive",
     "Write one English sentence about what is or was done to something (The door was opened...).",
     "The window was broken by the storm.",
     r"\b(?:am|is|are|was|were|be|been|being)\s+(?:not\s+|being\s+|already\s+|just\s+|never\s+|also\s+|"
     r"always\s+)?(?!" + _ADJ_ED + r"\b)" + _PASSIVE_PART + r"\b"
     # "get lost", "got stuck": no one did it to them.
     r"|\b(?:get|gets|got|getting)\s+(?:not\s+|already\s+|just\s+|never\s+|also\s+|always\s+)?"
     r"(?!(?:" + _ADJ_ED[3:-1] + r"|lost|stuck|started|dressed|drunk|engaged)\b)" + _PASSIVE_PART + r"\b"
     r"|['’](?:s|re|m)\s+(?:not\s+|being\s+|already\s+|just\s+|never\s+|also\s+|always\s+)?(?!" + _ADJ_ED + r"\b)"
     + _PASSIVE_PART + r"\b"
     r"|\b(?:is|are|was|were|be|been)\s+used\s+to\s+(?!" + _DET_PRON + r"\b)(?!\w{3,}ing\b)\w+"
     r"|\b(?:is|are|was|were|be|been|get|got)\s+" + _PASSIVE_ERR + r"\s+by\b"),
    ("reported", "B1", "Reported speech",
     "Tell what someone said, without quote marks (She said that she was...).",
     "She said that she was too busy.",
     r"\b(?:said(?!\s+to\s+(?:have|be)\b)|told\s+\w+(?:\s+\w+)?|explained|mentioned|promised|admitted|replied|answered"
     r"|asked(?:\s+\w+){0,2}\s+(?:if|whether|where|when|why|how|what|who|which))\s+(?:that\s+)?(?:\w+\s+){1,3}?"
     r"(?:was|were|had|would|could|should|might|did|didn['’]t|wasn['’]t|weren['’]t|wanted|needed|liked|knew|will|"
     r"won['’]t|is|are|can|has|\w{2,}ed)\b"
     r"|\b(?:said|told\s+\w+)\s+(?:that\s+)?(?:i|you|he|she|we|they|it)\s+(?:\w+\s+)?" + _PAST + r"\b"
     r"|\b(?:said|told\s+\w+)\s+that\s+(?:the|my|your|his|her|our|their)\s+(?:\w+\s+)?\w+\s+\w+"),
    ("rather", "B1", "I'd rather",
     "Say what you would prefer, with 'I'd rather' or 'I would prefer'.",
     "I'd rather walk than take the bus.",
     r"(?:['’]d|\bwould)\s+(?:much\s+)?(?:rather|prefer)\b"),
    ("indirect_q", "B1", "An indirect question",
     "Ask something politely in a longer way (Do you know where...?).",
     "Do you know where the library is?",
     r"\b(?:know|tell\s+me|wonder(?:ing)?|ask(?:ed)?(?:\s+\w+){0,2}|idea|sure|remember|explain|understand)\s+"
     r"(?:if|whether|where|when|why|how|what|who|whose|which)\s+(?!to\b)"
     r"(?:i|you|he|she|we|they|it|the|this|that|there|my|your|his|her|our|their|\w+)\s+\w+"),
    # B2
    ("third_cond", "B2", "Third conditional",
     "Imagine the past going another way, with 'if ... had' and 'would have'.",
     "If I had known, I would have come earlier.",
     r"\bif\s+[^.!?]*?(?:\bhad|['’]d|\bhadn['’]t|\bwould\s+have|\bwould['’]ve)\s+(?:not\s+|never\s+)?\w+[^.!?]*?"
     r"\b(?:would|could|might|should)(?:n['’]t|\s+not)?(?:\s+have|['’]ve)\b"
     r"|\b(?:would|could|might)(?:n['’]t|\s+not)?(?:\s+have|['’]ve)\s+\w+[^.!?]*?\bif\s+[^.!?]*?"
     r"\b(?:had|hadn['’]t|would\s+have)\s+"
     # The past simple where the past perfect belongs ("If I knew, I would have come"): a try that counts.
     r"|\bif\s+[^.!?]*?\b" + _IF_PAST + r"\b[^.!?]*?\b(?:would|could|might)(?:n['’]t|\s+not)?(?:\s+have|['’]ve)\s+"
     + _PPART + r"\b"),
    ("past_perfect", "B2", "Past perfect",
     "Tell what had already happened before something else, with 'had' + a past participle.",
     "When we arrived, the train had already left.",
     r"\b(?:had|hadn['’]t)\s+(?:never\s+|already\s+|just\s+|not\s+|ever\s+|always\s+|only\s+|finally\s+|really\s+|"
     r"also\s+)?(?!(?:got|used)\s+to\b)(?!" + _NOT_PART + r"\b)" + _PPART + r"\b"
     r"|['’]d\s+(?:never\s+|already\s+|just\s+)?(?:been|done|seen|gone|made|left|lost|forgotten|\w{2,}ed)\b"
     r"(?!\s+to\b)"
     r"|^\W*(?:had|hadn['’]t)\s+(?:i|you|he|she|we|they|it|the\s+\w+)\s+(?:never\s+|already\s+|just\s+|not\s+|"
     r"ever\s+|only\s+)?" + _PPART + r"\b"
     r"|\b(?:hardly|scarcely|barely|no\s+sooner|never|seldom|rarely)\s+had\s+(?:i|you|he|she|we|they|it|the\s+\w+)\s+"
     r"(?:\w+\s+)?" + _PPART + r"\b"
     r"|\b(?:i|you|he|she|we|they|it)\s+(?:had|hadn['’]t)\s+(?:never\s+|already\s+|just\s+|not\s+|ever\s+)?"
     + _BASE_VERB + r"\b"),
    ("whose_where", "B2", "Whose and where",
     "Describe a person or place with 'whose' or 'where' (the café where we met...).",
     "This is the café where we first met.",
     r"(?<!\bask\s)(?<!\basked\s)(?<!\basks\s)(?<!\btell\s)(?<!\btold\s)(?<!\bshow\s)(?<!\bshowed\s)"
     r"\b(?!(?:" + _ASK_IN + r"|asks|tell|told|show|showed)\b)\w+,?\s+whose\s+\w+"
     r"|(?<!\bask\s)(?<!\basked\s)(?<!\basks\s)(?<!\btell\s)(?<!\btold\s)(?<!\btells\s)"
     r"\b(?:the|a|an|this|that|my|your|his|her|our|their)\s+(?:\w+\s+)?\w+,?\s+"
     r"(?:where\s+(?:i|you|he|she|we|they|it|people|the|my|our|your|everyone|nobody|someone)"
     r"|were\s+(?:i|you|he|she|we|they)(?!\s+(?:are|were|was|is)\b))\s+\w+"),
    ("wish", "B2", "I wish",
     "Say what you wish were different, with 'I wish' (I wish I had...).",
     "I wish I had more time.",
     r"\bwh?ish(?:ed|es)?\s+(?:that\s+)?(?:i|you|he|she|we|they|it|there|the|my|our|people)\s+(?:\w+\s+)?"
     r"(?:was|were|had|could|would|knew|did|didn['’]t|wasn['’]t|weren['’]t|hadn['’]t|couldn['’]t|wouldn['’]t|went|"
     r"saw|came|got|made|spoke|took|gave|found|felt|left|met|ran|sat|wrote|understood|lost|bought|brought|told|said|"
     r"thought|heard|\w{2,}ed)\b"
     r"|\bwh?ish(?:ed|es)?\s+(?:that\s+)?(?:i|we)\s+(?:have|has|can|am|is|are|will)\b|\bif\s+only\s+\w+"),
    ("modal_perfect", "B2", "Should have, might have",
     "Talk about the past with 'should have', 'must have' or 'might have'.",
     "You should have told me earlier.",
     r"\b(?:should|must|might|may|could|ought\s+to)(?:n['’]t|\s+not)?(?:\s+have|['’]ve|\s+of)\s+"
     r"(?:not\s+|never\s+|already\s+|just\s+|really\s+|probably\s+|definitely\s+|easily\s+|even\s+|also\s+|"
     r"totally\s+)?(?:" + _PART + "|" + _ERR_PART + "|" + _BASE + r")\b"
     r"|\b(?:shoulda|coulda|musta|mighta)\s+\w+"),
    ("not_only", "B2", "Not only ... but also",
     "Write one English sentence with 'not only ... but (also)'.",
     "She is not only smart but also very kind.",
     r"\bnot\s+only\b[^.!?]*?\bbut\b"),
    ("so_that", "B2", "So ... that",
     "Write one English sentence with 'so ... that' or 'such a ... that'.",
     "It was so cold that we stayed inside.",
     r"\b(?:so+\s+(?:\w+\s+)?\w+|such\s+(?:a\s+|an\s+)?(?:\w+\s+){0,2}\w+)\s+that\s+(?:i|you|he|she|we|they|it|the|my|"
     r"there|nobody|everyone|no\s+one|people)\b"
     # "that" left out: a result that could not or nearly did not happen ("so tired I couldn't think").
     r"|\bso+\s+(?!that\b)(?:\w+\s+)?\w+\s+(?:i|you|he|she|we|they|it|everyone|nobody|people)\s+"
     r"(?:could(?:n['’]t|\s+not)?|can['’]t|cannot|can\s+not|didn['’]t|almost|nearly|had\s+to)\b"),
    ("the_more", "B2", "The more ..., the more",
     "Write one English sentence with 'the more ..., the more' (or 'the better').",
     "The more I practise, the better I get.",
     r"\bthe\s+" + _MORE + r"\s+(?!the\b)\w[^.!?]*?,?\s*\bthe\s+" + _MORE + r"\b"
     r"|^\W*(?:more|less)\s+(?:i|you|he|she|we|they)\s+\w+[^.!?]*?\b(?:more|less)\s+(?:i|you|he|she|we|they)\b"),
    ("no_matter", "B2", "No matter what",
     "Write one English sentence with 'no matter what/how' or 'whatever'.",
     "No matter what happens, I'll stay with you.",
     r"\bno\s+matt?er\s+(?:how|what|who|where|when|why|if|which)\b"
     r"|\b(?:whatever|whoever|wherever|whenever|however\s+(?:much|hard|long|many))\s+(?:i|you|he|she|we|they|it|the|"
     r"my|happens)\b"),
    # C1
    ("participle", "C1", "A participle clause",
     "Start one English sentence with an -ing or -ed clause (Walking to the door, I...).",
     "Walking to the door, I hear someone laugh.",
     r"^\W*(?:having\s+(?:not\s+)?\w+|(?:being|(?:not\s+)?(?!(?:something|nothing|anything|everything|morning|evening|"
     r"during|king|thing|ring|bring|sing|spring|string|wing|ceiling|building|darling|pudding|wedding|meeting|ending|"
     r"beginning|amazing|interesting|boring|exciting|surprising|annoying|embarrassing|disappointing|shocking|"
     r"confusing|relaxing|charming|stunning|frightening|terrifying|tiring|according|including|regarding|concerning|"
     # An -ing word with its own verb before the comma is the subject ("Being late is bad, I know"): no clause.
     r"excluding|following|pending)\b)\w{3,}ing)\b(?:(?!\b(?:is|are|was|were|makes|made)\b)[^,.!?]){0,80},"
     # A participle that is also the base form starts an order ("Come on, ...", "Put it down, ...").
     r"|(?!(?:" + _NOT_PART[3:-1] + r"|come|become|run|put|let|shut|cut|hit)\b)" + _PART
     + r"\s+(?:by|in|with|from|at|for|after|of|on|into|about|over|under)\b[^,.!?]{0,80},)"),
    ("inversion", "C1", "Inversion",
     "Start one English sentence with 'Never have I...', 'Rarely do...' or 'Not only did...'.",
     "Never have I seen such a beautiful sunset.",
     r"^\W*(?:never(?:\s+before)?|rarely|seldom|hardly|scarcely|little|no\s+sooner|not\s+once|not\s+only|nowhere|"
     r"at\s+no\s+time|under\s+no\s+circumstances|only\s+(?:then|later|now|once|after\s+\w+|when\s+\w+(?:\s+\w+)?))"
     r"(?:\s+in\s+(?:all\s+)?(?:my|his|her|our|their|your|the)(?:\s+\w+){1,3}?)?"
     r"\s*,?\s*(?:have|has|had|did|do|does|was|were|is|are|will|would|could|can|should|shall|might|must)\s+"
     r"(?:i|you|he|she|we|they|it|there|the|my|anyone|nobody|someone)\b"),
    ("cleft", "C1", "A cleft sentence",
     "Put weight on one part, with 'What I need is...' or 'It was ... who...'.",
     "What I really need is a strong coffee.",
     r"^\W*(?:all\s+)?what\s+(?:i|you|he|she|we|they)\s+(?:[\w'’]+\s+){0,4}?(?:is|was)\b"
     r"|^(?![^?]*\?)\W*what\s+(?!(?:is|was|does|did|has|had|do|are|were)\b)\w+(?:s|ed)\s+(?:[\w'’]+\s+){0,4}?"
     r"(?:is|was)\b"
     r"|\bit(?:\s+is|\s+was|['’]s)\s+(?:not\s+)?(?:only\s+)?(?-i:[A-Z])\w+\s+(?:who|that)\s+"
     r"(?!(?:is|was)\s+(?:so|too|very)\b)\w+"
     r"|\bit(?:\s+is|\s+was|['’]s)\s+(?:not\s+)?(?:only\s+)?"
     r"(?:the|my|your|his|her|our|their|this|that|you|him|me|us|them)"
     r"\s+(?:\w+\s+){0,3}?(?:who|that)\s+(?!(?:is|was)\s+(?:so|too|very)\b)\w+"
     r"|\bit(?:\s+is|\s+was|['’]s)\s+(?:not\s+)?(?:only\s+)?"
     r"(?:in|at|on|from|because\s+of|after|before|during|with|for)\s+"
     r"(?:\w+\s+){0,3}?that\s+(?:i|you|he|she|we|they|it|the|my)\b"),
    ("had_i", "C1", "Had I known...",
     "Start one English sentence with 'Had I...', 'Were I...' or 'Should you...' instead of 'if'.",
     "Had I known, I would have come earlier.",
     r"^\W*(?:had|were|should)\s+(?:i|you|he|she|we|they|it|the|my|anyone)\s+(?:not\s+)?\w+[^.!?]*?,[^.!?]*?"
     r"(?:\bwould|\bcould|\bmight|['’]d|\bwill|['’]ll|\bplease|\bcall|\blet|\btell|\bcome|\bask)\b"),
    ("perfect_inf", "C1", "Seems to have done",
     "Write one English sentence with 'seems to have' or 'is said to have' + a past participle.",
     "She seems to have forgotten our meeting.",
     r"\b(?:seems?|seemed|appears?|appeared|said|supposed|expected|believed|thought|known|likely|happy|glad|sorry|"
     r"lucky|pretend(?:s|ed)?|claim(?:s|ed)?)\s+(?:not\s+)?to\s+(?:have|has)\s+(?:not\s+|never\s+|already\s+|just\s+|"
     r"really\s+|finally\s+|all\s+)?(?:" + _PART + "|" + _ERR_PART + "|" + _BASE + r")\b"),
    ("high_time", "C1", "It's high time",
     "Say that something should happen now, with 'It's (high) time we...'.",
     "It's high time we left this place.",
     r"\bit(?:['’]?s|\s+is|\s+was)\s+(?:high\s+|about\s+)?time\s+(?:i|we|you|he|she|they|somebody|someone|everyone)\s+"
     r"\w+"),
]
GAME_PATTERNS = {"en": [{"id": f"en_{k}", "band": b, "title": t, "goal": g, "example": ex, "re": rx}
                        for k, b, t, g, ex, rx in _PATTERNS_EN]}

# Keyword typos the pattern judge forgives (en_fix_keywords): the keywords of the patterns with 5+ letters ("though"
# and "wish" are too short to guess safely).
_EN_KEYWORDS = ("because", "although", "unless", "which", "whose", "where", "there", "would", "could", "should", "might",
                "rather", "prefer", "enough", "going", "yesterday", "matter", "whatever", "whenever", "wherever",
                "however", "whoever", "seems")
# Real English words one edit from a keyword that the frequency list (Zipf 4.0 and up) leaves out: wordfreq gives them
# Zipf 3.0 to 4.0, so they are never "fixed" ("hose" stays "hose", "goin" stays "goin").
_EN_NEAR_REAL = frozenset("whore hose whos theres theyre ther mould gould shoulda wight mather prefers goin gong batter "
                          "matte mater matteo fatter whomever stems seams deems whish".split())
# Contractions written without the apostrophe (always the contraction in a chat).
_EN_APOS = {"im": "i'm", "ive": "i've", "youre": "you're", "youve": "you've", "theyre": "they're", "theyve": "they've",
            "weve": "we've", "dont": "don't", "doesnt": "doesn't", "didnt": "didn't", "cant": "can't", "wont": "won't",
            "isnt": "isn't", "arent": "aren't", "wasnt": "wasn't", "werent": "weren't", "hasnt": "hasn't",
            "havent": "haven't", "hadnt": "hadn't", "wouldnt": "wouldn't", "couldnt": "couldn't",
            "shouldnt": "shouldn't", "theres": "there's", "thats": "that's", "whats": "what's"}


def _en_one_edit(a, b):
    """a and b differ by one edit: a letter added, dropped or changed, or two neighbours swapped."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        diff = [i for i in range(len(a)) if a[i] != b[i]]
        return len(diff) == 1 or (len(diff) == 2 and diff[1] == diff[0] + 1 and a[diff[0]] == b[diff[1]]
                                  and a[diff[1]] == b[diff[0]])
    s, t = (a, b) if len(a) < len(b) else (b, a)
    i = next((k for k in range(len(s)) if s[k] != t[k]), len(s))
    return s[i:] == t[i + 1:]


def en_fix_keywords(text):
    """A text with the keyword typos of the English pattern judge fixed (no model): a word one edit from a keyword of
    the patterns ("becuase", "althought", "unles", "wich", "woud") becomes the keyword, and a contraction written
    without its apostrophe gets it back ("Im", "dont", "theres"; "id" only before rather/like/love/prefer). A real word
    is never changed ("thought", "were", "father": in the frequency list, Zipf 3.0 or more), nor a word one edit from
    two keywords. The first letter keeps its case."""
    def case(word, new):
        return new[:1].upper() + new[1:] if word[:1].isupper() else new

    def fix(m):
        word = m.group(0)
        w = word.lower()
        if w in _EN_APOS:
            return case(word, _EN_APOS[w])
        if w == "id" and re.match(r"\s+(?:rather|like|love|prefer)\b", m.string[m.end():], re.I):
            return case(word, "i'd")
        if len(w) < 4 or w in _EN_KEYWORDS or w in _EN_NEAR_REAL or any(Freq.zipf(w, code) for code in Freq.LANGS):
            return word
        near = [k for k in _EN_KEYWORDS if _en_one_edit(w, k)]
        return case(word, near[0]) if len(near) == 1 else word
    return re.sub(r"[A-Za-z]+(?:['’][A-Za-z]+)?", fix, str(text or ""))

