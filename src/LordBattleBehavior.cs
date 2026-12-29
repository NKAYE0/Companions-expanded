using System;
using System.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Encounters;
using TaleWorlds.CampaignSystem.MapEvents;
using TaleWorlds.CampaignSystem.Settlements;

namespace CompanionsExpanded
{
    // Runs Lady Elizabeth's quest: her dialogue, the lord's words and the battle.
    internal class LordBattleBehavior : CampaignBehaviorBase
    {
        public const string Quest = "elizabeth";

        private const string ElizabethId = "ce_elizabeth";
        private const float CheckEvery = 0.2f;

        private bool _isDone;
        private bool _hasTalked;
        private bool _hasFailed;
        private float _sinceCheck;

        private static LordBattleQuest Running => CompanionQuest.Running<LordBattleQuest>();

        public override void RegisterEvents()
        {
            CampaignEvents.OnSessionLaunchedEvent.AddNonSerializedListener(this, AddDialogue);
            CampaignEvents.TickEvent.AddNonSerializedListener(this, OnTick);
            CampaignEvents.HourlyTickEvent.AddNonSerializedListener(this, () => Try(WatchCompanion));
            CampaignEvents.DailyTickEvent.AddNonSerializedListener(this, () => Try(RefillArmy));
            CampaignEvents.MapEventEnded.AddNonSerializedListener(this, OnBattleEnded);
        }

        public override void SyncData(IDataStore dataStore)
        {
            dataStore.SyncData("ce_elizabeth_quest_done", ref _isDone);
        }

        private static void Try(Action action)
        {
            try
            {
                action();
            }
            catch (Exception e)
            {
                SubModule.Log("Elizabeth's quest check failed: " + e);
            }
        }

        private void WatchCompanion()
        {
            LordBattleQuest quest = Running;
            if (quest == null || quest.IsSettled || quest.HasCompanion || PlayerEncounter.Current != null || quest.Army?.MapEvent != null)
                return;
            _isDone = true;
            quest.LoseCompanion();
        }

        // The lord replaces his losses overnight.
        private static void RefillArmy()
        {
            LordBattleQuest quest = Running;
            if (quest != null && quest.IsWaiting && PlayerEncounter.Current == null && quest.Army?.MapEvent == null)
                quest.Muster();
        }

        private void OnBattleEnded(MapEvent battle)
        {
            LordBattleQuest quest = Running;
            if (quest == null || !quest.IsWaiting || quest.Army == null || !battle.IsPlayerMapEvent || !battle.HasWinner || battle.WinningSide != battle.PlayerSide
                || !battle.InvolvedParties.Contains(quest.Army.Party))
                return;
            _hasTalked = false;
            quest.Win();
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
                SubModule.Log("Elizabeth's quest failed: " + e);
            }
        }

        private void CheckMap()
        {
            LordBattleQuest quest = Running;
            if (quest == null || quest.IsWaiting || !QuestMap.IsFree())
                return;
            if (quest.IsSettled)
            {
                _isDone = true;
                quest.Finish();
            }
            else if (!_hasTalked && QuestDialogue.IsHere(quest.QuestGiver, ElizabethId))
            {
                _hasTalked = true;
                QuestMap.Talk(quest.QuestGiver);
            }
        }

        private void AddDialogue(CampaignGameStarter starter)
        {
            QuestDialogue lines = new QuestDialogue(starter, "ce_lord", ElizabethId, text =>
            {
                Settlement town = Running?.Town ?? QuestCamps.FindTown(Quest);
                if (town != null)
                    text.SetTextVariable("TOWN", town.Name);
            });
            lines.AddOffer(() => !_isDone && Running == null && QuestCamps.FindTown(Quest) != null,
                () => new LordBattleQuest(Hero.OneToOneConversationHero, QuestCamps.FindTown(Quest)).Begin());

            lines.Player("remind", QuestDialogue.MainOptions, "ce_reminded", () => lines.IsTalking && Running?.IsWaiting == true);
            lines.Npc("reminded", "ce_reminded", QuestDialogue.MainOptions);

            // The lord himself, before the battle.
            lines.Npc("lord", QuestDialogue.Start, "ce_challenge", () => CharacterObject.OneToOneConversationCharacter?.StringId == LordArmy.LordId && Running?.IsWaiting == true);
            lines.Player("fight", "ce_challenge", "ce_defiance");
            lines.Player("walk_away", "ce_challenge", QuestDialogue.Close, null, () => PlayerEncounter.LeaveEncounter = true);
            lines.Npc("defiance", "ce_defiance", QuestDialogue.Close);

            lines.AddEnding(() => Running?.IsWon == true, () => Running?.Settle());
        }
    }
}
