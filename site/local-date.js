// The reader's own calendar day, in any time zone. Dated pages are built days
// ahead, so the home page and today.html can follow the device clock instead
// of waiting for Daily Publish to roll the static front pages. The static
// copies stay on the Taiwan publish day for readers without JavaScript and
// for crawlers. A day that is not built yet is never requested: the newest
// built day on or before the device date is shown.
(function () {
  "use strict";

  var DATES = ["2026-09-29", "2026-09-30", "2026-10-01", "2026-10-02", "2026-10-03", "2026-10-04", "2026-10-05", "2026-10-06", "2026-10-07", "2026-10-08", "2026-10-09", "2026-10-10", "2026-10-11", "2026-10-12", "2026-10-13", "2026-10-14", "2026-10-15", "2026-10-16", "2026-10-17", "2026-10-18", "2026-10-19", "2026-10-20", "2026-10-21", "2026-10-22", "2026-10-23", "2026-10-24", "2026-10-25", "2026-10-26", "2026-10-27", "2026-10-28", "2026-10-29", "2026-10-30", "2026-10-31", "2026-11-01", "2026-11-02", "2026-11-03", "2026-11-04", "2026-11-05", "2026-11-06", "2026-11-07", "2026-11-08", "2026-11-09", "2026-11-10", "2026-11-11", "2026-11-12", "2026-11-13", "2026-11-14", "2026-11-15", "2026-11-16", "2026-11-17", "2026-11-18", "2026-11-19", "2026-11-20", "2026-11-21", "2026-11-22", "2026-11-23", "2026-11-24", "2026-11-25", "2026-11-26", "2026-11-27", "2026-11-28", "2026-11-29", "2026-11-30", "2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-05", "2026-12-06", "2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11", "2026-12-12", "2026-12-13", "2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18", "2026-12-19", "2026-12-20", "2026-12-21", "2026-12-22", "2026-12-23", "2026-12-24", "2026-12-25", "2026-12-26", "2026-12-27", "2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31", "2027-01-01", "2027-01-02", "2027-01-03", "2027-01-04", "2027-01-05", "2027-01-06", "2027-01-07", "2027-01-08", "2027-01-09", "2027-01-10", "2027-01-11", "2027-01-12", "2027-01-13", "2027-01-14", "2027-01-15", "2027-01-16", "2027-01-17", "2027-01-18", "2027-01-19", "2027-01-20", "2027-01-21", "2027-01-22", "2027-01-23"];
  var HOME = {"zh": {"2026-12-28": {"label": "2026 年 12 月 28 日（星期一）", "verses": [["看哪， 波阿斯 正從 伯利恆 來，對收割的人說：「願耶和華與你們同在！」他們對他說：「願耶和華賜福給你！」", "路得記 2:4"], ["願平安( [ 6.23] 「平安」或譯「和平」。)、慈愛、信心從父上帝和主耶穌基督歸給弟兄們。", "以弗所書 6:23"]]}, "2026-12-29": {"label": "2026 年 12 月 29 日（星期二）", "verses": [["上帝啊，我的愚昧，你原知道， 我的罪愆不能向你隱瞞。", "詩篇 69:5"], ["耶穌第三次對他說：「 約翰 的兒子 西門 ，你愛我嗎？」 彼得 因為耶穌第三次對他說「你愛我嗎」，就憂愁，對耶穌說：「主啊，你無所不知，你知道我愛你。」耶穌說：「你餵養我的羊。", "約翰福音 21:17"]]}, "2026-12-30": {"label": "2026 年 12 月 30 日（星期三）", "verses": [["當遠離誣告的事。不可殺害無辜和義人，因我必不以惡人為義。", "出埃及記 23:7"], ["末了，弟兄們，凡是真實的、凡是可敬的、凡是公義的、凡是清潔的、凡是可愛的、凡是有美名的，若有甚麼德行，若有甚麼稱讚，你們都要留意。", "腓立比書 4:8"]]}, "2026-12-31": {"label": "2026 年 12 月 31 日（星期四）", "verses": [["你要謹守耶和華－你上帝的誡命，遵行他的道，敬畏他。", "申命記 8:6"], ["凡遵行我天父旨意的人就是我的兄弟、姊妹和母親。」", "馬太福音 12:50"]]}, "2027-01-01": {"label": "2027 年 1 月 1 日（星期五）", "verses": [["他們要把銀子拋棄在街上，看金子如污穢之物。正當耶和華發怒的日子，金銀不能拯救他們，不能滿足食慾，也不能使肚腹飽滿，反倒成了自己罪孽的絆腳石。", "以西結書 7:19"], ["耶穌說：「你若願意作完全人，去變賣你所擁有的，分給窮人，就必有財寶在天上；然後來跟從我。」", "馬太福音 19:21"]]}, "2027-01-02": {"label": "2027 年 1 月 2 日（星期六）", "verses": [["他僕人 亞伯拉罕 的後裔， 他所揀選 雅各 的子孫哪， 要記念他奇妙的作為和他的奇事， 並他口中的判語。", "詩篇 105:5"], ["深哉，上帝的豐富、智慧和知識！ 他的判斷何其難測！ 他的蹤跡何其難尋！", "羅馬書 11:33"]]}, "2027-01-03": {"label": "2027 年 1 月 3 日（星期日）", "verses": [["說：「我赤身出於母胎，也必赤身歸回；賞賜的是耶和華，收取的也是耶和華。耶和華的名是應當稱頌的。」", "約伯記 1:21"], ["看哪，那些忍耐的人，我們稱他們是有福的。你們聽見過 約伯 的忍耐，也看見主給他的結局，知道主是充滿憐憫和慈悲的。", "雅各書 5:11"]]}, "2027-01-04": {"label": "2027 年 1 月 4 日（星期一）", "verses": [["耶和華的名是堅固臺， 義人奔入就得安穩。", "箴言 18:10"], ["他曾救我們脫離那極大的死亡，他要繼續救我們，而且我們指望他將來還要救我們。", "哥林多後書 1:10"]]}, "2027-01-05": {"label": "2027 年 1 月 5 日（星期二）", "verses": [["你不要怕他們， 因為我與你同在，要拯救你。 這是耶和華說的。」", "耶利米書 1:8"], ["我對你們說了這些事，是要使你們在我裏面有平安。在世上你們有苦難，但你們要有勇氣( [ 16.33] 「但你們要有勇氣」或譯「但你們放心」。)，我已經勝過世界。」", "約翰福音 16:33"]]}, "2027-01-06": {"label": "2027 年 1 月 6 日（星期三）", "verses": [["凡事都有定期， 天下每一事務都有定時。", "傳道書 3:1"], ["「那生下來作 猶太 人之王的在哪裏？我們在東方看見他的星，特來拜他。」", "馬太福音 2:2"]]}, "2027-01-07": {"label": "2027 年 1 月 7 日（星期四）", "verses": [["王對 但以理 說：「你既能講明這奧祕，你們的上帝誠然是萬神之神、萬王之主，是奧祕的啟示者。」", "但以理書 2:47"], ["「諸位，為甚麼做這些事呢？我們也是人，性情和你們一樣。我們傳福音給你們，是要你們離棄這些虛妄的事，歸向那創造天、地、海和其中萬物的永生的上帝。", "使徒行傳 14:15"]]}, "2027-01-08": {"label": "2027 年 1 月 8 日（星期五）", "verses": [["耶和華啊，你認識我，看見我， 你察驗我向你的心如何。 求你將他們拉出來， 如將宰的羊， 為殺戮的日子分別出來。", "耶利米書 12:3"], ["耶穌第三次對他說：「 約翰 的兒子 西門 ，你愛我嗎？」 彼得 因為耶穌第三次對他說「你愛我嗎」，就憂愁，對耶穌說：「主啊，你無所不知，你知道我愛你。」耶穌說：「你餵養我的羊。", "約翰福音 21:17"]]}, "2027-01-09": {"label": "2027 年 1 月 9 日（星期六）", "verses": [["耶和華不算為有罪， 內心沒有詭詐的人有福了！", "詩篇 32:2"], ["我們若認自己的罪，上帝是信實的，是公義的，必要赦免我們的罪，洗淨我們一切的不義。", "約翰一書 1:9"]]}, "2027-01-10": {"label": "2027 年 1 月 10 日（星期日）", "verses": [["耶和華如此說： 「不要出聲哀哭， 你的眼目也不要流淚； 因你的辛勞必有報償， 他們必從仇敵之地歸回。 這是耶和華說的。", "耶利米書 31:16"], ["於是耶穌進前來，按着槓，抬的人就站住了。耶穌說：「年輕人，我吩咐你，起來！」那死人就坐了起來，開始說話，耶穌就把他交給他的母親。", "路加福音 7:14–15"]]}, "2027-01-11": {"label": "2027 年 1 月 11 日（星期一）", "verses": [["耶和華啊，你的慈愛上及諸天， 你的信實達到穹蒼，", "詩篇 36:5"], ["願你的國降臨； 願你的旨意行在地上， 如同行在天上。", "馬太福音 6:10"]]}, "2027-01-12": {"label": "2027 年 1 月 12 日（星期二）", "verses": [["一篇詩歌。交給聖詠團長，用絲弦的樂器。 願上帝憐憫我們，賜福給我們， 使他的臉向我們發光，（細拉）", "詩篇 67:1"], ["願賜平安( [ 5.23] 「平安」或譯「和平」。)的上帝親自使你們完全成聖！願你們的靈、魂、體得蒙保守，在我們的主耶穌基督來臨的時候，完全無可指責。", "帖撒羅尼迦前書 5:23"]]}, "2027-01-13": {"label": "2027 年 1 月 13 日（星期三）", "verses": [["因此你的僕人受警戒， 遵守這些有極大的賞賜。", "詩篇 19:11"], ["你們要彼此相愛，像我愛你們一樣，這是我的命令。", "約翰福音 15:12"]]}, "2027-01-14": {"label": "2027 年 1 月 14 日（星期四）", "verses": [["因為在你那裏有生命的泉源， 在你的光中，我們必得見光。", "詩篇 36:9"], ["那吩咐光從黑暗裏照出來的上帝已經照在我們心裏，使我們知道上帝榮耀的光顯在耶穌基督的臉上。", "哥林多後書 4:6"]]}, "2027-01-15": {"label": "2027 年 1 月 15 日（星期五）", "verses": [["自有日子以來，我就是上帝， 誰也不能救人脫離我的手。 我要行事，誰能逆轉呢？", "以賽亞書 43:13"], ["既然你們稱那不偏待人、按各人行為審判人的主為父( [ 1.17] 「稱那…為父」或譯「求告那不偏待人、按各人行為審判人的父」。)，就當存敬畏的心，度你們在世寄居的日子。", "彼得前書 1:17"]]}, "2027-01-16": {"label": "2027 年 1 月 16 日（星期六）", "verses": [["「不可殺人。", "出埃及記 20:13"], ["愛是不對鄰人作惡，所以愛就成全了律法。", "羅馬書 13:10"]]}, "2027-01-17": {"label": "2027 年 1 月 17 日（星期日）", "verses": [["「你要對他們說，耶和華如此說： 人跌倒，不再起來嗎？ 人轉去，不再轉回來嗎？", "耶利米書 8:4"], ["弟兄們，我們勸你們，要警戒不守規矩的人，勉勵灰心的人，扶助軟弱的人，對眾人要有耐心。", "帖撒羅尼迦前書 5:14"]]}, "2027-01-18": {"label": "2027 年 1 月 18 日（星期一）", "verses": [["摩西 說：「求你顯出你的榮耀給我看。」", "出埃及記 33:18"], ["道成了肉身，住在我們中間，充充滿滿地有恩典有真理，我們也見過他的榮光，正是父獨一兒子( [ 1.14] 「獨一兒子」或譯「獨生子」； 18節同。)的榮光。", "約翰福音 1:14"]]}, "2027-01-19": {"label": "2027 年 1 月 19 日（星期二）", "verses": [["上帝救贖我的性命免入地府， 我的生命也必見光。』", "約伯記 33:28"], ["我真苦啊！誰能救我脫離這必死的身體呢？感謝上帝，靠着我們的主耶穌基督就能！這樣看來，一方面，我內心順服上帝的律，另一方面，肉體卻順服罪的律了。", "羅馬書 7:24–25"]]}, "2027-01-20": {"label": "2027 年 1 月 20 日（星期三）", "verses": [["因為他必站在貧窮人的右邊， 救他脫離定他死罪的人。", "詩篇 109:31"], ["耶穌就直起腰來，對她說：「婦人，那些人在哪裏呢？沒有任何人定你的罪嗎？」她說：「主啊，沒有。」耶穌說：「我也不定你的罪。去吧！從今以後不要再犯罪了。」〕( [ 8.11] 最早的古卷沒有括弧內7:53和8:1-11這段經文；有古卷把它放在約翰福音21:24之後；另有古卷把它放在路加福音21:38之後。)", "約翰福音 8:10–11"]]}, "2027-01-21": {"label": "2027 年 1 月 21 日（星期四）", "verses": [["耶和華說：「我確實看見了我百姓在 埃及 所受的困苦，我也聽見了他們因受監工苦待所發的哀聲；我確實知道他們的痛苦。", "出埃及記 3:7"], ["上帝的選民晝夜呼籲他，他豈會延遲不給他們伸冤嗎？我告訴你們，他很快就要給他們伸冤。然而，人子來的時候，能在世上找到這樣的信德嗎？」", "路加福音 18:7–8"]]}, "2027-01-22": {"label": "2027 年 1 月 22 日（星期五）", "verses": [["我使虛謊的預兆失效， 愚弄占卜的人， 使智慧人退後， 使他的知識變為愚拙；", "以賽亞書 44:25"], ["現在你們既然認識上帝，更可說是被上帝所認識的，怎麼還要轉回那懦弱無用的粗淺學說( [ 4.9] 「粗淺學說」或譯「星宿之學」。)，情願再給它們作奴隸呢？", "加拉太書 4:9"]]}, "2027-01-23": {"label": "2027 年 1 月 23 日（星期六）", "verses": [["求你從天上，從你的聖所垂看，賜福給你的百姓 以色列 和你向我們列祖起誓所賜給我們的這片土地，就是流奶與蜜之地。』」", "申命記 26:15"], ["眾人都驚奇，歸榮耀給上帝，說：「有大先知在我們當中興起了！」又說：「上帝眷顧了他的百姓！」", "路加福音 7:16"]]}}, "en": {"2026-12-28": {"label": "Monday, December 28, 2026", "verses": [["Just then Boaz arrived from Bethlehem and greeted the harvesters, “The Lord be with you!” “The Lord bless you!” they answered.", "Ruth 2:4"], ["Peace to the brothers and sisters, and love with faith from God the Father and the Lord Jesus Christ.", "Ephesians 6:23"]]}, "2026-12-29": {"label": "Tuesday, December 29, 2026", "verses": [["You, God, know my folly; my guilt is not hidden from you.", "Psalm 69:5"], ["The third time he said to him, “Simon son of John, do you love me?” Peter was hurt because Jesus asked him the third time, “Do you love me?” He said, “Lord, you know all things; you know that I love you.” Jesus said, “Feed my sheep.", "John 21:17"]]}, "2026-12-30": {"label": "Wednesday, December 30, 2026", "verses": [["Have nothing to do with a false charge and do not put an innocent or honest person to death, for I will not acquit the guilty.", "Exodus 23:7"], ["Finally, brothers and sisters, whatever is true, whatever is noble, whatever is right, whatever is pure, whatever is lovely, whatever is admirable—if anything is excellent or praiseworthy—think about such things.", "Philippians 4:8"]]}, "2026-12-31": {"label": "Thursday, December 31, 2026", "verses": [["Observe the commands of the Lord your God, walking in obedience to him and revering him.", "Deuteronomy 8:6"], ["For whoever does the will of my Father in heaven is my brother and sister and mother.”", "Matthew 12:50"]]}, "2027-01-01": {"label": "Friday, January 1, 2027", "verses": [["“ ‘They will throw their silver into the streets, and their gold will be treated as a thing unclean. Their silver and gold will not be able to deliver them in the day of the Lord’s wrath. It will not satisfy their hunger or fill their stomachs, for it has caused them to stumble into sin.", "Ezekiel 7:19"], ["Jesus answered, “If you want to be perfect, go, sell your possessions and give to the poor, and you will have treasure in heaven. Then come, follow me.”", "Matthew 19:21"]]}, "2027-01-02": {"label": "Saturday, January 2, 2027", "verses": [["Remember the wonders he has done, his miracles, and the judgments he pronounced,", "Psalm 105:5"], ["Oh, the depth of the riches of the wisdom and knowledge of God! How unsearchable his judgments, and his paths beyond tracing out!", "Romans 11:33"]]}, "2027-01-03": {"label": "Sunday, January 3, 2027", "verses": [["and said: “Naked I came from my mother’s womb, and naked I will depart. The Lord gave and the Lord has taken away; may the name of the Lord be praised.”", "Job 1:21"], ["As you know, we count as blessed those who have persevered. You have heard of Job’s perseverance and have seen what the Lord finally brought about. The Lord is full of compassion and mercy.", "James 5:11"]]}, "2027-01-04": {"label": "Monday, January 4, 2027", "verses": [["The name of the Lord is a fortified tower; the righteous run to it and are safe.", "Proverbs 18:10"], ["He has delivered us from such a deadly peril, and he will deliver us again. On him we have set our hope that he will continue to deliver us,", "2 Corinthians 1:10"]]}, "2027-01-05": {"label": "Tuesday, January 5, 2027", "verses": [["Do not be afraid of them, for I am with you and will rescue you,” declares the Lord.", "Jeremiah 1:8"], ["“I have told you these things, so that in me you may have peace. In this world you will have trouble. But take heart! I have overcome the world.”", "John 16:33"]]}, "2027-01-06": {"label": "Wednesday, January 6, 2027", "verses": [["There is a time for everything, and a season for every activity under the heavens:", "Ecclesiastes 3:1"], ["and asked, “Where is the one who has been born king of the Jews? We saw his star when it rose and have come to worship him.”", "Matthew 2:2"]]}, "2027-01-07": {"label": "Thursday, January 7, 2027", "verses": [["The king said to Daniel, “Surely your God is the God of gods and the Lord of kings and a revealer of mysteries, for you were able to reveal this mystery.”", "Daniel 2:47"], ["“Friends, why are you doing this? We too are only human, like you. We are bringing you good news, telling you to turn from these worthless things to the living God, who made the heavens and the earth and the sea and everything in them.", "Acts 14:15"]]}, "2027-01-08": {"label": "Friday, January 8, 2027", "verses": [["Yet you know me, Lord; you see me and test my thoughts about you. Drag them off like sheep to be butchered! Set them apart for the day of slaughter!", "Jeremiah 12:3"], ["The third time he said to him, “Simon son of John, do you love me?” Peter was hurt because Jesus asked him the third time, “Do you love me?” He said, “Lord, you know all things; you know that I love you.” Jesus said, “Feed my sheep.", "John 21:17"]]}, "2027-01-09": {"label": "Saturday, January 9, 2027", "verses": [["Blessed is the one whose sin the Lord does not count against them and in whose spirit is no deceit.", "Psalm 32:2"], ["If we confess our sins, he is faithful and just and will forgive us our sins and purify us from all unrighteousness.", "1 John 1:9"]]}, "2027-01-10": {"label": "Sunday, January 10, 2027", "verses": [["This is what the Lord says: “Restrain your voice from weeping and your eyes from tears, for your work will be rewarded,” declares the Lord. “They will return from the land of the enemy.", "Jeremiah 31:16"], ["Then he went up and touched the bier they were carrying him on, and the bearers stood still. He said, “Young man, I say to you, get up!” The dead man sat up and began to talk, and Jesus gave him back to his mother.", "Luke 7:14-15"]]}, "2027-01-11": {"label": "Monday, January 11, 2027", "verses": [["Your love, Lord, reaches to the heavens, your faithfulness to the skies.", "Psalm 36:5"], ["your kingdom come, your will be done, on earth as it is in heaven.", "Matthew 6:10"]]}, "2027-01-12": {"label": "Tuesday, January 12, 2027", "verses": [["Psalm 67 May God be gracious to us and bless us and make his face shine on us—", "Psalm 67:1"], ["May God himself, the God of peace, sanctify you through and through. May your whole spirit, soul and body be kept blameless at the coming of our Lord Jesus Christ.", "1 Thessalonians 5:23"]]}, "2027-01-13": {"label": "Wednesday, January 13, 2027", "verses": [["By them your servant is warned; in keeping them there is great reward.", "Psalm 19:11"], ["My command is this: Love each other as I have loved you.", "John 15:12"]]}, "2027-01-14": {"label": "Thursday, January 14, 2027", "verses": [["For with you is the fountain of life; in your light we see light.", "Psalm 36:9"], ["For God, who said, “Let light shine out of darkness,” made his light shine in our hearts to give us the light of the knowledge of God’s glory displayed in the face of Christ.", "2 Corinthians 4:6"]]}, "2027-01-15": {"label": "Friday, January 15, 2027", "verses": [["Yes, and from ancient days I am he. No one can deliver out of my hand. When I act, who can reverse it?”", "Isaiah 43:13"], ["Since you call on a Father who judges each person’s work impartially, live out your time as foreigners here in reverent fear.", "1 Peter 1:17"]]}, "2027-01-16": {"label": "Saturday, January 16, 2027", "verses": [["You shall not murder.", "Exodus 20:13"], ["Love does no harm to a neighbor. Therefore love is the fulfillment of the law.", "Romans 13:10"]]}, "2027-01-17": {"label": "Sunday, January 17, 2027", "verses": [["“Say to them, ‘This is what the Lord says: “ ‘When people fall down, do they not get up? When someone turns away, do they not return?", "Jeremiah 8:4"], ["And we urge you, brothers and sisters, warn those who are idle and disruptive, encourage the disheartened, help the weak, be patient with everyone.", "1 Thessalonians 5:14"]]}, "2027-01-18": {"label": "Monday, January 18, 2027", "verses": [["Then Moses said, “Now show me your glory.”", "Exodus 33:18"], ["The Word became flesh and made his dwelling among us. We have seen his glory, the glory of the one and only Son, who came from the Father, full of grace and truth.", "John 1:14"]]}, "2027-01-19": {"label": "Tuesday, January 19, 2027", "verses": [["God has delivered me from going down to the pit, and I shall live to enjoy the light of life.’", "Job 33:28"], ["What a wretched man I am! Who will rescue me from this body that is subject to death? Thanks be to God, who delivers me through Jesus Christ our Lord! So then, I myself in my mind am a slave to God’s law, but in my sinful nature a slave to the law of sin.", "Romans 7:24-25"]]}, "2027-01-20": {"label": "Wednesday, January 20, 2027", "verses": [["For he stands at the right hand of the needy, to save their lives from those who would condemn them.", "Psalm 109:31"], ["Jesus straightened up and asked her, “Woman, where are they? Has no one condemned you?” “No one, sir,” she said. “Then neither do I condemn you,” Jesus declared. “Go now and leave your life of sin.” ————————————————————", "John 8:10-11"]]}, "2027-01-21": {"label": "Thursday, January 21, 2027", "verses": [["The Lord said, “I have indeed seen the misery of my people in Egypt. I have heard them crying out because of their slave drivers, and I am concerned about their suffering.", "Exodus 3:7"], ["And will not God bring about justice for his chosen ones, who cry out to him day and night? Will he keep putting them off? I tell you, he will see that they get justice, and quickly. However, when the Son of Man comes, will he find faith on the earth?”", "Luke 18:7-8"]]}, "2027-01-22": {"label": "Friday, January 22, 2027", "verses": [["who foils the signs of false prophets and makes fools of diviners, who overthrows the learning of the wise and turns it into nonsense,", "Isaiah 44:25"], ["But now that you know God—or rather are known by God—how is it that you are turning back to those weak and miserable forces? Do you wish to be enslaved by them all over again?", "Galatians 4:9"]]}, "2027-01-23": {"label": "Saturday, January 23, 2027", "verses": [["Look down from heaven, your holy dwelling place, and bless your people Israel and the land you have given us as you promised on oath to our ancestors, a land flowing with milk and honey.”", "Deuteronomy 26:15"], ["They were all filled with awe and praised God. “A great prophet has appeared among us,” they said. “God has come to help his people.”", "Luke 7:16"]]}}};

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
