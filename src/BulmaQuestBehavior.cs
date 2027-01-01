using System;
using System.Collections.Generic;
using System.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Encounters;
using TaleWorlds.CampaignSystem.Extensions;
using TaleWorlds.CampaignSystem.MapEvents;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.Core;
using TaleWorlds.Library;
using TaleWorlds.Localization;

namespace CompanionsExpanded
{
    // Runs Bulma's two quests: the starred orbs and the training area.
    internal class BulmaQuestBehavior : CampaignBehaviorBase, IReplayable
    {
        private const string BulmaId = "ce_bulma";
        private const string TextGroup = "ce_orb";
        private const float CheckEvery = 0.2f;

        // What is left to say about the last hideout once the player is back on the map.
        private TextObject _news;
        private bool _hasTalked;
        private bool _hasFailed;
        private float _sinceCheck;
        private bool _hasWished;
        private bool _hasTrained;

        private static StarOrbsQuest Orbs => CompanionQuest.Running<StarOrbsQuest>();

        private static TrainingQuest Training => CompanionQuest.Running<TrainingQuest>();

        public IEnumerable<QuestReplay> Replays => new[]
        {
            new QuestReplay(BulmaId, QuestText.Find(TextGroup, "title"), () => Reset(false)),
            new QuestReplay(BulmaId, QuestText.Find(TextGroup, "train_title"), () => Reset(true))
        };

        // "hasWished" is true to go straight to the training area.
        private void Reset(bool hasWished)
        {
            StarOrbsQuest orbs = Orbs;
            if (orbs != null)
            {
                orbs.CompleteQuestWithCancel();
                orbs.SendConvoyAway();
            }
            Training?.CompleteQuestWithCancel();
            StarOrbsQuest.LoseOrbs();
            _hasWished = hasWished;
            _hasTrained = false;
            _news = null;
            _hasTalked = false;
            _hasFailed = false;
        }

        public override void RegisterEvents()
        {
            CampaignEvents.OnSessionLaunchedEvent.AddNonSerializedListener(this, OnSessionLaunched);
            CampaignEvents.HourlyTickEvent.AddNonSerializedListener(this, () => Try(WatchCompanion));
            CampaignEvents.DailyTickEvent.AddNonSerializedListener(this, () => Try(RefillConvoy));
            CampaignEvents.TickEvent.AddNonSerializedListener(this, OnTick);
            CampaignEvents.MapEventEnded.AddNonSerializedListener(this, battle => Try(() => OnBattleEnded(battle)));
            CampaignEvents.OnHideoutBattleCompletedEvent.AddNonSerializedListener(this, OnHideoutBattleCompleted);
            CampaignEvents.PlayerInventoryExchangeEvent.AddNonSerializedListener(this, (bought, sold, isTrading) => Try(() => Training?.ShowProgress()));
        }

        public override void SyncData(IDataStore dataStore)
        {
            dataStore.SyncData("ce_bulma_wish_done", ref _hasWished);
            dataStore.SyncData("ce_bulma_training_done", ref _hasTrained);
        }

        private static void Try(Action action)
        {
            try
            {
                action();
            }
            catch (Exception e)
            {
                SubModule.Log("Bulma's quest failed: " + e);
            }
        }

        // If she leaves, the quest can be started again once she is hired back.
        private static void WatchCompanion()
        {
            CompanionQuest.Running<OrbQuest>()?.CompleteQuestWithCancel();
            if (Orbs?.HasCompanion == false)
                Orbs.LoseCompanion();
            if (Training?.HasCompanion == false)
                Training.LoseCompanion();
        }

        private void OnHideoutBattleCompleted(BattleSideEnum winner, HideoutEventComponent battle, HideoutEventComponent.HideoutBattleEndState state)
        {
            Try(() =>
            {
                StarOrbsQuest quest = Orbs;
                if (quest == null || !quest.HasCompanion || quest.HasAll || quest.HasNews || quest.IsHuntingWarlord || !battle.MapEvent.IsPlayerMapEvent || winner != BattleSideEnum.Attacker)
                    return;
                ItemObject orb = quest.Search();
                _news = orb == null ? QuestText.Find(TextGroup, "nothing")
                    : QuestText.Find(TextGroup, quest.HasAll ? "found_last" : "found").SetTextVariable("ORB", orb.Name).SetTextVariable("COUNT", quest.FoundCount);
            });
        }

        private void OnTick(float dt)
        {
            _sinceCheck += dt;
            if (_hasFailed || _sinceCheck < CheckEvery)
                return;
            _sinceCheck = 0f;
            try
            {
                CheckMap();
            }
            catch (Exception e)
            {
                // Stops trying until the save is loaded again.
                _hasFailed = true;
                SubModule.Log("the hunt for the orbs failed: " + e);
            }
        }

        private void CheckMap()
        {
            StarOrbsQuest quest = Orbs;
            if (quest?.IsHuntingWarlord == true)
                GuideConvoy(quest.Convoy);
            if (!QuestMap.IsFree())
                return;
            if (_news != null)
            {
                MBInformationManager.AddQuickInformation(_news, 0, quest?.QuestGiver?.CharacterObject);
                _news = null;
            }
            if (quest == null)
                return;
            if (!quest.HasNews)
                _hasTalked = false;
            else if (!_hasTalked && QuestDialogue.IsHere(quest.QuestGiver, BulmaId))
            {
                _hasTalked = true;
                QuestMap.Talk(quest.QuestGiver);
            }
            if (!quest.HasNews && !quest.IsHuntingWarlord)
                quest.SendConvoyAway();
        }

        private static void GuideConvoy(MobileParty convoy)
        {
            if (convoy != null && convoy.IsActive && convoy.MapEvent == null && PlayerEncounter.Current == null)
                QuestArmy.Convoy.Hunt(convoy, StarOrbsQuest.Home);
        }

        // The warlord replaces his losses, so he has to be beaten in one battle.
        private static void RefillConvoy()
        {
            StarOrbsQuest quest = Orbs;
            if (quest?.IsHuntingWarlord == true && PlayerEncounter.Current == null && quest.Convoy?.MapEvent == null)
                quest.Muster();
        }

        private void OnBattleEnded(MapEvent battle)
        {
            StarOrbsQuest quest = Orbs;
            if (quest?.Convoy == null || !quest.IsHuntingWarlord || !battle.IsPlayerMapEvent || !battle.HasWinner || battle.WinningSide != battle.PlayerSide
                || !battle.InvolvedParties.Contains(quest.Convoy.Party))
                return;
            ItemObject orb = quest.BeatWarlord();
            if (orb != null)
                _news = QuestText.Find(TextGroup, "found_convoy").SetTextVariable("ORB", orb.Name);
        }

        private void OnSessionLaunched(CampaignGameStarter starter)
        {
            QuestDialogue lines = new QuestDialogue(starter, TextGroup, BulmaId, text => text
                .SetTextVariable("COUNT", Orbs?.FoundCount ?? 0)
                .SetTextVariable("PLACE", StarOrbsQuest.DescribeHome())
                .SetTextVariable("WEAPON", Shenron.Weapon.IsEmpty ? TextObject.GetEmpty() : Shenron.Weapon.GetModifiedItemName())
                .SetTextVariable("MATERIALS", TrainingQuest.Materials.FullList)
                .SetTextVariable("MISSING", TrainingQuest.Materials.MissingList));
            AddOrbHunt(lines);
            AddWarlord(lines);
            AddWish(lines);
            AddTraining(lines);
        }

        private void AddOrbHunt(QuestDialogue lines)
        {
            lines.AddOffer(() => !_hasWished && Orbs == null, () => new StarOrbsQuest(Hero.OneToOneConversationHero).Begin());
            lines.Player("remind", QuestDialogue.MainOptions, "ce_reminded", () => lines.IsTalking && Orbs?.HasAll == false);
            lines.Npc("reminded_lost", "ce_reminded", QuestDialogue.MainOptions, () => Orbs?.HasFoundAll == true);
            lines.Npc("reminded", "ce_reminded", QuestDialogue.MainOptions, () => Orbs?.HasFoundAll == false && !Orbs.IsHuntingWarlord);
            lines.Npc("reminded_convoy", "ce_reminded", QuestDialogue.MainOptions, () => Orbs?.IsHuntingWarlord == true);
        }

        // With six orbs found, Bulma knows who has the last one.
        private static void AddWarlord(QuestDialogue lines)
        {
            lines.Npc("six_news", QuestDialogue.Start, "ce_six_first", () => lines.IsTalking && Orbs?.HasNews == true);
            lines.Player("six_first", "ce_six_first", "ce_six_good");
            lines.Npc("six_good", "ce_six_good", "ce_six_then");
            lines.Player("six_then", "ce_six_then", "ce_six_bad");
            lines.Npc("six_bad", "ce_six_bad", "ce_six_guards");
            lines.Npc("six_guards", "ce_six_guards", "ce_six_answer");
            lines.Player("six_accept", "ce_six_answer", "ce_six_accepted");
            lines.Npc("six_accepted", "ce_six_accepted", QuestDialogue.Close, null, () => Later.Run(() => Orbs?.HuntWarlord()));

            lines.Npc("warlord", QuestDialogue.Start, "ce_warlord", () => CharacterObject.OneToOneConversationCharacter?.StringId == QuestArmy.Convoy.LeaderId && Orbs?.IsHuntingWarlord == true);
            lines.Player("warlord_take", "ce_warlord", "ce_warlord_angry");
            lines.Npc("warlord_angry", "ce_warlord_angry", QuestDialogue.Close);
            lines.Player("warlord_leave", "ce_warlord", "ce_warlord_left");
            lines.Npc("warlord_left", "ce_warlord_left", QuestDialogue.Close, null, () => PlayerEncounter.LeaveEncounter = true);
        }

        private void AddWish(QuestDialogue lines)
        {
            lines.Player("give", QuestDialogue.MainOptions, "ce_given", () => lines.IsTalking && Orbs?.HasAll == true);
            lines.Npc("given", "ce_given", "ce_what");
            lines.Player("what", "ce_what", "ce_hush");
            lines.Npc("hush", "ce_hush", "ce_question");
            lines.Npc("question", "ce_question", "ce_wish");

            lines.Player("wish_gold", "ce_wish", "ce_gold");
            lines.Npc("gold", "ce_gold", QuestDialogue.Close, null, () => MakeWish(quest => quest.WishForGold()));

            lines.Player("wish_weapon", "ce_wish", "ce_weapon", null, null, Shenron.Problem);
            lines.Npc("weapon", "ce_weapon", "ce_hand_over");
            lines.Player("hand_over", "ce_hand_over", "ce_forged");
            lines.Player("keep", "ce_hand_over", "ce_kept");
            lines.Npc("kept", "ce_kept", QuestDialogue.MainOptions);
            lines.Npc("forged", "ce_forged", "ce_returned");
            lines.Npc("returned", "ce_returned", QuestDialogue.Close, null, () => MakeWish(quest => quest.WishForWeapon()));
        }

        // The wish comes true once the conversation has closed.
        private void MakeWish(Action<StarOrbsQuest> wish)
        {
            Later.Run(() =>
            {
                StarOrbsQuest quest = Orbs;
                if (quest == null || !quest.HasAll)
                    return;
                _hasWished = true;
                wish(quest);
            });
        }

        private void AddTraining(QuestDialogue lines)
        {
            lines.AddOffer(() => _hasWished && !_hasTrained && Training == null, () => new TrainingQuest(Hero.OneToOneConversationHero).Begin(), "train_");
            lines.Player("train_remind", QuestDialogue.MainOptions, "ce_train_reminded", () => lines.IsTalking && Training?.IsBuilt == false && !Training.HasEverything);
            lines.Npc("train_reminded", "ce_train_reminded", QuestDialogue.MainOptions);

            lines.Player("train_give", QuestDialogue.MainOptions, "ce_train_given", () => lines.IsTalking && Training?.IsBuilt == false && Training.HasEverything);
            lines.Npc("train_given", "ce_train_given", "ce_train_choose", null, () => Training?.Build());
            // Asked again if the player closed the list without choosing.
            lines.Player("train_again", QuestDialogue.MainOptions, "ce_train_choose", () => lines.IsTalking && Training?.IsBuilt == true);
            lines.Npc("train_choose", "ce_train_choose", QuestDialogue.Close, null, () => Later.Run(PickSkill));
        }

        // Lists every skill in the game, including those added by other mods.
        private void PickSkill()
        {
            if (Training?.IsBuilt != true)
                return;
            List<InquiryElement> skills = Skills.All.Select(s =>
            {
                int now = Hero.MainHero.GetSkillValue(s);
                return new InquiryElement(s, s.Name + "  " + now + " > " + (now + TrainingQuest.Boost), null);
            }).ToList();
            MBInformationManager.ShowMultiSelectionInquiry(new MultiSelectionInquiryData(QuestText.Find(TextGroup, "train_pick").ToString(),
                QuestText.Find(TextGroup, "train_pick_text").SetTextVariable("BOOST", TrainingQuest.Boost).ToString(), skills, true, 1, 1,
                GameTexts.FindText("str_done").ToString(), GameTexts.FindText("str_cancel").ToString(), picked =>
                {
                    if (picked != null && picked.Count > 0)
                        Try(() => Train((SkillObject)picked[0].Identifier));
                }, null), true);
        }

        private void Train(SkillObject skill)
        {
            TrainingQuest quest = Training;
            if (quest?.IsBuilt != true)
                return;
            Hero bulma = quest.QuestGiver;
            _hasTrained = true;
            quest.Train(skill);
            MBInformationManager.AddQuickInformation(QuestText.Find(TextGroup, "train_done").SetTextVariable("SKILL", skill.Name).SetTextVariable("BOOST", TrainingQuest.Boost), 0, bulma.CharacterObject);
        }
    }

    // Runs something as soon as the current conversation has closed.
    internal static class Later
    {
        private static Action _next;

        public static void Run(Action action)
        {
            _next = action;
        }

        public static void Clear()
        {
            _next = null;
        }

        // Runs every frame.
        public static void Tick()
        {
            if (_next == null || Campaign.Current == null || Campaign.Current.ConversationManager.IsConversationInProgress)
                return;
            Action action = _next;
            _next = null;
            try
            {
                action();
            }
            catch (Exception e)
            {
                SubModule.Log("a quest step after a conversation failed: " + e);
            }
        }
    }
}
