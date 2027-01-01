using System;
using System.Collections.Generic;
using System.Linq;
using Helpers;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Party.PartyComponents;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Localization;
using TaleWorlds.ObjectSystem;

namespace CompanionsExpanded
{
    // The fighters who guard a quest's camp.
    internal class CampCrew
    {
        private const string PartyId = "ce_quest_crew_";
        private const int Parties = 4;

        // The first wave holds the camp. The leader and the rest stay back until it falls.
        public readonly int FirstWave;
        public readonly int LastWave;
        public readonly string LeaderId;

        // True when none of the quest's own fighters can be kept as prisoners.
        public bool LeavesNoPrisoners { get; set; }

        // Gives the crew's own banner, or null to use the bandits' banner.
        public Func<Banner> Banner { get; set; }

        // The kind of banner the crew plants around the camp, or null for none.
        public string Pole { get; set; }

        // Where the names of the crew's people are kept, or null to use the bandits' names.
        public string PeopleText { get; set; }

        public bool HasOwnPeople => PeopleText != null;

        private readonly string _partyId;
        private readonly Dictionary<string, int> _troops;

        // The troops are everyone except the leader.
        public CampCrew(string key, string leaderId, int firstWave, int lastWave, Dictionary<string, int> troops)
        {
            _partyId = PartyId + key;
            LeaderId = leaderId;
            FirstWave = firstWave;
            LastWave = lastWave;
            _troops = troops;
        }

        // Puts the full crew in the camp and sends any other bandits away.
        public void Assemble(Settlement camp)
        {
            SendAwayOthers(camp);

            int wanted = Math.Max(Parties, Campaign.Current.Models.BanditDensityModel.NumberOfMinimumBanditPartiesInAHideoutToInfestIt);
            List<MobileParty> crew = camp.Parties.Where(IsCrew).ToList();
            while (crew.Count < wanted)
                crew.Add(CreateParty(camp, !crew.Any(p => p.IsBanditBossParty)));

            foreach (MobileParty party in crew)
                party.MemberRoster.Clear();
            ClaimCamp(camp);
            MobileParty first = crew.FirstOrDefault(p => p.IsBanditBossParty) ?? crew[0];
            first.MemberRoster.AddToCounts(Find(LeaderId), 1);

            // Shares the crew out so no party is left empty.
            int next = 0;
            foreach (KeyValuePair<string, int> troop in _troops)
            {
                for (int i = 0; i < troop.Value; i++)
                    crew[next++ % crew.Count].MemberRoster.AddToCounts(Find(troop.Key), 1);
            }
        }

        // Gives the camp and the crew their own banner and name.
        public void ClaimCamp(Settlement camp)
        {
            List<PartyBase> crew = camp.Parties.Where(IsCrew).Select(p => p.Party).ToList();
            Banner banner = Banner?.Invoke();
            if (banner != null)
            {
                foreach (PartyBase party in crew.Append(camp.Party).Where(p => p.CustomBanner == null))
                    party.SetCustomBanner(new Banner(banner));
            }
            if (!HasOwnPeople)
                return;
            foreach (PartyBase party in crew.Where(p => TextObject.IsNullOrEmpty(p.CustomName)))
                party.SetCustomName(QuestText.Find(PeopleText, "people"));
            if (TextObject.IsNullOrEmpty(camp.Party.CustomName))
                camp.Party.SetCustomName(QuestText.Find(PeopleText, "camp_name"));
        }

        // Gives the camp its ordinary look and name back.
        public void LeaveCamp(Settlement camp)
        {
            if (Banner != null && camp.Party.CustomBanner != null)
                camp.Party.SetCustomBanner(null);
            if (HasOwnPeople && !TextObject.IsNullOrEmpty(camp.Party.CustomName))
                camp.Party.SetCustomName(TextObject.GetEmpty());
        }

        // True when the whole crew is in the camp.
        public bool IsFull(Settlement camp)
        {
            return camp.Parties.Where(IsCrew).Sum(p => p.MemberRoster.TotalManCount) >= _troops.Values.Sum() + 1;
        }

        // Removes whoever is left once the quest is over.
        public void Disband()
        {
            foreach (MobileParty party in MobileParty.AllBanditParties.Where(IsCrew).ToList())
            {
                if (party.MapEvent == null)
                    DestroyPartyAction.Apply(null, party);
            }
        }

        // A leader made for the quest does not stay behind as a prisoner to recruit.
        public void RemoveLeader()
        {
            RemovePrisoners(LeaderId);
            if (LeavesNoPrisoners)
                _troops.Keys.ToList().ForEach(RemovePrisoners);
        }

        // True for the quest's leader, and for everyone made for a quest that leaves no prisoners.
        public bool IsNeverPrisoner(string id)
        {
            return id.StartsWith("ce_", StringComparison.Ordinal) && (id == LeaderId || LeavesNoPrisoners && _troops.ContainsKey(id));
        }

        private static void RemovePrisoners(string id)
        {
            CharacterObject troop = id.StartsWith("ce_", StringComparison.Ordinal) ? Find(id) : null;
            int held = troop == null ? 0 : MobileParty.MainParty.PrisonRoster.GetTroopCount(troop);
            if (held > 0)
                MobileParty.MainParty.PrisonRoster.AddToCounts(troop, -held);
        }

        // Moves ordinary bandits out of a camp that is kept for a quest.
        public void SendAwayOthers(Settlement camp)
        {
            foreach (MobileParty party in camp.Parties.Where(p => p.IsBandit && !IsCrew(p) && p.MapEvent == null).ToList())
            {
                // Their leaders never travel, so they would stand still on the map.
                if (party.IsBanditBossParty)
                {
                    DestroyPartyAction.Apply(null, party);
                    continue;
                }
                Hideout other = Hideout.All.Where(h => h.Settlement != camp && h.Settlement.Culture == camp.Culture)
                    .OrderBy(h => h.Settlement.GetPosition2D.DistanceSquared(camp.GetPosition2D)).FirstOrDefault();
                if (other != null)
                    party.BanditPartyComponent.SetHomeHideout(other);
                LeaveSettlementAction.ApplyForParty(party);
            }
        }

        // True for the fighters of any quest's camp.
        public static bool IsAnyCrew(MobileParty party)
        {
            return party != null && party.StringId.StartsWith(PartyId, StringComparison.Ordinal);
        }

        private bool IsCrew(MobileParty party)
        {
            return party.StringId.StartsWith(_partyId, StringComparison.Ordinal);
        }

        private static CharacterObject Find(string id)
        {
            return MBObjectManager.Instance.GetObject<CharacterObject>(id);
        }

        private MobileParty CreateParty(Settlement camp, bool isBoss)
        {
            Clan clan = Clan.BanditFactions.First(c => c.Culture == camp.Culture && !FactionHelper.IsLooterFaction(c));
            MobileParty party = BanditPartyComponent.CreateBanditParty(_partyId, clan, camp.Hideout, isBoss, clan.DefaultPartyTemplate, camp.GatePosition);
            party.Party.SetVisualAsDirty();
            party.ActualClan = clan;
            EnterSettlementAction.ApplyForParty(party, camp);
            // They guard the camp and never go out raiding.
            party.Ai.DisableAi();
            return party;
        }
    }
}
