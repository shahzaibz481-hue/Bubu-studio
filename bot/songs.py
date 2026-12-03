"""Our own song lyrics (written for Bubu Toons, no lines or tunes from anybody else).

One short 4-line song per topic, said on the beat over the Bubu theme tune, in the middle of every
learning episode and before the finale of every story episode. Each line is (Hindi, Urdu, Roman);
the voice reads the Hindi line, subtitles use both scripts, the calendar page shows the Roman.
"""

LEARN_SONGS = {
    "colors": [
        ("लाल लाल सेब, पीला पीला केला,", "لال لال سیب، پیلا پیلا کیلا،", "Laal laal seb, peela peela kela,"),
        ("नीला नीला आसमान, हरा हरा पत्ता!", "نیلا نیلا آسمان، ہرا ہرا پتا!", "Neela neela aasmaan, hara hara patta!"),
        ("रंग रंगीले, आओ गिन लो सारे,", "رنگ رنگیلے، آؤ گن لو سارے،", "Rang rangeele, aao gin lo saare,"),
        ("दूदी डम डम के साथ, रंग हैं प्यारे प्यारे!", "دودی ڈم ڈم کے ساتھ، رنگ ہیں پیارے پیارے!", "Dudi Dam Dam ke saath, rang hain pyaare pyaare!"),
    ],
    "numbers": [
        ("एक, दो, तीन, चलो गिनें साथ,", "ایک، دو، تین، چلو گنیں ساتھ،", "Ek, do, teen, chalo ginen saath,"),
        ("चार, पाँच, छह, ताली मारो हाथ!", "چار، پانچ، چھ، تالی مارو ہاتھ!", "Chaar, paanch, chhe, taali maaro haath!"),
        ("सात, आठ, नौ, और फिर दस,", "سات، آٹھ، نو، اور پھر دس،", "Saat, aath, nau, aur phir das,"),
        ("गिनती हो गई पूरी, बस बस बस!", "گنتی ہو گئی پوری، بس بس بس!", "Ginti ho gayi poori, bas bas bas!"),
    ],
    "shapes": [
        ("गोल गोल गोला, गेंद जैसा गोल,", "گول گول دائرہ، گیند جیسا گول،", "Gol gol gola, gend jaisa gol,"),
        ("तीन कोने तिकोन, बजाओ ढोल!", "تین کونے تکون، بجاؤ ڈھول!", "Teen kone tikon, bajao dhol!"),
        ("चार कोने चौकोर, डिब्बे जैसा बन,", "چار کونے چوکور، ڈبے جیسا بن،", "Chaar kone chaukor, dibbe jaisa ban,"),
        ("शक्लें शक्लें ढूँढो, ख़ुश हो जाए मन!", "شکلیں شکلیں ڈھونڈو، خوش ہو جائے من!", "Shaklen shaklen dhoondo, khush ho jaaye man!"),
    ],
    "animals": [
        ("गाय बोले मूँ मूँ, बिल्ली म्याऊँ म्याऊँ,", "گائے بولے موں موں، بلی میاؤں میاؤں،", "Gaaye bole moo moo, billi meow meow,"),
        ("कुत्ता बोले भौं भौं, आओ आओ आओ!", "کتا بولے بھوں بھوں، آؤ آؤ آؤ!", "Kutta bole bhau bhau, aao aao aao!"),
        ("शेर करे दहाड़, हाथी की लंबी सूँड,", "شیر کرے دھاڑ، ہاتھی کی لمبی سونڈ،", "Sher kare dahaad, haathi ki lambi soond,"),
        ("जानवर सारे प्यारे, चलो इनको ढूँढ!", "جانور سارے پیارے، چلو ان کو ڈھونڈ!", "Jaanwar saare pyaare, chalo inko dhoondh!"),
    ],
    "vehicles": [
        ("गाड़ी बोले पीं पीं, बस बोले पूँ पूँ,", "گاڑی بولے پیں پیں، بس بولے پوں پوں،", "Gaadi bole peen peen, bus bole poon poon,"),
        ("रेल चली छुक छुक, जहाज़ ऊपर ऊँ!", "ریل چلی چھک چھک، جہاز اوپر اوں!", "Rail chali chhuk chhuk, jahaaz upar oon!"),
        ("पहिये घूमें गोल गोल, सबको ले चलो,", "پہیے گھومیں گول گول، سب کو لے چلو،", "Pahiye ghoomen gol gol, sab ko le chalo,"),
        ("सड़क पर ध्यान से, बड़ों का हाथ पकड़ो!", "سڑک پر دھیان سے، بڑوں کا ہاتھ پکڑو!", "Sadak par dhyaan se, badon ka haath pakdo!"),
    ],
    "fruits": [
        ("सेब लाल लाल, केला पीला पीला,", "سیب لال لال، کیلا پیلا پیلا،", "Seb laal laal, kela peela peela,"),
        ("तरबूज़ बड़ा बड़ा, संतरा रंगीला!", "تربوز بڑا بڑا، سنگترہ رنگیلا!", "Tarbooz bada bada, santra rangeela!"),
        ("गाजर खाओ कुर्र कुर्र, ताक़त आए भारी,", "گاجر کھاؤ کرر کرر، طاقت آئے بھاری،", "Gaajar khao kurr kurr, taaqat aaye bhaari,"),
        ("फल और सब्ज़ी खाओ, सेहत रहे हमारी!", "پھل اور سبزی کھاؤ، صحت رہے ہماری!", "Phal aur sabzi khao, sehat rahe hamaari!"),
    ],
    "phonics": [
        ("A से Apple, B से Ball,", "A سے Apple، B سے Ball،", "A se Apple, B se Ball,"),
        ("C से Car, चलो सब चल!", "C سے Car، چلو سب چل!", "C se Car, chalo sab chal!"),
        ("A B C D, गाओ साथ साथ,", "A B C D، گاؤ ساتھ ساتھ،", "A B C D, gaao saath saath,"),
        ("अक्षर सीखें, दूदी डम डम के साथ!", "حروف سیکھیں، دودی ڈم ڈم کے ساتھ!", "Akshar / huroof seekhen, Dudi Dam Dam ke saath!"),
    ],
    "habits": [
        ("सुबह उठो, दाँत करो चमक चमक,", "صبح اٹھو، دانت کرو چمک چمک،", "Subah utho, daant karo chamak chamak,"),
        ("हाथ धो लो साबुन से, झाग झाग झाग!", "ہاتھ دھو لو صابن سے، جھاگ جھاگ جھاگ!", "Haath dho lo saabun se, jhaag jhaag jhaag!"),
        ("खिलौने रखो जगह पर, खाना खाओ साफ़,", "کھلونے رکھو جگہ پر، کھانا کھاؤ صاف،", "Khilaune rakho jagah par, khaana khao saaf,"),
        ("अच्छी आदतें अपनाओ, दिल रहे साफ़!", "اچھی عادتیں اپناؤ، دل رہے صاف!", "Achhi aadaten apnao, dil rahe saaf!"),
    ],
}

STORY_SONGS = {
    "balloons": [
        ("गुब्बारे गुब्बारे, लाल नीले पीले,", "غبارے غبارے، لال نیلے پیلے،", "Gubbaare gubbaare, laal neele peele,"),
        ("ऊपर ऊपर उड़ते, हवा में रंगीले!", "اوپر اوپر اڑتے، ہوا میں رنگیلے!", "Upar upar udte, hawa mein rangeele!"),
        ("पकड़ो पकड़ो धागा, छोड़ो मत हाथ,", "پکڑو پکڑو دھاگا، چھوڑو مت ہاتھ،", "Pakdo pakdo dhaaga, chhodo mat haath,"),
        ("खेलो मिलकर सब, दोस्तों के साथ!", "کھیلو مل کر سب، دوستوں کے ساتھ!", "Khelo milkar sab, doston ke saath!"),
    ],
    "snow": [
        ("बर्फ़ गिरी छम छम, ठंडी ठंडी रात,", "برف گری چھم چھم، ٹھنڈی ٹھنڈی رات،", "Barf giri chham chham, thandi thandi raat,"),
        ("टोपी मोज़े पहनो, आओ खेलें साथ!", "ٹوپی موزے پہنو، آؤ کھیلیں ساتھ!", "Topi moze pehno, aao khelen saath!"),
        ("बर्फ़ का पुतला बनाओ, गोल गोल सर,", "برف کا پتلا بناؤ، گول گول سر،", "Barf ka putla banao, gol gol sar,"),
        ("दोस्त की मदद करो, रहे न कोई डर!", "دوست کی مدد کرو، رہے نہ کوئی ڈر!", "Dost ki madad karo, rahe na koi dar!"),
    ],
    "fruits": [
        ("फलों की टोकरी आई, रंग बिरंगा खाना,", "پھلوں کی ٹوکری آئی، رنگ برنگا کھانا،", "Phalon ki tokri aayi, rang birangaa khaana,"),
        ("सेब केला तरबूज़, सबको है खिलाना!", "سیب کیلا تربوز، سب کو ہے کھلانا!", "Seb kela tarbooz, sab ko hai khilaana!"),
        ("एक बाइट कुर्र कुर्र, दूसरी बाइट मीठी,", "ایک بائٹ کرر کرر، دوسری بائٹ میٹھی،", "Ek bite kurr kurr, doosri bite meethi,"),
        ("फल खाओ रोज़ रोज़, बात है ये सीधी!", "پھل کھاؤ روز روز، بات ہے یہ سیدھی!", "Phal khao roz roz, baat hai ye seedhi!"),
    ],
    "bedtime": [
        ("चंदा चमका आसमान में, तारे टिम टिम टिम,", "چندا چمکا آسمان میں، تارے ٹم ٹم ٹم،", "Chanda chamka aasmaan mein, taare tim tim tim,"),
        ("आँखें बंद करो धीरे, सो जाओ चुप चिम!", "آنکھیں بند کرو دھیرے، سو جاؤ چپ چم!", "Aankhen band karo dheere, so jao chup chim!"),
        ("तकिया नरम नरम, कंबल गरम गरम,", "تکیہ نرم نرم، کمبل گرم گرم،", "Takiya naram naram, kambal garam garam,"),
        ("शुभ रात्रि बच्चो, कल मिलेंगे हम!", "شب بخیر بچو، کل ملیں گے ہم!", "Shubh raatri / Shab bakhair bachcho, kal milenge hum!"),
    ],
    "bath": [
        ("छप छप पानी, झाग झाग साबुन,", "چھپ چھپ پانی، جھاگ جھاگ صابن،", "Chhap chhap paani, jhaag jhaag saabun,"),
        ("बतख तैरे साथ में, मच गई है धूम!", "بطخ تیرے ساتھ میں، مچ گئی ہے دھوم!", "Batakh taire saath mein, mach gayi hai dhoom!"),
        ("रगड़ो हाथ, रगड़ो पैर, बन जाओ साफ़,", "رگڑو ہاتھ، رگڑو پیر، بن جاؤ صاف،", "Ragdo haath, ragdo pair, ban jao saaf,"),
        ("रोज़ नहाओ बच्चो, सब कहें वाह वाह!", "روز نہاؤ بچو، سب کہیں واہ واہ!", "Roz nahao bachcho, sab kahen waah waah!"),
    ],
    "rain": [
        ("टिप टिप टिप, बारिश आई,", "ٹپ ٹپ ٹپ، بارش آئی،", "Tip tip tip, baarish aayi,"),
        ("छाता खोलो, चलो भाई!", "چھتری کھولو، چلو بھائی!", "Chhata / chhatri kholo, chalo bhai!"),
        ("छप छप कूदो, पानी में धीरे,", "چھپ چھپ کودو، پانی میں دھیرے،", "Chhap chhap koodo, paani mein dheere,"),
        ("बारिश के बाद देखो, रंग धनक के!", "بارش کے بعد دیکھو، رنگ دھنک کے!", "Baarish ke baad dekho, rang dhanak ke!"),
    ],
    "beach": [
        ("समंदर की लहरें, आईं छप छप,", "سمندر کی لہریں، آئیں چھپ چھپ،", "Samandar ki lehren, aayin chhap chhap,"),
        ("रेत का घर बनाओ, थप थप थप!", "ریت کا گھر بناؤ، تھپ تھپ تھپ!", "Ret ka ghar banao, thap thap thap!"),
        ("सीपी ढूँढो, गेंद उछालो,", "سیپی ڈھونڈو، گیند اچھالو،", "Seepi dhoondo, gend uchhaalo,"),
        ("दोस्त की मदद करो, साथ में खेलो!", "دوست کی مدد کرو، ساتھ میں کھیلو!", "Dost ki madad karo, saath mein khelo!"),
    ],
    "birthday": [
        ("आज है ख़ुशी का दिन, ताली बजाओ ज़ोर,", "آج ہے خوشی کا دن، تالی بجاؤ زور،", "Aaj hai khushi ka din, taali bajao zor,"),
        ("केक पे मोमबत्ती, फूँको एक और!", "کیک پہ موم بتی، پھونکو ایک اور!", "Cake pe mombatti, phoonko ek aur!"),
        ("तोहफ़ा खोलो, गुब्बारे उड़ाओ,", "تحفہ کھولو، غبارے اڑاؤ،", "Tohfa kholo, gubbaare udao,"),
        ("सालगिरह मुबारक, सबको बुलाओ!", "سالگرہ مبارک، سب کو بلاؤ!", "Saalgirah mubarak, sab ko bulao!"),
    ],
    "cars": [
        ("गाड़ी चली पीं पीं, सड़क पे देखो,", "گاڑی چلی پیں پیں، سڑک پہ دیکھو،", "Gaadi chali peen peen, sadak pe dekho,"),
        ("लाल गाड़ी नीली गाड़ी, लाइन में रोको!", "لال گاڑی نیلی گاڑی، لائن میں روکو!", "Laal gaadi neeli gaadi, line mein roko!"),
        ("मिल के धक्का मारो, गाड़ी चली फिर से,", "مل کے دھکا مارو، گاڑی چلی پھر سے،", "Mil ke dhakka maaro, gaadi chali phir se,"),
        ("मिलकर काम करो, मुश्किल भागे दूर से!", "مل کر کام کرو، مشکل بھاگے دور سے!", "Milkar kaam karo, mushkil bhaage door se!"),
    ],
    "butterflies": [
        ("तितली उड़ी फूल पे, पंख रंग बिरंगे,", "تتلی اڑی پھول پہ، پنکھ رنگ برنگے،", "Titli udi phool pe, pankh rang birange,"),
        ("गोल गोल घूम रही, साथ में हम भी नाचेंगे!", "گول گول گھوم رہی، ساتھ میں ہم بھی ناچیں گے!", "Gol gol ghoom rahi, saath mein hum bhi naachenge!"),
        ("फूल को प्यार से देखो, मत तोड़ो भाई,", "پھول کو پیار سے دیکھو، مت توڑو بھائی،", "Phool ko pyaar se dekho, mat todo bhai,"),
        ("तितली रानी मुस्काई, बाय बाय बाय!", "تتلی رانی مسکائی، بائے بائے بائے!", "Titli rani muskaai, bye bye bye!"),
    ],
    "abc": [
        ("A B C के ब्लॉक, ऊपर ऊपर रखो,", "A B C کے بلاک، اوپر اوپر رکھو،", "A B C ke block, upar upar rakho,"),
        ("गिर गए धम से? फिर से कोशिश करो!", "گر گئے دھم سے؟ پھر سے کوشش کرو!", "Gir gaye dham se? Phir se koshish karo!"),
        ("एक ब्लॉक, दो ब्लॉक, बन गया महल,", "ایک بلاک، دو بلاک، بن گیا محل،", "Ek block, do block, ban gaya mahal,"),
        ("हार न मानो बच्चो, करते रहो पहल!", "ہار نہ مانو بچو، کرتے رہو پہل!", "Haar na maano bachcho, karte raho pehal!"),
    ],
    "numbers": [
        ("तारे गिनो आसमान में, एक दो तीन,", "تارے گنو آسمان میں، ایک دو تین،", "Taare gino aasmaan mein, ek do teen,"),
        ("चमक चमक करते, कितने हसीन!", "چمک چمک کرتے، کتنے حسین!", "Chamak chamak karte, kitne haseen!"),
        ("चार पाँच छह, गिनो और ज़ोर,", "چار پانچ چھ، گنو اور زور،", "Chaar paanch chhe, gino aur zor,"),
        ("गिनती है मज़ेदार, गाओ चारों ओर!", "گنتی ہے مزے دار، گاؤ چاروں اور!", "Ginti hai mazedaar, gaao chaaron or!"),
    ],
    "music": [
        ("ढोल बजाओ धम धम, ताली छम छम,", "ڈھول بجاؤ دھم دھم، تالی چھم چھم،", "Dhol bajao dham dham, taali chham chham,"),
        ("सीटी बजाओ पीं पीं, गाओ हम तुम!", "سیٹی بجاؤ پیں پیں، گاؤ ہم تم!", "Seeti bajao peen peen, gaao hum tum!"),
        ("शर्माओ मत बच्चो, आओ साथ गाओ,", "شرماؤ مت بچو، آؤ ساتھ گاؤ،", "Sharmao mat bachcho, aao saath gaao,"),
        ("सबके साथ मिलकर, ख़ुशी मनाओ!", "سب کے ساتھ مل کر، خوشی مناؤ!", "Sab ke saath milkar, khushi manao!"),
    ],
    "bubbles": [
        ("बुलबुले बुलबुले, गोल गोल चमकीले,", "بلبلے بلبلے، گول گول چمکیلے،", "Bulbule bulbule, gol gol chamkeele,"),
        ("हवा में उड़ते जाएँ, रंग हैं रंगीले!", "ہوا میں اڑتے جائیں، رنگ ہیں رنگیلے!", "Hawa mein udte jaayen, rang hain rangeele!"),
        ("पॉप पॉप फूटे, हँसो हिहि हिहि,", "پاپ پاپ پھوٹے، ہنسو ہی ہی ہی ہی،", "Pop pop phoote, hanso hihi hihi,"),
        ("छोटी छोटी चीज़ों में, ख़ुशी है बड़ी!", "چھوٹی چھوٹی چیزوں میں، خوشی ہے بڑی!", "Chhoti chhoti cheezon mein, khushi hai badi!"),
    ],
    "sharing": [
        ("मेरी गेंद, तेरी गेंद, आओ खेलें साथ,", "میری گیند، تیری گیند، آؤ کھیلیں ساتھ،", "Meri gend, teri gend, aao khelen saath,"),
        ("बाँट के खेलो बच्चो, पकड़ो दोस्त का हाथ!", "بانٹ کے کھیلو بچو، پکڑو دوست کا ہاتھ!", "Baant ke khelo bachcho, pakdo dost ka haath!"),
        ("एक तेरा, एक मेरा, सबको मिले ख़ुशी,", "ایک تیرا، ایک میرا، سب کو ملے خوشی،", "Ek tera, ek mera, sab ko mile khushi,"),
        ("बाँटना अच्छी बात है, याद रखो यही!", "بانٹنا اچھی بات ہے، یاد رکھو یہی!", "Baantna achhi baat hai, yaad rakho yahi!"),
    ],
}

CHORUS_ROMAN = ["Aao bachcho, aao aao!", "{topic}, {topic}, seekhen hum!", "Dudi, Dam Dam, taali bajao!", "Haath upar, jhoomo gaao!"]


def song_for(topic):
    return LEARN_SONGS.get(topic) or STORY_SONGS.get(topic)
