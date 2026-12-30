using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // Jack Rackham's treasure hunt: win battles at sea, find the cove, beat the crew, then share the gold or keep it all.
    public class UrcaGoldQuest : CampQuest
    {
        public const int Haul = 1000000;
        public const int Half = Haul / 2;

        private const int Betrayed = Settled + 1;
        private const int WinsNeeded = 5;

        [SaveableField(1)]
        private int _wins;

        public UrcaGoldQuest(Hero jack, Settlement camp) : base("ce_urca_gold", jack, camp, Half)
        {
        }

        public override string Key => CampHunt.Jack;

        public override string TextGroup => "ce_treasure";

        protected override int TrustGoal => WinsNeeded;

        protected override int Trust => _wins;

        public override void OnVictory(bool atSea)
        {
            if (atSea && IsProving)
                _wins++;
        }

        public override void EarnTrust()
        {
            _wins = WinsNeeded;
        }

        public void Betray()
        {
            Settle(Betrayed);
        }

        // Without Jack there is nobody to share with.
        protected override void GiveReward()
        {
            GiveGoldAction.ApplyBetweenCharacters(null, Hero.MainHero, HasCompanion ? Half : Haul);
        }

        public override void Finish()
        {
            if (Stage != Betrayed)
            {
                base.Finish();
                return;
            }

            Hero jack = QuestGiver;
            CompleteQuestWithBetrayal(Text("log_betrayed"));
            GiveGoldAction.ApplyBetweenCharacters(null, Hero.MainHero, Haul);
            // He and Anne leave the clan and are never seen again.
            RemoveCompanionAction.ApplyAfterQuest(Clan.PlayerClan, jack);
            KillCharacterAction.ApplyByRemove(jack, false, true);
            CompanionPairBehavior.DismissPartner(jack);
        }
    }
}
