using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using HarmonyLib;
using SandBox.CampaignBehaviors;
using TaleWorlds.CampaignSystem;
using TaleWorlds.Core;
using TaleWorlds.Localization;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // A quest that a companion can be asked about.
    internal class QuestInvite
    {
        public readonly string Key;
        public readonly string TextGroup;
        public readonly string Title;
        public readonly string CompanionId;
        public readonly Func<bool> IsOffered;

        public QuestInvite(string textGroup, string name, string companionId, Func<bool> isOffered)
        {
            Key = textGroup + "." + name;
            TextGroup = textGroup;
            Title = name + "title";
            CompanionId = companionId;
            IsOffered = isOffered;
        }
    }

    // The journal entry that tells the player who to talk to.
    public class InviteQuest : CompanionQuest
    {
        [SaveableField(1)]
        private readonly string _key;

        internal InviteQuest(Hero companion, QuestInvite invite) : base("ce_invite_" + invite.Key, companion, 0)
        {
            _key = invite.Key;
        }

        public string Key => _key;

        public override string TextGroup => "ce_quest";

        public override TextObject Title => Text("invite_title").SetTextVariable("NAME", QuestGiver.Name);

        internal void Begin(TextObject quest)
        {
            StartQuest();
            AddQuietLog(Text("invite_log").SetTextVariable("NAME", QuestGiver.Name).SetTextVariable("QUEST", quest));
        }
    }

    // Speaking to a companion is not worth a notice of its own, because the real quest begins at the same moment.
    internal static class InviteNoticePatch
    {
        public static void Apply(Harmony harmony)
        {
            MethodInfo notice = AccessTools.Method(typeof(DefaultNotificationsCampaignBehavior), "OnQuestCompleted");
            if (notice == null)
                SubModule.Log("invite notice patch target not found");
            else
                harmony.Patch(notice, prefix: new HarmonyMethod(typeof(InviteNoticePatch), nameof(IsWorthANotice)));
        }

        private static bool IsWorthANotice(QuestBase __0)
        {
            return !(__0 is InviteQuest);
        }
    }

    // Starts a journal entry as soon as a companion has a quest, and closes it once the quest begins.
    internal class InviteBehavior : CampaignBehaviorBase
    {
        // How often the map is checked, in seconds.
        private const float CheckEvery = 2f;

        private static readonly List<QuestInvite> Invites = new List<QuestInvite>();

        private float _sinceCheck;
        private bool _hasFailed;

        public static void Clear()
        {
            Invites.Clear();
        }

        public static void Add(QuestInvite invite)
        {
            Invites.Add(invite);
        }

        public override void RegisterEvents()
        {
            CampaignEvents.TickEvent.AddNonSerializedListener(this, OnTick);
        }

        public override void SyncData(IDataStore dataStore)
        {
        }

        private void OnTick(float dt)
        {
            _sinceCheck += dt;
            if (_hasFailed || _sinceCheck < CheckEvery)
                return;
            _sinceCheck = 0f;
            try
            {
                if (QuestMap.IsFree())
                    Check();
            }
            catch (Exception e)
            {
                // Stops trying until the save is loaded again.
                _hasFailed = true;
                SubModule.Log("quest invites failed: " + e);
            }
        }

        private static void Check()
        {
            List<InviteQuest> open = Campaign.Current.QuestManager.Quests.OfType<InviteQuest>().Where(q => q.IsOngoing).ToList();
            foreach (InviteQuest quest in open)
            {
                QuestInvite invite = Invites.FirstOrDefault(i => i.Key == quest.Key);
                if (invite != null && quest.HasCompanion && invite.IsOffered())
                    continue;
                if (invite != null && quest.HasCompanion && HasBegun(invite))
                    quest.CompleteQuestWithSuccess();
                else
                    quest.CompleteQuestWithCancel();
            }
            foreach (QuestInvite invite in Invites)
            {
                if (open.Any(q => q.Key == invite.Key))
                    continue;
                Hero companion = CompanionLoadouts.FindHero(invite.CompanionId);
                if (companion != null && QuestDialogue.IsHere(companion, invite.CompanionId) && invite.IsOffered())
                    new InviteQuest(companion, invite).Begin(QuestText.Find(invite.TextGroup, invite.Title));
            }
        }

        private static bool HasBegun(QuestInvite invite)
        {
            return Campaign.Current.QuestManager.Quests.OfType<CompanionQuest>().Any(q => q.IsOngoing && q.TextGroup == invite.TextGroup);
        }
    }
}
