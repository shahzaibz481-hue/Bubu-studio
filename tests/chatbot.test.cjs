/* The assistant must understand the owner's own way of writing.   node tests/chatbot.test.cjs */
const assert = require("assert"), { understand, studioDay } = require("../docs/shared/chatbot.js");
const now = new Date("2026-12-25T17:00:00Z"), it = (id, mode, title, status = "ready_for_review", x = {}) => ({ production_id: id, mode, title, status, ...x });   // Friday 10 PM in Pakistan
const items = [it("a", "main", "Krakatoa: The Loudest Sound in History"), it("a-short-01", "short", "The Sound Heard 4,800 km Away"), it("a-short-02", "short", "The Colour of the Sky"), it("a-part-01", "clip", "Krakatoa: The Loudest Sound in History | Part 1/6", "ready_for_review", { part: 1 }), it("b", "main", "The Ghost Ship Mary Celeste", "approved")];
const u = (t, studio = "documentary") => understand(t, { now, items, studio }); let n = 0;
const same = (t, want, studio) => { const r = u(t, studio); for (const k in want) assert.deepStrictEqual(r[k], want[k], `${t} -> ${JSON.stringify({ ...r, hits: r.hits && r.hits.map(x => x.production_id) })}`); n++; };
same("aaj kya ban raha hai?", { do: "status" }); same("Bn rhi ha?", { do: "status" }); same("kitni videos approval k liye hain", { do: "waiting" });
same("youtube ke views kitne hain", { do: "numbers", p: "youtube" }); same("یوٹیوب کے ویوز کتنے ہیں؟", { do: "numbers", p: "youtube" }); same("kitne followers hain", { do: "numbers", p: undefined });
same("tiktok kholo", { do: "open", tab: "tiktok" }); same("insta dikhao", { do: "open", tab: "instagram" }); same("facebook ka link do", { do: "links", p: "facebook" });
same("kal ka topic: Pyramids of Giza", { do: "topic", day: "Saturday", topic: "Pyramids of Giza" }); same("monday ka topic taj mahal rakho", { do: "topic", day: "Monday", topic: "taj mahal" }); same("Peer ka topic Taj Mahal kr do", { do: "topic", day: "Monday", topic: "Taj Mahal" });
same("sunday ka topic auto", { do: "topic", day: "Sunday", topic: "" }); same("kal ka topic kya hai?", { do: "week", day: "Saturday" }); same("weekly topics dikhao", { do: "week" });
same("Bermuda Triangle par mat banana", { do: "avoid", topic: "Bermuda Triangle" });
same("posting rok do", { do: "switch", what: "posting", on: false }); same("posting chalu kr do", { do: "switch", what: "posting", on: true }); same("پوسٹنگ بند کر دو", { do: "switch", what: "posting", on: false });
same("video banana band kr do", { do: "switch", what: "production", on: false }); same("video banana shuru kro", { do: "switch", what: "production", on: true }); same("aaj ki video abhi banao", { do: "start" });
same("sab se zyada dekhi gayi video", { do: "best" }); same("cartoon studio kholo", { do: "studio", to: "cartoon" }); same("documentary studio kholo", { do: "studio", to: "documentary" }, "cartoon");
same("agli post kab hogi", { do: "when" }); same("tum kya kya kar sakte ho", { do: "help" }); same("salam", { do: "help", hello: true }); same("asdf qwer", { do: "unknown" });
const pick = (t, act, ids, note) => { const r = u(t); assert.equal(r.do, "decide", t); assert.equal(r.act, act, t); assert.equal(r.hits.map(x => x.production_id).join(), ids, t); if (note !== undefined) assert.equal(r.note, note); n++; };
pick("krakatoa approve karo", "approve", "a,a-part-01"); pick("short 2 approve kr do", "approve", "a-short-02"); pick("part 1 reject karo", "reject", "a-part-01"); pick("mary celeste reject kro", "reject", "b"); pick("mary celeste revision: awaz tez karo", "revision", "b", "awaz tez karo"); pick("mary celeste approve karo", "approve", "a,a-short-01,a-short-02,a-part-01");
assert.equal(studioDay(new Date("2026-12-25T13:30:00Z")), "Friday"); assert.equal(studioDay(new Date("2026-12-26T02:00:00Z")), "Friday"); n += 2;
console.log(`${n} assistant checks passed`);
