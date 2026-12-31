using System;
using System.Collections.Generic;
using System.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Settlements;

namespace CompanionsExpanded
{
    // Describes each quest that has a hidden camp: whose it is, what kind of hideout it uses and who guards it.
    internal class CampHunt
    {
        public const string Jack = "jack";
        public const string Ghost = "ashen_ghost";
        public const string Silver = "silver";
        public const string Takeshi = "takeshi";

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
                    LeavesNoPrisoners = true
                })
            {
                StartsItself = true,
                MarksPlace = true,
                TeamIds = new[] { "ce_ashen_ghost" }
            },
            // Imperial soldiers of the same strength crew the ship without Realm of Thrones.
            new CampHunt(Silver, "ce_silver", "ce_ship", "sea_raiders", (hero, camp) => new ManOWarQuest(hero, camp),
                new CampCrew(Silver, WarshipCaptain.Imperial, 35, 10, new Dictionary<string, int>
                {
                    { "imperial_trained_infantryman", 10 },
                    { "imperial_veteran_infantryman", 24 },
                    { "imperial_legionary", 10 }
                }),
                new CampCrew(Silver, WarshipCaptain.Velaryon, 35, 10, new Dictionary<string, int>
                {
                    { "velaryon_soldier", 10 },
                    { "velaryon_warrior", 24 },
                    { "velaryon_renegade", 8 },
                    { "velaryon_sea_guard", 2 }
                }))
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
                }))
            {
                TeamIds = new[] { "ce_takeshi" }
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
