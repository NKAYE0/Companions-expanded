using System;
using System.Collections.Generic;
using TaleWorlds.CampaignSystem;
using TaleWorlds.Core;
using TaleWorlds.MountAndBlade;
using TaleWorlds.ObjectSystem;

namespace CompanionsExpanded
{
    // Changes the gear and looks of a quest's own characters.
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
                troop.Race = TaleWorlds.Core.FaceGen.GetRaceOrDefault(race);
            foreach (KeyValuePair<EquipmentIndex, string> piece in gear)
            {
                ItemObject item = MBObjectManager.Instance.GetObject<ItemObject>(piece.Value);
                if (item == null)
                    SubModule.Log("quest gear not found: " + piece.Value);
                else
                    worn[piece.Key] = new EquipmentElement(item);
            }
        }

        // Puts one of the game's face paints on a quest character. The color runs from 0 to 1 along the game's paint colors.
        public static void PaintFace(string troopId, int paint, float color)
        {
            try
            {
                MBBodyProperty look = MBObjectManager.Instance.GetObject<CharacterObject>(troopId)?.BodyPropertyRange;
                if (look == null)
                {
                    SubModule.Log("quest character not found: " + troopId);
                    return;
                }
                BodyProperties body = look.BodyPropertyMin;
                FaceGenerationParams face = FaceGenerationParams.Create();
                MBBodyProperties.GetParamsFromKey(ref face, body, false, false);
                face.CurrentFaceTattoo = paint;
                face.CurrentFaceTattooColorOffset1 = color;
                MBBodyProperties.ProduceNumericKeyWithParams(face, false, false, ref body);
                look.Init(body, body);
            }
            catch (Exception e)
            {
                SubModule.Log("face paint failed for " + troopId + ": " + e);
            }
        }
    }
}
