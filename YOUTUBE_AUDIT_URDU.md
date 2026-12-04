# YouTube API audit: Claude ke baghair posting kaise chalu ho

## Abhi kya ho raha hai
- **Research, story, videos banana aur approval** pehle se GitHub par chalte hain. Claude bhi band ho jaye to yeh chalte rahenge.
- **Sirf YouTube par upload** ke liye abhi Claude (vidIQ ke zariye) chahiye. Wajah: Google naye, bina audit wale API projects ki upload ki hui videos ko **private lock** kar deta hai. Isi liye 2 Dec ko upload vidIQ par shift ki gayi thi.
- vidIQ ko seedha GitHub mein nahi joda ja sakta: vidIQ ki **API key sirf parhne ke liye hai**, us se post ya publish nahi hota (vidIQ ka apna support page yehi kehta hai).

## Hal: Google se audit pass karwana (free, ek dafa)
Audit pass hote hi GitHub khud YouTube par upload karega. Phir na Claude chahiye, na vidIQ.

1. Wohi Gmail kholein jis par Bubu Toons channel aur `bubu-studio` Google Cloud project hai.
2. Yeh form kholein: **https://support.google.com/youtube/contact/yt_api_form**
3. "I would like to" mein **"Request a quota extension / audit"** (API Services audit) chunein.
4. Neeche diye gaye English jawab copy paste kar dein.
5. Submit karein. Google aam tor par 1 se 3 hafte mein email karta hai. Koi sawal poochein to Claude se jawab likhwa lein.

### Form ke jawab (copy paste)
- **Project number:** Google Cloud console mein `bubu-studio` project ke Dashboard par "Project number" likha hai, woh daalein.
- **API client name:** Bubu Studio
- **Website / privacy policy:** https://shahzaibz481-hue.github.io/Bubu-studio/privacy.html
- **Who uses the client:** Only me, the owner of the YouTube channel BUBU TOONS (channel ID UCRm4t-WrvIHlI-j2H7KZDEA). It is a private internal tool, not offered to other users.
- **What does the client do:** It is my own publishing tool for my kids' cartoon channel. A GitHub Actions workflow renders original animated videos (our own drawings, synthesized music and voices). I review every video on a private dashboard and approve it. Only after my approval does the tool upload the video to my own channel with videos.insert, set it as Made for Kids, schedule it with publishAt, and set the thumbnail. It also reads my own channel statistics for a dashboard, adds my videos to my own playlists, updates my channel branding, and searches public kids videos to pick topics.
- **API methods used:** videos.insert, videos.update, videos.list, thumbnails.set, channels.list, channels.update, channelBanners.insert, playlists.insert, playlistItems.insert, playlistItems.list, search.list
- **Expected uploads:** about 3 to 4 videos per day to one channel.
- **Data storage:** No data from other users is stored. Only my own video links and view counts are saved in my GitHub repository.

## Audit pass hone ke baad (ek line ki tabdeeli)
`config.json` mein yeh line:

```
"youtube_upload": "vidiq",
```

badal kar yeh kar dein:

```
"youtube_upload": "api",
```

Bas. Is ke baad dashboard par **Approve** dabate hi GitHub khud videos YouTube par schedule karega, links dashboard par aa jayenge, aur Claude wali scheduled task band ki ja sakti hai.

Jab tak audit pass nahi hota, Claude wali scheduled task ko **band na karein**, warna approve ki hui videos post nahi hongi.
