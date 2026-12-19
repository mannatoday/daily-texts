// The reader's own calendar day, in any time zone. Dated pages are built days
// ahead, so the home page and today.html can follow the device clock instead
// of waiting for Daily Publish to roll the static front pages. The static
// copies stay on the Taiwan publish day for readers without JavaScript and
// for crawlers. A day that is not built yet is never requested: the newest
// built day on or before the device date is shown.
(function () {
  "use strict";

  var DATES = ["2026-09-29", "2026-09-30", "2026-10-01", "2026-10-02", "2026-10-03", "2026-10-04", "2026-10-05", "2026-10-06", "2026-10-07", "2026-10-08", "2026-10-09", "2026-10-10", "2026-10-11", "2026-10-12", "2026-10-13", "2026-10-14", "2026-10-15", "2026-10-16", "2026-10-17", "2026-10-18", "2026-10-19", "2026-10-20", "2026-10-21", "2026-10-22", "2026-10-23", "2026-10-24", "2026-10-25", "2026-10-26", "2026-10-27", "2026-10-28", "2026-10-29", "2026-10-30", "2026-10-31", "2026-11-01", "2026-11-02", "2026-11-03", "2026-11-04", "2026-11-05", "2026-11-06", "2026-11-07", "2026-11-08", "2026-11-09", "2026-11-10", "2026-11-11", "2026-11-12", "2026-11-13", "2026-11-14", "2026-11-15", "2026-11-16", "2026-11-17", "2026-11-18", "2026-11-19", "2026-11-20", "2026-11-21", "2026-11-22", "2026-11-23", "2026-11-24", "2026-11-25", "2026-11-26", "2026-11-27", "2026-11-28", "2026-11-29", "2026-11-30", "2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-05", "2026-12-06", "2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11", "2026-12-12", "2026-12-13", "2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18", "2026-12-19", "2026-12-20", "2026-12-21", "2026-12-22", "2026-12-23", "2026-12-24", "2026-12-25", "2026-12-26", "2026-12-27", "2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31", "2027-01-01", "2027-01-02", "2027-01-03", "2027-01-04", "2027-01-05", "2027-01-06", "2027-01-07", "2027-01-08", "2027-01-09", "2027-01-10"];
  var HOME = {"zh": {"2026-12-15": {"label": "2026 年 12 月 15 日（星期二）", "verses": [["耶路撒冷 啊，你當洗去心中的惡， 使你可以得救。 惡念在你裏面要存到幾時呢？", "耶利米書 4:14"], ["赦免我們的罪， 因為我們也赦免凡虧欠我們的人。 不叫我們陷入試探。( [ 11.4] 有古卷加「救我們脫離那惡者。」)』」", "路加福音 11:4"]]}, "2026-12-16": {"label": "2026 年 12 月 16 日（星期三）", "verses": [["「不可心裏恨你的弟兄；要指摘你的鄰舍，免得因他承擔罪過。", "利未記 19:17"], ["末了，弟兄們，願你們喜樂。要追求完全；要接受鼓勵；要同心合意；要彼此和睦。如此，慈愛和平的上帝必與你們同在。", "哥林多後書 13:11"]]}, "2026-12-17": {"label": "2026 年 12 月 17 日（星期四）", "verses": [["我為他寫了許多條( [ 8.12] 「許多條」：原文另譯「萬條」。)律法， 他卻以為與他毫無關係。", "何西阿書 8:12"], ["從前所寫的聖經都是為教導我們寫的，要使我們藉着忍耐和因聖經所生的安慰，得着盼望。", "羅馬書 15:4"]]}, "2026-12-18": {"label": "2026 年 12 月 18 日（星期五）", "verses": [["上行之詩。 耶和華啊， 我從深處求告你！主啊，求你聽我的聲音！ 求你側耳聽我懇求的聲音！", "詩篇 130:1–2"], ["有一大羣人到他那裏，帶着瘸子、盲人、肢殘的、聾啞的，和好些別的病人，都放在他腳前，他就治好了他們。", "馬太福音 15:30"]]}, "2026-12-19": {"label": "2026 年 12 月 19 日（星期六）", "verses": [["耶和華啊，沒有誰能與你相比！ 你本為大，你的名也大有能力。", "耶利米書 10:6"], ["因為，出於上帝的話，沒有一句不帶能力的。」", "路加福音 1:37"]]}, "2026-12-20": {"label": "2026 年 12 月 20 日（星期日）", "verses": [["有一道河，這河的分汊使上帝的城歡喜， 這城就是至高者居住的聖所。上帝在其中，城必不動搖； 到天一亮，上帝必幫助這城。", "詩篇 46:4–5"], ["列國要藉着城的光行走；地上的君王要把自己的榮耀帶給那城。", "啟示錄 21:24"]]}, "2026-12-21": {"label": "2026 年 12 月 21 日（星期一）", "verses": [["主啊，你為我伸冤， 你救贖了我的命。", "耶利米哀歌 3:58"], ["他們正用石頭打 司提反 的時候，他呼求說：「主耶穌啊，求你接納我的靈魂！」", "使徒行傳 7:59"]]}, "2026-12-22": {"label": "2026 年 12 月 22 日（星期二）", "verses": [["願耶和華使你們 和你們的子孫日見增加。", "詩篇 115:14"], ["高聲喊着說： 「你在婦女中是有福的！ 你所懷的胎也是有福的！", "路加福音 1:42"]]}, "2026-12-23": {"label": "2026 年 12 月 23 日（星期三）", "verses": [["上帝就照着他的形像創造人，照着上帝的形像創造他們([1.27]「他們」：原文是「他」。)；他創造了他們，有男有女。", "創世記 1:27"], ["然而，照主的安排，女人不可沒有男人，男人也不可沒有女人。因為女人原是由男人而出，男人是藉着女人而生；但萬有都是出於上帝。", "哥林多前書 11:11–12"]]}, "2026-12-24": {"label": "2026 年 12 月 24 日（星期四）", "verses": [["亞撒 出去迎戰，在 瑪利沙 的 洗法谷 彼此擺陣。", "歷代志下 14:10"], ["父差子作世人的救主，這是我們所看見並且作見證的。", "約翰一書 4:14"]]}, "2026-12-25": {"label": "2026 年 12 月 25 日（星期五）", "verses": [["你的話是我腳前的燈， 是我路上的光。", "詩篇 119:105"], ["眾天使離開他們，升天去了。牧羊人彼此說：「我們往 伯利恆 去，看看所成的事，就是主所告訴我們的。」", "路加福音 2:15"]]}, "2026-12-26": {"label": "2026 年 12 月 26 日（星期六）", "verses": [["耶和華對我說：「你看得不錯；因為我要看守( [ 1.12] 「看守」與「杏樹枝」的希伯來話發音相近。)我的話，使它實現。」", "耶利米書 1:12"], ["等到時候成熟，上帝就差遣他的兒子，為女子所生，且生在律法之下，為要把律法之下的人贖出來，使我們獲得兒子的名分。", "加拉太書 4:4–5"]]}, "2026-12-27": {"label": "2026 年 12 月 27 日（星期日）", "verses": [["大衛的訓誨詩。 過犯得赦免， 罪惡蒙遮蓋的人有福了！", "詩篇 32:1"], ["我們藉着這愛子的血得蒙救贖，過犯得以赦免，這是照他豐富的恩典，", "以弗所書 1:7"]]}, "2026-12-28": {"label": "2026 年 12 月 28 日（星期一）", "verses": [["看哪， 波阿斯 正從 伯利恆 來，對收割的人說：「願耶和華與你們同在！」他們對他說：「願耶和華賜福給你！」", "路得記 2:4"], ["願平安( [ 6.23] 「平安」或譯「和平」。)、慈愛、信心從父上帝和主耶穌基督歸給弟兄們。", "以弗所書 6:23"]]}, "2026-12-29": {"label": "2026 年 12 月 29 日（星期二）", "verses": [["上帝啊，我的愚昧，你原知道， 我的罪愆不能向你隱瞞。", "詩篇 69:5"], ["耶穌第三次對他說：「 約翰 的兒子 西門 ，你愛我嗎？」 彼得 因為耶穌第三次對他說「你愛我嗎」，就憂愁，對耶穌說：「主啊，你無所不知，你知道我愛你。」耶穌說：「你餵養我的羊。", "約翰福音 21:17"]]}, "2026-12-30": {"label": "2026 年 12 月 30 日（星期三）", "verses": [["當遠離誣告的事。不可殺害無辜和義人，因我必不以惡人為義。", "出埃及記 23:7"], ["末了，弟兄們，凡是真實的、凡是可敬的、凡是公義的、凡是清潔的、凡是可愛的、凡是有美名的，若有甚麼德行，若有甚麼稱讚，你們都要留意。", "腓立比書 4:8"]]}, "2026-12-31": {"label": "2026 年 12 月 31 日（星期四）", "verses": [["你要謹守耶和華－你上帝的誡命，遵行他的道，敬畏他。", "申命記 8:6"], ["凡遵行我天父旨意的人就是我的兄弟、姊妹和母親。」", "馬太福音 12:50"]]}, "2027-01-01": {"label": "2027 年 1 月 1 日（星期五）", "verses": [["他們要把銀子拋棄在街上，看金子如污穢之物。正當耶和華發怒的日子，金銀不能拯救他們，不能滿足食慾，也不能使肚腹飽滿，反倒成了自己罪孽的絆腳石。", "以西結書 7:19"], ["耶穌說：「你若願意作完全人，去變賣你所擁有的，分給窮人，就必有財寶在天上；然後來跟從我。」", "馬太福音 19:21"]]}, "2027-01-02": {"label": "2027 年 1 月 2 日（星期六）", "verses": [["他僕人 亞伯拉罕 的後裔， 他所揀選 雅各 的子孫哪， 要記念他奇妙的作為和他的奇事， 並他口中的判語。", "詩篇 105:5"], ["深哉，上帝的豐富、智慧和知識！ 他的判斷何其難測！ 他的蹤跡何其難尋！", "羅馬書 11:33"]]}, "2027-01-03": {"label": "2027 年 1 月 3 日（星期日）", "verses": [["說：「我赤身出於母胎，也必赤身歸回；賞賜的是耶和華，收取的也是耶和華。耶和華的名是應當稱頌的。」", "約伯記 1:21"], ["看哪，那些忍耐的人，我們稱他們是有福的。你們聽見過 約伯 的忍耐，也看見主給他的結局，知道主是充滿憐憫和慈悲的。", "雅各書 5:11"]]}, "2027-01-04": {"label": "2027 年 1 月 4 日（星期一）", "verses": [["耶和華的名是堅固臺， 義人奔入就得安穩。", "箴言 18:10"], ["他曾救我們脫離那極大的死亡，他要繼續救我們，而且我們指望他將來還要救我們。", "哥林多後書 1:10"]]}, "2027-01-05": {"label": "2027 年 1 月 5 日（星期二）", "verses": [["你不要怕他們， 因為我與你同在，要拯救你。 這是耶和華說的。」", "耶利米書 1:8"], ["我對你們說了這些事，是要使你們在我裏面有平安。在世上你們有苦難，但你們要有勇氣( [ 16.33] 「但你們要有勇氣」或譯「但你們放心」。)，我已經勝過世界。」", "約翰福音 16:33"]]}, "2027-01-06": {"label": "2027 年 1 月 6 日（星期三）", "verses": [["凡事都有定期， 天下每一事務都有定時。", "傳道書 3:1"], ["「那生下來作 猶太 人之王的在哪裏？我們在東方看見他的星，特來拜他。」", "馬太福音 2:2"]]}, "2027-01-07": {"label": "2027 年 1 月 7 日（星期四）", "verses": [["王對 但以理 說：「你既能講明這奧祕，你們的上帝誠然是萬神之神、萬王之主，是奧祕的啟示者。」", "但以理書 2:47"], ["「諸位，為甚麼做這些事呢？我們也是人，性情和你們一樣。我們傳福音給你們，是要你們離棄這些虛妄的事，歸向那創造天、地、海和其中萬物的永生的上帝。", "使徒行傳 14:15"]]}, "2027-01-08": {"label": "2027 年 1 月 8 日（星期五）", "verses": [["耶和華啊，你認識我，看見我， 你察驗我向你的心如何。 求你將他們拉出來， 如將宰的羊， 為殺戮的日子分別出來。", "耶利米書 12:3"], ["耶穌第三次對他說：「 約翰 的兒子 西門 ，你愛我嗎？」 彼得 因為耶穌第三次對他說「你愛我嗎」，就憂愁，對耶穌說：「主啊，你無所不知，你知道我愛你。」耶穌說：「你餵養我的羊。", "約翰福音 21:17"]]}, "2027-01-09": {"label": "2027 年 1 月 9 日（星期六）", "verses": [["耶和華不算為有罪， 內心沒有詭詐的人有福了！", "詩篇 32:2"], ["我們若認自己的罪，上帝是信實的，是公義的，必要赦免我們的罪，洗淨我們一切的不義。", "約翰一書 1:9"]]}, "2027-01-10": {"label": "2027 年 1 月 10 日（星期日）", "verses": [["耶和華如此說： 「不要出聲哀哭， 你的眼目也不要流淚； 因你的辛勞必有報償， 他們必從仇敵之地歸回。 這是耶和華說的。", "耶利米書 31:16"], ["於是耶穌進前來，按着槓，抬的人就站住了。耶穌說：「年輕人，我吩咐你，起來！」那死人就坐了起來，開始說話，耶穌就把他交給他的母親。", "路加福音 7:14–15"]]}}, "en": {"2026-12-15": {"label": "Tuesday, December 15, 2026", "verses": [["Jerusalem, wash the evil from your heart and be saved. How long will you harbor wicked thoughts?", "Jeremiah 4:14"], ["Forgive us our sins, for we also forgive everyone who sins against us. And lead us not into temptation.’ ”", "Luke 11:4"]]}, "2026-12-16": {"label": "Wednesday, December 16, 2026", "verses": [["“ ‘Do not hate a fellow Israelite in your heart. Rebuke your neighbor frankly so you will not share in their guilt.", "Leviticus 19:17"], ["Finally, brothers and sisters, rejoice! Strive for full restoration, encourage one another, be of one mind, live in peace. And the God of love and peace will be with you.", "2 Corinthians 13:11"]]}, "2026-12-17": {"label": "Thursday, December 17, 2026", "verses": [["I wrote for them the many things of my law, but they regarded them as something foreign.", "Hosea 8:12"], ["For everything that was written in the past was written to teach us, so that through the endurance taught in the Scriptures and the encouragement they provide we might have hope.", "Romans 15:4"]]}, "2026-12-18": {"label": "Friday, December 18, 2026", "verses": [["Psalm 130 Out of the depths I cry to you, Lord; Lord, hear my voice. Let your ears be attentive to my cry for mercy.", "Psalm 130:1-2"], ["Great crowds came to him, bringing the lame, the blind, the crippled, the mute and many others, and laid them at his feet; and he healed them.", "Matthew 15:30"]]}, "2026-12-19": {"label": "Saturday, December 19, 2026", "verses": [["No one is like you, Lord; you are great, and your name is mighty in power.", "Jeremiah 10:6"], ["For no word from God will ever fail.”", "Luke 1:37"]]}, "2026-12-20": {"label": "Sunday, December 20, 2026", "verses": [["There is a river whose streams make glad the city of God, the holy place where the Most High dwells. God is within her, she will not fall; God will help her at break of day.", "Psalm 46:4-5"], ["The nations will walk by its light, and the kings of the earth will bring their splendor into it.", "Revelation 21:24"]]}, "2026-12-21": {"label": "Monday, December 21, 2026", "verses": [["You, Lord, took up my case; you redeemed my life.", "Lamentations 3:58"], ["While they were stoning him, Stephen prayed, “Lord Jesus, receive my spirit.”", "Acts 7:59"]]}, "2026-12-22": {"label": "Tuesday, December 22, 2026", "verses": [["May the Lord cause you to flourish, both you and your children.", "Psalm 115:14"], ["In a loud voice she exclaimed: “Blessed are you among women, and blessed is the child you will bear!", "Luke 1:42"]]}, "2026-12-23": {"label": "Wednesday, December 23, 2026", "verses": [["So God created mankind in his own image, in the image of God he created them; male and female he created them.", "Genesis 1:27"], ["Nevertheless, in the Lord woman is not independent of man, nor is man independent of woman. For as woman came from man, so also man is born of woman. But everything comes from God.", "1 Corinthians 11:11-12"]]}, "2026-12-24": {"label": "Thursday, December 24, 2026", "verses": [["Asa went out to meet him, and they took up battle positions in the Valley of Zephathah near Mareshah.", "2 Chronicles 14:10"], ["And we have seen and testify that the Father has sent his Son to be the Savior of the world.", "1 John 4:14"]]}, "2026-12-25": {"label": "Friday, December 25, 2026", "verses": [["Your word is a lamp for my feet, a light on my path.", "Psalm 119:105"], ["When the angels had left them and gone into heaven, the shepherds said to one another, “Let’s go to Bethlehem and see this thing that has happened, which the Lord has told us about.”", "Luke 2:15"]]}, "2026-12-26": {"label": "Saturday, December 26, 2026", "verses": [["The Lord said to me, “You have seen correctly, for I am watching to see that my word is fulfilled.”", "Jeremiah 1:12"], ["But when the set time had fully come, God sent his Son, born of a woman, born under the law, to redeem those under the law, that we might receive adoption to sonship.", "Galatians 4:4-5"]]}, "2026-12-27": {"label": "Sunday, December 27, 2026", "verses": [["Psalm 32 Blessed is the one whose transgressions are forgiven, whose sins are covered.", "Psalm 32:1"], ["In him we have redemption through his blood, the forgiveness of sins, in accordance with the riches of God’s grace", "Ephesians 1:7"]]}, "2026-12-28": {"label": "Monday, December 28, 2026", "verses": [["Just then Boaz arrived from Bethlehem and greeted the harvesters, “The Lord be with you!” “The Lord bless you!” they answered.", "Ruth 2:4"], ["Peace to the brothers and sisters, and love with faith from God the Father and the Lord Jesus Christ.", "Ephesians 6:23"]]}, "2026-12-29": {"label": "Tuesday, December 29, 2026", "verses": [["You, God, know my folly; my guilt is not hidden from you.", "Psalm 69:5"], ["The third time he said to him, “Simon son of John, do you love me?” Peter was hurt because Jesus asked him the third time, “Do you love me?” He said, “Lord, you know all things; you know that I love you.” Jesus said, “Feed my sheep.", "John 21:17"]]}, "2026-12-30": {"label": "Wednesday, December 30, 2026", "verses": [["Have nothing to do with a false charge and do not put an innocent or honest person to death, for I will not acquit the guilty.", "Exodus 23:7"], ["Finally, brothers and sisters, whatever is true, whatever is noble, whatever is right, whatever is pure, whatever is lovely, whatever is admirable—if anything is excellent or praiseworthy—think about such things.", "Philippians 4:8"]]}, "2026-12-31": {"label": "Thursday, December 31, 2026", "verses": [["Observe the commands of the Lord your God, walking in obedience to him and revering him.", "Deuteronomy 8:6"], ["For whoever does the will of my Father in heaven is my brother and sister and mother.”", "Matthew 12:50"]]}, "2027-01-01": {"label": "Friday, January 1, 2027", "verses": [["“ ‘They will throw their silver into the streets, and their gold will be treated as a thing unclean. Their silver and gold will not be able to deliver them in the day of the Lord’s wrath. It will not satisfy their hunger or fill their stomachs, for it has caused them to stumble into sin.", "Ezekiel 7:19"], ["Jesus answered, “If you want to be perfect, go, sell your possessions and give to the poor, and you will have treasure in heaven. Then come, follow me.”", "Matthew 19:21"]]}, "2027-01-02": {"label": "Saturday, January 2, 2027", "verses": [["Remember the wonders he has done, his miracles, and the judgments he pronounced,", "Psalm 105:5"], ["Oh, the depth of the riches of the wisdom and knowledge of God! How unsearchable his judgments, and his paths beyond tracing out!", "Romans 11:33"]]}, "2027-01-03": {"label": "Sunday, January 3, 2027", "verses": [["and said: “Naked I came from my mother’s womb, and naked I will depart. The Lord gave and the Lord has taken away; may the name of the Lord be praised.”", "Job 1:21"], ["As you know, we count as blessed those who have persevered. You have heard of Job’s perseverance and have seen what the Lord finally brought about. The Lord is full of compassion and mercy.", "James 5:11"]]}, "2027-01-04": {"label": "Monday, January 4, 2027", "verses": [["The name of the Lord is a fortified tower; the righteous run to it and are safe.", "Proverbs 18:10"], ["He has delivered us from such a deadly peril, and he will deliver us again. On him we have set our hope that he will continue to deliver us,", "2 Corinthians 1:10"]]}, "2027-01-05": {"label": "Tuesday, January 5, 2027", "verses": [["Do not be afraid of them, for I am with you and will rescue you,” declares the Lord.", "Jeremiah 1:8"], ["“I have told you these things, so that in me you may have peace. In this world you will have trouble. But take heart! I have overcome the world.”", "John 16:33"]]}, "2027-01-06": {"label": "Wednesday, January 6, 2027", "verses": [["There is a time for everything, and a season for every activity under the heavens:", "Ecclesiastes 3:1"], ["and asked, “Where is the one who has been born king of the Jews? We saw his star when it rose and have come to worship him.”", "Matthew 2:2"]]}, "2027-01-07": {"label": "Thursday, January 7, 2027", "verses": [["The king said to Daniel, “Surely your God is the God of gods and the Lord of kings and a revealer of mysteries, for you were able to reveal this mystery.”", "Daniel 2:47"], ["“Friends, why are you doing this? We too are only human, like you. We are bringing you good news, telling you to turn from these worthless things to the living God, who made the heavens and the earth and the sea and everything in them.", "Acts 14:15"]]}, "2027-01-08": {"label": "Friday, January 8, 2027", "verses": [["Yet you know me, Lord; you see me and test my thoughts about you. Drag them off like sheep to be butchered! Set them apart for the day of slaughter!", "Jeremiah 12:3"], ["The third time he said to him, “Simon son of John, do you love me?” Peter was hurt because Jesus asked him the third time, “Do you love me?” He said, “Lord, you know all things; you know that I love you.” Jesus said, “Feed my sheep.", "John 21:17"]]}, "2027-01-09": {"label": "Saturday, January 9, 2027", "verses": [["Blessed is the one whose sin the Lord does not count against them and in whose spirit is no deceit.", "Psalm 32:2"], ["If we confess our sins, he is faithful and just and will forgive us our sins and purify us from all unrighteousness.", "1 John 1:9"]]}, "2027-01-10": {"label": "Sunday, January 10, 2027", "verses": [["This is what the Lord says: “Restrain your voice from weeping and your eyes from tears, for your work will be rewarded,” declares the Lord. “They will return from the land of the enemy.", "Jeremiah 31:16"], ["Then he went up and touched the bier they were carrying him on, and the bearers stood still. He said, “Young man, I say to you, get up!” The dead man sat up and began to talk, and Jesus gave him back to his mother.", "Luke 7:14-15"]]}}};

  function pad(n) {
    return (n < 10 ? "0" : "") + n;
  }

  function deviceISO() {
    try {
      var now = new Date();
      if (isNaN(now.getTime())) return "";
      var y = now.getFullYear();
      var m = now.getMonth() + 1;
      var d = now.getDate();
      if (y < 1000 || m < 1 || m > 12 || d < 1 || d > 31) return "";
      return y + "-" + pad(m) + "-" + pad(d);
    } catch (err) {
      return "";
    }
  }

  // The device's own day. Kept under this name for the code below.
  function siteISO() {
    return deviceISO();
  }

  function published() {
    var copy = [];
    if (!DATES || !DATES.length) return copy;
    for (var i = 0; i < DATES.length; i++) {
      if (/^\d{4}-\d{2}-\d{2}$/.test(DATES[i])) copy.push(DATES[i]);
    }
    copy.sort();
    return copy;
  }

  function choiceQuery() {
    try {
      var params = new URLSearchParams(window.location.search);
      var next = new URLSearchParams();
      var lang = params.get("lang");
      var version = params.get("version");
      if (lang === "zh" || lang === "en") next.set("lang", lang);
      if (version) next.set("version", version);
      var query = next.toString();
      return query ? "?" + query : "";
    } catch (err) {
      return "";
    }
  }

  function isTodayPage() {
    try {
      return /(?:^|\/)today\.html$/.test(window.location.pathname || "");
    } catch (err) {
      return false;
    }
  }

  function pageDate() {
    var link = document.querySelector('link[rel="canonical"]');
    if (!link) return "";
    var match = (link.getAttribute("href") || "").match(/(\d{4}-\d{2}-\d{2})\.html/);
    return match ? match[1] : "";
  }

  // The newest built day on or before the device day. "" when every built day
  // is later (or none is built).
  function siteTarget(dates) {
    var today = siteISO();
    if (!today || !dates.length) return "";
    var pick = "";
    for (var i = 0; i < dates.length; i++) {
      if (dates[i] <= today) pick = dates[i];
    }
    return pick;
  }

  if (window.__dailyTextsRedirect) return;

  var dates = published();
  var target = siteTarget(dates);
  var latest = dates.length ? dates[dates.length - 1] : "";

  if (isTodayPage() && target) {
    var shown = pageDate();
    if (shown && target !== shown) {
      try {
        window.location.replace(target + ".html" + choiceQuery());
      } catch (err) {}
      return;
    }
  }

  function pageLang() {
    var lang = document.documentElement.getAttribute("data-page-lang");
    return lang === "en" ? "en" : "zh";
  }

  // Show the device day's verses and date on the home page, and list that day
  // and the two before it. The static markup stays as the no-script fallback.
  function showHomeDay() {
    var open = document.querySelector(".today-open[data-date]");
    if (!open || !target) return;
    var shownDay = open.getAttribute("data-date") || "";
    if (!shownDay || shownDay === target) return;
    var lang = pageLang();
    var table = HOME && HOME[lang] ? HOME[lang] : {};
    var entry = table[target];
    if (!entry || !entry.verses || entry.verses.length !== 2) return;
    var verses = open.querySelectorAll(".verse-block");
    if (verses.length !== 2) return;
    for (var i = 0; i < 2; i++) {
      var text = verses[i].querySelector(".verse");
      var ref = verses[i].querySelector(".ref");
      if (!text || !ref) return;
    }
    for (var j = 0; j < 2; j++) {
      verses[j].querySelector(".verse").textContent = entry.verses[j][0];
      verses[j].querySelector(".ref").textContent = "— " + entry.verses[j][1];
    }
    var label = open.querySelector(".today-open__date");
    if (label && entry.label) label.textContent = entry.label;
    open.setAttribute("data-date", target);
    var go = open.querySelector(".today-open__go");
    if (go) go.setAttribute("href", target + ".html" + choiceQuery());

    var list = document.querySelector("ul.archive-list");
    if (!list) return;
    var recent = [];
    for (var k = dates.length - 1; k >= 0 && recent.length < 3; k--) {
      if (dates[k] <= target && table[dates[k]]) recent.push(dates[k]);
    }
    if (recent.length < 3 || recent[0] !== target) return;
    while (list.firstChild) list.removeChild(list.firstChild);
    for (var n = 0; n < recent.length; n++) {
      var day = recent[n];
      var li = document.createElement("li");
      var a = document.createElement("a");
      a.setAttribute("href", day + ".html");
      a.setAttribute("data-date", day);
      var name = document.createElement("span");
      name.textContent = table[day].label || day;
      var iso = document.createElement("span");
      iso.className = "iso";
      iso.textContent = day;
      a.appendChild(name);
      a.appendChild(iso);
      li.appendChild(a);
      list.appendChild(li);
    }
  }

  // Days after the reader's own day stay hidden in the calendar.
  function archiveLimit() {
    return deviceISO();
  }

  function hideArchive(local) {
    var root = document.querySelector(".archive-page");
    if (!root || !local) return;
    var nodes = root.querySelectorAll("[data-date]");
    Array.prototype.forEach.call(nodes, function (node) {
      var day = node.getAttribute("data-date") || "";
      if (!day || day <= local) return;
      var item = node.closest("li");
      if (item) item.classList.add("is-after-local");
      if (node.classList.contains("cal-day")) {
        node.classList.add("is-after-local");
        node.removeAttribute("href");
        node.removeAttribute("aria-current");
        node.setAttribute("aria-disabled", "true");
        node.setAttribute("tabindex", "-1");
      }
    });
    var months = root.querySelectorAll(".archive-month");
    Array.prototype.forEach.call(months, function (month) {
      var items = month.querySelectorAll(".archive-list li");
      if (!items.length) return;
      var hidden = month.querySelectorAll(".archive-list li.is-after-local");
      if (hidden.length === items.length) month.classList.add("is-after-local");
    });
    var opened = root.querySelector(".archive-month[open].is-after-local");
    if (opened) {
      opened.removeAttribute("open");
      var visibleMonth = root.querySelector(".archive-month:not(.is-after-local)");
      if (visibleMonth) visibleMonth.setAttribute("open", "");
    }
    var checked = root.querySelector(".cal-pick:checked");
    if (!checked) return;
    var sheet = checked.closest(".cal-month");
    if (!sheet) return;
    var links = sheet.querySelectorAll("a.cal-day[data-date]");
    if (!links.length) return;
    var blocked = sheet.querySelectorAll("a.cal-day.is-after-local");
    if (blocked.length !== links.length) return;
    var picks = root.querySelectorAll(".cal-month .cal-pick");
    for (var i = picks.length - 1; i >= 0; i--) {
      var month = picks[i].closest(".cal-month");
      if (month && month.querySelector("a.cal-day[data-date]:not(.is-after-local)")) {
        picks[i].checked = true;
        return;
      }
    }
  }

  function applyDom() {
    showHomeDay();
    if (target && latest && target !== latest) {
      var query = choiceQuery();
      var links = document.querySelectorAll('a[href="today.html"]');
      Array.prototype.forEach.call(links, function (link) {
        link.setAttribute("href", target + ".html" + query);
      });
    }
    hideArchive(archiveLimit());
    if (isTodayPage() || document.querySelector(".today-open[data-date]")) startMidnightWatch();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", applyDom);
  } else {
    applyDom();
  }

  // An installed app or a tab left open past the reader's own midnight shows the
  // new day when it comes back to the screen (or within a minute while open).
  // Only the home page and today.html do this, and never while a field is focused.
  function startMidnightWatch() {
    var openedOn = siteISO();
    function typing() {
      var el = document.activeElement;
      return !!el && /^(TEXTAREA|INPUT|SELECT)$/.test(el.tagName || "");
    }
    function refreshIfDayChanged() {
      try {
        if (document.visibilityState && document.visibilityState !== "visible") return;
        if (typing()) return;
        if (siteISO() && siteISO() !== openedOn) window.location.reload();
      } catch (err) {}
    }
    document.addEventListener("visibilitychange", refreshIfDayChanged);
    window.addEventListener("pageshow", function (event) {
      if (event && event.persisted) refreshIfDayChanged();
    });
    window.setInterval(refreshIfDayChanged, 60000);
  }

})();
