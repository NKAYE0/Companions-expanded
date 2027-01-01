using System;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Conversation;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.Core;
using TaleWorlds.Localization;

namespace CompanionsExpanded
{
    // Adds a quest's conversation lines. The words come from the quest's text group.
    internal class QuestDialogue
    {
        public const string MainOptions = "hero_main_options";
        public const string Start = "start";
        public const string Close = "close_window";

        // Runs before the base game's own lines.
        private const int Priority = 5000;

        private readonly CampaignGameStarter _starter;
        private readonly string _group;
        private readonly string _companionId;
        private readonly Action<TextObject> _fill;

        // "fill" adds place names to each line just before it is shown.
        public QuestDialogue(CampaignGameStarter starter, string group, string companionId, Action<TextObject> fill)
        {
            _starter = starter;
            _group = group;
            _companionId = companionId;
            _fill = fill;
        }

        public bool IsTalking => IsHere(Hero.OneToOneConversationHero, _companionId);

        // True when the companion is hired and riding with the player.
        public static bool IsHere(Hero hero, string companionId)
        {
            return CompanionLoadouts.Find(hero)?.Id == companionId && hero.CompanionOf == Clan.PlayerClan && hero.PartyBelongedTo == MobileParty.MainParty;
        }

        // The companion tells their story and asks for help.
        // A companion with a second quest puts "name" in front of its lines.
        // "isAnnounced" tells when the journal should send the player to the companion.
        public void AddOffer(Func<bool> canOffer, Action begin, string name = "", Func<bool> isAnnounced = null)
        {
            Announce(isAnnounced ?? canOffer, name);
            string step = "ce_" + name;
            Player(name + "ask", MainOptions, step + "story", () => IsTalking && canOffer());
            Npc(name + "story", step + "story", step + "place");
            Npc(name + "place", step + "place", step + "offer");
            Npc(name + "offer", step + "offer", step + "answer");
            Player(name + "accept", step + "answer", step + "accepted");
            Player(name + "refuse", step + "answer", step + "refused");
            Npc(name + "accepted", step + "accepted", MainOptions, null, begin);
            Npc(name + "refused", step + "refused", MainOptions);
        }

        // Puts "Speak to" the companion in the journal while the quest can be started.
        public void Announce(Func<bool> isOffered, string name = "")
        {
            InviteBehavior.Add(new QuestInvite(_group, name, _companionId, isOffered));
        }

        // The companion speaks once the fight is won, and the quest can end.
        public void AddEnding(Func<bool> isWon, Action settle, string name = "")
        {
            string step = "ce_" + name;
            Npc(name + "won", Start, step + "thanks", () => IsTalking && isWon());
            Player(name + "thanks", step + "thanks", step + "farewell");
            Npc(name + "farewell", step + "farewell", Close, null, settle);
        }

        // The player can ask what is left to do.
        // "current" gives the id of the answer that fits now, or null when there is nothing to ask.
        public void AddReminder(Func<string> current, string name, string[] answers)
        {
            Player(name + "remind", MainOptions, "ce_" + name + "reminded", () => IsTalking && current() != null);
            foreach (string answer in answers)
                Npc(name + answer, "ce_" + name + "reminded", MainOptions, () => current() == answer);
        }

        // Steps that start with "ce_" belong to this quest alone. Any other step is the base game's.
        // "problem" gives the text that explains why the line cannot be chosen, or null if it can.
        public void Player(string id, string from, string to, Func<bool> condition = null, Action consequence = null, Func<string> problem = null)
        {
            _starter.AddPlayerLine(_group + "_" + id, Step(from), Step(to), Line(id), () => Prepare(id, condition), Run(consequence), 100, Check(problem));
        }

        private ConversationSentence.OnClickableConditionDelegate Check(Func<string> problem)
        {
            if (problem == null)
                return null;
            return (out TextObject reason) =>
            {
                string found = problem();
                reason = found == null ? null : QuestText.Find(_group, found);
                return found == null;
            };
        }

        public void Npc(string id, string from, string to, Func<bool> condition = null, Action consequence = null)
        {
            _starter.AddDialogLine(_group + "_" + id, Step(from), Step(to), Line(id), () => Prepare(id, condition), Run(consequence), Priority);
        }

        private static ConversationSentence.OnConsequenceDelegate Run(Action consequence)
        {
            return consequence == null ? null : new ConversationSentence.OnConsequenceDelegate(consequence);
        }

        private string Step(string name)
        {
            return name.StartsWith("ce_", StringComparison.Ordinal) ? _group + name.Substring(2) : name;
        }

        private string Variable(string id)
        {
            return (_group + "_" + id).ToUpperInvariant();
        }

        private string Line(string id)
        {
            return "{=!}{" + Variable(id) + "}";
        }

        // Fills in the words just before a line is shown.
        private bool Prepare(string id, Func<bool> condition)
        {
            if (condition != null && !condition())
                return false;
            TextObject text = QuestText.Find(_group, id);
            _fill(text);
            MBTextManager.SetTextVariable(Variable(id), text);
            return true;
        }
    }

    // Small checks the quests make on the campaign map.
    internal static class QuestMap
    {
        // True when nothing else is happening on the campaign map.
        public static bool IsFree()
        {
            return Game.Current.GameStateManager.ActiveState is TaleWorlds.CampaignSystem.GameState.MapState state && !state.AtMenu
                && TaleWorlds.CampaignSystem.Encounters.PlayerEncounter.Current == null && !Hero.MainHero.IsPrisoner
                && MobileParty.MainParty.MapEvent == null && MobileParty.MainParty.CurrentSettlement == null
                && !Campaign.Current.ConversationManager.IsConversationInProgress && !TaleWorlds.Library.InformationManager.IsAnyInquiryActive();
        }

        // The companion speaks up without being asked.
        public static void Talk(Hero companion)
        {
            Talk(companion.CharacterObject);
        }

        public static void Talk(CharacterObject person)
        {
            CampaignMapConversation.OpenConversation(new ConversationCharacterData(CharacterObject.PlayerCharacter, PartyBase.MainParty),
                new ConversationCharacterData(person, PartyBase.MainParty, true));
        }
    }
}
