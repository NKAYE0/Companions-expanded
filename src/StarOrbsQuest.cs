using System.Collections.Generic;
using System.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Roster;
using TaleWorlds.Core;
using TaleWorlds.Localization;
using TaleWorlds.ObjectSystem;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // Bulma's first quest: find the seven starred orbs in hideouts, then make a wish.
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

        public StarOrbsQuest(Hero bulma) : base("ce_starred_orbs_" + (int)CampaignTime.Now.ToHours, bulma, 0)
        {
        }

        public override string TextGroup => "ce_orb";

        private static ItemRoster Bags => PartyBase.MainParty.ItemRoster;

        public static int Total => OrbIds.Length;

        public int FoundCount => Enumerable.Range(0, Total).Count(IsFound);

        public bool HasFoundAll => FoundCount == Total;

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
            AddDiscreteLog(Text("log_start"), Text("task"), FoundCount, Total);
            if (HasFoundAll)
                AddLog(Text("log_all"));
        }

        // Looks for an orb in a cleared hideout. Gives the orb found, or null.
        public ItemObject Search()
        {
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

        // Hands over every missing orb. Used by the cheat menu.
        public void FindTheRest()
        {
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
            for (int orb = 0; orb < Total; orb++)
            {
                if (IsCarried(orb))
                    Bags.AddToCounts(Orb(orb), -1);
            }
            AddLog(Text(log));
            CompleteQuestWithSuccess();
            ChangeRelationAction.ApplyPlayerRelation(QuestGiver, 20);
        }

        public void LoseCompanion()
        {
            CompleteQuestWithFail(Text("log_lost"));
        }
    }

    // Makes the weapon in the player's first slot legendary.
    internal static class Shenron
    {
        public static EquipmentElement Weapon => Hero.MainHero.BattleEquipment[EquipmentIndex.Weapon0];

        // Why the weapon cannot be improved, or null if it can.
        public static string Problem()
        {
            if (Blessing(Weapon.Item) == null)
                return "no_weapon";
            return Weapon.ItemModifier?.ItemQuality == ItemQuality.Legendary ? "already_legendary" : null;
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

        // Each kind of weapon gets the same bonus as the base game's legendary one.
        public static ItemModifier Blessing(ItemObject item)
        {
            string kind = Kind(item?.PrimaryWeapon?.WeaponClass ?? WeaponClass.Undefined);
            return kind == null ? null : MBObjectManager.Instance.GetObject<ItemModifier>("ce_shenron_" + kind);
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
