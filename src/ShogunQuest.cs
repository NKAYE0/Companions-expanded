using System.Collections.Generic;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.MapEvents;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.MountAndBlade;
using TaleWorlds.ObjectSystem;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // Takeshi's quest: prove yourself in close combat, then face the shogun who exiled him.
    public class ShogunQuest : CampQuest
    {
        private const int KillsNeeded = 300;
        private const int Respect = 30;

        [SaveableField(1)]
        private int _kills;

        public ShogunQuest(Hero takeshi, Settlement camp) : base("ce_shogun", takeshi, camp, 0)
        {
        }

        public override string Key => CampHunt.Takeshi;

        public override string TextGroup => "ce_exile";

        protected override int TrustGoal => KillsNeeded;

        protected override int Trust => _kills;

        public void CountKill()
        {
            if (IsProving && _kills < KillsNeeded)
                _kills++;
        }

        public override void EarnTrust()
        {
            _kills = KillsNeeded;
        }

        public override void BeginSearch()
        {
            base.BeginSearch();
            ChangeRelationAction.ApplyPlayerRelation(QuestGiver, Respect);
        }

        // The player wins everything the shogun wore.
        protected override void GiveReward()
        {
            foreach (string id in Shogun.Gear.Values)
                GiveItem(id);
        }
    }

    // What the samurai and their lords wear and carry. These items only exist with Realm of Thrones.
    internal static class Shogun
    {
        // A golden dragon in a black and gold ring, on red.
        public const string Banner = "11.142.142.1528.1528.764.764.1.0.0.503.116.116.700.700.764.764.0.0.0.500.171.116.690.690.764.764.0.0.0.154.171.116.520.520.764.764.0.0.0";

        // A white moon around a blossom, on dark blue.
        public const string MoonBanner = "11.205.205.1528.1528.764.764.1.0.0.500.35.116.690.690.764.764.0.0.0.428.35.116.520.520.764.764.0.0.90.220.75.116.230.230.800.764.0.0.0";

        private const string Culture = "yiti";

        public static readonly Dictionary<EquipmentIndex, string> Gear = Samurai("samurai_helmet3", "samurai_shoulders", "ce_red_death_rot");

        private static readonly Dictionary<string, Dictionary<EquipmentIndex, string>> Troops = new Dictionary<string, Dictionary<EquipmentIndex, string>>
        {
            { "ce_shogun", Gear },
            { "ce_samurai", Samurai("samurai_helmet", "samurai_shoulders2", "katana") },
            { "ce_samurai_archer", Samurai("samurai_helmet", "samurai_shoulders2", "katana", "steppe_war_bow", "steppe_arrows", "steppe_arrows") },
            { "ce_samurai_master", Samurai("samurai_helmet2", "samurai_shoulders", "katana") },
            { "ce_samurai_rider", Mounted(Samurai("samurai_helmet2", "samurai_shoulders2", "steppe_war_bow", "steppe_arrows", "steppe_arrows", "katana")) },
            { "ce_moon_lord", Samurai("samurai_helmet3", "samurai_shoulders2", "ce_moon_tide_rot") }
        };

        private static Dictionary<EquipmentIndex, string> Samurai(string helmet, string shoulders, params string[] weapons)
        {
            Dictionary<EquipmentIndex, string> gear = new Dictionary<EquipmentIndex, string>
            {
                { EquipmentIndex.Head, helmet },
                { EquipmentIndex.Body, "samurai_armor" },
                { EquipmentIndex.Cape, shoulders },
                { EquipmentIndex.Gloves, "samurai_gloves" },
                { EquipmentIndex.Leg, "samurai_shoes" }
            };
            for (int i = 0; i < weapons.Length; i++)
                gear[EquipmentIndex.Weapon0 + i] = weapons[i];
            return gear;
        }

        private static Dictionary<EquipmentIndex, string> Mounted(Dictionary<EquipmentIndex, string> gear)
        {
            gear[EquipmentIndex.Horse] = "t3_khuzait_horse";
            gear[EquipmentIndex.HorseHarness] = "volantene_horse_armor";
            return gear;
        }

        public static void Dress()
        {
            if (!CompanionLoadouts.IsRotActive)
                return;
            CultureObject culture = MBObjectManager.Instance.GetObject<CultureObject>(Culture);
            foreach (KeyValuePair<string, Dictionary<EquipmentIndex, string>> troop in Troops)
            {
                QuestTroops.Equip(troop.Key, null, troop.Value);
                CharacterObject samurai = MBObjectManager.Instance.GetObject<CharacterObject>(troop.Key);
                if (culture != null && samurai != null)
                    ((BasicCharacterObject)samurai).Culture = culture;
            }
        }
    }

    // Counts the enemies the player beats up close while Takeshi is watching.
    internal class MeleeKillCounter : MissionLogic
    {
        public static void AddTo(Mission mission)
        {
            if (CompanionQuest.Running<ShogunQuest>()?.IsProving == true)
                mission.AddMissionBehavior(new MeleeKillCounter());
        }

        public override void OnAgentRemoved(Agent affectedAgent, Agent affectorAgent, AgentState agentState, KillingBlow blow)
        {
            if (!IsPlayerKill(affectedAgent, affectorAgent, agentState, blow))
                return;
            ShogunQuest quest = CompanionQuest.Running<ShogunQuest>();
            if (quest != null && QuestDialogue.IsHere(quest.QuestGiver, "ce_takeshi"))
                quest.CountKill();
        }

        // True when the player has beaten an enemy up close. Practice fights and tournaments are not battles, so they do not count.
        public static bool IsPlayerKill(Agent affectedAgent, Agent affectorAgent, AgentState agentState, KillingBlow blow)
        {
            return IsPlayerWin(affectedAgent, affectorAgent, agentState) && IsMelee(blow);
        }

        // The same, with any weapon.
        public static bool IsPlayerWin(Agent affectedAgent, Agent affectorAgent, AgentState agentState)
        {
            return MapEvent.PlayerMapEvent != null && affectedAgent != null && affectedAgent.IsHuman && affectorAgent?.Character == CharacterObject.PlayerCharacter
                && (agentState == AgentState.Killed || agentState == AgentState.Unconscious) && affectedAgent.IsEnemyOf(affectorAgent);
        }

        // One-handed, two-handed and polearm weapons, as long as they were not thrown.
        private static bool IsMelee(KillingBlow blow)
        {
            return !blow.IsMissile && blow.WeaponClass >= (int)WeaponClass.Dagger && blow.WeaponClass <= (int)WeaponClass.LowGripPolearm;
        }
    }
}
