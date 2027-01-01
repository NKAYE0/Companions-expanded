using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Xml;
using TaleWorlds.CampaignSystem;
using TaleWorlds.Core;
using TaleWorlds.ModuleManager;
using TaleWorlds.ObjectSystem;

namespace CompanionsExpanded
{
    // Settings for one companion, read from companion_loadouts.xml.
    internal class CompanionLoadout
    {
        public string Id;
        public int Price;
        // The level the player needs before this companion appears. 0 for everyone else.
        public int MinLevel;
        public string RotCulture;
        public string PartnerId;
        public bool IsEnabled;
        public bool JoinsWithPartner;
        // Only set for hair the game has no color for.
        public uint? HairColor;
        public readonly Dictionary<EquipmentIndex, string> RotBattle = new Dictionary<EquipmentIndex, string>();
        public readonly Dictionary<EquipmentIndex, string> RotCivilian = new Dictionary<EquipmentIndex, string>();

        // True while the player is not strong enough for this companion.
        public bool IsHeldBack => ModSettings.LimitStrongCompanions && Hero.MainHero.Level < MinLevel;

        public CharacterObject Template => MBObjectManager.Instance.GetObject<CharacterObject>(Id);
    }

    internal static class CompanionLoadouts
    {
        private const string ModuleId = "CompanionsExpanded";
        private const string OwnItemPrefix = "ce_";
        private const string EmptySlot = "none";

        private static readonly Dictionary<string, CompanionLoadout> ById = new Dictionary<string, CompanionLoadout>();

        public static bool IsRotActive { get; private set; }

        public static bool IsWarSailsActive { get; private set; }

        public static IEnumerable<CompanionLoadout> All => ById.Values;

        // Reads the settings file.
        public static void Load()
        {
            ById.Clear();
            IsRotActive = ModuleHelper.IsModuleActive("ROT-Content");
            IsWarSailsActive = ModuleHelper.IsModuleActive("NavalDLC");
            try
            {
                XmlDocument document = new XmlDocument();
                document.Load(Path.Combine(ModuleHelper.GetModuleFullPath(ModuleId), "ModuleData", "companion_loadouts.xml"));
                foreach (XmlElement node in document.SelectNodes("/CompanionLoadouts/Companion"))
                {
                    CompanionLoadout loadout = new CompanionLoadout
                    {
                        Id = node.GetAttribute("id"),
                        Price = int.Parse(node.GetAttribute("price")),
                        RotCulture = node.GetAttribute("rot_culture"),
                        PartnerId = node.GetAttribute("partner"),
                        IsEnabled = node.GetAttribute("enabled") != "false" && (IsRotActive || node.GetAttribute("rot_only") != "true")
                            && (IsWarSailsActive || node.GetAttribute("war_sails_only") != "true"),
                        JoinsWithPartner = node.GetAttribute("joins_with_partner") == "true",
                        HairColor = ReadColor(node.GetAttribute("hair_color"))
                    };
                    int.TryParse(node.GetAttribute("min_level"), out loadout.MinLevel);
                    // Realm of Thrones companions cost far more, so prices are raised to match.
                    if (IsRotActive && int.TryParse(node.GetAttribute("rot_price"), out int rotPrice))
                        loadout.Price = rotPrice;
                    ReadSlots(node, "Battle", loadout.RotBattle);
                    ReadSlots(node, "Civilian", loadout.RotCivilian);
                    ById[loadout.Id] = loadout;
                }
            }
            catch (Exception e)
            {
                SubModule.Log("could not read companion_loadouts.xml: " + e);
            }
        }

        // Reads a color written as #RRGGBB.
        private static uint? ReadColor(string text)
        {
            return text.Length == 7 && uint.TryParse(text.Substring(1), NumberStyles.HexNumber, CultureInfo.InvariantCulture, out uint color) ? 0xFF000000 | color : (uint?)null;
        }

        private static void ReadSlots(XmlElement node, string name, Dictionary<EquipmentIndex, string> target)
        {
            foreach (XmlElement slot in node.SelectNodes(name))
            {
                string slotName = slot.GetAttribute("slot").Replace("Item", "Weapon");
                if (Enum.TryParse(slotName, out EquipmentIndex index))
                    target[index] = slot.GetAttribute("item");
            }
        }

        // Gives the companion's home culture, which can differ with Realm of Thrones.
        public static CultureObject GetCulture(CompanionLoadout loadout)
        {
            CultureObject culture = null;
            if (IsRotActive && !string.IsNullOrEmpty(loadout.RotCulture))
                culture = MBObjectManager.Instance.GetObject<CultureObject>(loadout.RotCulture);
            return culture ?? loadout.Template.Culture;
        }

        // Finds the settings for a hero, or null if the hero is not from this mod.
        public static CompanionLoadout Find(Hero hero)
        {
            string id = hero?.Template?.StringId;
            return id != null && ById.TryGetValue(id, out CompanionLoadout loadout) ? loadout : null;
        }

        // Finds the living hero made from a companion entry.
        public static Hero FindHero(string companionId)
        {
            if (string.IsNullOrEmpty(companionId))
                return null;
            foreach (Hero hero in Hero.AllAliveHeroes)
            {
                if (hero.Template?.StringId == companionId)
                    return hero;
            }
            return null;
        }

        // Finds a partner who can still be hired together with this hero.
        public static Hero FindHireablePartner(Hero hero)
        {
            Hero partner = FindHero(Find(hero)?.PartnerId);
            return partner != null && IsHireable(partner) ? partner : null;
        }

        // True when hiring this hero also brings a partner.
        public static bool HasPartnerToHire(Hero hero)
        {
            return FindHireablePartner(hero) != null || IsPartnerWaiting(hero);
        }

        // True when the partner stays out of sight until this hero is hired.
        private static bool IsPartnerWaiting(Hero hero)
        {
            string partnerId = Find(hero)?.PartnerId;
            return IsHireable(hero) && !string.IsNullOrEmpty(partnerId) && ById.TryGetValue(partnerId, out CompanionLoadout partner)
                && CompanionSpawnBehavior.Current?.IsWaitingToJoin(partner) == true;
        }

        // A pair needs two free companion slots.
        public static bool LacksRoomForPair(Hero hero)
        {
            return hero != null && Clan.PlayerClan.Companions.Count + 2 > Clan.PlayerClan.CompanionLimit && HasPartnerToHire(hero);
        }

        // Finds a partner who currently serves the player.
        public static Hero FindPartnerInPlayerClan(Hero hero)
        {
            Hero partner = FindHero(Find(hero)?.PartnerId);
            return partner != null && partner.CompanionOf == Clan.PlayerClan ? partner : null;
        }

        public static bool IsHireable(Hero hero)
        {
            return hero.IsActive && hero.IsWanderer && hero.CompanionOf == null && hero.PartyBelongedTo == null && !hero.IsPrisoner;
        }

        // Swaps in Realm of Thrones gear where it exists and lowers the resale value of ordinary gear.
        public static void PrepareEquipment()
        {
            ItemModifier wellUsed = MBObjectManager.Instance.GetObject<ItemModifier>("ce_well_used");
            foreach (CompanionLoadout loadout in All)
            {
                CharacterObject template = loadout.Template;
                if (template == null)
                    continue;
                PrepareSet(template.FirstBattleEquipment, loadout.RotBattle, wellUsed);
                PrepareSet(template.FirstCivilianEquipment, loadout.RotCivilian, wellUsed);
            }
        }

        private static void PrepareSet(Equipment equipment, Dictionary<EquipmentIndex, string> rotItems, ItemModifier wellUsed)
        {
            if (equipment == null)
                return;

            for (EquipmentIndex index = EquipmentIndex.WeaponItemBeginSlot; index < EquipmentIndex.NumEquipmentSetSlots; index++)
            {
                ItemObject item = equipment[index].Item;
                string rotItemId = null;
                if (IsRotActive && rotItems.TryGetValue(index, out rotItemId) && rotItemId == EmptySlot)
                {
                    equipment[index] = EquipmentElement.Invalid;
                    continue;
                }
                if (rotItemId != null)
                    item = MBObjectManager.Instance.GetObject<ItemObject>(rotItemId) ?? item;
                if (item == null)
                    continue;

                bool isOwnItem = item.StringId.StartsWith(OwnItemPrefix, StringComparison.Ordinal);
                equipment[index] = new EquipmentElement(item, isOwnItem ? null : wellUsed);
            }
        }
    }
}
