using MCM.Abstractions.FluentBuilder;
using MCM.Abstractions.FluentBuilder.Models;
using MCM.Common;
using TaleWorlds.Localization;

namespace CompanionsExpanded
{
    // The choices a player can make for the whole mod.
    internal static class ModSettings
    {
        // Strong companions only appear once the player has reached their level.
        public static bool LimitStrongCompanions { get; set; } = true;
    }

    // The mod's page in Mod Configuration Menu. Only used when that mod is installed.
    internal static class SettingsMenu
    {
        public static void Register()
        {
            ISettingsBuilder page = BaseSettingsBuilder.Create("CompanionsExpanded_v1", "Companions Expanded");
            if (page == null)
            {
                SubModule.Log("Mod Configuration Menu is not ready");
                return;
            }
            page.SetFormat("json2").SetFolderName("CompanionsExpanded");
            page.CreateGroup(new TextObject("{=ce_set_group}Recruitment").ToString(), AddRecruitment);
            page.BuildAsGlobal().Register();
        }

        private static void AddRecruitment(ISettingsPropertyGroupBuilder group)
        {
            group.AddBool("limit_strong_companions", new TextObject("{=ce_set_limit}Strong companions need a higher level").ToString(),
                new ProxyRef<bool>(() => ModSettings.LimitStrongCompanions, value => ModSettings.LimitStrongCompanions = value), DescribeLimit);
        }

        private static void DescribeLimit(ISettingsPropertyBoolBuilder option)
        {
            option.SetHintText(new TextObject("{=ce_set_limit_hint}Companions with very good gear or skills, such as Strider, only appear in taverns from level 10. The very best, such as Gomli, only appear from level 18. Changes take effect the next day.").ToString()).SetRequireRestart(false);
        }
    }
}
