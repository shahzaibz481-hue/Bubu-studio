# Baqi numbers kholne ke liye 3 chhote kaam (sab free)

Yeh kaam sirf account ka malik kar sakta hai, kyunke Google, Facebook aur Instagram ijazat aap hi se maangte hain. Koi key ya password kisi ko na bhejein: sirf GitHub ke Secrets page par paste karein. Agar yeh kaam na karein to videos banna aur post hona phir bhi chalta rahega, bas yeh numbers dashboard par "Not available yet" rahenge.

## 1. YouTube: thumbnail kitni baar dikha aur kitnon ne click kiya
**Faida:** studio jaan lega ke thumbnail kamzor hai ya video, aur agla title aur thumbnail usi hisab se banega.
**Nuqsan:** koi nahi. Yeh sirf numbers parhne ki ijazat hai.

1. [Google Cloud Credentials](https://console.cloud.google.com/apis/credentials) kholein, apna OAuth client chunein, **Client ID** aur **Client secret** saamne rakhein.
2. [YouTube Reporting API](https://console.cloud.google.com/apis/library/youtubereporting.googleapis.com) par **Enable** dabayen.
3. [OAuth Playground](https://developers.google.com/oauthplayground) kholein. Upar ⚙️ mein **Use your own OAuth credentials** tick karein aur dono cheezein daalein.
4. Baayen taraf box mein yeh poori line paste karein:
   `https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube https://www.googleapis.com/auth/yt-analytics.readonly`
5. **Authorize APIs** dabayen, **Bubu Noir** wala channel chunein, **Allow** karein, phir **Exchange authorization code for tokens**.
6. **Refresh token** copy karein aur [GitHub Secrets](https://github.com/shahzaibz481-hue/Bubu-studio/settings/secrets/actions) mein **YT_REFRESH_TOKEN** ko Update karke paste karein.

YouTube pehli report bante hi agle din se numbers deta hai, purane din nahi.

## 2. Facebook: views, reach aur watch time
**Faida:** Facebook par kaunsi video chalti hai, yeh pehli baar nazar aayega.
**Nuqsan:** koi nahi, magar naya token lagate waqt purani teen permissions bhi tick rehni chahiyen, warna posting ruk jayegi.

1. [Graph API Explorer](https://developers.facebook.com/tools/explorer/) kholein aur upar apni app chunein.
2. Permissions mein yeh chaar rakhein: `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `read_insights`.
3. **Generate Access Token** dabayen aur apna Page allow karein.
4. ℹ️ dabayen, **Open in Access Token Tool**, phir **Extend Access Token**. Naya lamba token Explorer mein paste karein.
5. Upar `me/accounts` likh kar **Submit** dabayen. Apne Page ka `access_token` copy karein.
6. [GitHub Secrets](https://github.com/shahzaibz481-hue/Bubu-studio/settings/secrets/actions) mein **FB_PAGE_TOKEN** ko Update karke paste karein.

## 3. Instagram: views, likes aur followers
**Faida:** Instagram ke numbers aayenge aur uske behtareen waqt asli views se chune jayenge.
**Nuqsan:** koi nahi.

[Instagram connect page](https://shahzaibz481-hue.github.io/Bubu-studio/instagram.html) kholein aur wahan likhe steps karein.

Teeno ke baad kuch aur karna nahi parta. Studio teen ghante ke andar naye numbers khud parh leta hai.
