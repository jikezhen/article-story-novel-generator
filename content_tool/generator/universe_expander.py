"""故事宇宙七层扩展器 UE-01~07"""

from __future__ import annotations

from content_tool.generator.universe_models import (
    CharacterNode,
    EmotionBeat,
    EmotionThread,
    Intrigue,
    IntrigueEscalation,
    MainPlotline,
    Milestone,
    Relationship,
    StoryUniverse,
    SubPlot,
)
from content_tool.genres import GenreClassifier, GenreRegistry
from content_tool.models import ContentProfile


def _val(field, default="") -> str:
    if isinstance(field, dict):
        return str(field.get("value", default) or default)
    return str(field or default)


class UniverseExpander:
    """将 ContentProfile 扩展为完整 StoryUniverse"""

    def expand(self, profile: ContentProfile) -> StoryUniverse:
        classification = GenreClassifier().classify(profile.source_keyword)
        genre_id = classification.primary_genre_id
        kw = profile.source_keyword.replace(" ", "")

        if genre_id in ("xuanhuan", "wuxia", "xianxia", "transmigration", "system"):
            universe = self._expand_xuanhuan_family(profile, kw, classification)
        else:
            universe = self._expand_generic(profile, kw, classification)

        quota = GenreRegistry.resolve_novel_quota(universe.target_chapters)
        universe.content_quota = {
            "min_chapters": quota.min_chapters,
            "words_per_chapter": list(quota.words_per_chapter),
            "description": quota.description,
        }
        from content_tool.generator.universe_validator import validate_universe
        if genre_id in ("xuanhuan", "wuxia", "xianxia", "transmigration", "system"):
            validate_universe(universe)
        return universe

    def _expand_xuanhuan_family(self, profile, kw: str, clf) -> StoryUniverse:
        return self._expand_xuanhuan(profile, kw, clf)

    def _expand_xuanhuan(self, profile: ContentProfile, kw: str, clf) -> StoryUniverse:
        chars = [
            CharacterNode(
                id="chen_an", name="陈安", role="protagonist",
                public_identity="青云宗外门杂役，淬体三重「废物」",
                secret="穿越者；暗中修炼《龟息养元诀》已至淬体四重；古碑选中之人",
                traits=["谨慎", "腹黑", "隐忍", "观察力极强"],
                goal="在武道世界低调成圣，不惹是非",
                fear="过早暴露实力引来杀身之祸",
                arc="从只想苟活到不得不入局博弈",
                speech_style="表面恭敬谦卑，内心吐槽犀利",
            ),
            CharacterNode(
                id="zhao_kui", name="赵魁", role="antagonist",
                public_identity="外门一霸，淬体六重",
                secret="每月从孙执事处领取「打压新人」的任务",
                traits=["嚣张", "欺软怕硬", "好面子"],
                goal="在外门小比前立威，争取内门推荐名额",
                fear="被内门弟子看清自己其实平庸",
                arc="从施暴者沦为棋子",
                speech_style="高声张扬，爱用「废物」羞辱人",
            ),
            CharacterNode(
                id="lin_suyi", name="林素衣", role="supporting",
                public_identity="外门剑道天才，淬体七重",
                secret="实为内门剑峰长老之女，微服历练",
                traits=["清冷", "剑心通透", "不喜纷争"],
                goal="在底层看清人心",
                fear="身份暴露后失去历练意义",
                arc="从旁观到对陈安产生好奇与怀疑",
                first_appearance_chapter=1,
                speech_style="言简意赅，偶尔一针见血",
            ),
            CharacterNode(
                id="sun_zhishi", name="孙执事", role="antagonist",
                public_identity="外门执事，掌管灵米分配",
                secret="贪污灵米，与血煞盟外围有染",
                traits=["圆滑", "贪婪", "笑面虎"],
                goal="稳住外门秩序，中饱私囊",
                fear="贪污案被宗门清查",
                arc="从暗中操控到引火烧身",
                speech_style="官腔十足，笑里藏刀",
            ),
            CharacterNode(
                id="qian_buer", name="钱不二", role="supporting",
                public_identity="外门「老好人」，消息灵通",
                secret="孙执事的眼线，专门挑动弟子互斗",
                traits=["谄媚", "精明", "两面三刀"],
                goal="借乱牟利，攀附权贵",
                fear="两面派身份被揭穿",
                arc="从幕后推手到被反噬",
                speech_style="亲热称呼满天飞，话里藏针",
            ),
            CharacterNode(
                id="zhou_yan", name="周衍", role="supporting",
                public_identity="沉默寡言的外门弟子",
                secret="内门执法堂暗探，监视外门异动",
                traits=["寡言", "敏锐", "铁面"],
                goal="查清外门腐败与禁地异动",
                fear="打草惊蛇导致任务失败",
                arc="从冷眼旁观到锁定陈安",
                speech_style="惜字如金，问一句答半句",
            ),
            CharacterNode(
                id="han_elder", name="韩长老", role="hidden",
                public_identity="藏经阁扫地老人",
                secret="青云宗太上长老残魂寄体，古碑守护者",
                traits=["慈祥", "深不可测"],
                goal="等待古碑选中的「苟道者」",
                fear="青云宗传承断绝",
                arc="从暗中观察到正式入局",
                first_appearance_chapter=3,
                speech_style="慢条斯理，常讲古训",
            ),
            CharacterNode(
                id="shen_qingluan", name="沈青鸾", role="supporting",
                public_identity="内门剑峰真传",
                secret="奉命考察外门可造之材",
                traits=["高傲", "好胜", "眼光毒辣"],
                goal="为剑峰挑选弟子",
                fear="选错人辜负师门",
                first_appearance_chapter=5,
                speech_style="居高临下，但不无真诚",
            ),
        ]

        relationships = [
            Relationship(from_id="zhao_kui", to_id="chen_an", type="enemy",
                         surface="师兄欺压师弟", reality="被指使的立威工具", tension=8),
            Relationship(from_id="qian_buer", to_id="zhao_kui", type="pawn",
                         surface="好兄弟", reality="利用赵魁当打手", tension=6),
            Relationship(from_id="sun_zhishi", to_id="qian_buer", type="ally",
                         surface="上下级", reality="贪污利益链", tension=7),
            Relationship(from_id="lin_suyi", to_id="chen_an", type="rival",
                         surface="路人", reality="察觉其不凡", tension=4),
            Relationship(from_id="zhou_yan", to_id="sun_zhishi", type="spy",
                         surface="普通弟子", reality="暗中调查孙执事", tension=7),
            Relationship(from_id="han_elder", to_id="chen_an", type="mentor",
                         surface="扫地老人", reality="古碑守护者", tension=3),
            Relationship(from_id="qian_buer", to_id="chen_an", type="pawn",
                         surface="热心师兄", reality="试探并陷害", tension=6),
        ]

        main_plot = MainPlotline(
            core_goal="在宗门暗流与天地大变中，以隐忍之道登顶武道巅峰",
            stakes="暴露实力则死，退缩则被逐出宗门",
            milestones=[
                Milestone(chapter_range="1-5", title="外门立足",
                          summary="在欺压与小比中存活，暗中突破", emotional_peak="第一次被迫反击"),
                Milestone(chapter_range="6-20", title="禁地之谜",
                          summary="古碑异动，卷入宗门暗战", emotional_peak="古碑认主"),
                Milestone(chapter_range="21-50", title="青州风云",
                          summary="外出历练，血煞盟浮出水面", emotional_peak="以弱胜强"),
                Milestone(chapter_range="51-100", title="成圣之路",
                          summary="揭开世界真相，踏上成圣", emotional_peak="天道叩问"),
            ],
            climax_chapters=[5, 20, 50, 100],
            ending_direction="陈安以苟道成圣，重塑武道秩序",
        )

        sub_plots = [
            SubPlot(id="sp_outer_tournament", name="外门小比生存战", layer=1,
                    trigger_chapter=1, resolve_chapter=8,
                    summary="外门小比提前，输三场逐出宗门；赵魁受命打压陈安",
                    linked_characters=["chen_an", "zhao_kui", "lin_suyi"],
                    merge_to_main="陈安被迫展露部分实力，引起周衍注意"),
            SubPlot(id="sp_rice_corruption", name="灵米贪污案", layer=1,
                    trigger_chapter=1, resolve_chapter=15,
                    summary="孙执事克扣灵米，钱不二挑拨弟子互斗转移视线",
                    linked_characters=["sun_zhishi", "qian_buer", "zhou_yan"],
                    merge_to_main="揭开外门腐败，引出血煞盟外围"),
            SubPlot(id="sp_inner_recruit", name="内门收徒暗战", layer=1,
                    trigger_chapter=3, resolve_chapter=25,
                    summary="各峰暗中争夺外门天才，沈青鸾考察林素衣与陈安",
                    linked_characters=["shen_qingluan", "lin_suyi", "chen_an"],
                    merge_to_main="陈安进入内门视野"),
            SubPlot(id="sp_zhao_betrayal", name="赵魁反水", layer=2, parent_id="sp_outer_tournament",
                    trigger_chapter=4, resolve_chapter=7,
                    summary="赵魁发现被钱不二利用，转而与陈安短暂联手",
                    linked_characters=["zhao_kui", "qian_buer", "chen_an"],
                    merge_to_main="外门小比格局逆转"),
            SubPlot(id="sp_ancient_stele", name="古碑封印之谜", layer=1,
                    trigger_chapter=1, resolve_chapter=50,
                    summary="后山禁地古碑因陈安突破而微震，韩长老暗中关注",
                    linked_characters=["chen_an", "han_elder"],
                    merge_to_main="揭示陈安「苟道成圣」的天命"),
            SubPlot(id="sp_stele_fragment", name="碑纹残缺之谜", layer=2, parent_id="sp_ancient_stele",
                    trigger_chapter=2, resolve_chapter=30,
                    summary="古碑碑文残缺，暗示上古圣战真相",
                    linked_characters=["chen_an", "han_elder"],
                    merge_to_main="世界观深层展开"),
            SubPlot(id="sp_blood_alliance", name="血煞盟渗透", layer=3, parent_id="sp_rice_corruption",
                    trigger_chapter=6, resolve_chapter=20,
                    summary="血煞盟通过孙执事渗透外门，搜集弟子精血",
                    linked_characters=["sun_zhishi", "zhou_yan"],
                    merge_to_main="宗门危机升级"),
        ]

        emotion_threads = [
            EmotionThread(
                character_id="chen_an", thread_name="隐忍与爆发",
                beats=[
                    EmotionBeat(chapter=1, emotion="警觉", intensity=7, trigger="穿越觉醒"),
                    EmotionBeat(chapter=1, emotion="压抑", intensity=8, trigger="被赵魁羞辱"),
                    EmotionBeat(chapter=1, emotion="冷静自信", intensity=6, trigger="暗中突破"),
                    EmotionBeat(chapter=1, emotion="决然", intensity=8, trigger="接受后山切磋"),
                ],
            ),
            EmotionThread(
                character_id="lin_suyi", thread_name="好奇与怀疑",
                beats=[
                    EmotionBeat(chapter=1, emotion="冷淡", intensity=3, trigger="旁观演武场"),
                    EmotionBeat(chapter=1, emotion="疑惑", intensity=5, trigger="察觉陈安气息不稳"),
                ],
            ),
            EmotionThread(
                character_id="zhao_kui", thread_name="嚣张到不安",
                beats=[
                    EmotionBeat(chapter=1, emotion="狂妄", intensity=8, trigger="欺压陈安"),
                    EmotionBeat(chapter=1, emotion="隐隐不安", intensity=4, trigger="钱不二暗示「上面有人」"),
                ],
            ),
        ]

        intrigues = [
            Intrigue(
                id="int_qian_frame", schemer_id="qian_buer", target_id="chen_an",
                motive="替孙执事试探陈安底细，制造「偷窃灵米」罪名",
                method="故意透露「灵米藏处」，引陈安撞见贪污现场",
                info_asymmetry="钱不二知贪污案；陈安只知有诈；周衍暗中观察",
                chapter_planted=1, chapter_reveal=4,
                collateral=["sun_zhishi", "zhao_kui"],
                escalation=[
                    IntrigueEscalation(chapter=1, action="钱不二「热心」提醒陈安去膳堂领灵米", result="陈安听到小比消息"),
                    IntrigueEscalation(chapter=1, action="钱不二暗示赵魁「上面有人要陈安出局」", result="赵魁约战陈安"),
                ],
            ),
            Intrigue(
                id="int_sun_rice", schemer_id="sun_zhishi", target_id="chen_an",
                motive="减少灵米开支，逼走「无用」杂役",
                method="克扣陈安灵米份额，逼其闹事再名正言顺驱逐",
                info_asymmetry="孙执事掌握分配权；众弟子只知灵米少了",
                chapter_planted=1, chapter_reveal=6,
                collateral=["qian_buer"],
                escalation=[
                    IntrigueEscalation(chapter=1, action="膳堂灵米减半", result="弟子怨声载道"),
                ],
            ),
            Intrigue(
                id="int_zhou_watch", schemer_id="zhou_yan", target_id="sun_zhishi",
                motive="执法堂暗探任务，搜集孙执事贪污证据",
                method="伪装沉默弟子，记录灵米流向与人员往来",
                info_asymmetry="周衍知自己在调查；孙执事不知已被盯上",
                chapter_planted=1, chapter_reveal=10,
                collateral=["chen_an", "qian_buer"],
                escalation=[
                    IntrigueEscalation(chapter=1, action="周衍在膳堂角落观察陈安反应", result="记下陈安异常冷静"),
                ],
            ),
            Intrigue(
                id="int_lin_test", schemer_id="lin_suyi", target_id="chen_an",
                motive="试探陈安是否隐藏实力",
                method="演武场「无意」一剑逼向陈安，观察其反应",
                info_asymmetry="林素衣在试探；陈安不知对方身份",
                chapter_planted=1, chapter_reveal=3,
                collateral=[],
                escalation=[
                    IntrigueEscalation(chapter=1, action="林素衣路过演武场，目光在陈安身上停留", result="陈安后背微凉"),
                ],
            ),
        ]

        world_bible = {
            "power_system": [
                "淬体（九重）→ 凝气（九重）→ 化劲 → 宗师 → 大宗师 → 圣人",
                "每境突破需天时地利，强行突破易走火入魔",
                "苟道者讲究「藏劲于骨」，气息可压低一至两个小境界",
            ],
            "geography": [
                {
                    "name": "剑坪石阶",
                    "visual": "石阶长满青苔，踩上去有细碎碎石滑动声，两侧立着斑驳木人桩",
                },
                {
                    "name": "执事堂后厨",
                    "visual": "灶火终年不灭，墙上挂着发黑的灵米量斗，角落里堆着发霉的草袋",
                },
                {
                    "name": "后山禁地入口",
                    "visual": "两株枯松夹道，石门上刻着褪色禁制符文，夜里有冷风如刀",
                },
                {
                    "name": "杂居区最后一排茅屋",
                    "visual": "屋顶漏雨，墙皮剥落，门缝永远塞着破布挡风",
                },
                {
                    "name": "血煞盟暗桩市集",
                    "visual": "宗门外三里黑市，灯笼血红，摊位下藏着刻有血纹的铜钱",
                },
                {
                    "name": "藏经阁废墟",
                    "visual": "断壁残垣间斜生古藤，残页在风里翻飞，扫地老人的扫帚痕印在尘上",
                },
                {
                    "name": "灵米仓背阴处",
                    "visual": "潮湿阴冷，木梁上结霜，老鼠在粮袋间穿梭，地上有可疑的拖拽痕迹",
                },
            ],
            "factions": {
                "青云宗": "正道大宗，内门外门矛盾深重",
                "血煞盟": "邪道势力，以精血修炼，渗透外围",
                "散修联盟": "灰色地带，买卖消息与功法残篇",
            },
            "history": [
                "千年前圣战，武圣陨落，古碑封印圣道残韵",
                "百年前青云宗内乱，外门地位一落千丈",
            ],
            "world_rules": [
                "强者为尊具象为：外门弟子每月灵米按境界分档，淬体三重只能领稀粥，淬体六重可领整碗干饭，低于三重者连粥都领不全",
                "禁地擅入者死具象为：后山石门每晚子时自行闭合，擅闯者次日必在崖底发现尸体，宗门只以「试炼意外」草草结案",
                "武道突破具象为：淬体境每升一重，筋骨会发出轻微爆鸣；苟道者用《龟息养元诀》可将爆鸣压至几乎不可闻，但丹田会短暂发热",
            ],
            "hidden_truths": [
                "古碑选中之人将以「苟道」重塑圣途",
                "血煞盟盟主与青云宗某位长老有旧怨",
            ],
        }

        return StoryUniverse(
            profile_id=profile.id,
            source_keyword=profile.source_keyword,
            genre_id=clf.primary_genre_id,
            genre_name=clf.primary_genre_name,
            secondary_genres=clf.secondary_genre_ids,
            entry_hook=clf.entry_hook,
            story_center=clf.story_center,
            content_type="novel_long",
            target_chapters=100,
            world_bible=world_bible,
            characters=chars,
            relationships=relationships,
            main_plotline=main_plot,
            sub_plots=sub_plots,
            emotion_threads=emotion_threads,
            intrigues=intrigues,
        )

    def _expand_generic(self, profile: ContentProfile, kw: str, clf) -> StoryUniverse:
        chars = [
            CharacterNode(id="hero", name="主角", role="protagonist",
                            public_identity="普通人", goal="改变命运", speech_style="沉稳"),
            CharacterNode(id="villain", name="对手", role="antagonist",
                            public_identity="对立者", goal="阻挠主角", speech_style="刻薄"),
        ]
        return StoryUniverse(
            profile_id=profile.id,
            source_keyword=profile.source_keyword,
            genre_id=clf.primary_genre_id,
            genre_name=clf.primary_genre_name,
            entry_hook=clf.entry_hook,
            story_center=clf.story_center,
            content_type="story_short",
            target_chapters=1,
            world_bible={"setting": _val(profile.world.get("setting", ""), kw)},
            characters=chars,
            main_plotline=MainPlotline(
                core_goal=_val(profile.plot.get("premise", ""), "完成命运转折"),
                stakes="失败则失去一切",
            ),
            sub_plots=[SubPlot(name="主线副本", layer=1, summary="主要冲突展开")],
            intrigues=[Intrigue(
                id="int_main", schemer_id="villain", target_id="hero",
                motive="打压主角", method="正面冲突",
                info_asymmetry="对手不知主角底牌",
            )],
        )
