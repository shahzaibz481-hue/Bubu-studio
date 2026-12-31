# YouTube: Claude ke baghair posting chalu karna (ek dafa ka form)

Google bina audit wale tool ki upload ki hui videos ko private lock kar deta hai. Audit pass hote hi studio khud pehchan leta hai
(hafte mein do dafa check hota hai) aur Approve ke baad GitHub seedha YouTube par video lagata hai. Aap ko koi code nahi badalna.
Faisla Google ka hai, pass hone ki guarantee nahi. Tab tak YouTube ki videos vidIQ ke zariye lagti rahengi.

1. Us Gmail se login karein jis par Bubu Noir channel hai.
2. Form kholein: https://support.google.com/youtube/contact/yt_api_form
3. API audit / quota wali request chunein aur neeche ke jawab copy karein.

- **Project number:** Google Cloud console mein `bubu-studio` project ke Dashboard par likha hai.
- **API client name:** Bubu Studio
- **Privacy policy:** https://shahzaibz481-hue.github.io/Bubu-studio/privacy.html
- **Who uses the client:** Only me, the owner of the YouTube channel Bubu Noir (channel ID UCRm4t-WrvIHlI-j2H7KZDEA). It is an internal tool, not offered to other users.
- **What does the client do:** It is my own publishing tool for my documentary channel. GitHub Actions renders original 3D documentaries with Urdu narration, English subtitles and named sources. I watch every video on a dashboard and approve it. Only after my approval does the tool upload it to my own channel with videos.insert, schedule it with publishAt and set its thumbnail. The videos are for a general audience, not made for kids. It also reads my own channel statistics, adds my videos to my own playlists, and once a week searches public documentaries to see which subjects interest people.
- **API methods used:** videos.insert, videos.update, videos.list, thumbnails.set, channels.list, channels.update, playlists.list, playlists.insert, playlistItems.list, playlistItems.insert, search.list, and YouTube Analytics reports.query
- **Expected uploads:** 3 videos a day to one channel.
- **Data storage:** No data of other users is stored. Links and view counts of my own videos and public view counts of other documentaries are kept in my GitHub repository.
