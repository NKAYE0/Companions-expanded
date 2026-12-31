using System.Collections.Generic;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // John Silver's quest: win battles together, earn his friendship, find the beached warship and take her.
    public class ManOWarQuest : CampQuest
    {
        private const int WinsNeeded = 10;
        private const int Respect = 15;
        private const int FriendshipNeeded = 35;

        [SaveableField(1)]
        private int _wins;

        // True once the battles are won and only his friendship is missing.
        [SaveableField(2)]
        private bool _isTested;

        [SaveableField(3)]
        private bool _isFriend;

        public ManOWarQuest(Hero silver, Settlement camp) : base("ce_man_o_war", silver, camp, 0)
        {
        }

        public override string Key => CampHunt.Silver;

        public override string TextGroup => "ce_ship";

        protected override int TrustGoal => _isTested ? FriendshipNeeded : WinsNeeded;

        protected override int Trust => _isTested ? (int)QuestGiver.GetRelationWithPlayer() : _wins;

        public override bool HasProven => _isTested && base.HasProven;

        // Fighting side by side brings him closer, most of all at sea.
        public override void OnVictory(bool atSea)
        {
            ChangeRelationAction.ApplyPlayerRelation(QuestGiver, atSea ? 2 : 1);
            if (IsProving && !_isTested)
                _wins++;
        }

        public override void EarnTrust()
        {
            _wins = WinsNeeded;
            ShowTrust();
            if (TrustLeft > 0)
                ChangeRelationAction.ApplyPlayerRelation(QuestGiver, TrustLeft);
        }

        // Moves on from the battles to his friendship, and then to his secret.
        public override void ShowTrust()
        {
            base.ShowTrust();
            if (IsProving && !_isTested && _wins >= WinsNeeded)
            {
                _isTested = true;
                ChangeRelationAction.ApplyPlayerRelation(QuestGiver, Respect);
                TrackTrust("log_tested", "task_friend");
                Announce("tested");
            }
            else if (HasProven && !_isFriend)
            {
                _isFriend = true;
                AddLog(Text("log_proven"));
                Announce("respected");
            }
        }

        private void Announce(string id)
        {
            MBInformationManager.AddQuickInformation(Text(id), 0, QuestGiver.CharacterObject);
        }

        // The player sails off in the ship. If Silver is gone, she waits in a harbour instead.
        protected override void GiveReward()
        {
            PrizeShip.Give(PrizeShip.Warship, Text("ship"), HasCompanion);
        }
    }

    // The captain of the warship. With Realm of Thrones he dresses like the Velaryon Sea Guards.
    internal static class WarshipCaptain
    {
        public const string Imperial = "ce_ship_captain";
        public const string Velaryon = "ce_ship_captain_rot";

        public static void Dress()
        {
            if (!CompanionLoadouts.IsRotActive)
                return;
            QuestTroops.Equip(Velaryon, null, new Dictionary<EquipmentIndex, string>
            {
                { EquipmentIndex.Weapon0, "velaryon_cutlass" },
                { EquipmentIndex.Weapon1, "northern_throwing_axe_1_t1" },
                { EquipmentIndex.Weapon2, "velaryon_axe" },
                { EquipmentIndex.Weapon3, "reinforced_kite_shield" },
                { EquipmentIndex.Head, "velaryon_soldier_helmet" },
                { EquipmentIndex.Cape, "velaryon_soldier_pauldrons" },
                { EquipmentIndex.Body, "velaryon_soldier_armor" },
                { EquipmentIndex.Gloves, "velaryon_soldier_bracers" },
                { EquipmentIndex.Leg, "jon_snow_boots" }
            });
        }
    }
}
