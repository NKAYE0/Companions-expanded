using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using HarmonyLib;
using Helpers;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.CampaignBehaviors;
using TaleWorlds.CampaignSystem.CampaignBehaviors.BarterBehaviors;
using TaleWorlds.CampaignSystem.GameComponents;
using TaleWorlds.CampaignSystem.MapEvents;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Localization;
using TaleWorlds.ObjectSystem;

namespace CompanionsExpanded
{
    // The Stormborn: a clan of Baratheon loyalists that is founded during Rodrick Storm's quest.
    internal static class StormClan
    {
        private const string Id = "ce_stormborn";
        private const string TextGroup = "ce_storm";
        private const string Culture = "stormlands";

        // Enough for three parties.
        private const int Renown = 2500;
        private const int Gold = 400000;

        // Days of food each party sets out with.
        private const int Food = 40;

        // The clan whose stag they carry, and the colors they give it: a black stag on gold.
        private const string StagClan = "clan_empire_west_2";
        private const string GoldColor = "171";
        private const string BlackColor = "116";
        private const string PlainBanner = "11.171.171.1528.1528.764.764.1.0.0.521.116.116.700.700.764.764.0.0.0";

        // The first one leads the clan.
        private static readonly string[] Lords = { "ce_storm_orryn", "ce_storm_ysolde", "ce_storm_harlan" };

        // What each of them brings to the battle.
        private static readonly Dictionary<string, int> Troops = new Dictionary<string, int>
        {
            { "stormlands_houseguard", 20 }, { "stormlands_master_archer", 20 }, { "stormlands_crusher", 12 },
            { "stormlands_fell_knight", 10 }, { "stormlands_thunderknight", 8 }
        };

        private static readonly Dictionary<string, Dictionary<EquipmentIndex, string>> Gear = new Dictionary<string, Dictionary<EquipmentIndex, string>>
        {
            { "ce_storm_orryn", Dressed("baratheon_helmet", "stormlands_plate", "baratheon_cloak", "marches_warhammer", "baratheon_shield") },
            { "ce_storm_ysolde", Dressed("baratheon_archers_helmet", "stormlands_armor", "stormlands_shoulders", "vlandia_sword_4_t4", "composite_bow", "vlandic_arrows", "vlandic_arrows") },
            { "ce_storm_harlan", Dressed("baratheon_helmet3", "stormlands_armor", "stormlands_shoulders2", "gendry_hammer") }
        };

        private static Dictionary<EquipmentIndex, string> Dressed(string helmet, string armor, string cape, params string[] weapons)
        {
            Dictionary<EquipmentIndex, string> gear = new Dictionary<EquipmentIndex, string>
            {
                { EquipmentIndex.Head, helmet },
                { EquipmentIndex.Body, armor },
                { EquipmentIndex.Cape, cape },
                { EquipmentIndex.Gloves, "baratheon_plate_gloves" },
                { EquipmentIndex.Leg, "baratheon_boots" },
                { EquipmentIndex.Horse, "vlandia_horse" },
                { EquipmentIndex.HorseHarness, "rot_horse_armor3" }
            };
            for (int i = 0; i < weapons.Length; i++)
                gear[EquipmentIndex.Weapon0 + i] = weapons[i];
            return gear;
        }

        // Dresses the three before any of them is born.
        public static void Dress()
        {
            foreach (KeyValuePair<string, Dictionary<EquipmentIndex, string>> lord in Gear)
                QuestTroops.Equip(lord.Key, null, lord.Value);
        }

        public static bool IsIt(Clan clan)
        {
            return clan?.StringId != null && clan.StringId.StartsWith(Id, StringComparison.Ordinal);
        }

        public static Clan Find()
        {
            return Clan.All.FirstOrDefault(c => IsIt(c) && !c.IsEliminated);
        }

        // The clan's leader, or the clan itself while it has none.
        public static TextObject LeaderName => Find()?.Leader?.EncyclopediaLinkWithName ?? QuestText.Find(TextGroup, "nobody");

        // The clan may only ever join a kingdom that the player rules.
        public static bool CanJoin(Kingdom kingdom)
        {
            return kingdom == null || kingdom.RulingClan == Clan.PlayerClan;
        }

        public static bool IsWithPlayer(Clan clan)
        {
            return clan.Kingdom != null && clan.Kingdom == Clan.PlayerClan.Kingdom;
        }

        public static Clan Found(Settlement home)
        {
            TextObject name = QuestText.Find(TextGroup, "clan");
            Clan clan = Clan.CreateClan(Id);
            clan.ChangeClanName(name, name);
            clan.Culture = MBObjectManager.Instance.GetObject<CultureObject>(Culture) ?? home.Culture;
            clan.Banner = CreateBanner();
            clan.SetInitialHomeSettlement(home);
            clan.IsNoble = true;
            List<Hero> lords = Lords.Select(id => Create(id, home, clan)).Where(h => h != null).ToList();
            clan.SetLeader(lords[0]);
            clan.UpdateBannerColor(clan.Banner.GetPrimaryColor(), clan.Banner.GetFirstIconColor());
            clan.AddRenown(Renown, false);
            GiveGoldAction.ApplyBetweenCharacters(null, clan.Leader, Gold, true);
            CampaignEventDispatcher.Instance.OnClanCreated(clan, false);
            return clan;
        }

        private static Hero Create(string id, Settlement home, Clan clan)
        {
            CharacterObject person = MBObjectManager.Instance.GetObject<CharacterObject>(id);
            if (person == null)
            {
                SubModule.Log("lord not found: " + id);
                return null;
            }
            Hero hero = HeroCreator.CreateSpecialHero(person, home, clan, null, (int)person.Age);
            hero.SetName(person.Name, QuestText.Find(TextGroup, "first_name_" + id));
            hero.Culture = clan.Culture;
            hero.SetNewOccupation(Occupation.Lord);
            hero.EncyclopediaText = QuestText.Find(TextGroup, "bio_" + id);
            hero.HeroDeveloper.InitializeHeroDeveloper(true);
            hero.ChangeState(Hero.CharacterStates.Active);
            hero.SetHasMet();
            return hero;
        }

        internal static Banner CreateBanner()
        {
            string code = Clan.All.FirstOrDefault(c => c.StringId == StagClan)?.Banner?.BannerCode;
            string recolored = Recolor(code);
            return new Banner(recolored ?? PlainBanner);
        }

        // Every ten numbers are one layer, with its two colors in second and third place. The cloth comes first.
        // The layers in the color of the cloth cut shapes out of the others, so they stay the color of the cloth.
        internal static string Recolor(string code)
        {
            string[] parts = code?.Split(new[] { '.' }, StringSplitOptions.RemoveEmptyEntries);
            if (parts == null || parts.Length < 20 || parts.Length % 10 != 0)
                return null;
            string cloth = parts[1];
            for (int i = 0; i < parts.Length; i += 10)
            {
                string color = i == 0 || parts[i + 1] == cloth ? GoldColor : BlackColor;
                parts[i + 1] = color;
                parts[i + 2] = color;
            }
            return string.Join(".", parts);
        }

        // Calls the clan to the player's side, each party at full strength.
        public static void Rally(Clan clan)
        {
            if (Hero.MainHero.IsPrisoner)
                return;
            foreach (Hero lord in clan.AliveLords.ToList())
            {
                if (lord.IsChild || lord.PartyBelongedTo?.MapEvent != null)
                    continue;
                if (lord.IsPrisoner)
                    EndCaptivityAction.ApplyByEscape(lord);
                MobileParty party = lord.PartyBelongedTo;
                if (party == null || party.LeaderHero != lord)
                {
                    if (party != null)
                        continue;
                    if (!lord.IsActive)
                        lord.ChangeState(Hero.CharacterStates.Active);
                    if (lord.CurrentSettlement != null)
                        LeaveSettlementAction.ApplyForCharacterOnly(lord);
                    party = MobilePartyHelper.SpawnLordParty(lord, Beside(MobileParty.MainParty), 0.5f);
                }
                Fill(party, lord);
            }
            Follow(clan);
        }

        private static CampaignVec2 Beside(MobileParty party)
        {
            CampaignVec2 near = party.IsCurrentlyAtSea ? StormQuest.Seat.GatePosition : party.Position;
            return NavigationHelper.FindReachablePointAroundPosition(near, MobileParty.NavigationType.Default, 3f, 1f, false);
        }

        private static void Fill(MobileParty party, Hero lord)
        {
            party.MemberRoster.RemoveIf(t => t.Character != lord.CharacterObject);
            foreach (KeyValuePair<string, int> troop in Troops)
            {
                CharacterObject fighter = MBObjectManager.Instance.GetObject<CharacterObject>(troop.Key);
                if (fighter == null)
                    SubModule.Log("quest troop not found: " + troop.Key);
                else
                    party.MemberRoster.AddToCounts(fighter, troop.Value);
            }
            if (lord.IsWounded)
                lord.HitPoints = lord.MaxHitPoints;
            int missing = Food - party.ItemRoster.GetItemNumber(DefaultItems.Grain);
            if (missing > 0)
                party.ItemRoster.AddToCounts(DefaultItems.Grain, missing);
        }

        private static IEnumerable<MobileParty> Parties(Clan clan)
        {
            return clan.WarPartyComponents.Select(p => p.MobileParty).Where(p => p != null && p.IsActive && p.LeaderHero != null).ToList();
        }

        // The clan rides with the player and leaves every other fight alone.
        public static void Follow(Clan clan)
        {
            foreach (MobileParty party in Parties(clan).Where(p => p.MapEvent == null))
            {
                if (!party.IsCurrentlyUsedByAQuest)
                    party.SetPartyUsedByQuest(true);
                party.IgnoreByOtherPartiesTill(CampaignTime.Never);
                party.ShouldJoinPlayerBattles = true;
                party.Ai.SetDoNotMakeNewDecisions(true);
                party.Ai.SetInitiative(0f, 0f, CampaignTime.HoursInDay * 1000f);
                if (party.DefaultBehavior != AiBehavior.EscortParty || party.TargetParty != MobileParty.MainParty)
                    party.SetMoveEscortParty(MobileParty.MainParty, MobileParty.NavigationType.Default, false);
            }
        }

        // The clan goes its own way again.
        public static void Release(Clan clan)
        {
            foreach (MobileParty party in Parties(clan))
            {
                if (party.IsCurrentlyUsedByAQuest)
                    party.SetPartyUsedByQuest(false);
                party.IgnoreByOtherPartiesTill(CampaignTime.Now);
                party.ShouldJoinPlayerBattles = false;
                party.Ai.SetDoNotMakeNewDecisions(false);
                party.Ai.SetInitiative(1f, 1f, 0f);
                if (party.MapEvent == null)
                    party.SetMoveModeHold();
            }
        }

        // Brings the clan into the player's battle, however far behind they are.
        public static void Join(Clan clan)
        {
            MapEventSide side = MobileParty.MainParty.MapEventSide;
            if (side == null)
                return;
            foreach (MobileParty party in Parties(clan).Where(p => p.MapEvent == null))
            {
                if (party.CurrentSettlement != null)
                    LeaveSettlementAction.ApplyForParty(party);
                party.Position = MobileParty.MainParty.Position;
                party.MapEventSide = side;
            }
        }
    }

    // Keeps the Stormborn independent until the player rules a kingdom they can join.
    internal static class StormClanPatch
    {
        public static void Apply(Harmony harmony)
        {
            Patch(harmony, AccessTools.Method(typeof(ChangeKingdomAction), "ApplyInternal"), nameof(StayLoyal), null);
            Patch(harmony, AccessTools.Method(typeof(DiplomaticBartersBehavior), "DailyTickClan"), nameof(SkipOffers), null);
            Patch(harmony, AccessTools.Method(typeof(FactionDiscontinuationCampaignBehavior), "CanClanBeDiscontinued"), null, nameof(StayTogether));
            Patch(harmony, AccessTools.Method(typeof(DefaultDefectionModel), nameof(DefaultDefectionModel.CanHeroDefectToFaction)), null, nameof(RefuseBargain));
        }

        private static void Patch(Harmony harmony, MethodInfo target, string prefix, string postfix)
        {
            if (target == null)
                SubModule.Log("storm clan patch target not found: " + (prefix ?? postfix));
            else
                harmony.Patch(target, prefix == null ? null : new HarmonyMethod(typeof(StormClanPatch), prefix), postfix == null ? null : new HarmonyMethod(typeof(StormClanPatch), postfix));
        }

        // They join no kingdom except the player's own.
        private static bool StayLoyal(Clan clan, Kingdom newKingdom)
        {
            return !StormClan.IsIt(clan) || StormClan.CanJoin(newKingdom);
        }

        // They make no peace and no bargains of their own.
        private static bool SkipOffers(Clan clan)
        {
            return !StormClan.IsIt(clan);
        }

        // A clan without land or a kingdom would fall apart after a while.
        private static void StayTogether(Clan clan, ref bool __result)
        {
            if (__result && StormClan.IsIt(clan))
                __result = false;
        }

        // They cannot be talked into a kingdom the usual way. Their leader is asked directly.
        private static void RefuseBargain(Hero hero, ref bool __result)
        {
            if (__result && StormClan.IsIt(hero?.Clan))
                __result = false;
        }
    }
}
