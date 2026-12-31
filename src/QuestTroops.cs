using System.Collections.Generic;
using TaleWorlds.CampaignSystem;
using TaleWorlds.Core;
using TaleWorlds.ObjectSystem;

namespace CompanionsExpanded
{
    // Dresses a quest's own fighters in items from another mod.
    internal static class QuestTroops
    {
        public static void Equip(string troopId, string race, Dictionary<EquipmentIndex, string> gear)
        {
            CharacterObject troop = MBObjectManager.Instance.GetObject<CharacterObject>(troopId);
            Equipment worn = troop?.FirstBattleEquipment;
            if (worn == null)
            {
                SubModule.Log("quest fighter not found: " + troopId);
                return;
            }
            if (race != null)
                troop.Race = FaceGen.GetRaceOrDefault(race);
            foreach (KeyValuePair<EquipmentIndex, string> piece in gear)
            {
                ItemObject item = MBObjectManager.Instance.GetObject<ItemObject>(piece.Value);
                if (item == null)
                    SubModule.Log("quest gear not found: " + piece.Value);
                else
                    worn[piece.Key] = new EquipmentElement(item);
            }
        }
    }
}
