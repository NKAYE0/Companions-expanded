using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using HarmonyLib;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.AgentOrigins;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Roster;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Library;
using TaleWorlds.MountAndBlade;

namespace CompanionsExpanded
{
    // Flokmar's last quest: beat the giant who carries Mjolnir, and the men who guard him.
    public class ThunderQuest : CampQuest
    {
        private const string RagnarsAxe = "ce_ragnar_axe";

        public ThunderQuest(Hero flokmar, Settlement camp) : base("ce_thunder", flokmar, camp, 0)
        {
        }

        public override string Key => CampHunt.Thunder;

        public override string TextGroup => "ce_thunder";

        // The seeress marks the camp on the map.
        public override bool IsPlaceKnown => true;

        // The hammer is only given once, and nobody else gets the axe made for Ragnar.
        public override void AddLoot(ItemRoster loot)
        {
            foreach (ItemRosterElement item in loot.Where(i => IsSpecial(i.EquipmentElement.Item)).ToList())
                loot.AddToCounts(item.EquipmentElement, -item.Amount);
        }

        private static bool IsSpecial(ItemObject item)
        {
            return item != null && (item.StringId == RagnarsAxe || item.StringId == Thunder.Hammer);
        }

        protected override void GiveReward()
        {
            GiveItem(CompanionLoadouts.IsRotActive ? Thunder.Hammer + "_rot" : Thunder.Hammer);
        }
    }

    // The giant and his warriors: what they wear and the banner they fight under.
    internal static class Thunder
    {
        public const string Giant = "ce_thunder_giant";
        public const string Reaver = "ce_thunder_reaver";
        public const string ShieldBearer = "ce_thunder_shieldbearer";
        public const string Thrower = "ce_thunder_thrower";
        public const string Guard = "ce_thunder_guard";
        public const string Hammer = "ce_mjolnir";

        // A hammer between two bolts of lightning, in a ring of gold.
        public const string Banner = "11.233.233.1528.1528.764.764.1.0.0.500.171.116.700.700.764.764.0.0.0.524.115.116.250.400.612.690.1.0.0.524.115.116.250.400.916.690.1.1.0.505.109.116.84.360.764.665.1.0.0.505.171.116.92.16.764.600.0.0.0.505.171.116.92.16.764.660.0.0.0.505.171.116.92.16.764.720.0.0.0.503.109.116.110.110.764.480.1.0.0.505.116.116.300.110.764.868.0.0.0.438.109.116.560.780.764.880.1.0.0";

        // All of this gear comes with War Sails.
        public static void Dress()
        {
            if (!CompanionLoadouts.IsWarSailsActive)
                return;
            QuestTroops.Equip(Reaver, null, new Dictionary<EquipmentIndex, string>
            {
                { EquipmentIndex.Weapon1, "nord_throwing_axe_1_t5" },
                { EquipmentIndex.Head, "berserker_helmet_reinforced" },
                { EquipmentIndex.Cape, "berserker_cloak" },
                { EquipmentIndex.Body, "northman_raider_armor" },
                { EquipmentIndex.Gloves, "northman_wrist_armor" },
                { EquipmentIndex.Leg, "northman_raider_boot" }
            });
            QuestTroops.Equip(ShieldBearer, null, new Dictionary<EquipmentIndex, string>
            {
                { EquipmentIndex.Weapon0, "nord_battle_axe_1_t5" },
                { EquipmentIndex.Weapon1, "nord_shield_tier_6_a" },
                { EquipmentIndex.Weapon2, "nord_throwing_axe_1_t5" },
                { EquipmentIndex.Head, "nord_helmet_a" },
                { EquipmentIndex.Cape, "northman_raider_shoulder" },
                { EquipmentIndex.Body, "nord_king_armor_d" },
                { EquipmentIndex.Gloves, "mail_mitten_d" },
                { EquipmentIndex.Leg, "northman_raider_boot" }
            });
            QuestTroops.Equip(Thrower, null, new Dictionary<EquipmentIndex, string>
            {
                { EquipmentIndex.Weapon0, "nord_throwing_axe_1_t5" },
                { EquipmentIndex.Weapon1, "nord_throwing_axe_1_t5" },
                { EquipmentIndex.Weapon2, "nord_battle_axe_2_t5" },
                { EquipmentIndex.Weapon3, "nord_shield_tier_6_b" },
                { EquipmentIndex.Head, "wolfhead_ulfhedinn" },
                { EquipmentIndex.Cape, "wolf_shoulder_ulfhedinn" },
                { EquipmentIndex.Body, "nord_chainmail_armor" },
                { EquipmentIndex.Gloves, "northman_wrist_armor" },
                { EquipmentIndex.Leg, "northman_raider_boot" }
            });
            QuestTroops.Equip(Guard, null, new Dictionary<EquipmentIndex, string>
            {
                { EquipmentIndex.Weapon1, "nord_throwing_axe_1_t5" },
                { EquipmentIndex.Head, "nord_helmet_c" },
                { EquipmentIndex.Cape, "northman_raider_cape" },
                { EquipmentIndex.Body, "nord_king_armor_b" },
                { EquipmentIndex.Gloves, "hybrid_armor_gloves_b" },
                { EquipmentIndex.Leg, "hybrid_armor_boots_b" }
            });
        }
    }

    // Puts a crew's own banner on the shields its fighters carry.
    internal static class CrewBannerPatch
    {
        public static void Apply(Harmony harmony)
        {
            MethodInfo banner = AccessTools.PropertyGetter(typeof(PartyGroupAgentOrigin), nameof(PartyGroupAgentOrigin.Banner));
            if (banner == null)
                SubModule.Log("crew banner patch target not found");
            else
                harmony.Patch(banner, postfix: new HarmonyMethod(typeof(CrewBannerPatch), nameof(UseOwnBanner)));
        }

        private static void UseOwnBanner(PartyGroupAgentOrigin __instance, ref Banner __result)
        {
            PartyBase party = __instance.Party;
            if (party?.CustomBanner != null && (CampCrew.IsAnyCrew(party.MobileParty) || QuestArmy.FindOwnPeople(party.MobileParty) != null))
                __result = party.CustomBanner;
        }
    }

    // Makes the giant as strong as he looks.
    internal class ThunderCamp : MissionLogic
    {
        private const float GiantHealth = 350f;

        public static void AddTo(Mission mission)
        {
            if (CampQuestBehavior.CurrentHunt?.Key == CampHunt.Thunder)
                mission.AddMissionBehavior(new ThunderCamp());
        }

        public override void OnAgentBuild(Agent agent, Banner banner)
        {
            if (agent.Character?.StringId != Thunder.Giant)
                return;
            agent.BaseHealthLimit = GiantHealth;
            agent.HealthLimit = GiantHealth;
            agent.Health = GiantHealth;
        }
    }
}
