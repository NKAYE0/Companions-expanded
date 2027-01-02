using System.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Library;
using TaleWorlds.Localization;
using TaleWorlds.MountAndBlade;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // Hit's quests. Every fight is one against one: first Hit himself, then four champions in a row, then the sultan.
    public class DuelQuest : StagedQuest, IArenaQuest
    {
        internal const string Spar = "hit_spar";
        internal const string Champions = "hit_champions";
        internal const string Sultan = "hit_sultan";

        internal const int Purse = 15000;

        private const string Sword = "ce_sultans_wrath";

        // How long the player has to rest after a defeat, in hours.
        private const int RestHours = 24;

        [SaveableField(1)]
        private readonly string _key;

        [SaveableField(2)]
        private readonly Settlement _town;

        [SaveableField(3)]
        private int _outcome;

        [SaveableField(4)]
        private CampaignTime _nextTry;

        // The first duel can be fought in any town, so it has none of its own.
        public DuelQuest(Hero hit, string key) : base(key, hit, 0)
        {
            _key = key;
            _town = key == Spar ? null : FindTown();
            _nextTry = CampaignTime.Now;
        }

        public override string Key => _key;

        public override string TextGroup => "ce_duel";

        public override string Prefix => _key == Champions ? "pits_" : _key == Sultan ? "sultan_" : "";

        internal override Settlement Place => _town;

        public int Outcome
        {
            get => _outcome;
            set => _outcome = value;
        }

        public bool CanTry => !_nextTry.IsFuture;

        // The town with the fighting pits, or any town if this map has none.
        internal static Settlement FindTown()
        {
            return QuestCamps.FindTown("hit") ?? Settlement.All.FirstOrDefault(s => s.IsTown);
        }

        internal override void Fill(TextObject text)
        {
            base.Fill(text);
            text.SetTextVariable("PURSE", Purse);
        }

        public override void Begin()
        {
            base.Begin();
            if (_town != null)
                AddTrackedObject(_town);
        }

        public void Rest()
        {
            _nextTry = CampaignTime.HoursFromNow(RestHours);
        }

        public bool IsHeldIn(Settlement town)
        {
            return town != null && town.IsTown && (_town == null || town == _town);
        }

        // Hit only has to be fit when he is the one to beat.
        public TextObject FindProblem()
        {
            return IsCompanionHere && (_key != Spar || !QuestGiver.IsWounded) ? null : QuestText.Find("missing").SetTextVariable("HERO", QuestGiver.Name);
        }

        ArenaFight IArenaQuest.CreateFight()
        {
            return new DuelFight(this);
        }

        protected override void GiveReward()
        {
            if (_key == Champions)
                GiveGoldAction.ApplyBetweenCharacters(null, Hero.MainHero, Purse);
            else if (_key == Sultan)
                GiveItem(CompanionLoadouts.IsRotActive ? Sword + "_rot" : Sword);
        }

        protected override void Thank(Hero companion)
        {
            ChangeRelationAction.ApplyPlayerRelation(companion, _key == Sultan ? 30 : 10);
        }
    }

    // The fighters of the pits.
    internal static class PitFighters
    {
        public const string Sultan = "ce_pit_sultan";

        // In the order they are met.
        public static readonly string[] Champions = { "ce_pit_hermit", "ce_pit_three_eyes", "ce_pit_giant", "ce_pit_prince" };

        // A golden sun on dark red.
        public const string Banner = "11.148.148.1528.1528.764.764.1.0.0.521.171.116.700.700.764.764.0.0.0";
        public const uint Color = 0xFFE0B040;
        public const uint Color2 = 0xFF6B1A1A;
    }

    // The player alone against one fighter after the other.
    internal class DuelFight : ArenaFight
    {
        // The sultan gets back up twice, and has to be worn down all over again each time.
        private const int Forms = 3;

        // How much of the player's health comes back after each champion, and each time the sultan rises.
        private const float Breath = 0.4f;
        private const float SecondWind = 0.3f;

        // The glow around the sultan once he has risen: first gold, then red.
        private static readonly uint[] Glows = { 0xFFFFD040, 0xFFFF3020 };

        private readonly DuelQuest _quest;
        private int _form = 1;

        public DuelFight(DuelQuest quest) : base(quest)
        {
            _quest = quest;
            Waves = (quest.Key == DuelQuest.Spar ? new[] { Hit }
                : quest.Key == DuelQuest.Champions ? PitFighters.Champions.Select(Find).ToArray()
                : new[] { Find(PitFighters.Sultan) }).Select(f => new[] { f }).ToArray();
        }

        protected override string Field => "arena_aserai_a";

        private CharacterObject Hit => _quest.QuestGiver.CharacterObject;

        private bool IsSultan => _quest.Key == DuelQuest.Sultan;

        protected override CharacterObject[] Team => new[] { CharacterObject.PlayerCharacter };

        protected override CharacterObject[][] Waves { get; }

        protected override Banner EnemyBanner => new Banner(PitFighters.Banner);

        protected override uint EnemyColor => PitFighters.Color;

        protected override uint EnemyColor2 => PitFighters.Color2;

        // Old wounds do not count in the pits.
        protected override float StartHealth(Agent friend)
        {
            return friend.HealthLimit;
        }

        protected override void OnWave(int wave)
        {
            if (wave > 1)
                Recover(Breath);
            if (IsSultan)
            {
                Agent sultan = Enemies[0];
                float health = sultan.HealthLimit * Forms;
                sultan.BaseHealthLimit = health;
                sultan.HealthLimit = health;
                sultan.Health = health;
            }
            Say("foe_" + wave, Waves[wave - 1][0]);
        }

        protected override void OnFight()
        {
            if (!IsSultan || _form >= Forms)
                return;
            Agent sultan = Enemies[0];
            int form = FormAt(sultan.Health / sultan.HealthLimit);
            if (form <= _form)
                return;
            _form = form;
            sultan.AgentVisuals?.SetContourColor(Glows[_form - 2], true);
            Recover(SecondWind);
            Say("form_" + _form, Waves[0][0]);
        }

        // Each form lasts for an equal part of the sultan's health.
        internal static int FormAt(float health)
        {
            return MBMath.ClampInt(Forms - MathF.Ceiling(health * Forms) + 1, 1, Forms);
        }

        // Gives the player some health back.
        private void Recover(float part)
        {
            if (Friends.Count > 0)
                Friends[0].Health = MathF.Min(Friends[0].HealthLimit, Friends[0].Health + Friends[0].HealthLimit * part);
        }

        protected override void OnEnd(bool isWon)
        {
            Say(isWon ? "win" : "lose", Hit);
        }

        // Only the sultan dies in the pits.
        protected override bool IsSpared(BasicCharacterObject fighter)
        {
            return IsSafe(fighter);
        }

        internal static bool IsSafe(BasicCharacterObject fighter)
        {
            return fighter?.StringId != PitFighters.Sultan;
        }
    }

    // Runs Hit's line of duels.
    internal class HitQuestBehavior : StagedQuestBehavior
    {
        // How long Hit rides along before each quest, in hours.
        private const int WaitHours = 72;
        private const int NextHours = 24;

        public HitQuestBehavior() : base("ce_hit", "ce_duel")
        {
        }

        protected override QuestStep[] CreateSteps()
        {
            return new[]
            {
                new QuestStep(DuelQuest.Spar, "", hero => new DuelQuest(hero, DuelQuest.Spar)) { Wait = WaitHours },
                new QuestStep(DuelQuest.Champions, "pits_", hero => new DuelQuest(hero, DuelQuest.Champions)) { IsVolunteered = true, Wait = NextHours, IsPossible = HasTown },
                new QuestStep(DuelQuest.Sultan, "sultan_", hero => new DuelQuest(hero, DuelQuest.Sultan)) { IsVolunteered = true, Wait = NextHours, IsPossible = HasTown }
            };
        }

        private static bool HasTown()
        {
            return DuelQuest.FindTown() != null;
        }

        protected override void Fill(TextObject text)
        {
            text.SetTextVariable("TOWN", DuelQuest.FindTown()?.Name).SetTextVariable("PURSE", DuelQuest.Purse);
        }

        protected override void AddLines(CampaignGameStarter starter, QuestDialogue lines)
        {
            new ArenaGate("ce_duel", () => CompanionQuest.Running<DuelQuest>()).AddMenus(starter);
        }
    }
}
