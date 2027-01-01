using System.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.GameMenus;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Localization;
using TaleWorlds.ObjectSystem;

namespace CompanionsExpanded
{
    // Daryl's quest: ask at the Wall whether the dead walk, then beat their horde.
    public class HordeQuest : ArmyQuest
    {
        private const int Asking = 0;
        private const int Told = 1;
        private const int Gratitude = 50;

        public HordeQuest(Hero daryl) : base("daryl_horde", daryl, 0)
        {
        }

        public override string Key => "horde";

        public override string TextGroup => "ce_dead";

        internal override QuestArmy Plan => QuestArmy.Horde;

        internal static Settlement Wall => QuestCamps.FindPlace("daryl");

        internal override Settlement Home => QuestCamps.FindPlace("daryl_horde");

        internal override Settlement Place => IsAsking ? Wall : Home;

        internal override MobileParty FearlessParty => Army;

        public bool IsAsking => Stage == Asking;

        // The dead take no prisoners, unless deaths are turned off in the campaign options.
        public static bool IsDeadly => !CampaignOptions.IsLifeDeathCycleDisabled;

        public override string Reminder => !IsOpen ? null : IsAsking ? "reminded" : "reminded_horde";

        internal override void Fill(TextObject text)
        {
            text.SetTextVariable("TOWN", Wall.EncyclopediaLinkWithName).SetTextVariable("PLACE", Home.EncyclopediaLinkWithName);
        }

        public override void Begin()
        {
            base.Begin();
            AddTrackedObject(Wall);
        }

        // The maester has said where the horde is.
        public void Learn()
        {
            if (!IsAsking)
                return;
            Stage = Told;
            RemoveTrackedObject(Wall);
            Muster();
            AddLog(Line("log_told"));
            if (IsDeadly)
                AddQuietLog(Line("log_deadly"));
        }

        // The lords whose lands the horde would have reached first are grateful.
        public override void OnVictory()
        {
            base.OnVictory();
            foreach (Hero lord in new[] { Home, Wall }.Select(s => s.OwnerClan?.Leader).Distinct().ToList())
            {
                if (lord != null && lord.IsAlive && lord.Clan != Clan.PlayerClan && lord.Culture?.StringId != WhiteWalkers.Culture)
                    ChangeRelationAction.ApplyPlayerRelation(lord, Gratitude);
            }
        }

        // The player falls in the battle, and the game goes on with an heir if there is one.
        public override void OnDefeat()
        {
            if (IsDeadly)
                KillCharacterAction.ApplyByBattle(Hero.MainHero, null);
        }

        protected override void Thank(Hero companion)
        {
            LevelUp(companion, 3);
            ChangeRelationAction.ApplyPlayerRelation(companion, 50);
        }
    }

    // Runs Daryl's quest and the talk with the maester.
    internal class HordeQuestBehavior : StagedQuestBehavior
    {
        private const string TextGroup = "ce_dead";

        // Two weeks.
        private const int DaysBeforeAsking = 14;

        public HordeQuestBehavior() : base("ce_daryl", TextGroup)
        {
        }

        private static HordeQuest Running => CompanionQuest.Running<HordeQuest>();

        protected override QuestStep[] CreateSteps()
        {
            if (HordeQuest.Wall == null || QuestCamps.FindPlace("daryl_horde") == null)
                return new QuestStep[0];
            return new[]
            {
                new QuestStep("horde", "", hero => new HordeQuest(hero)) { Wait = DaysBeforeAsking * CampaignTime.HoursInDay, Reminders = new[] { "reminded", "reminded_horde" } }
            };
        }

        protected override void Fill(TextObject text)
        {
            text.SetTextVariable("TOWN", HordeQuest.Wall?.Name);
        }

        protected override void AddLines(CampaignGameStarter starter, QuestDialogue lines)
        {
            WhiteWalkers.Dress();
            QuestPeople.ShapeFaces();
            AddLeader(lines, "");

            lines.Npc("aemon", QuestDialogue.Start, "ce_asking", () => CharacterObject.OneToOneConversationCharacter?.StringId == QuestPeople.Aemon);
            lines.Player("asking", "ce_asking", "ce_truth");
            lines.Npc("truth", "ce_truth", "ce_gather");
            lines.Npc("gather", "ce_gather", "ce_promise");
            lines.Player("promise", "ce_promise", "ce_warn");
            lines.Npc("warn_deadly", "ce_warn", QuestDialogue.Close, () => HordeQuest.IsDeadly, () => Later.Run(() => Running?.Learn()));
            lines.Npc("warn", "ce_warn", QuestDialogue.Close, () => !HordeQuest.IsDeadly, () => Later.Run(() => Running?.Learn()));

            starter.AddGameMenuOption("town", "ce_dead_visit", "{=!}{CE_DEAD_VISIT}", CanVisit, _ => QuestMap.Talk(MBObjectManager.Instance.GetObject<CharacterObject>(QuestPeople.Aemon)), false, 5);
        }

        // Nobody is left to ask while the dead hold the castle.
        private static bool CanVisit(MenuCallbackArgs args)
        {
            if (Running?.IsAsking != true || Settlement.CurrentSettlement != HordeQuest.Wall)
                return false;
            args.optionLeaveType = GameMenuOption.LeaveType.Conversation;
            MBTextManager.SetTextVariable("CE_DEAD_VISIT", QuestText.Find(TextGroup, "visit"));
            if (HordeQuest.Wall.MapFaction?.Culture?.StringId == WhiteWalkers.Culture)
            {
                args.IsEnabled = false;
                args.Tooltip = QuestText.Find(TextGroup, "visit_closed");
            }
            return true;
        }
    }
}
