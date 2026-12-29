using System;
using System.Collections.Generic;
using System.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Settlements;

namespace CompanionsExpanded
{
    // Describes each quest that has a hidden camp: whose it is, what kind of hideout it uses and who guards it.
    internal class CampHunt
    {
        public const string Jack = "jack";
        public const string Ghost = "ashen_ghost";
        public const string Bulma = "bulma";

        public static readonly CampHunt[] All =
        {
            new CampHunt(Jack, "ce_jack", "ce_treasure", "sea_raiders", (hero, camp) => new UrcaGoldQuest(hero, camp),
                new CampCrew(Jack, "ce_treasure_captain", 45, 15, new Dictionary<string, int>
                {
                    { "ce_treasure_deckhand", 23 },
                    { "ce_treasure_gunner", 14 },
                    { "ce_treasure_veteran", 22 }
                })),
            // Only Realm of Thrones has these hideouts, so the quest is never offered without it.
            new CampHunt(Ghost, "ce_ashen_ghost", "ce_blades", "wildlings", (hero, camp) => new BladesQuest(hero, camp),
                new CampCrew(Ghost, "sadistic_wight", 55, 15, new Dictionary<string, int>
                {
                    { "angry_wight", 14 },
                    { "scorned_wight", 16 },
                    { "cursed_wight", 15 },
                    { "vicious_wight", 12 },
                    { "dexterous_wight", 6 },
                    { "sadistic_wight", 6 }
                })),
            new CampHunt(Bulma, "ce_bulma", "ce_orb", "forest_bandits", (hero, camp) => new OrbQuest(hero, camp),
                new CampCrew(Bulma, "forest_bandits_boss", 30, 10, new Dictionary<string, int>
                {
                    { "forest_bandits_bandit", 16 },
                    { "forest_bandits_raider", 14 },
                    { "forest_bandits_chief", 9 }
                }))
        };

        public readonly string Key;
        public readonly string CompanionId;
        public readonly string TextGroup;
        public readonly string Culture;
        public readonly CampCrew Crew;
        private readonly Func<Hero, Settlement, CampQuest> _create;

        private CampHunt(string key, string companionId, string textGroup, string culture, Func<Hero, Settlement, CampQuest> create, CampCrew crew)
        {
            Key = key;
            CompanionId = companionId;
            TextGroup = textGroup;
            Culture = culture;
            Crew = crew;
            _create = create;
        }

        // The running quest, or null.
        public CampQuest Quest => Campaign.Current?.QuestManager?.Quests.OfType<CampQuest>().FirstOrDefault(q => q.IsOngoing && q.Key == Key);

        // The quest's camp, or the one kept ready for it. Null if this map has none.
        public Settlement Camp => Quest?.Camp ?? QuestCamps.Find(this);

        public void Begin(Hero companion)
        {
            _create(companion, QuestCamps.Find(this)).Begin();
        }
    }
}
