using System.Collections.Generic;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.GameMenus;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Localization;
using TaleWorlds.ObjectSystem;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // Flokmar's first quest: bring him what he needs to build a longship.
    public class BoatQuest : StagedQuest
    {
        internal static readonly QuestMaterials Materials = new QuestMaterials(QuestMaterials.Of("hardwood", 50), QuestMaterials.Of("wool", 10),
            QuestMaterials.Of("linen", 10), QuestMaterials.Of("tools", 5), QuestMaterials.Of("ironIngot3", 10));

        public BoatQuest(Hero flokmar) : base("flokmar_boat", flokmar, 0)
        {
        }

        public override string Key => "boat";

        public override string TextGroup => "ce_boat";

        public override string Reminder => !IsOpen ? null : Materials.HasEverything ? "reminded_ready" : "reminded";

        internal override bool HasShortcut => IsOpen;

        internal override void Fill(TextObject text)
        {
            text.SetTextVariable("MATERIALS", Materials.FullList).SetTextVariable("MISSING", Materials.MissingList);
        }

        public override void Begin()
        {
            base.Begin();
            TrackMaterials(Materials, "log_item");
        }

        public void ShowProgress()
        {
            ShowMaterials(Materials);
        }

        // Puts what is missing in the player's bags.
        internal override void TakeShortcut()
        {
            Materials.GiveMissing();
            ShowProgress();
        }

        protected override void GiveReward()
        {
            PrizeShip.Give(PrizeShip.Longship, Text("ship"), false);
        }

        protected override void Thank(Hero companion)
        {
            ChangeRelationAction.ApplyPlayerRelation(companion, 20);
        }
    }

    // Flokmar's second quest: sail to an island of ice and win the sword kept there.
    public class VoyageQuest : StagedQuest
    {
        private const int WaitAfterMistake = 24;

        // When the seeress is willing to talk again.
        [SaveableField(1)]
        private CampaignTime _nextTalk;

        public VoyageQuest(Hero flokmar) : base("flokmar_voyage", flokmar, 0)
        {
            _nextTalk = CampaignTime.Now;
        }

        public override string Key => "voyage";

        public override string TextGroup => "ce_boat";

        public override string Prefix => "isle_";

        internal static Settlement Island => QuestCamps.FindPlace("flokmar");

        // What the people there call the island.
        internal static TextObject IslandName => QuestText.Find("ce_boat", CompanionLoadouts.IsRotActive ? "isle_name_rot" : "isle_name");

        internal override Settlement Place => Island;

        public bool CanTalk => _nextTalk.IsPast;

        internal override void Fill(TextObject text)
        {
            base.Fill(text);
            text.SetTextVariable("ISLE", IslandName);
        }

        public override void Begin()
        {
            base.Begin();
            AddTrackedObject(Island);
        }

        public void SendAway()
        {
            _nextTalk = CampaignTime.HoursFromNow(WaitAfterMistake);
        }

        public void TakeSword()
        {
            if (!IsOpen)
                return;
            RemoveTrackedObject(Island);
            Win();
            GiveItem("ce_sword_of_kings");
        }

        protected override void Thank(Hero companion)
        {
            ChangeRelationAction.ApplyPlayerRelation(companion, 20);
        }
    }

    // Runs Flokmar's quests: the harbour, and the seeress who keeps the sword.
    internal class FlokmarQuestBehavior : StagedQuestBehavior
    {
        private const string TextGroup = "ce_boat";
        private const string Seeress = "ce_sword_keeper";
        private const string TownMenu = "town";

        // Dark paint around the eyes and on the lips, in black.
        private const int SeeressPaint = 16;
        private const float BlackPaint = 1f;

        // Where the good answer stands among the three choices of each question.
        private static readonly int[] GoodPlaces = { 1, 0, 2 };

        public FlokmarQuestBehavior() : base("ce_flokmar", TextGroup)
        {
        }

        // Both quests need ships.
        protected override QuestStep[] CreateSteps()
        {
            if (!CompanionLoadouts.IsWarSailsActive)
                return new QuestStep[0];
            QuestStep boat = new QuestStep("boat", "", hero => new BoatQuest(hero)) { EndsAtOnce = true, Reminders = new[] { "reminded", "reminded_ready" } };
            if (VoyageQuest.Island == null)
                return new[] { boat };
            return new[] { boat, new QuestStep("voyage", "isle_", hero => new VoyageQuest(hero)) { IsVolunteered = true } };
        }

        protected override void Fill(TextObject text)
        {
            text.SetTextVariable("MATERIALS", BoatQuest.Materials.FullList);
            if (VoyageQuest.Island != null)
                text.SetTextVariable("TOWN", VoyageQuest.Island.Name).SetTextVariable("ISLE", VoyageQuest.IslandName);
        }

        public override void RegisterEvents()
        {
            base.RegisterEvents();
            CampaignEvents.PlayerInventoryExchangeEvent.AddNonSerializedListener(this, (bought, sold, isTrading) => Try(() => (Quest as BoatQuest)?.ShowProgress()));
        }

        protected override void OnHour()
        {
            base.OnHour();
            (Quest as BoatQuest)?.ShowProgress();
        }

        protected override void AddLines(CampaignGameStarter starter, QuestDialogue lines)
        {
            starter.AddGameMenuOption(TownMenu, "ce_boat_build", "{=!}{CE_BOAT_BUILD}", CanBuild, _ => Build(), false, 5);
            starter.AddGameMenuOption(TownMenu, "ce_isle_visit", "{=!}{CE_ISLE_VISIT}", CanVisit, _ => QuestMap.Talk(MBObjectManager.Instance.GetObject<CharacterObject>(Seeress)), false, 5);

            // The seeress asks three questions, each with one good answer and two bad ones.
            QuestTroops.PaintFace(Seeress, SeeressPaint, BlackPaint);
            lines.Npc("isle_keeper", QuestDialogue.Start, "ce_isle_what", () => CharacterObject.OneToOneConversationCharacter?.StringId == Seeress);
            lines.Player("isle_what", "ce_isle_what", "ce_isle_sword");
            lines.Npc("isle_sword", "ce_isle_sword", "ce_isle_question_1");
            for (int i = 1; i <= GoodPlaces.Length; i++)
            {
                string step = "ce_isle_answer_" + i;
                lines.Npc("isle_question_" + i, "ce_isle_question_" + i, step);
                List<string> answers = new List<string> { "isle_bad_" + i + "a", "isle_bad_" + i + "b" };
                string good = "isle_good_" + i;
                answers.Insert(GoodPlaces[i - 1], good);
                string next = i == GoodPlaces.Length ? "ce_isle_given" : "ce_isle_question_" + (i + 1);
                foreach (string answer in answers)
                    lines.Player(answer, step, answer == good ? next : "ce_isle_wrong");
            }
            lines.Npc("isle_wrong", "ce_isle_wrong", QuestDialogue.Close, null, () => (Quest as VoyageQuest)?.SendAway());
            lines.Npc("isle_given", "ce_isle_given", QuestDialogue.Close, null, () => Later.Run(TakeSword));
        }

        private bool CanBuild(MenuCallbackArgs args)
        {
            if (!(Quest is BoatQuest) || !IsHere || Settlement.CurrentSettlement?.HasPort != true)
                return false;
            args.optionLeaveType = GameMenuOption.LeaveType.Craft;
            MBTextManager.SetTextVariable("CE_BOAT_BUILD", QuestText.Find(TextGroup, "build"));
            if (!BoatQuest.Materials.HasEverything)
                Disable(args, QuestText.Find(TextGroup, "missing").SetTextVariable("MISSING", BoatQuest.Materials.MissingList));
            return true;
        }

        private void Build()
        {
            Try(() =>
            {
                if (!(Quest is BoatQuest quest) || !BoatQuest.Materials.HasEverything)
                    return;
                CharacterObject flokmar = quest.QuestGiver.CharacterObject;
                BoatQuest.Materials.Take();
                End(quest);
                MBInformationManager.AddQuickInformation(QuestText.Find(TextGroup, "built"), 0, flokmar);
            });
            GameMenu.SwitchToMenu(TownMenu);
        }

        private bool CanVisit(MenuCallbackArgs args)
        {
            if (!(Quest is VoyageQuest quest) || !quest.IsOpen || !IsHere || Settlement.CurrentSettlement != quest.Place)
                return false;
            args.optionLeaveType = GameMenuOption.LeaveType.Conversation;
            MBTextManager.SetTextVariable("CE_ISLE_VISIT", QuestText.Find(TextGroup, "isle_visit"));
            if (!quest.CanTalk)
                Disable(args, QuestText.Find(TextGroup, "isle_wait"));
            return true;
        }

        private void TakeSword()
        {
            if (!(Quest is VoyageQuest quest))
                return;
            quest.TakeSword();
            // Hides the option straight away.
            if (Campaign.Current.CurrentMenuContext != null)
                GameMenu.SwitchToMenu(TownMenu);
        }

        private static void Disable(MenuCallbackArgs args, TextObject reason)
        {
            args.IsEnabled = false;
            args.Tooltip = reason;
        }
    }
}
