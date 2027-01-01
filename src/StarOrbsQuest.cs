using System.Collections.Generic;
using System.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Roster;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Localization;
using TaleWorlds.ObjectSystem;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // Bulma's first quest: find six starred orbs in hideouts, take the last from a warlord, then make a wish.
    public class StarOrbsQuest : CompanionQuest
    {
        public const int GoldWish = 1000000;

        // The chance in a hundred that a cleared hideout holds an orb.
        private const int FindChance = 30;

        // After this many empty hideouts in a row, the next one always holds an orb.
        private const int MostEmpty = 3;

        private static readonly string[] OrbIds = { "ce_star_orb_1", "ce_star_orb_2", "ce_star_orb_3", "ce_star_orb", "ce_star_orb_5", "ce_star_orb_6", "ce_star_orb_7" };

        // One bit for each orb that has been found.
        [SaveableField(1)]
        private int _found;

        // Empty hideouts since the last orb.
        [SaveableField(2)]
        private int _empty;

        // The warlord's convoy, which carries the last orb.
        [SaveableField(3)]
        private MobileParty _convoy;

        // True once Bulma has told the player about the warlord.
        [SaveableField(4)]
        private bool _knowsWarlord;

        public StarOrbsQuest(Hero bulma) : base(Dated("ce_starred_orbs"), bulma, 0)
        {
        }

        public override string TextGroup => "ce_orb";

        private static ItemRoster Bags => PartyBase.MainParty.ItemRoster;

        public static int Total => OrbIds.Length;

        public int FoundCount => Enumerable.Range(0, Total).Count(IsFound);

        public bool HasFoundAll => FoundCount == Total;

        // The town or castle the warlord rides around, or null if this map has none.
        internal static Settlement Home => QuestCamps.FindPlace("orb");

        // The last orb is not in a hideout. Without a place for the warlord it is found like the others.
        private bool IsOneLeft => FoundCount == Total - 1 && Home != null;

        // True when Bulma has found out where the last orb is.
        public bool HasNews => IsOneLeft && !_knowsWarlord;

        public bool IsHuntingWarlord => IsOneLeft && _knowsWarlord;

        public MobileParty Convoy => _convoy;

        // True when the player is carrying the full set.
        public bool HasAll => Enumerable.Range(0, Total).All(IsCarried);

        private bool IsFound(int orb)
        {
            return (_found & 1 << orb) != 0;
        }

        private static ItemObject Orb(int orb)
        {
            return MBObjectManager.Instance.GetObject<ItemObject>(OrbIds[orb]);
        }

        private static bool IsCarried(int orb)
        {
            ItemObject item = Orb(orb);
            return item != null && Bags.GetItemNumber(item) > 0;
        }

        public void Begin()
        {
            StartQuest();
            // Orbs the player already carries count.
            foreach (int orb in Enumerable.Range(0, Total).Where(IsCarried))
                _found |= 1 << orb;
            AddQuietCount(Text("log_start"), Text("task"), FoundCount, Total);
            if (HasFoundAll)
                AddQuietLog(Text("log_all"));
        }

        // Looks for an orb in a cleared hideout. Gives the orb found, or null.
        public ItemObject Search()
        {
            if (IsOneLeft)
                return null;
            if (_empty < MostEmpty && MBRandom.RandomInt(100) >= FindChance)
            {
                _empty++;
                return null;
            }
            _empty = 0;
            return FindOne();
        }

        // Each orb is found once. An orb that was lost can only turn up again after the whole set has been found.
        private ItemObject FindOne()
        {
            List<int> hidden = Enumerable.Range(0, Total).Where(o => HasFoundAll ? !IsCarried(o) : !IsFound(o)).ToList();
            if (hidden.Count == 0)
                return null;
            int orb = hidden[MBRandom.RandomInt(hidden.Count)];
            ItemObject item = Orb(orb);
            if (item == null)
            {
                SubModule.Log("orb not found: " + OrbIds[orb]);
                return null;
            }

            bool isNew = !IsFound(orb);
            _found |= 1 << orb;
            Bags.AddToCounts(item, 1);
            JournalLog progress = JournalEntries.FirstOrDefault(e => e.Range == Total);
            if (isNew && progress != null)
                UpdateQuestTaskStage(progress, FoundCount);
            if (isNew && HasFoundAll)
                AddLog(Text("log_all"));
            return item;
        }

        // Puts the warlord on the map once Bulma has told the player about him.
        public void HuntWarlord()
        {
            if (!HasNews)
                return;
            _knowsWarlord = true;
            AddLog(Text("log_convoy").SetTextVariable("PLACE", DescribeHome()));
            Muster();
        }

        // Brings the convoy back to full strength.
        public void Muster()
        {
            if (_convoy != null && _convoy.IsActive)
            {
                QuestArmy.Convoy.Fill(_convoy);
                return;
            }
            if (_convoy != null)
                RemoveTrackedObject(_convoy);
            _convoy = QuestArmy.Convoy.Create(Home, Home.GatePosition);
            AddTrackedObject(_convoy);
        }

        // Gives the orb the warlord was carrying, or null.
        public ItemObject BeatWarlord()
        {
            if (!IsHuntingWarlord)
                return null;
            RemoveTrackedObject(_convoy);
            return FindOne();
        }

        // Clears the map of whatever is left of the convoy.
        public void SendConvoyAway()
        {
            if (_convoy == null)
                return;
            QuestArmy.Disband(_convoy);
            QuestArmy.Convoy.ReleaseLeader();
            _convoy = null;
        }

        // Names the town the warlord is at, or the castle and the town nearest to it.
        public static TextObject DescribeHome()
        {
            Settlement home = Home;
            if (home == null)
                return TextObject.GetEmpty();
            if (home.IsTown)
                return home.Name;
            Town nearest = Town.AllTowns.OrderBy(t => t.Settlement.GetPosition2D.DistanceSquared(home.GetPosition2D)).First();
            return QuestText.Find("ce_orb", "place_near").SetTextVariable("HOME", home.Name).SetTextVariable("TOWN", nearest.Name);
        }

        // Hands over the orbs from the hideouts, or the last one too if only that is missing. Used by the cheat menu.
        public void FindTheRest()
        {
            if (FoundCount < Total - 1 && Home != null)
            {
                while (!IsOneLeft && FindOne() != null)
                {
                }
                return;
            }
            if (_convoy != null)
                RemoveTrackedObject(_convoy);
            while (!HasAll && FindOne() != null)
            {
            }
        }

        public void WishForGold()
        {
            Finish("log_gold");
            GiveGoldAction.ApplyBetweenCharacters(null, Hero.MainHero, GoldWish);
        }

        public void WishForWeapon()
        {
            TextObject weapon = Shenron.Weapon.GetModifiedItemName();
            Finish("log_weapon");
            Shenron.Bless();
            MBInformationManager.AddQuickInformation(Text("blessed").SetTextVariable("WEAPON", weapon), 0, QuestGiver.CharacterObject);
        }

        // Ends the quest before paying out, so the wish can only be made once.
        private void Finish(string log)
        {
            TakeOrbs();
            AddQuietLog(Text(log));
            CompleteQuestWithSuccess();
            ChangeRelationAction.ApplyPlayerRelation(QuestGiver, 20);
        }

        // Takes one of each orb from the player.
        private static void TakeOrbs()
        {
            for (int orb = 0; orb < Total; orb++)
            {
                if (IsCarried(orb))
                    Bags.AddToCounts(Orb(orb), -1);
            }
        }

        // Takes every orb away so the hunt starts from nothing. Used by the cheat menu.
        public static void LoseOrbs()
        {
            while (Enumerable.Range(0, Total).Any(IsCarried))
                TakeOrbs();
        }

        public void LoseCompanion()
        {
            CompleteQuestWithFail(Text("log_lost"));
            SendConvoyAway();
        }
    }

    // Makes the weapon in the player's first slot legendary.
    internal static class Shenron
    {
        // Every version of the blessing has an id that starts with this.
        public const string Prefix = "ce_shenron_";

        public static EquipmentElement Weapon => Hero.MainHero.BattleEquipment[EquipmentIndex.Weapon0];

        // Why the weapon cannot be improved, or null if it can.
        public static string Problem()
        {
            if (Blessing(Weapon.Item) == null)
                return "no_weapon";
            return Weapon.ItemModifier?.StringId.StartsWith(Prefix) == true ? "already_blessed" : null;
        }

        // Moves the weapon to the player's bags with its new power.
        public static void Bless()
        {
            ItemObject item = Weapon.Item;
            ItemModifier blessing = Blessing(item);
            if (blessing == null)
            {
                SubModule.Log("no weapon to bless");
                return;
            }
            Hero.MainHero.BattleEquipment[EquipmentIndex.Weapon0] = EquipmentElement.Invalid;
            PartyBase.MainParty.ItemRoster.AddToCounts(new EquipmentElement(item, blessing), 1);
        }

        // Each kind of weapon gets the same bonus as the base game's legendary one, so a legendary weapon keeps its stats.
        public static ItemModifier Blessing(ItemObject item)
        {
            string kind = Kind(item?.PrimaryWeapon?.WeaponClass ?? WeaponClass.Undefined);
            return kind == null ? null : MBObjectManager.Instance.GetObject<ItemModifier>(Prefix + kind);
        }

        private static string Kind(WeaponClass weapon)
        {
            switch (weapon)
            {
                case WeaponClass.Dagger:
                case WeaponClass.OneHandedSword:
                case WeaponClass.TwoHandedSword:
                case WeaponClass.OneHandedAxe:
                case WeaponClass.TwoHandedAxe:
                case WeaponClass.Mace:
                case WeaponClass.Pick:
                case WeaponClass.TwoHandedMace:
                case WeaponClass.OneHandedPolearm:
                case WeaponClass.TwoHandedPolearm:
                case WeaponClass.LowGripPolearm:
                    return "melee";
                case WeaponClass.Bow:
                    return "bow";
                case WeaponClass.Crossbow:
                    return "crossbow";
                case WeaponClass.Sling:
                    return "sling";
                case WeaponClass.Arrow:
                    return "arrows";
                case WeaponClass.Bolt:
                    return "bolts";
                case WeaponClass.SlingStone:
                    return "sling_stones";
                case WeaponClass.ThrowingAxe:
                    return "throwing_axe";
                case WeaponClass.ThrowingKnife:
                    return "throwing_knife";
                case WeaponClass.Javelin:
                    return "javelin";
                case WeaponClass.SmallShield:
                case WeaponClass.LargeShield:
                    return "shield";
                default:
                    return null;
            }
        }
    }
}
