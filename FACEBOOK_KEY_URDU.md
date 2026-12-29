# Facebook page ki nayi key

Kab: jab studio khud likhe ke Facebook ke numbers band hone wale hain (har taqreeban 90 din), ya jab Facebook par posting ruk jaye.
Key kabhi chat ya screenshot mein na bhejein. Woh sirf GitHub ke `FB_PAGE_TOKEN` mein jati hai.

1. https://developers.facebook.com/tools/explorer/ kholein. Upar **Meta App** mein **Bubu Noir Studio** chunein (purani "Bubu Studio" nahi).
2. In permissions par tick ho: `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `read_insights`. Phir **Generate Access Token** dabayein, page chunein aur sab allow karein.
3. (Yeh qadam zaroori hai, warna key 2 ghante mein khatam ho jati hai.) Key ke saath **(i)** dabayein, **Open in Access Token Tool**, phir neeche **Extend Access Token**. Nayi lambi key copy karein.
4. Explorer mein wapas aa kar woh key **Access Token** ke khane mein paste karein.
5. Submit ke saath wale khane mein yeh likhein aur **Submit** dabayein: `1277090715692566?fields=name,access_token`
6. Jawab mein `access_token` ke aage quotes ke andar wali poori key copy karein, quotes ke baghair.
7. https://github.com/shahzaibz481-hue/Bubu-studio/settings/secrets/actions/FB_PAGE_TOKEN kholein, paste karein, **Update secret** dabayein.

`FB_PAGE_ID` mein hamesha yeh number rehta hai: `1277090715692566`. Wahan key kabhi na daalein.
