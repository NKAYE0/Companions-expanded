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
        public void AddOffer(Func<bool> canOffer, Action begin)
        {
            Player("ask", MainOptions, "ce_story", () => IsTalking && canOffer());
            Npc("story", "ce_story", "ce_place");
            Npc("place", "ce_place", "ce_offer");
            Npc("offer", "ce_offer", "ce_answer");
            Player("accept", "ce_answer", "ce_accepted");
            Player("refuse", "ce_answer", "ce_refused");
            Npc("accepted", "ce_accepted", MainOptions, null, begin);
            Npc("refused", "ce_refused", MainOptions);
        }

        // The companion speaks once the fight is won, and the quest can end.
        public void AddEnding(Func<bool> isWon, Action settle)
        {
            Npc("won", Start, "ce_thanks", () => IsTalking && isWon());
            Player("thanks", "ce_thanks", "ce_farewell");
            Npc("farewell", "ce_farewell", Close, null, settle);
        }

        // Steps that start with "ce_" belong to this quest alone. Any other step is the base game's.
        public void Player(string id, string from, string to, Func<bool> condition = null, Action consequence = null)
        {
            _starter.AddPlayerLine(_group + "_" + id, Step(from), Step(to), Line(id), () => Prepare(id, condition), Run(consequence), 100);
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
            CampaignMapConversation.OpenConversation(new ConversationCharacterData(CharacterObject.PlayerCharacter, PartyBase.MainParty),
                new ConversationCharacterData(companion.CharacterObject, PartyBase.MainParty, true));
        }
    }
}
