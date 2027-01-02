using System.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.ComponentInterfaces;
using TaleWorlds.CampaignSystem.Encounters;
using TaleWorlds.CampaignSystem.Map;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Roster;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Localization;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // Robin Hood's quests: rob a rich caravan in the woods, and then one with a lord and his soldiers.
    public class AmbushQuest : ArmyQuest
    {
        internal const string Caravan = "caravan";
        internal const string Lord = "lord";
        internal const string Bow = "ce_hartsong";

        // Robin gets as much as the player does.
        private const int Share = 10000;

        [SaveableField(1)]
        private readonly bool _hasLord;

        [SaveableField(2)]
        private bool _isGivenAway;

        public AmbushQuest(Hero robin, bool hasLord) : base("robin_" + (hasLord ? Lord : Caravan), robin, hasLord ? 0 : Share)
        {
            _hasLord = hasLord;
        }

        public override string Key => _hasLord ? Lord : Caravan;

        public override string TextGroup => "ce_robin";

        public override string Prefix => _hasLord ? "lord_" : "";

        internal override QuestArmy Plan => _hasLord ? QuestArmy.LordsCaravan : QuestArmy.RichCaravan;

        // The village in the forest where the caravans pass.
        internal static Settlement Woods => QuestCamps.FindPlace("robin");

        internal override Settlement Home => Woods;

        internal override Settlement Place => Woods;

        internal static void Describe(TextObject text)
        {
            if (Woods != null)
                QuestText.DescribePlace(text, Woods);
        }

        internal override void Fill(TextObject text)
        {
            Describe(text);
            text.SetTextVariable("SHARE", Text(_isGivenAway ? "share_given" : "share_kept"));
        }

        public override void Begin()
        {
            base.Begin();
            Muster();
        }

        // The player gives their gold to the poor or keeps it.
        public void Divide(bool isGivenAway)
        {
            _isGivenAway = isGivenAway;
            Settle();
        }

        protected override void GiveReward()
        {
            GiveItem("jewelry", _hasLord ? 10 : 6);
            GiveItem("velvet", _hasLord ? 15 : 10);
            if (_hasLord)
                GiveItem(CompanionLoadouts.IsRotActive ? Bow + "_rot" : Bow);
            else if (!_isGivenAway)
                GiveGoldAction.ApplyBetweenCharacters(null, Hero.MainHero, Share);
        }

        protected override void Thank(Hero companion)
        {
            if (_hasLord)
                ChangeRelationAction.ApplyPlayerRelation(companion, 20);
            else if (_isGivenAway)
                ChangeRelationAction.ApplyPlayerRelation(companion, 35);
        }
    }

    // Runs Robin Hood's quests.
    internal class RobinQuestBehavior : StagedQuestBehavior
    {
        // How long it takes for the next caravan to come by, in days.
        private const int DaysBetween = 3;

        public RobinQuestBehavior() : base("ce_robin", "ce_robin")
        {
        }

        protected override QuestStep[] CreateSteps()
        {
            if (AmbushQuest.Woods == null)
                return new QuestStep[0];
            return new[]
            {
                // Its ending has a choice, so it is written out below.
                new QuestStep(AmbushQuest.Caravan, "", hero => new AmbushQuest(hero, false)) { EndsAtOnce = true },
                new QuestStep(AmbushQuest.Lord, "lord_", hero => new AmbushQuest(hero, true)) { Wait = DaysBetween * CampaignTime.HoursInDay, IsVolunteered = true }
            };
        }

        protected override void Fill(TextObject text)
        {
            AmbushQuest.Describe(text);
        }

        public override void RegisterEvents()
        {
            base.RegisterEvents();
            CampaignEvents.OnCollectLootsItemsEvent.AddNonSerializedListener(this, (winner, loot) => Try(() => KeepFromLoot(winner, loot)));
        }

        protected override void AddLines(CampaignGameStarter starter, QuestDialogue lines)
        {
            AddTalk(lines, "");
            AddTalk(lines, "lord_");

            lines.Npc("won", QuestDialogue.Start, "ce_share", () => lines.IsTalking && Quest?.Key == AmbushQuest.Caravan && Quest.IsWon);
            lines.Player("donate", "ce_share", "ce_donated");
            lines.Player("hold", "ce_share", "ce_held");
            lines.Npc("donated", "ce_donated", QuestDialogue.Close, null, () => (Quest as AmbushQuest)?.Divide(true));
            lines.Npc("held", "ce_held", QuestDialogue.Close, null, () => (Quest as AmbushQuest)?.Divide(false));
        }

        // The player can rob the caravan or let it pass for now.
        private void AddTalk(QuestDialogue lines, string prefix)
        {
            AddLeader(lines, prefix);
            lines.Player(prefix + "pass", "ce_" + prefix + "challenge", "ce_" + prefix + "passed");
            lines.Npc(prefix + "passed", "ce_" + prefix + "passed", QuestDialogue.Close, null, () => PlayerEncounter.LeaveEncounter = true);
        }

        // The bow is handed over once, when the quest ends.
        private void KeepFromLoot(PartyBase winner, ItemRoster loot)
        {
            if (winner != PartyBase.MainParty || (Quest as AmbushQuest)?.Key != AmbushQuest.Lord)
                return;
            foreach (ItemRosterElement item in loot.Where(i => i.EquipmentElement.Item?.StringId == AmbushQuest.Bow).ToList())
                loot.AddToCounts(item.EquipmentElement, -item.Amount);
        }
    }

    // Both ambushes are fought in the same forest.
    internal class AmbushSceneModel : SceneModel
    {
        private const string Forest = "battle_terrain_r";
        private const string StormsEnd = "ROT_stormsend_field_battle_scene";

        public override string GetBattleSceneForMapPatch(MapPatchData mapPatch, bool isNavalEncounter)
        {
            MobileParty enemy = isNavalEncounter ? null : PlayerEncounter.EncounteredMobileParty;
            if (enemy != null && enemy == CompanionQuest.Running<AmbushQuest>()?.Army)
                return Forest;
            if (enemy != null && enemy == CompanionQuest.Running<StormQuest>()?.Army)
                return StormsEnd;
            return BaseModel.GetBattleSceneForMapPatch(mapPatch, isNavalEncounter);
        }

        public override string GetConversationSceneForMapPosition(CampaignVec2 campaignPosition) => BaseModel.GetConversationSceneForMapPosition(campaignPosition);
    }
}
