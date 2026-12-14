# Bubu Studio: final architecture aur test report (Phase 21, 14 Dec 2026)

Branch: `phase21-ai-free`. **Main mein merge nahi hua**: aap ki manzoori ke baad hi hoga.

**Asal baat:** Bubu Studio posting ke siwa sab kuch khud karta hai, kisi AI ke baghair. vidIQ sirf ek **free
posting connection** hai (YouTube, TikTok, Instagram). Facebook apne Facebook API se. Aap ka kaam: **Dashboard →
video dekhein → Approve.**

---

## 1. Studio: sab kuch khud, AI ke baghair

| Kaam | Kaun karta hai | AI? |
|---|---|---|
| Trend research | `bot/growth.py`: YouTube ki free search suggestions (roz, bina key ke, GitHub par live check hua) + `bot/munna_research.py`: hamari apni videos ke views, aur hafte ki top Hindi/Urdu kids videos (free YouTube Data API: **YT_API_KEY secret abhi nahi laga**, neeche dekhein). Internet na ho to saved data, "CACHED from <date>" likh kar | Nahi |
| Kahani, script, scenes | `bot/munna_gen.py` + `bot/munna.py`: 23 story shapes × cheezein × janwar, Hindi + Urdu | Nahi |
| Kahani dobara na aaye | ek batch mein ek shape ek dafa; shape 2 din aaram; title 30 din tak dobara nahi; 70% lines dohrane wali kahani card par flag | Nahi |
| Awaaz | Edge → Piper (offline) → eSpeak NG (offline) → koi nahi to "subtitle-led" video + card par note | Nahi |
| 3D video | Blender, 20 free GitHub machines; kamzor machine par chhota preset; 3D fail ho to 2D + note | Nahi |
| SEO, captions, hashtags | studio khud: YouTube title/description/tags, TikTok caption (#shorts samait), Instagram caption (sirf 5 hashtags), Facebook caption. "Trending" ya "4K" jaisa jhoota dawa text check rok deta hai | Nahi |
| Approval | dashboard: har video ke neeche **chaaron platforms** ka apna text, waqt aur haal | Nahi |
| Recovery | ruka hua daily run `data/run_state.json` mein; "Resume a stopped day" usay saved plan + frames se poora karta hai | Nahi |
| History, performance | `data/munna_history.json`, `docs/batches.json`, `tools/weekly_report.py` (apna data + free YouTube) | Nahi |

## 2. vidIQ: sirf free posting

- **Plan: Free** (150 credits/cycle, abhi 60 baaqi). **14 Dec ki saari posting: 0 credits.**
- **Pakda gaya:** 13 Dec ko 90 credits vidIQ research/analytics par lage (channel audit, analytics, breakout search,
  transcript). Ab yeh band hai: us research ki file `data/archive/` mein sirf record ke liye hai, koi code usay nahi
  parhta, aur weekly report ab sirf apni free research parhti hai.
- Dono publishers (Claude ka scheduled task aur ChatGPT backup) ke liye nayi hidayat: sirf 0-credit posting tools
  ki list; research / SEO / analytics / ideas / titles / thumbnails / generation mana; captions aur hashtags khud na
  likhein, web search na karein: studio ke banaye hue `tiktok_caption` / `instagram_caption` jaise hain waise post karein;
  credit ya paid plan chahiye ho to post na karein, bata dein. Facebook unka kaam nahi.
  - ChatGPT wali (`docs/chatgpt_publisher_prompt.md`) branch par badal di.
  - Claude wali (`docs/claude_publisher_prompt.md`) **taiyar hai lekin abhi lagai nahi**: aap ki manzoori ke baad scheduled task mein lagegi.
- **Free tier par sach mein kya chalta hai (aaj ki asli, approved posts se check kiya; koi test post nahi):**
  - YouTube: ✅ 3 videos upload, schedule ho kar apne waqt public. Had: 3 uploads/din.
  - TikTok: ✅ public posts apne waqt par gayin (links `docs/publishing_check.json` mein).
  - Instagram: ✅ 3 Reels published (vidIQ se Instagram schedule nahi hota, is liye 3-7 PM wale run mein foran).
- Sach: vidIQ ka GitHub ke liye koi posting API nahi; is ka free posting tool ek assistant session (Claude ya ChatGPT)
  hi chala sakta hai. Studio ko AI nahi chahiye; sirf yeh ek posting qadam, aap ke faisle se.

## 3. Facebook: apna API

- **Asli secrets ke saath read-only check (GitHub par, kuch post nahi hua):** token sahi, Page token, kabhi expire
  nahi hota, `pages_manage_posts` permission maujood, Page "Bubu Toons" ki pichli GitHub wali videos nazar aati hain.
- **Pakdi gayi kharabi:** 14 Dec ki main video (190 MB, 4K) Facebook par nahi gayi: "413 Request Entity Too Large"
  (11 Dec ki main bhi nahi gayi thi). **Theek kiya:** 90 MB se bari video ab tukdon mein jaati hai (Facebook ka resumable
  upload); chhoti videos bilkul purane tareeqe se.
- **Retry:** jo video Facebook ne mana ki (jaise 413) woh `fb_errors` mein rehti hai aur din mein 2 dafa khud dobara
  jaati hai (zyada se zyada 3 dafa, sirf approved batches). Jo shayad pahunch chuki ho (time-out) woh khud dobara
  **nahi** jaati, taake double post na ho. Jo Page par hai woh kabhi dobara nahi jaati.
- 14 Dec ki main video: merge ke baad Actions → "Facebook post (approved batch)" → batch `20261214` chalayein: sirf
  main jayegi (dono Shorts pehle se hain).

## 4. Approval

- Har video ke card par "📤 platforms": YouTube (title + description), TikTok (caption + waqt), Instagram (caption),
  Facebook (caption + waqt), aur har ek ka haal: approve ka intezar / scheduled / posted ✅ / fail, retry ke liye rakhi ⚠️.
- Approve se pehle kuch post nahi hota; doosra Approve dobara queue nahi karta; jo post ho chuka woh dobara nahi.

## 5. Aap ke karne ke kaam (sirf ek dafa)

1. **Research ke liye free YouTube key** (5 minute, free, koi AI nahi): Google Cloud (jahan YouTube ka project hai) → APIs & Services
   → Credentials → Create credentials → API key; "YouTube Data API v3" par restrict karein. GitHub → Settings → Secrets
   → Actions → New secret: naam `YT_API_KEY`. Is ke baghair market research khaali rehti hai (aaj tak `market_n: 0` tha);
   search suggestions aur apne views phir bhi chalte hain.
2. **Behtar offline awaaz:** Actions → "Offline voice (one-time setup)" → Run (Piper Hindi awaaz).
3. Report dekh kar merge ki manzoori, aur Claude publisher ki nayi hidayat lagane ki manzoori.

## 6. Test report (asli runs, 14 Dec 2026)

**Is machine par (asli 3D ke saath): 65/65 checks pass.** **GitHub par (eSpeak awaaz ke saath, bina 3D): 64/64 pass**
(ek check sirf wahan hota hai jahan Blender ho), plus purane 13/13 regression tests. Tafseel: `docs/independence_test.json`,
`docs/publishing_check.json` (vidIQ), `docs/platform_check.json` (Facebook + research).

| Aap ki maangi hui jaanch | Natija |
|---|---|
| AI ke baghair content | ✅ AI keys hata kar, AI websites block kar ke: main kahani (218 s, 60 lines) + Short, script, scenes. Kisi AI website se ek bhi connection ki koshish nahi |
| AI ke baghair trend research | ✅ YouTube suggestions GitHub par live chalin (bina key); internet band ho to saved data "CACHED from" likh kar. ⚠️ Hafte ki market research ke liye `YT_API_KEY` chahiye (abhi nahi laga) |
| Offline 3D + awaaz ka backup | ✅ Short Blender 3D mein bani, internet band, 1 CPU / 2 GB, 40% preset (46 minute). GitHub par eSpeak ne 65 lines offline boleen. Koi engine na ho to video subtitle-led + note |
| Har platform ke captions/hashtags | ✅ YouTube, TikTok (#shorts samait), Instagram (5 hashtags), Facebook: sab text check pass; "trending"/"4K" jaise dawe nahi |
| Approval + double se bachao | ✅ Approve qabool, batch "approved"; doosra Approve dobara queue nahi karta; Approve se pehle kuch post nahi |
| vidIQ free posting: YouTube, TikTok, Instagram | ✅ aaj ki asli approved posts se (0 credits, Free plan, teeno accounts canPublish). Koi test post nahi ki |
| Facebook API | ✅ asli token ka read-only check pass. Badi video ka 413 masla theek (mock Facebook par 190 MB 6 tukdon mein); retry sirf mana ki hui videos ki, double nahi |
| Ruke hue run ki recovery | ✅ ruka run RECOVERY dikhata hai; "Resume a stopped day" saved plan + frames se; 3D fail = 2D + note |

### Imaandari se: kya check nahi ho saka

- Facebook ka naya tukdon wala upload asli Facebook par abhi nahi chala (test post nahi karni thi). Merge ke baad 14 Dec
  ki main video ka retry hi iska pehla asli imtihan hoga; agar woh fail ho to card par ⚠️ aur `fb_errors` mein wajah aayegi.
- Piper offline awaaz: is machine se uski website band thi; GitHub par "Offline voice" workflow chalane par test hogi.
- TikTok: vidIQ "delivered" batata hai; video public hai ya nahi, woh TikTok app mein hi pakka dikhta hai.
- Subtitle-led video mein Hindi matra is machine ke ffmpeg mein thodi ghalat lagi; GitHub ka ffmpeg aam tor par sahi hota hai.
