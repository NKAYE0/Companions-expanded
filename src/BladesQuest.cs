using System.Collections.Generic;
using System.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.MapEvents;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Roster;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.MountAndBlade;
using TaleWorlds.ObjectSystem;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // The Ashen Ghost's quest: earn his respect in battle, then win back the blades he threw away beyond the Wall.
    public class BladesQuest : CampQuest
    {
        private const int BattlesNeeded = 30;
        private const int Respect = 30;

        private static readonly string[] Blades = { "ce_chaos_blade_left", "ce_chaos_blade_right" };

        [SaveableField(1)]
        private int _battles;

        [SaveableField(2)]
        private bool _isRespected;

        [SaveableField(3)]
        private bool _isLooted;

        // A siege can have more than one fight, but it is still one battle.
        private MapEvent _lastBattle;

        public BladesQuest(Hero ghost, Settlement camp) : base("ce_ashen_blades", ghost, camp, 0)
        {
        }

        public override string Key => CampHunt.Ghost;

        public override string TextGroup => "ce_blades";

        public override bool IsPlaceKnown => true;

        protected override int TrustGoal => BattlesNeeded;

        protected override int Trust => _battles;

        public void CountBattle(MapEvent battle)
        {
            if (!IsProving || _battles >= BattlesNeeded || battle == _lastBattle)
                return;
            _lastBattle = battle;
            _battles++;
        }

        public override void EarnTrust()
        {
            _battles = BattlesNeeded;
        }

        // Rewards the player once for the thirty battles.
        public override void ShowTrust()
        {
            base.ShowTrust();
            if (!HasProven || _isRespected)
                return;
            _isRespected = true;
            AddQuietLog(Text("log_proven"));
            ChangeRelationAction.ApplyPlayerRelation(QuestGiver, Respect);
            MBInformationManager.AddQuickInformation(Text("respected"), 0, QuestGiver.CharacterObject);
        }

        // Puts the blades among the spoils of the fight.
        public override void AddLoot(ItemRoster loot)
        {
            if (_isLooted)
                return;
            _isLooted = true;
            foreach (string id in Blades)
            {
                ItemObject blade = MBObjectManager.Instance.GetObject<ItemObject>(id);
                if (blade != null)
                    loot.AddToCounts(blade, 1);
            }
        }

        // Only hands over a blade that was left behind in the loot.
        protected override void GiveReward()
        {
            foreach (string id in Blades.Where(b => !IsHeld(b)))
                GiveItem(id);
        }

        private static bool IsHeld(string id)
        {
            return PartyBase.MainParty.ItemRoster.Any(i => i.EquipmentElement.Item?.StringId == id)
                || MobileParty.MainParty.MemberRoster.GetTroopRoster().Where(t => t.Character.IsHero).Any(t => IsWorn(t.Character.HeroObject.BattleEquipment, id));
        }

        private static bool IsWorn(Equipment gear, string id)
        {
            for (EquipmentIndex slot = EquipmentIndex.WeaponItemBeginSlot; slot < EquipmentIndex.NumAllWeaponSlots; slot++)
            {
                if (gear[slot].Item?.StringId == id)
                    return true;
            }
            return false;
        }
    }

    // Counts the battles the player fights in person with the Ashen Ghost in the party.
    internal class SharedBattleCounter : MissionLogic
    {
        public static void AddTo(Mission mission)
        {
            if (CompanionQuest.Running<BladesQuest>()?.IsProving == true)
                mission.AddMissionBehavior(new SharedBattleCounter());
        }

        protected override void OnEndMission()
        {
            // Tournaments and practice fights are not battles, and one that was left early was not fought to the end.
            MapEvent battle = MapEvent.PlayerMapEvent;
            BladesQuest quest = CompanionQuest.Running<BladesQuest>();
            if (battle != null && quest != null && Mission.MissionResult?.BattleResolved == true && QuestDialogue.IsHere(quest.QuestGiver, "ce_ashen_ghost"))
                quest.CountBattle(battle);
        }
    }

    // What the White Walkers look like and carry. All of it only exists with Realm of Thrones.
    internal static class WhiteWalkers
    {
        public const string Leader = "ce_white_walker_lord";
        public const string Walker = "ce_white_walker";
        public const string Rider = "ce_white_walker_rider";

        private const string Race = "whitewalker";
        public const string Culture = "whitewalker";

        // The banner of the Others.
        public static Banner FindBanner()
        {
            return Clan.All.FirstOrDefault(c => c.Culture?.StringId == Culture && c.Banner != null)?.Banner;
        }

        public static void Dress()
        {
            if (!CompanionLoadouts.IsRotActive)
                return;
            QuestTroops.Equip(Walker, Race, new Dictionary<EquipmentIndex, string>
            {
                { EquipmentIndex.Weapon0, "ice_sword2" },
                { EquipmentIndex.Weapon1, "ice_spear" },
                { EquipmentIndex.Body, "whitewalker_armor2" },
                { EquipmentIndex.Gloves, "whitewalker_bracers2" },
                { EquipmentIndex.Leg, "whitewalker_greaves" }
            });
            QuestTroops.Equip(Leader, Race, new Dictionary<EquipmentIndex, string>
            {
                { EquipmentIndex.Weapon0, "nightking_blade" },
                { EquipmentIndex.Weapon1, "ice_sword2" },
                { EquipmentIndex.Body, "whitewalker_armor" },
                { EquipmentIndex.Gloves, "nightking_bracers" },
                { EquipmentIndex.Leg, "nightking_boots" }
            });
            QuestTroops.Equip(Rider, Race, new Dictionary<EquipmentIndex, string>
            {
                { EquipmentIndex.Weapon0, "ice_spear" },
                { EquipmentIndex.Weapon1, "ice_sword2" },
                { EquipmentIndex.Body, "whitewalker_armor" },
                { EquipmentIndex.Gloves, "nightking_bracers" },
                { EquipmentIndex.Leg, "nightking_boots" },
                { EquipmentIndex.Horse, "wight_horse" },
                { EquipmentIndex.HorseHarness, "white_walker_saddle" }
            });
        }
    }
}
