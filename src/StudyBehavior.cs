using System;
using System.Collections.Generic;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.GameMenus;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Localization;

namespace CompanionsExpanded
{
    // Runs Edric Wexley's quest: his dialogue and the books for sale in the town.
    internal class StudyBehavior : CampaignBehaviorBase, IReplayable
    {
        public const string Quest = "wexley";

        private const string EdricId = "ce_wexley";
        private const string TextGroup = "ce_study";
        private const string TownMenu = "town";

        private bool _isDone;

        private static StudyQuest Running => CompanionQuest.Running<StudyQuest>();

        public IEnumerable<QuestReplay> Replays
        {
            get
            {
                if (QuestCamps.FindTown(Quest) != null)
                    yield return new QuestReplay(EdricId, QuestText.Find(TextGroup, "title"), Reset);
            }
        }

        private void Reset()
        {
            Running?.CompleteQuestWithCancel();
            _isDone = false;
        }

        public override void RegisterEvents()
        {
            CampaignEvents.OnSessionLaunchedEvent.AddNonSerializedListener(this, OnSessionLaunched);
            CampaignEvents.HourlyTickEvent.AddNonSerializedListener(this, WatchCompanion);
        }

        public override void SyncData(IDataStore dataStore)
        {
            dataStore.SyncData("ce_wexley_quest_done", ref _isDone);
        }

        private void WatchCompanion()
        {
            StudyQuest quest = Running;
            if (quest == null || quest.HasCompanion)
                return;
            quest.LoseCompanion();
        }

        private void OnSessionLaunched(CampaignGameStarter starter)
        {
            QuestDialogue lines = new QuestDialogue(starter, TextGroup, EdricId, text =>
            {
                Settlement town = Running?.Town ?? QuestCamps.FindTown(Quest);
                if (town != null)
                    text.SetTextVariable("TOWN", town.Name).SetTextVariable("COST", StudyQuest.Cost.ToString("N0"));
            });
            lines.AddOffer(() => !_isDone && Running == null && QuestCamps.FindTown(Quest) != null,
                () => new StudyQuest(Hero.OneToOneConversationHero, QuestCamps.FindTown(Quest)).Begin());
            lines.Player("remind", QuestDialogue.MainOptions, "ce_reminded", () => lines.IsTalking && Running != null);
            lines.Npc("reminded", "ce_reminded", QuestDialogue.MainOptions);

            starter.AddGameMenuOption(TownMenu, "ce_study_buy", "{=!}{CE_STUDY_BUY}", CanBuy, Buy, false, 5);
        }

        // Only shown in the right town while the quest is running.
        private static bool CanBuy(MenuCallbackArgs args)
        {
            StudyQuest quest = Running;
            if (quest == null || Settlement.CurrentSettlement != quest.Town || !quest.HasCompanion)
                return false;
            args.optionLeaveType = GameMenuOption.LeaveType.Trade;
            MBTextManager.SetTextVariable("CE_STUDY_BUY", QuestText.Find(TextGroup, "buy").SetTextVariable("COST", StudyQuest.Cost.ToString("N0")));
            if (Hero.MainHero.Gold < StudyQuest.Cost)
            {
                args.IsEnabled = false;
                args.Tooltip = QuestText.Find(TextGroup, "too_poor");
            }
            return true;
        }

        private void Buy(MenuCallbackArgs args)
        {
            StudyQuest quest = Running;
            if (quest == null || Hero.MainHero.Gold < StudyQuest.Cost)
                return;
            Hero edric = quest.QuestGiver;
            _isDone = true;
            try
            {
                quest.Buy();
                MBInformationManager.AddQuickInformation(QuestText.Find(TextGroup, "bought"), 0, edric.CharacterObject);
            }
            catch (Exception e)
            {
                SubModule.Log("Edric's studies failed: " + e);
            }
            GameMenu.SwitchToMenu(TownMenu);
        }
    }
}
