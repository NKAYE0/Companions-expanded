using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Localization;

namespace CompanionsExpanded
{
    // Jin Sakai's quest: ride east and beat the warlord whose army is burning villages.
    public class MoonHostQuest : ArmyQuest
    {
        private const string Sword = "ce_moon_tide";

        public MoonHostQuest(Hero jin) : base("jin_host", jin, 0)
        {
        }

        public override string Key => "host";

        public override string TextGroup => "ce_host";

        internal override QuestArmy Plan => QuestArmy.MoonHost;

        // The town in the east that the army has settled around.
        internal static Settlement East => QuestCamps.FindPlace("jin_host");

        internal override Settlement Home => East;

        internal override Settlement Place => East;

        public override void Begin()
        {
            base.Begin();
            Muster();
        }

        protected override void GiveReward()
        {
            GiveItem(CompanionLoadouts.IsRotActive ? Sword + "_rot" : Sword);
        }

        protected override void Thank(Hero companion)
        {
            ChangeRelationAction.ApplyPlayerRelation(companion, 40);
        }
    }

    // Runs Jin Sakai's quest.
    internal class JinQuestBehavior : StagedQuestBehavior
    {
        // One week.
        private const int DaysBeforeAsking = 7;

        public JinQuestBehavior() : base("ce_jin", "ce_host")
        {
        }

        protected override QuestStep[] CreateSteps()
        {
            if (MoonHostQuest.East == null)
                return new QuestStep[0];
            return new[]
            {
                new QuestStep("host", "", hero => new MoonHostQuest(hero)) { Wait = DaysBeforeAsking * CampaignTime.HoursInDay }
            };
        }

        protected override void Fill(TextObject text)
        {
            text.SetTextVariable("TOWN", MoonHostQuest.East?.Name);
        }

        protected override void AddLines(CampaignGameStarter starter, QuestDialogue lines)
        {
            if (MoonHostQuest.East == null)
                return;
            Shogun.Dress();
            AddLeader(lines, "");
        }
    }
}
