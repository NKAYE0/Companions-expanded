using System;
using HarmonyLib;
using TaleWorlds.Core;
using TaleWorlds.Library;
using TaleWorlds.ObjectSystem;

namespace CompanionsExpanded
{
    // Makes ready-made weapons hit as hard in battle as their listed damage. The game only does this for smithed weapons.
    internal static class WeaponDamage
    {
        private const float SwingSpeedScale = 4.5454545f;
        private const float ThrustSpeedScale = 11.764706f;

        private static readonly string[] WeaponIds = { "ce_anne_knife", "ce_anne_knife_left", "ce_anne_knife_right", "ce_chaos_blade_left", "ce_chaos_blade_right" };

        public static void Apply()
        {
            foreach (string id in WeaponIds)
            {
                try
                {
                    ItemObject item = MBObjectManager.Instance.GetObject<ItemObject>(id);
                    if (item?.PrimaryWeapon != null)
                        Match(item, item.PrimaryWeapon);
                }
                catch (Exception e)
                {
                    SubModule.Log("could not set the damage of " + id + ": " + e);
                }
            }
        }

        private static void Match(ItemObject item, WeaponComponentData weapon)
        {
            // Finds the best hit along the outer half of the blade.
            float swing = 0f;
            for (float point = 0.5f; point <= 0.95f; point += 0.05f)
            {
                swing = MathF.Max(swing, CombatStatCalculator.CalculateStrikeMagnitudeForSwing(weapon.SwingSpeed / SwingSpeedScale, point,
                    item.Weight, weapon.GetRealWeaponLength(), weapon.TotalInertia, weapon.CenterOfMass, 0f));
            }
            float thrust = CombatStatCalculator.CalculateStrikeMagnitudeForThrust(weapon.ThrustSpeed / ThrustSpeedScale, item.Weight, 0f, false);

            if (swing > 0f)
                SetFactor(weapon, nameof(WeaponComponentData.SwingDamageFactor), weapon.SwingDamage / swing);
            if (thrust > 0f)
                SetFactor(weapon, nameof(WeaponComponentData.ThrustDamageFactor), weapon.ThrustDamage / thrust);
        }

        private static void SetFactor(WeaponComponentData weapon, string property, float value)
        {
            AccessTools.PropertySetter(typeof(WeaponComponentData), property).Invoke(weapon, new object[] { value });
        }
    }
}
