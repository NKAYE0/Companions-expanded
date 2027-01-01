using System;
using TaleWorlds.Core;
using TaleWorlds.ObjectSystem;

namespace CompanionsExpanded
{
    // Carries chosen one handed swords on the back instead of the hip.
    internal static class BackCarry
    {
        private static readonly string[] SwordIds = { "ce_red_death", "ce_red_death_rot", "ce_moon_tide", "ce_moon_tide_rot" };
        private static readonly string[] StrapSwordIds = { "ce_trunks_sword" };
        private static readonly string[] BackPositions = { "sword_back", "sword_back_2", "sword_back_3", "sword_back_4" };
        // Lines up with the shoulder strap.
        private static readonly string[] StrapPositions = { "ce_strap_back", "sword_back_2", "sword_back_3", "sword_back_4" };

        public static void Apply()
        {
            Move(SwordIds, BackPositions);
            Move(StrapSwordIds, StrapPositions);
        }

        private static void Move(string[] swordIds, string[] backPositions)
        {
            foreach (string id in swordIds)
            {
                try
                {
                    // Each sword has its own list of positions, so other swords stay where they are.
                    string[] positions = MBObjectManager.Instance.GetObject<ItemObject>(id)?.ItemHolsters;
                    if (positions != null)
                        Array.Copy(backPositions, positions, Math.Min(backPositions.Length, positions.Length));
                }
                catch (Exception e)
                {
                    SubModule.Log("could not move " + id + " to the back: " + e);
                }
            }
        }
    }
}
