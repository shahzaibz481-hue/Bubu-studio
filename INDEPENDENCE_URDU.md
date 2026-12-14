# Bubu Studio: AI ke baghair (Phase 21, 14 Dec 2026)

**Asal baat:** Bubu Studio roz ki videos banane ke liye Claude, ChatGPT, Gemini ya kisi bhi AI ka mohtaj nahi.
Saara kaam aap ki apni repository mein, GitHub Actions par (free) chalta hai. Claude ya ChatGPT uninstall ho jayein,
subscription khatam ho jaye, credits zero ho jayein: videos phir bhi roz banengi aur dashboard par Approve ke liye aayengi.

**Posting waise hi hai jaise pehle thi (aap ka faisla, 14 Dec):** YouTube, TikTok aur Instagram vidIQ ki *free limit*
se (vidIQ ke credits kabhi kharch nahi hote), aur Facebook seedha Facebook API se. Is phase mein posting ko bilkul
nahi chheda gaya.

Aap ka roz ka kaam: **Dashboard kholein → video dekhein → Approve.**

---

## Kya kya AI ke baghair chalta hai

| Kaam | Kaun karta hai | AI? |
|---|---|---|
| Roz ka plan, topic | `bot/munna.py` plan_day (calendar + research + history) | Nahi |
| Research | `bot/munna_research.py` (YouTube ka free Data API + hamare apne views). Internet na ho to purana saved data, **"CACHED from <date>"** likh kar | Nahi |
| Kahani + script | `bot/munna_gen.py` + `bot/munna.py`: 23 story shapes × cheezein × janwar, har slot Hindi + Urdu mein | Nahi |
| Kahani dobara na aaye | 14 din tak wahi kahani nahi; ek batch mein ek shape sirf ek dafa; 2 din tak wahi shape aaram karti hai; 30 din tak wahi title nahi; agar kisi kahani ki 70% lines haal hi ki kisi kahani jaisi hon to approval card par note | Nahi |
| Awaaz | Edge voice → Piper (offline) → eSpeak NG (offline) → awaaz nahi to video "subtitle-led" (alfaaz tasveer mein) aur card par saaf note | Nahi |
| 3D video | Blender (bpy) + 20 free machines; fail ho to 2D engine, card par note | Nahi |
| Subtitles | Hindi + Urdu SRT, har video ke saath | Nahi |
| Captions + hashtags | YouTube, TikTok, Instagram (sirf 5 hashtags), **Facebook (naya)**, sab kahani se | Nahi |
| Quality check | `bot/review.py`: video (size, sound, black frames...) + text (khaali `{T}` slot, jhoota "4K" ya "trending" dawa) | Nahi |
| Approval | Dashboard ka Approve button → GitHub issue → `bot/approvals.py` | Nahi |
| Posting | vidIQ free limit (YouTube/TikTok/Instagram) + Facebook API | Waise hi (aap ka faisla) |

`python -m bot.independence --scan` har dafa check karta hai ke `bot/` aur `studio/` mein koi AI library ya AI website
nahi. Test bhi yahi check karta hai.

## Modes (dashboard par "AI-free studio" card)

- **NO_AI**: normal din. Koi AI nahi.
- **FULL**: NO_AI + internet + bari machine.
- **OFFLINE**: internet nahi. Kahani, offline awaaz, render, subtitles, check sab chalte hain; research purane saved
  data se (CACHED likha hota hai).
- **LIMITED**: kamzor machine. 3D chhoti scale par banta hai (75% → 55% → 40%), aur video ka size sach sach likha jata
  hai. Upscale ki hui video ko kabhi "4K render" nahi kaha jata: meta.json mein `resolution` = "2160p, upscaled from 1080p".
- **RECOVERY**: pichla daily run beech mein ruk gaya (`data/run_state.json`). **Actions → "Resume a stopped day" →
  run_id** se wahi din uske saved plan aur 3D frames se poora ho jata hai, shuru se dobara nahi.

## Aap ka ek dafa ka kaam (behtar offline awaaz ke liye)

GitHub → **Actions → "Offline voice (one-time setup)" → Run workflow**. Yeh free Piper Hindi awaaz aap ki apni
release `offline-voices` mein rakh deta hai. Uske baad internet ki Edge awaaz na mile to robot (eSpeak) ki jagah
behtar offline awaaz lagegi. Yeh na bhi karein to eSpeak NG pehle se har machine par hai.

## Test (AI hata kar asli simulation)

`python tests/test_independence.py`: har scenario repository ki alag copy mein chalta hai, AI keys hata kar, AI
websites block kar ke, aur "day" mein poora internet band, Edge awaaz band, trend sources band, aur machine 1 CPU / 2 GB.
Natija: `docs/independence_test.json` (dashboard card par bhi). Har code push par GitHub par bhi chalta hai
(`.github/workflows/tests.yml`).

Natije neeche "Test results" mein hain.

## Test results (asli run, 14 Dec 2026, 2-CPU cloud machine)

**48/48 checks pass.** Poora report: `docs/independence_test.json`.

| Scenario | Halaat | Natija |
|---|---|---|
| static | code, packages, workflows | `bot/` + `studio/` mein koi AI library / AI website nahi; requirements.txt mein koi AI package nahi; daily/approval workflows mein koi AI key nahi |
| text | AI websites band | 14 Dec ka `پانچ {T}!` bug theek: ab "पाँच जूस! / پانچ جوس!". Text check khaali slot, jhoota "4K" aur "trending" pakadta hai |
| variety | AI websites band | 2 YouTube Shorts + 4 TikTok Shorts = 6 alag kism ki kahaniyan; "Bobo Ke Liye Surprise" do dafa nahi (ab "...: Gubbara" / "...: Kashti"); 80% lines dohrane wali kahani card par flag |
| voice | internet band, Edge band | khaali awaaz pakdi jati hai; Edge 3 line fail ho to us run mein band (intezar nahi); koi engine na ho to line silent + "subtitle-led" note |
| modes | | ruka hua run = RECOVERY; 1 CPU / 1 GB = "minimum" preset; 3D fail = 2D video + card par note; posting routes waise hi (vidIQ free + Facebook API) |
| **day** | **AI keys hata di, AI websites + poora internet band, Edge band, trend sources band, machine 1 CPU / 2 GB** | research: saved data, "CACHED from 2026-12-14" likha; plan; asli main kahani (218 s, 60 lines) + Short; **Short Blender 3D mein bani (offline, 40% preset, 48 min)**; size sach likha "1080p (3D drawn at 40%...)"; subtitles Hindi + Urdu; quality check chala; 4 platforms ke captions/hashtags (Instagram 5 hashtags, Facebook naya); dashboard par approval card; **Approve qabool** (batch "approved", vidIQ publisher ke liye mehfooz); doosra Approve batch ko dobara queue nahi karta; **kisi AI website se ek bhi connection ki koshish nahi hui** |

### Imaandari se: kya baaqi hai / kya dhyan rakhna hai

- Is test machine par koi offline awaaz (eSpeak / Piper) install nahi thi, is liye "day" ki video **subtitle-led** bani
  (awaaz ki jagah alfaaz tasveer mein) aur quality check ne "sound too quiet" likh kar flag kiya, jaisa hona chahiye.
  GitHub par eSpeak NG har din install hota hai, aur "Offline voice" workflow ek dafa chalane se Piper ki behtar awaaz
  milti hai. Piper awaaz yahan test nahi ho saki (is machine se uski website band thi); GitHub par workflow khud test karta hai.
- Is machine ke ffmpeg mein Hindi matra thodi ghalat jagah lagi ("कसिका"). GitHub ka Ubuntu ffmpeg (HarfBuzz ke saath)
  aam tor par sahi dikhata hai, lekin subtitle-led video aaye to ek nazar dekh lein.
- 3D Short 1 CPU par ~48 minute leti hai; poora 4-5 minute ka main video ek kamzor machine par ghanton lega. Roz ka
  kaam GitHub ki 20 free machines par hi hota hai; kamzor machine sirf mushkil waqt ka backup hai.
- Approval GitHub ke zariye hota hai (dashboard ka button GitHub issue kholta hai), is liye Approve ke liye GitHub
  chalna chahiye. Platforms ka internet band ho to batch "approved" rehta hai aur publisher baad mein post karta hai.
- Posting (vidIQ free limit) aap ke faisle se waise hi hai. vidIQ ka publisher abhi Claude/ChatGPT scheduled task se
  chalta hai; woh na chale to approved videos mehfooz rehti hain, aur dashboard ke Download button se khud bhi upload ho sakti hain.
