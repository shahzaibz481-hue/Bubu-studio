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
        ("{a} {b} के साथ, रंग हैं प्यारे प्यारे!", "{ua} {ub} کے ساتھ، رنگ ہیں پیارے پیارے!", "{a} {b} ke saath, rang hain pyaare pyaare!"),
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
        ("अक्षर सीखें, {a} {b} के साथ!", "حروف سیکھیں، {ua} {ub} کے ساتھ!", "Akshar / huroof seekhen, {a} {b} ke saath!"),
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

STORY_SONGS.update({
    "zoo": [
        ("चिड़ियाघर चलो, देखो शेर दहाड़े,", "چڑیا گھر چلو، دیکھو شیر دھاڑے،", "Chidiyaghar chalo, dekho sher dahaade,"),
        ("हाथी की सूँड लंबी, ज़ेबरा धारी वाले!", "ہاتھی کی سونڈ لمبی، زیبرا دھاری والے!", "Haathi ki soond lambi, zebra dhaari waale!"),
        ("मेंढक कूदे टर्र टर्र, चिड़िया गाए गाना,", "مینڈک کودے ٹر ٹر، چڑیا گائے گانا،", "Mendak koode tarr tarr, chidiya gaaye gaana,"),
        ("जानवरों से प्यार करो, कभी न सताना!", "جانوروں سے پیار کرو، کبھی نہ ستانا!", "Jaanwaron se pyaar karo, kabhi na sataana!"),
    ],
    "kite": [
        ("पतंग उड़ी ऊपर ऊपर, हवा में लहराए,", "پتنگ اڑی اوپر اوپر، ہوا میں لہرائے،", "Patang udi upar upar, hawa mein lehraaye,"),
        ("लाल नीली पीली पतंग, बादल को छू आए!", "لال نیلی پیلی پتنگ، بادل کو چھو آئے!", "Laal neeli peeli patang, baadal ko chhoo aaye!"),
        ("धागा पकड़ो कस के, खींचो धीरे धीरे,", "دھاگا پکڑو کس کے، کھینچو دھیرے دھیرے،", "Dhaaga pakdo kas ke, kheencho dheere dheere,"),
        ("खुली जगह में खेलो, सड़क से दूर रहो रे!", "کھلی جگہ میں کھیلو، سڑک سے دور رہو رے!", "Khuli jagah mein khelo, sadak se door raho re!"),
    ],
    "icecream": [
        ("आइसक्रीम ठंडी ठंडी, मीठी मीठी प्यारी,", "آئس کریم ٹھنڈی ٹھنڈی، میٹھی میٹھی پیاری،", "Ice cream thandi thandi, meethi meethi pyaari,"),
        ("एक चम्मच मेरा, एक चम्मच तुम्हारी!", "ایک چمچ میرا، ایک چمچ تمہاری!", "Ek chammach mera, ek chammach tumhaari!"),
        ("मिल बाँट कर खाओ, ख़ुशी हो दुगनी,", "مل بانٹ کر کھاؤ، خوشی ہو دگنی،", "Mil baant kar khao, khushi ho dugni,"),
        ("आइसक्रीम पार्टी, सबकी है अपनी!", "آئس کریم پارٹی، سب کی ہے اپنی!", "Ice cream party, sab ki hai apni!"),
    ],
    "train": [
        ("छुक छुक छुक, रेलगाड़ी आई,", "چھک چھک چھک، ریل گاڑی آئی،", "Chhuk chhuk chhuk, railgaadi aayi,"),
        ("सीटी बजाई पूँ पूँ, सब चढ़ो भाई!", "سیٹی بجائی پوں پوں، سب چڑھو بھائی!", "Seeti bajaayi poon poon, sab chadho bhai!"),
        ("लाइन में आओ बच्चो, बारी बारी चलो,", "لائن میں آؤ بچو، باری باری چلو،", "Line mein aao bachcho, baari baari chalo,"),
        ("खिड़की से देखो बाहर, हाथ अंदर रखो!", "کھڑکی سے دیکھو باہر، ہاتھ اندر رکھو!", "Khidki se dekho baahar, haath andar rakho!"),
    ],
    "moon": [
        ("चंदा मामा गोल गोल, चमके आसमान में,", "چندا ماموں گول گول، چمکے آسمان میں،", "Chanda mama gol gol, chamke aasmaan mein,"),
        ("तारे टिम टिम करते, सोने के समय में!", "تارے ٹم ٹم کرتے، سونے کے وقت میں!", "Taare tim tim karte, sone ke samay mein!"),
        ("बादल ओढ़ के सोया, चंदा भी अब थक के,", "بادل اوڑھ کے سویا، چندا بھی اب تھک کے،", "Baadal odh ke soya, chanda bhi ab thak ke,"),
        ("तुम भी सो जाओ बच्चो, सपने देखो हँस के!", "تم بھی سو جاؤ بچو، سپنے دیکھو ہنس کے!", "Tum bhi so jao bachcho, sapne dekho hans ke!"),
    ],
    "farm": [
        ("खेत में चलो भाई, गाय बोले मूँ,", "کھیت میں چلو بھائی، گائے بولے موں،", "Khet mein chalo bhai, gaaye bole moo,"),
        ("बतख बोले क्वैक क्वैक, चूज़ा बोले चूँ!", "بطخ بولے کویک کویک، چوزہ بولے چوں!", "Batakh bole quack quack, chooza bole choon!"),
        ("कुत्ता भागे भौं भौं, बिल्ली करे म्याऊँ,", "کتا بھاگے بھوں بھوں، بلی کرے میاؤں،", "Kutta bhaage bhau bhau, billi kare meow,"),
        ("जानवर सब दोस्त हैं, आओ मिल के गाऊँ!", "جانور سب دوست ہیں، آؤ مل کے گاؤں!", "Jaanwar sab dost hain, aao mil ke gaaoon!"),
    ],
    "tidy": [
        ("खिलौने बिखरे इधर उधर, चलो उठाएँ सारे,", "کھلونے بکھرے ادھر ادھر، چلو اٹھائیں سارے،", "Khilaune bikhre idhar udhar, chalo uthaayen saare,"),
        ("गेंद डिब्बे में, ब्लॉक डिब्बे में, प्यारे!", "گیند ڈبے میں، بلاک ڈبے میں، پیارے!", "Gend dibbe mein, block dibbe mein, pyaare!"),
        ("एक दो तीन, कमरा हुआ साफ़,", "ایک دو تین، کمرہ ہوا صاف،", "Ek do teen, kamra hua saaf,"),
        ("खेल के बाद समेटो, अम्मी कहें वाह!", "کھیل کے بعد سمیٹو، امی کہیں واہ!", "Khel ke baad sameto, ammi kahen waah!"),
    ],
    "brushing": [
        ("ब्रश उठाओ, पेस्ट लगाओ, ऊपर नीचे घुमाओ,", "برش اٹھاؤ، پیسٹ لگاؤ، اوپر نیچے گھماؤ،", "Brush uthao, paste lagao, upar neeche ghumao,"),
        ("आगे पीछे चमक चमक, दाँत चमकाओ!", "آگے پیچھے چمک چمک، دانت چمکاؤ!", "Aage peechhe chamak chamak, daant chamkao!"),
        ("कुल्ला करो छप छप, मुस्कान हो प्यारी,", "کلی کرو چھپ چھپ، مسکان ہو پیاری،", "Kulla karo chhap chhap, muskaan ho pyaari,"),
        ("सुबह और रात ब्रश, ये आदत हमारी!", "صبح اور رات برش، یہ عادت ہماری!", "Subah aur raat brush, ye aadat hamaari!"),
    ],
    "boat": [
        ("छोटी सी नाव चली, पानी पे धीरे धीरे,", "چھوٹی سی کشتی چلی، پانی پہ دھیرے دھیرے،", "Chhoti si naav / kashti chali, paani pe dheere dheere,"),
        ("मछली बोले हेलो, बतख तैरे तीरे!", "مچھلی بولے ہیلو، بطخ تیرے تیرے!", "Machhli bole hello, batakh taire teere!"),
        ("चप्पू चलाओ चप चप, लहरें गाएँ गाना,", "چپو چلاؤ چپ چپ، لہریں گائیں گانا،", "Chappu chalao chap chap, lehren gaayen gaana,"),
        ("पानी के पास बच्चो, बड़ों के साथ जाना!", "پانی کے پاس بچو، بڑوں کے ساتھ جانا!", "Paani ke paas bachcho, badon ke saath jaana!"),
    ],
    "garden": [
        ("बगीचे में आओ, फूल खिले रंग रंग,", "باغ میں آؤ، پھول کھلے رنگ رنگ،", "Bageeche / baagh mein aao, phool khile rang rang,"),
        ("चिड़िया गाए चीं चीं, तितली उड़े संग!", "چڑیا گائے چیں چیں، تتلی اڑے سنگ!", "Chidiya gaaye cheen cheen, titli ude sang!"),
        ("पौधों को पानी दो, गाजर उगे लाल,", "پودوں کو پانی دو، گاجر اگے لال،", "Paudhon ko paani do, gaajar uge laal,"),
        ("फूल मत तोड़ो बच्चो, रखो इनका ख़याल!", "پھول مت توڑو بچو، رکھو ان کا خیال!", "Phool mat todo bachcho, rakho inka khayaal!"),
    ],
})

CHORUS_ROMAN = ["Aao bachcho, aao aao!", "{topic}, {topic}, seekhen hum!", "{a}, {b}, taali bajao!", "Haath upar, jhoomo gaao!"]


def song_for(topic):
    return LEARN_SONGS.get(topic) or STORY_SONGS.get(topic)


# ---- full song videos with their own verses and chorus (our own words and tune)
SPECIAL_SONGS = {
    "bus": dict(
        title=("बुबु बस", "ببو بس", "Bubu Bus Song"), bg="park", music="party",
        prop=("bus", "yellow"), like="vehicles", drive=True,
        verse1=[("बुबु बस आई, पीं पीं पीं,", "ببو بس آئی، پیں پیں پیں،", "Bubu bus aayi, peen peen peen,"),
                ("सब बच्चे चढ़ गए, एक दो तीन!", "سب بچے چڑھ گئے، ایک دو تین!", "Sab bachche chadh gaye, ek do teen!"),
                ("पहिये घूमें घूम घूम घूम,", "پہیے گھومیں گھوم گھوم گھوم،", "Pahiye ghoomen ghoom ghoom ghoom,"),
                ("बस चली स्कूल, धूम धूम धूम!", "بس چلی اسکول، دھوم دھوم دھوم!", "Bus chali school, dhoom dhoom dhoom!")],
        verse2=[("हॉर्न बोले पीं पीं, रस्ता दो भाई,", "ہارن بولے پیں پیں، رستہ دو بھائی،", "Horn bole peen peen, rasta do bhai,"),
                ("दरवाज़ा खुला खट खट, सवारी आई!", "دروازہ کھلا کھٹ کھٹ، سواری آئی!", "Darwaaza khula khat khat, sawaari aayi!"),
                ("बच्चे बोलें ये ये, हाथ हिलाओ,", "بچے بولیں یے یے، ہاتھ ہلاؤ،", "Bachche bolen yay yay, haath hilao,"),
                ("बुबु बस में बैठ के, गाना गाओ!", "ببو بس میں بیٹھ کے، گانا گاؤ!", "Bubu bus mein baith ke, gaana gaao!")],
        chorus=[("चलो चलो चलो, बुबु बस में चलो,", "چلو چلو چلو، ببو بس میں چلو،", "Chalo chalo chalo, Bubu bus mein chalo,"),
                ("खिड़की से हाथ हिला के, सबको हेलो बोलो!", "کھڑکی سے ہاتھ ہلا کے، سب کو ہیلو بولو!", "Khidki se haath hila ke, sab ko hello bolo!"),
                ("{a} {b} साथ हैं, ताली बजाओ,", "{ua} {ub} ساتھ ہیں، تالی بجاؤ،", "{a} {b} saath hain, taali bajao,"),
                ("घूम घूम पहिये, आगे बढ़ते जाओ!", "گھوم گھوم پہیے، آگے بڑھتے جاؤ!", "Ghoom ghoom pahiye, aage badhte jao!")],
    ),
}

# ---- songs in the style of the most-watched Hindi/Urdu kids' rhymes (bot/viral.py finds them).
# Only the kind of song is shared (a fish song, a big elephant, a mother-child question song, a ride,
# a vegetable question song, a counting-down song); every word and the tune are our own.
# like = our topic it belongs to (playlists, tags, research), drive = the prop moves across each line.
SPECIAL_SONGS.update({
    "machli": dict(
        title=("मछली", "مچھلی", "Machli Fish Song"), bg="beach", music="playful",
        prop=("fish", "orange"), items=[("bubble", None), ("bubble", None)], like="animals", drive=True, drive_y=0.66, size=0.2,
        verse1=[("छोटी मछली पानी में, छप छप छप,", "چھوٹی مچھلی پانی میں، چھپ چھپ چھپ،", "Chhoti machhli paani mein, chhap chhap chhap,"),
                ("पूँछ हिलाए इधर उधर, टप टप टप!", "دُم ہلائے اِدھر اُدھر، ٹپ ٹپ ٹپ!", "Poonch hilaaye idhar udhar, tap tap tap!"),
                ("बुलबुले बनाए, गोल गोल गोल,", "بلبلے بنائے، گول گول گول،", "Bulbule banaaye, gol gol gol,"),
                ("पानी उसका घर है, पानी अनमोल!", "پانی اس کا گھر ہے، پانی انمول!", "Paani uska ghar hai, paani anmol!")],
        verse2=[("नीली नीली लहरें, आओ खेलें साथ,", "نیلی نیلی لہریں، آؤ کھیلیں ساتھ،", "Neeli neeli lehren, aao khelen saath,"),
                ("मछली बोली हेलो, हिलाओ अपना हाथ!", "مچھلی بولی ہیلو، ہلاؤ اپنا ہاتھ!", "Machhli boli hello, hilaao apna haath!"),
                ("पानी को बचाओ, नल बंद करो,", "پانی کو بچاؤ، نل بند کرو،", "Paani ko bachao, nal band karo,"),
                ("मछली ख़ुश रहे, तुम भी ख़ुश रहो!", "مچھلی خوش رہے، تم بھی خوش رہو!", "Machhli khush rahe, tum bhi khush raho!")],
        chorus=[("तैरो तैरो मछली, तैरो दूर दूर,", "تیرو تیرو مچھلی، تیرو دور دور،", "Tairo tairo machhli, tairo door door,"),
                ("पानी में नाचे, ख़ुशी से भरपूर!", "پانی میں ناچے، خوشی سے بھرپور!", "Paani mein naache, khushi se bharpoor!"),
                ("{a} {b} बोलें, ता ता थैया,", "{ua} {ub} بولیں، تا تا تھیا،", "{a} {b} bolen, ta ta thaiya,"),
                ("छोटी मछली प्यारी, नाचे ता थैया!", "چھوٹی مچھلی پیاری، ناچے تا تھیا!", "Chhoti machhli pyaari, naache ta thaiya!")],
    ),
    "haathi": dict(
        title=("हाथी दादा", "ہاتھی دادا", "Haathi Dada Song"), bg="park", music="silly",
        prop=("elephant", None), items=[("banana", None)], like="animals", drive=True,
        verse1=[("भारी भरकम हाथी, धम धम धम,", "بھاری بھرکم ہاتھی، دھم دھم دھم،", "Bhaari bharkam haathi, dham dham dham,"),
                ("लंबी लंबी सूँड हिलाए, झूमे हरदम!", "لمبی لمبی سونڈ ہلائے، جھومے ہر دم!", "Lambi lambi soond hilaaye, jhoome hardam!"),
                ("बड़े बड़े कान, पंखे जैसे हिलें,", "بڑے بڑے کان، پنکھے جیسے ہلیں،", "Bade bade kaan, pankhe jaise hilen,"),
                ("छोटी छोटी आँखें, सबसे हँस के मिलें!", "چھوٹی چھوٹی آنکھیں، سب سے ہنس کے ملیں!", "Chhoti chhoti aankhen, sab se hans ke milen!")],
        verse2=[("सूँड से पानी, फुर्र फुर्र फुर्र,", "سونڈ سے پانی، پھرر پھرر پھرر،", "Soond se paani, phurr phurr phurr,"),
                ("गर्मी भागी दूर, मज़ा हुआ भरपूर!", "گرمی بھاگی دور، مزا ہوا بھرپور!", "Garmi bhaagi door, mazaa hua bharpoor!"),
                ("केले खाए दस दस, गन्ने खाए चार,", "کیلے کھائے دس دس، گنے کھائے چار،", "Kele khaaye das das, ganne khaaye chaar,"),
                ("हाथी दादा सबसे करते प्यार!", "ہاتھی دادا سب سے کرتے پیار!", "Haathi daada sab se karte pyaar!")],
        chorus=[("हाथी दादा आए, धम धम धम,", "ہاتھی دادا آئے، دھم دھم دھم،", "Haathi daada aaye, dham dham dham,"),
                ("साथ में नाचें, आओ हम तुम!", "ساتھ میں ناچیں، آؤ ہم تم!", "Saath mein naachen, aao hum tum!"),
                ("{a} {b} बोलें, सूँड उठाओ,", "{ua} {ub} بولیں، سونڈ اٹھاؤ،", "{a} {b} bolen, soond uthao,"),
                ("हाथी जैसे झूम के, ताली बजाओ!", "ہاتھی جیسے جھوم کے، تالی بجاؤ!", "Haathi jaise jhoom ke, taali bajao!")],
    ),
    "sach": dict(
        title=("सच", "سچ", "Sach Bolo Song"), bg="room", music="playful",
        prop=("cake", "pink"), items=[("toothbrush", None)], like="habits",
        verse1=[("{a} बेटा? जी अम्मी!", "{ua} بیٹا؟ جی امی!", "{a} beta? Ji Ammi!"),
                ("चुपके से केक खाया? ना ना अम्मी!", "چپکے سے کیک کھایا؟ نا نا امی!", "Chupke se cake khaaya? Na na Ammi!"),
                ("मुँह पे क्रीम लगी है! हा हा हा!", "منہ پہ کریم لگی ہے! ہا ہا ہا!", "Munh pe cream lagi hai! Ha ha ha!"),
                ("सच सच बोलो बच्चा, सच है अच्छा!", "سچ سچ بولو بچہ، سچ ہے اچھا!", "Sach sach bolo bachcha, sach hai achha!")],
        verse2=[("{b} बेटा? जी अम्मी!", "{ub} بیٹا؟ جی امی!", "{b} beta? Ji Ammi!"),
                ("दाँत साफ़ किए? हाँ जी अम्मी!", "دانت صاف کیے؟ ہاں جی امی!", "Daant saaf kiye? Haan ji Ammi!"),
                ("ब्रश करके दिखाओ! चम चम चम!", "برش کر کے دکھاؤ! چم چم چم!", "Brush karke dikhao! Cham cham cham!"),
                ("सच्चे बच्चे चमकें, जैसे चाँद हम!", "سچے بچے چمکیں، جیسے چاند ہم!", "Sachche bachche chamken, jaise chaand hum!")],
        chorus=[("सच बोलो, सच बोलो, सबसे प्यारा सच,", "سچ بولو، سچ بولو، سب سے پیارا سچ،", "Sach bolo, sach bolo, sab se pyaara sach,"),
                ("झूठ से दूर रहो, बोलो हमेशा सच!", "جھوٹ سے دور رہو، بولو ہمیشہ سچ!", "Jhooth se door raho, bolo hamesha sach!"),
                ("{a} {b} बोलें, हम हैं सच्चे,", "{ua} {ub} بولیں، ہم ہیں سچے،", "{a} {b} bolen, hum hain sachche,"),
                ("सच बोलने वाले, सबसे अच्छे बच्चे!", "سچ بولنے والے، سب سے اچھے بچے!", "Sach bolne waale, sab se achhe bachche!")],
    ),
    "zebra": dict(
        title=("ज़ेबरा की सवारी", "زیبرا کی سواری", "Zebra Ride Song"), bg="meadow", music="adventure",
        prop=("zebra", None), like="animals", drive=True,
        verse1=[("टगडक टगडक ज़ेबरा, दौड़ा मैदान,", "ٹگڈک ٹگڈک زیبرا، دوڑا میدان،", "Tagdak tagdak zebra, dauda maidaan,"),
                ("काली सफ़ेद धारियाँ, सबकी है जान!", "کالی سفید دھاریاں، سب کی ہے جان!", "Kaali safed dhaariyaan, sab ki hai jaan!"),
                ("पीठ पे बैठो बच्चो, पकड़ो कस के,", "پیٹھ پہ بیٹھو بچو، پکڑو کس کے،", "Peeth pe baitho bachcho, pakdo kas ke,"),
                ("चलो घूमने चलें, हँस हँस के!", "چلو گھومنے چلیں، ہنس ہنس کے!", "Chalo ghoomne chalen, hans hans ke!")],
        verse2=[("नदी के पार गया, पेड़ों के पास,", "ندی کے پار گیا، پیڑوں کے پاس،", "Nadi ke paar gaya, pedon ke paas,"),
                ("थक के बैठा ज़ेबरा, खाई हरी घास!", "تھک کے بیٹھا زیبرا، کھائی ہری گھاس!", "Thak ke baitha zebra, khaayi hari ghaas!"),
                ("पानी पिया ठंडा, फिर से तैयार,", "پانی پیا ٹھنڈا، پھر سے تیار،", "Paani piya thanda, phir se taiyaar,"),
                ("टगडक टगडक दौड़ा, घर को इस बार!", "ٹگڈک ٹگڈک دوڑا، گھر کو اس بار!", "Tagdak tagdak dauda, ghar ko is baar!")],
        chorus=[("चल मेरे ज़ेबरा, टगडक टगडक,", "چل میرے زیبرا، ٹگڈک ٹگڈک،", "Chal mere zebra, tagdak tagdak,"),
                ("ऊपर नीचे कूदे, धक धक धक!", "اوپر نیچے کودے، دھک دھک دھک!", "Upar neeche koode, dhak dhak dhak!"),
                ("{a} {b} बैठे, ताली बजाओ,", "{ua} {ub} بیٹھے، تالی بجاؤ،", "{a} {b} baithe, taali bajao,"),
                ("ज़ेबरा की सवारी, सब मिल के गाओ!", "زیبرا کی سواری، سب مل کے گاؤ!", "Zebra ki sawaari, sab mil ke gaao!")],
    ),
    "gajar": dict(
        title=("गाजर मियाँ", "گاجر میاں", "Gaajar Miyaan Song"), bg="meadow", music="silly",
        prop=("carrot", None), items=[("apple", "red"), ("watermelon", None)], like="fruits",
        verse1=[("गाजर मियाँ, गाजर मियाँ, कहाँ गए थे?", "گاجر میاں، گاجر میاں، کہاں گئے تھے؟", "Gaajar miyaan, gaajar miyaan, kahaan gaye the?"),
                ("खेत में छुप के, धूप में सोए थे!", "کھیت میں چھپ کے، دھوپ میں سوئے تھے!", "Khet mein chhup ke, dhoop mein soye the!"),
                ("मटर भैया, मटर भैया, क्या करते हो?", "مٹر بھیا، مٹر بھیا، کیا کرتے ہو؟", "Matar bhaiya, matar bhaiya, kya karte ho?"),
                ("फली में बैठ के, गिनती गिनते हैं!", "پھلی میں بیٹھ کے، گنتی گنتے ہیں!", "Phali mein baith ke, ginti ginte hain!")],
        verse2=[("टमाटर रानी, टमाटर रानी, लाल क्यों हो?", "ٹماٹر رانی، ٹماٹر رانی، لال کیوں ہو؟", "Tamaatar raani, tamaatar raani, laal kyon ho?"),
                ("शरमा गई मैं, सब मुझे देखो!", "شرما گئی میں، سب مجھے دیکھو!", "Sharma gayi main, sab mujhe dekho!"),
                ("आलू भाई, आलू भाई, कहाँ से आए?", "آلو بھائی، آلو بھائی، کہاں سے آئے؟", "Aaloo bhai, aaloo bhai, kahaan se aaye?"),
                ("मिट्टी के अंदर से, ढेर सारे लाए!", "مٹی کے اندر سے، ڈھیر سارے لائے!", "Mitti ke andar se, dher saare laaye!")],
        chorus=[("सब्ज़ी खाओ, सब्ज़ी खाओ, बनो पहलवान,", "سبزی کھاؤ، سبزی کھاؤ، بنو پہلوان،", "Sabzi khao, sabzi khao, bano pehelwaan,"),
                ("गाजर मटर आलू, सबमें है जान!", "گاجر مٹر آلو، سب میں ہے جان!", "Gaajar matar aaloo, sab mein hai jaan!"),
                ("{a} {b} बोलें, यम यम यम,", "{ua} {ub} بولیں، یم یم یم،", "{a} {b} bolen, yum yum yum,"),
                ("थाली साफ़ करेंगे, मिल के हम!", "تھالی صاف کریں گے، مل کے ہم!", "Thaali saaf karenge, mil ke hum!")],
    ),
    "battakh": dict(
        title=("पाँच छोटी बत्तखों", "پانچ چھوٹی بطخوں", "Paanch Chhoti Battakh Song"), bg="meadow", music="happy",
        prop=("duck", None), items=[("duck", None), ("duck", None)], like="numbers",
        verse1=[("पाँच छोटी बत्तख, चलीं घूमने,", "پانچ چھوٹی بطخیں، چلیں گھومنے،", "Paanch chhoti battakh, chalin ghoomne,"),
                ("क्वैक क्वैक क्वैक, लगीं झूमने!", "کواک کواک کواک، لگیں جھومنے!", "Quack quack quack, lagin jhoomne!"),
                ("एक छुप गई झाड़ी में, रह गईं चार,", "ایک چھپ گئی جھاڑی میں، رہ گئیں چار،", "Ek chhup gayi jhaadi mein, reh gayin chaar,"),
                ("अम्मी बत्तख बोली, आ जाओ इस बार!", "امی بطخ بولی، آ جاؤ اس بار!", "Ammi battakh boli, aa jao is baar!")],
        verse2=[("चार गईं, फिर तीन, फिर दो, फिर एक,", "چار گئیں، پھر تین، پھر دو، پھر ایک،", "Chaar gayin, phir teen, phir do, phir ek,"),
                ("अम्मी बत्तख ढूँढे, इधर उधर देख!", "امی بطخ ڈھونڈے، اِدھر اُدھر دیکھ!", "Ammi battakh dhoonde, idhar udhar dekh!"),
                ("क्वैक क्वैक बोली अम्मी, ज़ोर से एक बार,", "کواک کواک بولی امی، زور سے ایک بار،", "Quack quack boli Ammi, zor se ek baar,"),
                ("पाँचों दौड़ी आईं, हो गया प्यार!", "پانچوں دوڑی آئیں، ہو گیا پیار!", "Paanchon daudi aayin, ho gaya pyaar!")],
        chorus=[("एक दो तीन चार पाँच, गिनो साथ साथ,", "ایک دو تین چار پانچ، گنو ساتھ ساتھ،", "Ek do teen chaar paanch, gino saath saath,"),
                ("बत्तख चलीं लाइन में, पकड़े सबका हाथ!", "بطخیں چلیں لائن میں، پکڑے سب کا ہاتھ!", "Battakh chalin line mein, pakde sab ka haath!"),
                ("{a} {b} बोलें, क्वैक क्वैक क्वैक,", "{ua} {ub} بولیں، کواک کواک کواک،", "{a} {b} bolen, quack quack quack,"),
                ("सब बच्चे घर लौटे, एकदम ठीक ठाक!", "سب بچے گھر لوٹے، ایک دم ٹھیک ٹھاک!", "Sab bachche ghar laute, ekdam theek thaak!")],
    ),
})


def _merge_auto_topics():  # the 4-line song of each trend engine topic
    import sys
    from . import autodata
    from .trend_engine import merge_one
    for _k, _A in autodata.topics().items():
        try:
            merge_one(_k, _A, songs=sys.modules[__name__])
        except Exception as e:
            print("auto topic skipped:", _k, e)


_merge_auto_topics()
