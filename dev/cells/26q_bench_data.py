# The bench's built-in material (BenchMixin). Sentences as an Indonesian learner writes them (German A0-B1, English
# B1), each with its one known mistake: "span" (the learner's wrong words, as written), "fix" (the right form, for the
# reader of a result) and "type" (from Learner.GRAMMAR_TYPES). The last ten are right ("span" and "type" empty): a
# change to one of them is a false alarm.
BENCH_CORRECTIONS = [
    # German: word order
    {"id": "de01", "lang": "de", "text": "Gestern ich habe Pizza gegessen.", "span": "ich habe", "fix": "habe ich",
     "type": "word_order"},
    {"id": "de02", "lang": "de", "text": "Ich weiß nicht, wo ist der Bahnhof.", "span": "ist der Bahnhof",
     "fix": "der Bahnhof ist", "type": "word_order"},
    {"id": "de03", "lang": "de", "text": "Heute ich gehe nicht zur Arbeit.", "span": "ich gehe", "fix": "gehe ich",
     "type": "word_order"},
    # German: article
    {"id": "de04", "lang": "de", "text": "Ich habe einen Schwester.", "span": "einen", "fix": "eine", "type": "article"},
    {"id": "de05", "lang": "de", "text": "Der Sonne scheint heute schön.", "span": "Der", "fix": "Die", "type": "article"},
    {"id": "de06", "lang": "de", "text": "Ich brauche ein Tasche für die Reise.", "span": "ein", "fix": "eine",
     "type": "article"},
    # German: case
    {"id": "de07", "lang": "de", "text": "Ich fahre mit der Bus zur Uni.", "span": "der", "fix": "dem", "type": "case"},
    {"id": "de08", "lang": "de", "text": "Ich gebe die Frau das Buch.", "span": "die", "fix": "der", "type": "case"},
    {"id": "de09", "lang": "de", "text": "Wir warten auf dem Zug.", "span": "dem", "fix": "den", "type": "case"},
    {"id": "de10", "lang": "de", "text": "Ich danke dich für die Hilfe.", "span": "dich", "fix": "dir", "type": "case"},
    # German: verb form
    {"id": "de11", "lang": "de", "text": "Er haben keine Zeit heute.", "span": "haben", "fix": "hat",
     "type": "verb_form"},
    {"id": "de12", "lang": "de", "text": "Kannst du mir hilfst?", "span": "hilfst", "fix": "helfen", "type": "verb_form"},
    {"id": "de13", "lang": "de", "text": "Ich bin gestern nach Hause gegeht.", "span": "gegeht", "fix": "gegangen",
     "type": "verb_form"},
    # German: tense
    {"id": "de14", "lang": "de", "text": "Vor zwei Tagen kaufe ich ein Handy.", "span": "kaufe",
     "fix": "habe ich ein Handy gekauft", "type": "tense"},
    {"id": "de15", "lang": "de", "text": "Letztes Jahr wohne ich in Jakarta.", "span": "wohne", "fix": "habe ich gewohnt",
     "type": "tense"},
    {"id": "de16", "lang": "de", "text": "Gestern Abend esse ich mit meiner Familie.", "span": "esse",
     "fix": "habe ich gegessen", "type": "tense"},
    # German: preposition
    {"id": "de17", "lang": "de", "text": "Morgen fahre ich in Berlin.", "span": "in", "fix": "nach",
     "type": "preposition"},
    {"id": "de18", "lang": "de", "text": "Ich warte für den Bus.", "span": "für", "fix": "auf", "type": "preposition"},
    {"id": "de19", "lang": "de", "text": "Ich komme von Indonesien.", "span": "von", "fix": "aus", "type": "preposition"},
    # German: spelling
    {"id": "de20", "lang": "de", "text": "Ich trinke gerne Kafee am Morgen.", "span": "Kafee", "fix": "Kaffee",
     "type": "spelling"},
    {"id": "de21", "lang": "de", "text": "Das ist sehr schwirig für mich.", "span": "schwirig", "fix": "schwierig",
     "type": "spelling"},
    {"id": "de22", "lang": "de", "text": "Heute muss ich lange arbeitten.", "span": "arbeitten", "fix": "arbeiten",
     "type": "spelling"},
    # German: word choice
    {"id": "de23", "lang": "de", "text": "Ich weiß Lisa schon lange.", "span": "weiß", "fix": "kenne",
     "type": "word_choice"},
    {"id": "de24", "lang": "de", "text": "Das Essen war lecker, ich bin voll.", "span": "voll", "fix": "satt",
     "type": "word_choice"},
    {"id": "de25", "lang": "de", "text": "Mein Bruder ist sehr lang.", "span": "lang", "fix": "groß",
     "type": "word_choice"},
    # English: tense
    {"id": "en01", "lang": "en", "text": "Yesterday I go to the market with my mother.", "span": "go", "fix": "went",
     "type": "tense"},
    {"id": "en02", "lang": "en", "text": "Last week we watch a movie at the cinema.", "span": "watch", "fix": "watched",
     "type": "tense"},
    {"id": "en03", "lang": "en", "text": "I live here since 2020.", "span": "live", "fix": "have lived", "type": "tense"},
    # English: article
    {"id": "en04", "lang": "en", "text": "She is teacher at my school.", "span": "is teacher", "fix": "is a teacher",
     "type": "article"},
    {"id": "en05", "lang": "en", "text": "I want to buy a umbrella.", "span": "a", "fix": "an", "type": "article"},
    {"id": "en06", "lang": "en", "text": "The life in Jakarta is very busy.", "span": "The", "fix": "(no word)",
     "type": "article"},
    # English: preposition
    {"id": "en07", "lang": "en", "text": "We discussed about the plan yesterday.", "span": "about", "fix": "(no word)",
     "type": "preposition"},
    {"id": "en08", "lang": "en", "text": "I am good in cooking.", "span": "in", "fix": "at", "type": "preposition"},
    {"id": "en09", "lang": "en", "text": "She arrived to the airport late.", "span": "to", "fix": "at",
     "type": "preposition"},
    # English: word order
    {"id": "en10", "lang": "en", "text": "I very like this song.", "span": "very like", "fix": "really like",
     "type": "word_order"},
    {"id": "en11", "lang": "en", "text": "Can you tell me where is the station?", "span": "is the station",
     "fix": "the station is", "type": "word_order"},
    {"id": "en12", "lang": "en", "text": "I always am late on Monday.", "span": "always am", "fix": "am always",
     "type": "word_order"},
    # English: verb form
    {"id": "en13", "lang": "en", "text": "He can speaks English very well.", "span": "speaks", "fix": "speak",
     "type": "verb_form"},
    {"id": "en14", "lang": "en", "text": "I am interesting in music.", "span": "interesting", "fix": "interested",
     "type": "verb_form"},
    {"id": "en15", "lang": "en", "text": "She didn't came to class today.", "span": "came", "fix": "come",
     "type": "verb_form"},
    # English: agreement
    {"id": "en16", "lang": "en", "text": "He don't like spicy food.", "span": "don't", "fix": "doesn't",
     "type": "agreement"},
    {"id": "en17", "lang": "en", "text": "My friends lives near the campus.", "span": "lives", "fix": "live",
     "type": "agreement"},
    {"id": "en18", "lang": "en", "text": "There is many people at the station.", "span": "is", "fix": "are",
     "type": "agreement"},
    {"id": "en19", "lang": "en", "text": "My sister have two cats.", "span": "have", "fix": "has", "type": "agreement"},
    # English: spelling
    {"id": "en20", "lang": "en", "text": "I recieved your message this morning.", "span": "recieved", "fix": "received",
     "type": "spelling"},
    {"id": "en21", "lang": "en", "text": "This place is very beautifull.", "span": "beautifull", "fix": "beautiful",
     "type": "spelling"},
    {"id": "en22", "lang": "en", "text": "I will meet you tommorow at the cafe.", "span": "tommorow", "fix": "tomorrow",
     "type": "spelling"},
    # English: word choice
    {"id": "en23", "lang": "en", "text": "Please borrow me your pen.", "span": "borrow", "fix": "lend",
     "type": "word_choice"},
    {"id": "en24", "lang": "en", "text": "I will make my homework tonight.", "span": "make", "fix": "do",
     "type": "word_choice"},
    {"id": "en25", "lang": "en", "text": "Can you open the lamp? It is dark here.", "span": "open", "fix": "turn on",
     "type": "word_choice"},
    # right sentences: nothing to fix
    {"id": "ok01", "lang": "de", "text": "Ich heiße Rina und ich komme aus Indonesien.", "span": "", "fix": "",
     "type": ""},
    {"id": "ok02", "lang": "de", "text": "Kannst du mir bitte helfen?", "span": "", "fix": "", "type": ""},
    {"id": "ok03", "lang": "de", "text": "Ich trinke gern Tee mit Milch.", "span": "", "fix": "", "type": ""},
    {"id": "ok04", "lang": "de", "text": "Wir treffen uns morgen um acht Uhr.", "span": "", "fix": "", "type": ""},
    {"id": "ok05", "lang": "de", "text": "Das Wetter ist heute schön.", "span": "", "fix": "", "type": ""},
    {"id": "ok06", "lang": "en", "text": "Could you tell me where the station is?", "span": "", "fix": "", "type": ""},
    {"id": "ok07", "lang": "en", "text": "I have lived in Bandung for three years.", "span": "", "fix": "", "type": ""},
    {"id": "ok08", "lang": "en", "text": "She works at a small cafe near my house.", "span": "", "fix": "", "type": ""},
    {"id": "ok09", "lang": "en", "text": "We watched a movie last night.", "span": "", "fix": "", "type": ""},
    {"id": "ok10", "lang": "en", "text": "Thank you for helping me with my homework.", "span": "", "fix": "", "type": ""},
]

# The bench's story turns: what the player writes, one turn after another, on a copy of the current story that is
# never stored. Plain moves any scene can take (look, greet, ask, say something in English, wait).
BENCH_SCENES = [
    {"id": "look", "text": "Aku melihat sekeliling dengan pelan. Ada apa di sini?"},
    {"id": "greet", "text": "„Hallo! Wie geht's?“ Aku tersenyum dan melambaikan tangan."},
    {"id": "ask", "text": "Aku mendekat dan bertanya pelan, „Kannst du mir helfen?“"},
    {"id": "english", "text": "I tell them in English that I'm new here and a bit lost."},
    {"id": "wait", "text": "Aku diam saja dan menunggu apa yang terjadi selanjutnya."},
]
