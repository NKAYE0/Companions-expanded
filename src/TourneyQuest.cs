using System.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Localization;
using TaleWorlds.MountAndBlade;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // The Black Swordsman's last quest: beat his old captain in front of a crowd, and take the Dragon Slayer back.
    public class TourneyQuest : StagedQuest, IArenaQuest
    {
        internal const string Tourney = "tourney";

        private const string Sword = "ce_dragon_slayer";

        // How long the captain refuses to fight again, in hours.
        private const int RestHours = 24;

        [SaveableField(1)]
        private readonly Settlement _town;

        [SaveableField(2)]
        private int _outcome;

        [SaveableField(3)]
        private CampaignTime _nextTry;

        public TourneyQuest(Hero swordsman, Settlement town) : base("swordsman_" + Tourney, swordsman, 0)
        {
            _town = town;
            _nextTry = CampaignTime.Now;
        }

        public override string Key => Tourney;

        public override string TextGroup => "ce_slayer";

        public override string Prefix => "tourney_";

        internal override Settlement Place => _town;

        public int Outcome
        {
            get => _outcome;
            set => _outcome = value;
        }

        public bool CanTry => !_nextTry.IsFuture;

        // The map's own town for the tourney, or any town if this map has none.
        internal static Settlement FindTown()
        {
            return QuestCamps.FindTown(Tourney) ?? Settlement.All.FirstOrDefault(s => s.IsTown);
        }

        public override void Begin()
        {
            base.Begin();
            AddTrackedObject(_town);
        }

        public void Rest()
        {
            _nextTry = CampaignTime.HoursFromNow(RestHours);
        }

        public bool IsHeldIn(Settlement town)
        {
            return town == _town;
        }

        // He has to be there, and well enough to fight.
        public TextObject FindProblem()
        {
            return IsCompanionHere && !QuestGiver.IsWounded ? null : QuestText.Find("missing").SetTextVariable("HERO", QuestGiver.Name);
        }

        ArenaFight IArenaQuest.CreateFight()
        {
            return new TourneyFight(this);
        }

        protected override void GiveReward()
        {
            GiveItem(CompanionLoadouts.IsRotActive ? Sword + "_rot" : Sword);
        }

        protected override void Thank(Hero companion)
        {
            ChangeRelationAction.ApplyPlayerRelation(companion, 20);
        }
    }

    // The captain and his men.
    internal static class WhiteHawks
    {
        public const string Captain = "ce_hawk_captain";
        public const string Veteran = "ce_hawk_veteran";
        public const string Champion = "ce_hawk_champion";

        // A white hawk on dark blue.
        public const string Banner = "11.159.159.1528.1528.764.764.1.0.0.104.172.149.1000.1000.764.764.1.0.0";
        public const uint Color = 0xFFF3F3F3;
        public const uint Color2 = 0xFF26406D;

        // The captain waits until his men are down.
        public static readonly string[][] Waves =
        {
            new[] { Veteran, Veteran, Veteran },
            new[] { Veteran, Veteran, Champion },
            new[] { Champion, Champion, Champion },
            new[] { Captain }
        };
    }

    // The fight on the tourney field: the player and the Black Swordsman against the captain's men.
    internal class TourneyFight : ArenaFight
    {
        public TourneyFight(TourneyQuest quest) : base(quest)
        {
        }

        // The same field is used on every map.
        protected override string Field => "arena_vlandia_a";

        private CharacterObject Swordsman => Quest.QuestGiver.CharacterObject;

        protected override CharacterObject[] Team => new[] { CharacterObject.PlayerCharacter, Swordsman };

        protected override CharacterObject[][] Waves { get; } = WhiteHawks.Waves.Select(w => w.Select(Find).ToArray()).ToArray();

        protected override Banner EnemyBanner => new Banner(WhiteHawks.Banner);

        protected override uint EnemyColor => WhiteHawks.Color;

        protected override uint EnemyColor2 => WhiteHawks.Color2;

        protected override void OnWave(int wave)
        {
            Say("wave_" + wave, Find(WhiteHawks.Captain));
        }

        protected override void OnFriendDown(Agent friend)
        {
            Say(friend.Character == CharacterObject.PlayerCharacter ? "watch" : "alone", Swordsman);
        }

        protected override void OnEnd(bool isWon)
        {
            Say(isWon ? "win" : "lose", isWon ? Swordsman : Find(WhiteHawks.Captain));
        }

        // The player and the Black Swordsman are only knocked out. The Hawks fight to the death.
        protected override bool IsSpared(BasicCharacterObject fighter)
        {
            return fighter == null || fighter.IsHero;
        }
    }
}
