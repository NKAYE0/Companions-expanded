using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.Settlements;

namespace CompanionsExpanded
{
    // John Silver's quest: earn his friendship, find the beached warship and take her.
    public class ManOWarQuest : CampQuest
    {
        private const int FriendshipNeeded = 35;

        public ManOWarQuest(Hero silver, Settlement camp) : base("ce_man_o_war", silver, camp, 0)
        {
        }

        public override string Key => CampHunt.Silver;

        public override string TextGroup => "ce_ship";

        protected override int TrustGoal => FriendshipNeeded;

        protected override int Trust => (int)QuestGiver.GetRelationWithPlayer();

        // Fighting side by side brings him closer, most of all at sea.
        public override void OnVictory(bool atSea)
        {
            ChangeRelationAction.ApplyPlayerRelation(QuestGiver, atSea ? 2 : 1);
        }

        public override void EarnTrust()
        {
            ChangeRelationAction.ApplyPlayerRelation(QuestGiver, TrustLeft);
        }

        // The player sails off in the ship. If Silver is gone, she waits in a harbour instead.
        protected override void GiveReward()
        {
            PrizeShip.Give(Text("ship"), HasCompanion);
        }
    }
}
