using System.Linq;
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
        private const int Respect = 35;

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

        // Jack and Anne both think better of the player once the sea battles are won.
        public override void BeginSearch()
        {
            base.BeginSearch();
            foreach (Hero hero in CampHunt.All.First(h => h.Key == Key).Team)
                ChangeRelationAction.ApplyPlayerRelation(hero, Respect);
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
