using System.Collections.Generic;
using System.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.GameMenus;
using TaleWorlds.CampaignSystem.MapEvents;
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

    // Runs Flokmar's quests: the harbour, and the seeress who keeps the sword and knows what comes after it.
    internal class FlokmarQuestBehavior : StagedQuestBehavior
    {
        private const string TextGroup = "ce_boat";
        internal const string Seeress = "ce_sword_keeper";
        private const string TownMenu = "town";

        // Dark paint around the eyes and on the lips, in black.
        private const int SeeressPaint = 16;
        private const float BlackPaint = 1f;

        // Where the good answer stands among the three choices of each question.
        private static readonly int[] GoodPlaces = { 1, 0, 2 };

        public FlokmarQuestBehavior() : base("ce_flokmar", TextGroup)
        {
        }

        // Every one of them needs ships.
        protected override QuestStep[] CreateSteps()
        {
            if (!CompanionLoadouts.IsWarSailsActive)
                return new QuestStep[0];
            QuestStep boat = new QuestStep("boat", "", hero => new BoatQuest(hero)) { EndsAtOnce = true, Reminders = new[] { "reminded", "reminded_ready" } };
            if (VoyageQuest.Island == null)
                return new[] { boat };
            return new[]
            {
                boat,
                new QuestStep("voyage", "isle_", hero => new VoyageQuest(hero)) { IsVolunteered = true },
                CreateTest(StrengthQuest.Sea, false),
                CreateTest(StrengthQuest.Land, true)
            };
        }

        // The seeress gives the last quest, which has a camp of its own.
        public override IEnumerable<QuestReplay> Replays
        {
            get
            {
                foreach (QuestReplay replay in base.Replays)
                {
                    yield return new QuestReplay(replay.CompanionId, replay.Title, () =>
                    {
                        CampQuestBehavior.Reset(CampHunt.Thunder);
                        replay.Restart();
                    });
                }
                if (!CompanionLoadouts.IsWarSailsActive || VoyageQuest.Island == null || CampHunt.All.First(h => h.Key == CampHunt.Thunder).Camp == null)
                    yield break;
                yield return new QuestReplay("ce_flokmar", QuestText.Find("ce_thunder", "title"), () =>
                {
                    CampQuestBehavior.Reset(CampHunt.Thunder);
                    GoToEnd();
                });
            }
        }

        private static QuestStep CreateTest(string key, bool isOnLand)
        {
            return new QuestStep(key, key + "_", hero => new StrengthQuest(hero, isOnLand)) { IsOffered = false, EndsAtOnce = true, Reminders = new[] { "reminded", "reminded_ready" } };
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
            // The test at sea begins by itself once the sword is won.
            if (Offered?.Key != StrengthQuest.Sea || !IsHere || !QuestMap.IsFree())
                return;
            new StrengthQuest(Companion, false).Begin();
            MBInformationManager.AddQuickInformation(QuestText.Find(TextGroup, "sea_begun"), 0, Keeper);
        }

        protected override void OnMap(StagedQuest quest)
        {
            (quest as StrengthQuest)?.ShowProgress();
        }

        protected override void OnWin(MapEvent battle)
        {
            (Quest as StrengthQuest)?.CountWin(battle);
        }

        private static CharacterObject Keeper => MBObjectManager.Instance.GetObject<CharacterObject>(Seeress);

        // True when the seeress has to hear about the battles at sea.
        private bool IsBackFromSea => Quest is StrengthQuest quest ? quest.IsProven && !quest.IsOnLand : Quest == null && Offered?.Key == StrengthQuest.Land;

        // True when she has to hear about the battles on land.
        private bool IsBackFromLand => Quest is StrengthQuest quest ? quest.IsProven && quest.IsOnLand : Quest == null && IsDone(StrengthQuest.Land) && CampQuestBehavior.CanGive(CampHunt.Thunder);

        protected override void AddLines(CampaignGameStarter starter, QuestDialogue lines)
        {
            starter.AddGameMenuOption(TownMenu, "ce_boat_build", "{=!}{CE_BOAT_BUILD}", CanBuild, _ => Build(), false, 5);
            starter.AddGameMenuOption(TownMenu, "ce_isle_visit", "{=!}{CE_ISLE_VISIT}", CanVisit, _ => QuestMap.Talk(Keeper), false, 5);

            // The seeress asks three questions, each with one good answer and two bad ones.
            QuestTroops.PaintFace(Seeress, SeeressPaint, BlackPaint);
            lines.Npc("isle_keeper", QuestDialogue.Start, "ce_isle_what", () => IsKeeperTalking && Quest is VoyageQuest);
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

            // She sends the player from the sea to the land, and then to the hammer.
            lines.Npc("land_keeper", QuestDialogue.Start, "ce_land_ready", () => IsKeeperTalking && IsBackFromSea);
            lines.Player("land_ready", "ce_land_ready", "ce_land_given");
            lines.Npc("land_given", "ce_land_given", QuestDialogue.Close, null, () => Later.Run(SendToLand));
            lines.Npc("god_keeper", QuestDialogue.Start, "ce_god_what", () => IsKeeperTalking && IsBackFromLand);
            lines.Player("god_what", "ce_god_what", "ce_god_hammer");
            lines.Npc("god_hammer", "ce_god_hammer", "ce_god_where");
            lines.Player("god_where", "ce_god_where", "ce_god_given");
            lines.Npc("god_given", "ce_god_given", QuestDialogue.Close, null, () => Later.Run(SendToHammer));
        }

        private static bool IsKeeperTalking => CharacterObject.OneToOneConversationCharacter?.StringId == Seeress;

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
            if (!IsHere || Settlement.CurrentSettlement == null || Settlement.CurrentSettlement != VoyageQuest.Island)
                return false;
            VoyageQuest voyage = Quest as VoyageQuest;
            if (voyage?.IsOpen != true && !IsBackFromSea && !IsBackFromLand)
                return false;
            args.optionLeaveType = GameMenuOption.LeaveType.Conversation;
            MBTextManager.SetTextVariable("CE_ISLE_VISIT", QuestText.Find(TextGroup, "isle_visit"));
            if (voyage?.CanTalk == false || IsBackFromLand && !CampQuestBehavior.CanGive(CampHunt.Thunder))
                Disable(args, QuestText.Find(TextGroup, "isle_wait"));
            return true;
        }

        private void TakeSword()
        {
            if (!(Quest is VoyageQuest quest))
                return;
            quest.TakeSword();
            HideVisit();
        }

        private void SendToLand()
        {
            if (!IsBackFromSea)
                return;
            if (Quest != null)
                End(Quest);
            if (Companion != null && Offered?.Key == StrengthQuest.Land)
                new StrengthQuest(Companion, true).Begin();
            HideVisit();
        }

        private void SendToHammer()
        {
            if (!IsBackFromLand || !CampQuestBehavior.CanGive(CampHunt.Thunder))
                return;
            if (Quest != null)
                End(Quest);
            CampQuestBehavior.Give(CampHunt.Thunder, Companion);
            HideVisit();
        }

        // Takes the option out of the town's menu straight away.
        private static void HideVisit()
        {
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
