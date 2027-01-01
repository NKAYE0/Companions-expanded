using System;
using System.Collections.Generic;
using System.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.Core;
using TaleWorlds.Localization;
using TaleWorlds.ObjectSystem;

namespace CompanionsExpanded
{
    // A quest that can be played again from its start. Used by the cheat menu.
    internal class QuestReplay
    {
        public readonly string CompanionId;
        public readonly TextObject Title;

        // Ends the quest if it is running and makes it ready to be given again.
        public readonly Action Restart;

        public QuestReplay(string companionId, TextObject title, Action restart)
        {
            CompanionId = companionId;
            Title = title;
            Restart = restart;
        }

        // Every quest this game has, one group for each companion, in the order they are played.
        public static List<IGrouping<string, QuestReplay>> FindAll()
        {
            return Campaign.Current.CampaignBehaviorManager.GetBehaviors<CampaignBehaviorBase>().OfType<IReplayable>().SelectMany(b => b.Replays).GroupBy(r => r.CompanionId).ToList();
        }

        public static TextObject NameOf(string companionId)
        {
            return CompanionLoadouts.FindHero(companionId)?.Name ?? MBObjectManager.Instance.GetObject<CharacterObject>(companionId)?.Name ?? new TextObject("{=!}" + companionId);
        }
    }

    // Something that runs quests which can be played again.
    internal interface IReplayable
    {
        IEnumerable<QuestReplay> Replays { get; }
    }
}
