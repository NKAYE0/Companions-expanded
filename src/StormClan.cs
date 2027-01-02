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
using TaleWorlds.CampaignSystem.Siege;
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

        // The clan whose stag they carry, and the colors they give it: a black stag on gold.
        private const string StagClan = "clan_empire_west_2";
        private const string GoldColor = "171";
        private const string BlackColor = "116";
        private const string PlainBanner = "11.171.171.1528.1528.764.764.1.0.0.521.116.116.700.700.764.764.0.0.0";

        // The first one leads the clan.
        private static readonly string[] Lords = { "ce_storm_orryn", "ce_storm_ysolde", "ce_storm_harlan" };

        // What each of the three brings to the first battle.
        public static readonly Dictionary<string, int> SmallHost = new Dictionary<string, int>
        {
            { "stormlands_houseguard", 20 }, { "stormlands_master_archer", 20 }, { "stormlands_crusher", 12 },
            { "stormlands_fell_knight", 10 }, { "stormlands_thunderknight", 8 }
        };

        // What each of them brings to the siege. Together they are six hundred.
        public static readonly Dictionary<string, int> GreatHost = new Dictionary<string, int>
        {
            { "stormlands_houseguard", 60 }, { "stormlands_master_archer", 55 }, { "stormlands_crusher", 34 },
            { "stormlands_fell_knight", 28 }, { "stormlands_thunderknight", 22 }
        };

        // How many more men their parties can hold while they ride with the player.
        private const int ExtraRoom = 600;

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

        public static TextObject Name => QuestText.Find(TextGroup, "clan");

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
            Clan clan = Clan.CreateClan(Id);
            clan.ChangeClanName(Name, Name);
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

        // Gives every lord of the clan a party at full strength. If one of them has died, the others bring more.
        public static void Call(Clan clan, Dictionary<string, int> host)
        {
            List<Hero> lords = clan.AliveLords.Where(l => !l.IsChild).ToList();
            float share = (float)Lords.Length / Math.Max(1, Math.Min(lords.Count, Lords.Length));
            foreach (Hero lord in lords)
            {
                if (lord.PartyBelongedTo?.MapEvent != null)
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
                Fill(party, lord, host, share);
            }
        }

        // Keeps their men from leaving parties that are larger than a lord's party normally is.
        public static int FindExtraRoom(PartyBase party)
        {
            return party?.MobileParty is MobileParty lords && lords.IsCurrentlyUsedByAQuest && IsIt(lords.ActualClan) ? ExtraRoom : 0;
        }

        private static CampaignVec2 Beside(MobileParty party)
        {
            CampaignVec2 near = party.IsCurrentlyAtSea ? StormQuest.Seat.GatePosition : party.Position;
            return NavigationHelper.FindReachablePointAroundPosition(near, MobileParty.NavigationType.Default, 3f, 1f, false);
        }

        private static void Fill(MobileParty party, Hero lord, Dictionary<string, int> host, float share)
        {
            party.MemberRoster.RemoveIf(t => t.Character != lord.CharacterObject);
            foreach (KeyValuePair<string, int> troop in host)
            {
                CharacterObject fighter = MBObjectManager.Instance.GetObject<CharacterObject>(troop.Key);
                if (fighter == null)
                    SubModule.Log("quest troop not found: " + troop.Key);
                else
                    party.MemberRoster.AddToCounts(fighter, (int)Math.Round(troop.Value * share));
            }
            if (lord.IsWounded)
                lord.HitPoints = lord.MaxHitPoints;
            // Food for about two weeks.
            int missing = party.MemberRoster.TotalManCount * 3 / 4 - party.ItemRoster.GetItemNumber(DefaultItems.Grain);
            if (missing > 0)
                party.ItemRoster.AddToCounts(DefaultItems.Grain, missing);
        }

        private static IEnumerable<MobileParty> Parties(Clan clan)
        {
            return clan.WarPartyComponents.Select(p => p.MobileParty).Where(p => p != null && p.IsActive && p.LeaderHero != null).ToList();
        }

        // They leave every fight alone that is not the player's.
        private static void Command(MobileParty party)
        {
            if (!party.IsCurrentlyUsedByAQuest)
                party.SetPartyUsedByQuest(true);
            party.IgnoreByOtherPartiesTill(CampaignTime.Never);
            party.ShouldJoinPlayerBattles = true;
            party.Ai.SetDoNotMakeNewDecisions(true);
            party.Ai.SetInitiative(0f, 0f, CampaignTime.HoursInDay * 1000f);
        }

        // The clan rides to a place and waits there.
        public static void Gather(Clan clan, Settlement place)
        {
            foreach (MobileParty party in Parties(clan).Where(p => p.MapEvent == null))
            {
                Command(party);
                LeaveCamp(party);
                if (party.DefaultBehavior != AiBehavior.GoToPoint)
                    party.SetMoveGoToPoint(NavigationHelper.FindReachablePointAroundPosition(place.GatePosition, MobileParty.NavigationType.Default, 2f, 0.5f, false), MobileParty.NavigationType.Default);
            }
        }

        // The clan joins the siege the player is laying.
        public static void Encamp(Clan clan)
        {
            BesiegerCamp camp = MobileParty.MainParty.BesiegerCamp;
            Settlement town = MobileParty.MainParty.BesiegedSettlement;
            if (camp == null || town == null)
                return;
            foreach (MobileParty party in Parties(clan).Where(p => p.MapEvent == null && p.BesiegerCamp != camp))
            {
                Command(party);
                if (party.CurrentSettlement != null)
                    LeaveSettlementAction.ApplyForParty(party);
                party.SetMoveBesiegeSettlement(town, MobileParty.NavigationType.Default);
                party.BesiegerCamp = camp;
            }
        }

        public static bool IsEncamped(Clan clan)
        {
            return Parties(clan).Any(p => p.BesiegerCamp != null && p.MapEvent == null);
        }

        private static void LeaveCamp(MobileParty party)
        {
            if (party.BesiegerCamp != null)
                party.BesiegerCamp = null;
        }

        // The clan rides with the player.
        public static void Follow(Clan clan)
        {
            foreach (MobileParty party in Parties(clan).Where(p => p.MapEvent == null))
            {
                Command(party);
                LeaveCamp(party);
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
                if (party.MapEvent != null)
                    continue;
                LeaveCamp(party);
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
            Patch(harmony, AccessTools.Method(typeof(DefaultEncounterModel), "GetLeaderOfEventInternal"), null, nameof(LetPlayerLead));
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

        // In a battle or a siege they fight together, the player is in command.
        private static void LetPlayerLead(IEnumerable<PartyBase> __0, ref Hero __result)
        {
            if (StormClan.IsIt(__result?.Clan) && __0.Contains(PartyBase.MainParty))
                __result = Hero.MainHero;
        }

        // They cannot be talked into a kingdom the usual way. Their leader is asked directly.
        private static void RefuseBargain(Hero hero, ref bool __result)
        {
            if (__result && StormClan.IsIt(hero?.Clan))
                __result = false;
        }
    }
}
