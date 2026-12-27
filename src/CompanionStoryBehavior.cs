using System.Collections.Generic;
using System.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Conversation;
using TaleWorlds.Core;
using TaleWorlds.Localization;

namespace CompanionsExpanded
{
    // Lets a companion's recruitment story have fewer parts than the base game expects, and a different answer to each reply.
    internal class CompanionStoryBehavior : CampaignBehaviorBase
    {
        // Runs before the base game's own lines, which use 100.
        private const int Priority = 200;

        // The base game's conversation steps in order: first words, three story parts, then the player's reply.
        private static readonly string[] Steps =
        {
            "wanderer_preintroduction", "wanderer_introduction_a", "wanderer_introduction_b", "wanderer_introduction_c", "wanderer_player_reaction"
        };

        private static readonly string[] TextIds = { "prebackstory", "backstory_a", "backstory_b", "backstory_c", "response_1", "response_2", "backstory_d" };

        private static readonly string[] Variables =
        {
            "WANDERER_PREBACKSTORY", "WANDERER_BACKSTORY_A", "WANDERER_BACKSTORY_B", "WANDERER_BACKSTORY_C", "BACKSTORY_RESPONSE_1", "BACKSTORY_RESPONSE_2", "WANDERER_BACKSTORY_D"
        };

        // The base game's names for the player's two replies, and this mod's text for the answer to the first one.
        private const string FirstReply = "wanderer_meet_player_response1_2";
        private const string SecondReply = "wanderer_meet_player_response2_2";
        private const string FirstAnswer = "ce_answer_1";

        // Said when the player tries to hire a pair without two free slots.
        private const string NoRoom = "ce_no_room";

        private const string Bio = "ce_bio";

        // Ending for lines that are only used without Realm of Thrones.
        private const string WithoutRot = "_no_rot";

        private bool _pickedFirstReply;

        public override void RegisterEvents()
        {
            CampaignEvents.OnSessionLaunchedEvent.AddNonSerializedListener(this, AddShortcuts);
            CampaignEvents.OnSessionLaunchedEvent.AddNonSerializedListener(this, _ => UseLinesWithoutRot());
        }

        public override void SyncData(IDataStore dataStore)
        {
        }

        // Swaps in the lines written for playing without Realm of Thrones.
        private static void UseLinesWithoutRot()
        {
            if (CompanionLoadouts.IsRotActive)
                return;

            foreach (string textId in TextIds.Concat(new[] { FirstAnswer, Bio }))
            {
                foreach (CompanionLoadout loadout in CompanionLoadouts.All)
                {
                    if (GameTexts.TryGetText(textId, out TextObject text, loadout.Id + WithoutRot))
                        Game.Current.GameTextManager.GetGameText(textId).SetVariationWithId(loadout.Id, text, new List<GameTextManager.ChoiceTag>());
                }
            }
        }

        // Adds a line for every way of jumping over missing story parts.
        private void AddShortcuts(CampaignGameStarter starter)
        {
            int last = Steps.Length - 1;
            for (int from = 0; from < last; from++)
            {
                for (int to = from + 2; to <= last; to++)
                {
                    int start = from;
                    int end = to;
                    starter.AddDialogLine("ce_story_" + start + "_" + end, Steps[start], Steps[end], "{=!}{" + Variables[start] + "}", () => ShouldJump(start, end), null, Priority);
                }
            }

            Campaign.Current.ConversationManager.ConsequenceRunned += RememberReply;
            starter.AddDialogLine(FirstAnswer, "wanderer_introduction_d", "wanderer_job_status", "{=!}{CE_ANSWER_1}", HasFirstAnswer, null, Priority);
            starter.AddDialogLine(NoRoom, "companion_hire", "lord_pretalk", "{=!}{CE_NO_ROOM}", NeedsMoreRoom, null, Priority);
        }

        private void RememberReply(ConversationSentence sentence)
        {
            if (sentence.Id == FirstReply)
                _pickedFirstReply = true;
            else if (sentence.Id == SecondReply)
                _pickedFirstReply = false;
        }

        // True when the first reply was picked and has its own answer. Otherwise the usual answer plays.
        private bool HasFirstAnswer()
        {
            string id = CompanionLoadouts.Find(Hero.OneToOneConversationHero)?.Id;
            if (!_pickedFirstReply || id == null || !GameTexts.TryGetText(FirstAnswer, out TextObject text, id) || string.IsNullOrWhiteSpace(text?.ToString()))
                return false;

            MBTextManager.SetTextVariable("CE_ANSWER_1", text);
            return true;
        }

        // True when a pair cannot join yet and has something to say about it.
        private static bool NeedsMoreRoom()
        {
            Hero hero = Hero.OneToOneConversationHero;
            string id = CompanionLoadouts.Find(hero)?.Id;
            if (id == null || !CompanionLoadouts.LacksRoomForPair(hero) || !GameTexts.TryGetText(NoRoom, out TextObject text, id))
                return false;

            MBTextManager.SetTextVariable("CE_NO_ROOM", text);
            return true;
        }

        // True when every part between two steps is missing and the second step is there.
        private static bool ShouldJump(int start, int end)
        {
            string id = CompanionLoadouts.Find(Hero.OneToOneConversationHero)?.Id;
            if (id == null)
                return false;

            for (int step = start + 1; step < end; step++)
            {
                if (HasText(step, id))
                    return false;
            }
            if (end < Steps.Length - 1 && !HasText(end, id))
                return false;

            // The base game normally fills these in at a step that may now be skipped.
            for (int i = 0; i < TextIds.Length; i++)
                MBTextManager.SetTextVariable(Variables[i], GameTexts.FindText(TextIds[i], id));
            return true;
        }

        private static bool HasText(int step, string id)
        {
            return GameTexts.TryGetText(TextIds[step], out TextObject text, id) && !string.IsNullOrWhiteSpace(text?.ToString());
        }
    }
}
