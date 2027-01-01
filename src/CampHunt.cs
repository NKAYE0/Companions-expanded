using System;
using System.Collections.Generic;
using System.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;

namespace CompanionsExpanded
{
    // Describes each quest that has a hidden camp: whose it is, what kind of hideout it uses and who guards it.
    internal class CampHunt
    {
        public const string Jack = "jack";
        public const string Ghost = "ashen_ghost";
        public const string Silver = "silver";
        public const string Takeshi = "takeshi";
        public const string Thunder = "thunder";

        public static readonly CampHunt[] All =
        {
            new CampHunt(Jack, "ce_jack", "ce_treasure", "sea_raiders", (hero, camp) => new UrcaGoldQuest(hero, camp),
                new CampCrew(Jack, "ce_treasure_captain", 45, 15, new Dictionary<string, int>
                {
                    { "ce_treasure_deckhand", 30 },
                    { "ce_treasure_gunner", 20 },
                    { "ce_treasure_veteran", 9 }
                }))
            {
                NeedsWarSails = true,
                TeamIds = new[] { "ce_jack", "ce_anne" }
            },
            // Only Realm of Thrones has these hideouts, so the quest is never offered without it.
            new CampHunt(Ghost, "ce_ashen_ghost", "ce_blades", "wildlings", (hero, camp) => new BladesQuest(hero, camp),
                new CampCrew(Ghost, WhiteWalkers.Leader, 55, 15, new Dictionary<string, int>
                {
                    { "angry_wight", 14 },
                    { "scorned_wight", 16 },
                    { "cursed_wight", 13 },
                    { "vicious_wight", 10 },
                    { "dexterous_wight", 6 },
                    { "sadistic_wight", 5 },
                    { WhiteWalkers.Walker, 5 }
                })
                {
                    LeavesNoPrisoners = true,
                    Banner = WhiteWalkers.FindBanner,
                    PeopleText = "ce_blades"
                })
            {
                StartsItself = true,
                MarksPlace = true,
                TeamIds = new[] { "ce_ashen_ghost" }
            },
            // Imperial sailors of the same strength crew the ship without Realm of Thrones.
            new CampHunt(Silver, "ce_silver", "ce_ship", "sea_raiders", (hero, camp) => new ManOWarQuest(hero, camp),
                new CampCrew(Silver, WarshipCaptain.Imperial, 42, 14, new Dictionary<string, int>
                {
                    { "empire_marine_t3", 6 },
                    { "empire_marine_t4", 18 },
                    { "empire_marine_t5", 15 },
                    { WarshipCaptain.Guard, 16 }
                })
                {
                    Banner = WarshipCaptain.FindBanner,
                    Pole = "empire_tier_2_banner",
                    PeopleText = "ce_ship"
                },
                new CampCrew(Silver, WarshipCaptain.Velaryon, 42, 14, new Dictionary<string, int>
                {
                    { "velaryon_soldier", 6 },
                    { "velaryon_warrior", 18 },
                    { "velaryon_renegade", 15 },
                    { "velaryon_sea_guard", 16 }
                })
                {
                    Banner = WarshipCaptain.FindBanner,
                    Pole = "vlandia_tier_2_banner",
                    PeopleText = "ce_ship_rot"
                })
            {
                NeedsWarSails = true,
                StartsItself = true,
                TeamIds = new[] { "ce_silver" }
            },
            // Only Realm of Thrones has these hideouts too.
            new CampHunt(Takeshi, "ce_takeshi", "ce_exile", "yiti_bandits", (hero, camp) => new ShogunQuest(hero, camp),
                new CampCrew(Takeshi, "ce_shogun", 20, 10, new Dictionary<string, int>
                {
                    { "ce_samurai", 14 },
                    { "ce_samurai_archer", 5 },
                    { "ce_samurai_master", 10 }
                })
                {
                    Banner = () => new Banner(Shogun.Banner),
                    Pole = "khuzait_tier_2_banner",
                    PeopleText = "ce_exile"
                })
            {
                TeamIds = new[] { "ce_takeshi" }
            },
            // The seeress gives this one. It belongs to Flokmar's line.
            new CampHunt(Thunder, "ce_flokmar", "ce_thunder", "sea_raiders", (hero, camp) => new ThunderQuest(hero, camp),
                new CampCrew(Thunder, CompanionsExpanded.Thunder.Giant, 20, 11, new Dictionary<string, int>
                {
                    { CompanionsExpanded.Thunder.Reaver, 8 },
                    { CompanionsExpanded.Thunder.ShieldBearer, 7 },
                    { CompanionsExpanded.Thunder.Thrower, 5 },
                    { CompanionsExpanded.Thunder.Guard, 10 }
                })
                {
                    Banner = () => new Banner(CompanionsExpanded.Thunder.Banner),
                    Pole = "sturgia_tier_2_banner",
                    PeopleText = "ce_thunder"
                })
            {
                NeedsWarSails = true,
                MarksPlace = true,
                IsGivenElsewhere = true
            }
        };

        public readonly string Key;
        public readonly string CompanionId;
        public readonly string TextGroup;
        public readonly string Culture;
        private readonly Func<Hero, Settlement, CampQuest> _create;
        private readonly CampCrew _crew;
        private readonly CampCrew _rotCrew;

        private CampHunt(string key, string companionId, string textGroup, string culture, Func<Hero, Settlement, CampQuest> create, CampCrew crew, CampCrew rotCrew = null)
        {
            Key = key;
            CompanionId = companionId;
            TextGroup = textGroup;
            Culture = culture;
            _create = create;
            _crew = crew;
            _rotCrew = rotCrew ?? crew;
        }

        private bool NeedsWarSails { get; set; }

        // True when the quest begins as soon as the companion is in the party.
        public bool StartsItself { get; private set; }

        // True when the companion marks the camp on the map, so the player never has to ask the way.
        public bool MarksPlace { get; private set; }

        // True when somebody other than the companion gives the quest. It can be given again if the companion leaves and comes back.
        public bool IsGivenElsewhere { get; private set; }

        // True when the companion wants the player to earn the secret first.
        public bool HasTrust => TeamIds.Length > 0;

        // The companions who have to be there for the whole quest.
        private string[] TeamIds { get; set; } = new string[0];

        public CampCrew Crew => CompanionLoadouts.IsRotActive ? _rotCrew : _crew;

        // Anyone in the team who has died or left is no longer needed.
        public List<Hero> Team => TeamIds.Select(CompanionLoadouts.FindHero).Where(h => h != null && h.IsAlive && h.CompanionOf == Clan.PlayerClan).ToList();

        public bool IsTeamHere => Team.All(h => h.PartyBelongedTo == MobileParty.MainParty);

        // The running quest, or null.
        public CampQuest Quest => Campaign.Current?.QuestManager?.Quests.OfType<CampQuest>().FirstOrDefault(q => q.IsOngoing && q.Key == Key);

        // The quest's camp, or the one kept ready for it. Null if this game cannot have the quest.
        public Settlement Camp => Quest?.Camp ?? (NeedsWarSails && !CompanionLoadouts.IsWarSailsActive ? null : QuestCamps.Find(this));

        public void Begin(Hero companion)
        {
            _create(companion, Camp).Begin();
        }
    }
}
