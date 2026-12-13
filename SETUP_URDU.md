# Bubu Toons Studio: setup guide (Roman Urdu)

Yeh aap ka apna tool hai, **100% independent**: is mein na vidIQ chahiye, na Claude, na koi connector, na koi credit. Yeh aap ke free **GitHub** account par chalta hai aur seedha **YouTube** aur **Facebook** se baat karta hai. Aap ka phone on rehna bhi zaroori nahi.

**Aap ka link (Chrome mein bookmark karein):** `https://<aap-ka-github-naam>.github.io/bubu-studio/`
Is link par roz ki videos chal kar dekh sakte hain, aur **✅ Approve**, **🔁 Naya banao** aur **❌ Cancel** ke buttons hain. Approve dabane par GitHub khulega, wahan sirf **Submit** dabana hai.

**Roz kya hota hai:**
1. **Dopahar 1:37 baje** tool khud chalta hai.
   - **Researcher:** YouTube par dekhta hai ke bachon ki kaunsi videos chal rahi hain, mausam ka bhi khayal rakhta hai, aur pichle topics dobara nahi leta.
   - **Director + Lyricist:** Dudi aur Dam Dam ki nayi kahani aur "dudi dudi dam dam" wale bol likhta hai.
   - **Editor:** 1 main video, 3 Shorts aur thumbnail banata hai.
   - **Reviewer:** sab check karta hai, aur gadbar ho to kahani dobara likhwata hai.
2. **Publisher:** aap ke phone par **GitHub app** ki notification aati hai, jis mein saari videos aur thumbnail hote hain. Aap neeche comment mein likhein:
   - **ok:** YouTube aur Facebook par schedule (shaam 7, raat 10, raat 3 aur subah 8 baje)
   - **redo:** naya set ban kar aata hai
   - **cancel**
3. Aap ke "ok" ke baghair **kuch bhi post nahi hota.** Comment karte hi kaam foran shuru ho jata hai.

Setup sirf **ek dafa** karna hai. Har step phone par ho jata hai, aur kahin atak jayen to Claude se pooch lein.

---

## Step 1: GitHub (kaam ki jagah)
1. **github.com** par free account banayen.
2. Upar **+** dabayen, phir **New repository**. Naam `bubu-studio` rakhein aur **Public** chunein. Public is liye ke tab GitHub ka chalne ka time unlimited aur free hota hai; aap ke passwords (secrets) phir bhi chhupe rehte hain.
3. Claude app mein **Settings → Connectors → GitHub** connect karein, phir Claude ko batayen: "repo bana di". Claude saara code khud daal dega.

## Step 1b: Aap ka link chalu karna (GitHub Pages)
1. Repo mein **Settings → Pages** kholein.
2. **Source** mein "Deploy from a branch" chunein, phir branch **main** aur folder **/docs**, aur **Save** dabayen.
3. Chand minute mein aap ka link `https://<github-naam>.github.io/bubu-studio/` chalu ho jayega. Isay Chrome mein bookmark kar lein.

## Step 2: GitHub app (notification ke liye, optional)
1. Phone par **GitHub** app install karein (Play Store ya App Store) aur login karein.
2. App ki **Settings → Notifications** mein **push notifications on** karein.
3. Bas itna hi. Roz approval ki notification isi app mein aayegi, aur aap ko email bhi aayega.

## Step 3: YouTube (upload aur research ke liye, free)
1. **console.cloud.google.com** kholein. Wohi Gmail istemal karein jis par Bubu Toons channel hai. **New Project** banayen, naam `bubu-studio`.
2. **APIs & Services → Library** mein "**YouTube Data API v3**" dhoond kar **Enable** karein.
3. **Credentials → Create credentials → API key** banayen. Yeh **YT_API_KEY** hai.
4. **OAuth consent screen** par jayen:
   - **External** chunein, app ka naam `Bubu Studio` aur apna email daalein.
   - Save karein, phir **Publish app** dabayen. Is se login har hafte expire nahi hoga.
5. **Credentials → Create credentials → OAuth client ID** banayen:
   - Type: **Web application**
   - Authorized redirect URI: `https://developers.google.com/oauthplayground`
   - Is ke baad jo **Client ID** aur **Client secret** milenge, woh **YT_CLIENT_ID** aur **YT_CLIENT_SECRET** hain.
6. **developers.google.com/oauthplayground** kholein:
   - Upar ⚙️ dabayen, **"Use your own OAuth credentials"** tick karein aur Client ID aur secret daalein.
   - Baayen taraf box mein yeh likhein: `https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube`
   - **Authorize APIs** dabayen aur **Bubu Toons** channel wala account chunein. "Google hasn't verified this app" aaye to **Advanced → Go to Bubu Studio** dabayen, phir **Allow**.
   - **Exchange authorization code for tokens** dabayen. Jo **Refresh token** milega, woh **YT_REFRESH_TOKEN** hai.

## Step 4: Facebook Page (free)
1. **developers.facebook.com** par **My Apps → Create App** dabayen. Type **Other → Business** chunein, naam `Bubu Studio`.
2. **Tools → Graph API Explorer** kholein:
   - Upar apni app chunein.
   - **Permissions** mein yeh teeno add karein: `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`.
   - **Generate Access Token** dabayen aur apna Page allow karein.
3. Token ko lambi muddat ka banayen:
   - Neeche ℹ️ dabayen, phir **Open in Access Token Tool → Extend Access Token**.
   - Naya lamba token copy karein aur Explorer mein paste karein.
4. Explorer mein `me/accounts` likh kar **Submit** dabayen. Apne Page ke saamne:
   - `id` likha hoga. Yeh **FB_PAGE_ID** hai.
   - `access_token` likha hoga. Yeh **FB_PAGE_TOKEN** hai, aur yeh expire nahi hota.

## Step 4b: TikTok (free, bina vidIQ ke)
Videos TikTok par **private (Only me)** jati hain, caption aur SEO hashtags ke saath. Public aap khud TikTok app mein karte hain.
Yeh TikTok ki apni free API hai: koi credit nahi lagta. TikTok ki apni hadd: ek account par din mein takreeban 15 posts (hamari 3 se kaafi zyada).

1. **developers.tiktok.com** kholein aur apne TikTok account se **Log in** karein.
2. **Manage apps → Connect an app** dabayen. Naam `Bubu Studio` rakhein aur ek icon (thumbnail) laga dein.
3. App ki details mein yeh likhein:
   - **Platform:** Web
   - **Website / Web URL:** `https://shahzaibz481-hue.github.io/Bubu-studio/`
   - **Terms of Service URL:** `https://shahzaibz481-hue.github.io/Bubu-studio/terms.html`
   - **Privacy Policy URL:** `https://shahzaibz481-hue.github.io/Bubu-studio/privacy.html`
   - Agar TikTok website "verify" karne ke liye koi file de, to woh file Claude ko de dein; woh `docs` mein daal dega.
4. **Add products** mein yeh 2 add karein:
   - **Login Kit**: Redirect URI `https://shahzaibz481-hue.github.io/Bubu-studio/tiktok.html`
   - **Content Posting API**: **Direct Post** on karein.
5. **Scopes** mein yeh 3 hon: `user.info.basic`, `video.upload`, `video.publish`.
6. Review ka intezar nahi karna. Upar **Sandbox** chunein, ek sandbox banayen, aur **Target users** mein apna TikTok account add karein.
   Sandbox mein videos sirf private jati hain, aur hamein yahi chahiye.
7. Wahan se **Client key** aur **Client secret** copy karein. Step 5 mein inhe GitHub secrets `TIKTOK_CLIENT_KEY` aur `TIKTOK_CLIENT_SECRET` ke naam se daalein.
8. Phone par `https://shahzaibz481-hue.github.io/Bubu-studio/tiktok.html` kholein:
   - Client key paste karein, phir **TikTok se connect karein** dabayen aur **Allow** karein.
   - Phir **GitHub par save karein** dabayen, aur GitHub mein **Submit new issue** dabayen.
   - Ek minute mein Issue mein "✅ TikTok connect ho gaya" aa jayega.

Bas. Ab dashboard par **Approve** dabate hi videos TikTok par bhi chali jayengi, aur unke link dashboard data mein `tt_links` mein save hote hain.
Koi purana batch TikTok par daalna ho to: **Actions → TikTok (connect + post) → Run workflow** dabayen aur batch id likhein.

## Step 5: Secrets daalna (passwords GitHub mein)
GitHub repo mein jayen: **Settings → Secrets and variables → Actions → New repository secret**. Yeh 6 secrets ek ek kar ke daalein:

| Naam | Kahan se mila |
|---|---|
| YT_API_KEY | Step 3 |
| YT_CLIENT_ID | Step 3 |
| YT_CLIENT_SECRET | Step 3 |
| YT_REFRESH_TOKEN | Step 3 |
| FB_PAGE_ID | Step 4 |
| FB_PAGE_TOKEN | Step 4 |
| TIKTOK_CLIENT_KEY | Step 4b |
| TIKTOK_CLIENT_SECRET | Step 4b |

Facebook abhi nahi karna to us ke 2 secrets chhor dein. Tab sirf YouTube par post hoga.

## Step 6: Pehla test
1. Repo mein **Actions** tab kholein. Agar poocha jaye to "I understand... enable" dabayen.
2. **Daily videos → Run workflow** dabayen.
3. 5 se 10 minute mein **Issues** tab mein "🎬 Approval" aa jayega, aur GitHub app mein notification bhi aayegi. Videos dekhein aur comment mein **ok** likhein.
4. 5 se 10 minute mein upload ho kar schedule ho jayengi, aur usi Issue mein YouTube aur Facebook ke links aa jayenge.

## Approve karne ke 2 tareeqe
1. **Link se (aasaan):** bookmark wala link kholein, ✅ dabayen, phir **Submit new issue** dabayen.
2. **Issue se:** "🎬 Approval" Issue mein comment karein.

## Comment commands (approval Issue mein)
| Aap likhein | Kya hoga |
|---|---|
| `ok` | Post schedule ho jayengi |
| `redo` | Naya set ban kar aayega |
| `cancel` | Aaj kuch post nahi hoga |

Nayi videos abhi foran chahiye? **Actions → Daily videos → Run workflow** dabayen.

Telegram chahiye ho to woh bhi optional mojood hai. Telegram ka token aur chat ID secrets mein daalein, aur Variables mein `USE_TELEGRAM = true` set karein.

## Settings badalna (`config.json`)
- `brand`: video par likha naam (abhi "Bubu Toons")
- `times`: post hone ke waqt (Pakistan time)
- `platforms`: `["youtube", "facebook"]`

## Zaroori baatein
- Har video YouTube par khud **Made for Kids** mark hoti hai.
- Videos 2D cartoon hain jo code se banti hain, Veo jaisi asal AI video nahi. Is liye yeh hamesha free hain.
- Claude bhi madad kar sakta hai. Woh khaas kahaniyan likh kar `stories/queue/` mein daal sakta hai, aur tool pehle unhein banayega.
