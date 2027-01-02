using System.Collections.Generic;
using System.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.Encounters;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Roster;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Localization;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // Bastian Crowe's first quest: rob three of a rich sultan's caravans on the road.
    public class SultanCaravanQuest : ArmyQuest
    {
        internal const string QuestKey = "caravans";

        private const int Caravans = 3;
        private const int Share = 15000;

        // How close a caravan comes to a town before it turns around, in map units.
        private const float AtStop = 4f;

        [SaveableField(1)]
        private int _robbed;

        [SaveableField(2)]
        private bool _isGoingBack;

        // True from the end of one robbery until the next caravan sets out.
        [SaveableField(3)]
        private bool _isBetween;

        [SaveableField(4)]
        private JournalLog _robbedLog;

        public SultanCaravanQuest(Hero bastian) : base("bastian_caravans", bastian, Share)
        {
        }

        public override string Key => QuestKey;

        public override string TextGroup => "ce_riches";

        internal override QuestArmy Plan => QuestArmy.SultansCaravan;

        // The towns on the sultan's trade road, in order. Each caravan travels between two of them.
        private static Settlement Stop(int index)
        {
            return QuestCamps.FindTown("bastian_stop_" + (index + 1));
        }

        internal static bool HasRoad => Enumerable.Range(0, Caravans + 1).All(i => Stop(i) != null);

        internal static Settlement FirstStop => Stop(0);

        internal static Settlement SecondStop => Stop(1);

        private Settlement From => Stop(System.Math.Min(_robbed, Caravans - 1));

        private Settlement To => Stop(System.Math.Min(_robbed, Caravans - 1) + 1);

        internal override Settlement Home => _isGoingBack ? From : To;

        internal override Settlement Place => From;

        public override bool IsHunting => base.IsHunting && !_isBetween;

        public bool IsBetween => IsOpen && _isBetween;

        internal static void Describe(TextObject text, Settlement from, Settlement to)
        {
            text.SetTextVariable("TOWN", from?.EncyclopediaLinkWithName).SetTextVariable("TARGET", to?.EncyclopediaLinkWithName);
        }

        internal override void Fill(TextObject text)
        {
            Describe(text, From, To);
            text.SetTextVariable("GOLD", Share);
        }

        public override void Begin()
        {
            base.Begin();
            _robbedLog = AddQuietCount(Line("log_robbed"), Line("robbed"), 0, Caravans);
            Muster();
        }

        // Caravans set out from the first of their two towns.
        public override void Muster()
        {
            Muster(From.GatePosition);
        }

        protected override void Wander()
        {
            if (Army.DefaultBehavior == AiBehavior.EngageParty || Army.GetPosition2D.Distance(Home.GatePosition.ToVec2()) > AtStop)
                return;
            _isGoingBack = !_isGoingBack;
            Army.SetMoveGoToPoint(Home.GatePosition, MobileParty.NavigationType.Default);
        }

        public override void OnVictory()
        {
            _robbed++;
            if (_robbedLog != null)
                UpdateQuestTaskStage(_robbedLog, _robbed);
            if (_robbed >= Caravans)
            {
                base.OnVictory();
                return;
            }
            RemoveTrackedObject(Army);
            _isBetween = true;
        }

        // Bastian hears of the next caravan.
        public void SendNext()
        {
            if (!IsBetween)
                return;
            QuestArmy.Disband(Army);
            _isBetween = false;
            _isGoingBack = false;
            Muster();
            AddLog(Line("log_next"));
        }

        protected override void GiveReward()
        {
            GiveGoldAction.ApplyBetweenCharacters(null, Hero.MainHero, Share);
        }

        protected override void Thank(Hero companion)
        {
            ChangeRelationAction.ApplyPlayerRelation(companion, 10);
        }
    }

    // His second quest: take the sultan's treasure ship.
    public class TreasureShipQuest : ArmyQuest
    {
        internal const string QuestKey = "ship";

        private const int Share = 30000;

        public TreasureShipQuest(Hero bastian) : base("bastian_ship", bastian, Share)
        {
        }

        public override string Key => QuestKey;

        public override string TextGroup => "ce_riches";

        public override string Prefix => "ship_";

        internal override QuestArmy Plan => QuestArmy.TreasureShip;

        // The harbour the ship sails from, or null without War Sails.
        internal static Settlement Harbour => CompanionLoadouts.IsWarSailsActive && QuestCamps.FindTown("bastian_ship") is Settlement town && town.HasPort ? town : null;

        internal override Settlement Home => Harbour;

        internal override Settlement Place => Harbour;

        internal override void Fill(TextObject text)
        {
            base.Fill(text);
            text.SetTextVariable("GOLD", Share);
        }

        public override void Begin()
        {
            base.Begin();
            Muster();
        }

        public override void Muster()
        {
            Muster(Harbour.PortPosition);
        }

        protected override void GiveReward()
        {
            GiveGoldAction.ApplyBetweenCharacters(null, Hero.MainHero, Share);
        }

        protected override void Thank(Hero companion)
        {
            ChangeRelationAction.ApplyPlayerRelation(companion, 10);
        }
    }

    // His third quest: break into the storehouse where the sultan keeps his riches.
    public class StorehouseQuest : StagedQuest, IArenaQuest
    {
        internal const string QuestKey = "storehouse";

        private const int Share = 60000;

        // How long the guards stay on the lookout after a failed attempt, in hours.
        private const int RestHours = 24;

        [SaveableField(1)]
        private readonly Settlement _town;

        [SaveableField(2)]
        private int _outcome;

        [SaveableField(3)]
        private CampaignTime _nextTry;

        public StorehouseQuest(Hero bastian) : base("bastian_storehouse", bastian, Share)
        {
            _town = FindTown();
            _nextTry = CampaignTime.Now;
        }

        public override string Key => QuestKey;

        public override string TextGroup => "ce_riches";

        public override string Prefix => "store_";

        internal override Settlement Place => _town;

        internal static Settlement FindTown()
        {
            return QuestCamps.FindTown("bastian_store");
        }

        public int Outcome
        {
            get => _outcome;
            set => _outcome = value;
        }

        public bool CanTry => !_nextTry.IsFuture;

        internal override void Fill(TextObject text)
        {
            base.Fill(text);
            text.SetTextVariable("GOLD", Share);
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

        // Only Bastian knows the way in.
        public TextObject FindProblem()
        {
            return IsCompanionHere && !QuestGiver.IsWounded ? null : QuestText.Find("missing").SetTextVariable("HERO", QuestGiver.Name);
        }

        ArenaFight IArenaQuest.CreateFight()
        {
            return new StorehouseFight(this);
        }

        protected override void GiveReward()
        {
            GiveGoldAction.ApplyBetweenCharacters(null, Hero.MainHero, Share);
            GiveItem("jewelry", 15);
            GiveItem("velvet", 15);
            GiveItem("silver", 20);
        }

        protected override void Thank(Hero companion)
        {
            ChangeRelationAction.ApplyPlayerRelation(companion, 15);
        }
    }

    // The last part: the sultan comes for the player himself. He can be met with an army or alone.
    public class SultanQuest : ArmyQuest, IFightQuest
    {
        internal const string QuestKey = "sultan";
        internal const string Sultan = "ce_sultan";
        internal const string PartyId = "ce_sultans_riders";

        // A golden sun on dark red.
        internal const string Banner = "11.148.148.1528.1528.764.764.1.0.0.521.171.116.700.700.764.764.0.0.0";
        internal const uint Color = 0xFFE0B040;
        internal const uint Color2 = 0xFF6B1A1A;

        private const string Sword = "ce_sultans_wrath";

        // Bastian has not told the player about him yet.
        private const int News = 0;
        private const int Riding = 1;
        // The player has agreed to fight him alone.
        private const int Challenged = 2;

        // How far the player may get from the sultan's last camp before he picks another, in map units.
        private const float CampRange = 20f;

        [SaveableField(1)]
        private Settlement _camp;

        [SaveableField(2)]
        private int _outcome;

        public SultanQuest(Hero bastian) : base("bastian_sultan", bastian, 0)
        {
        }

        public override string Key => QuestKey;

        public override string TextGroup => "ce_riches";

        public override string Prefix => "sultan_";

        internal override QuestArmy Plan => QuestArmy.SultansRiders;

        internal override Settlement Home => _camp ?? (_camp = NearestToPlayer());

        public bool IsNew => Stage == News;

        public bool IsChallenged => Stage == Challenged;

        public override bool IsHunting => Stage == Riding && Army != null;

        public override string Reminder => IsHunting ? "reminded" : null;

        public int Outcome
        {
            get => _outcome;
            set => _outcome = value;
        }

        internal static bool IsSword(string itemId)
        {
            return itemId == Sword || itemId == Sword + "_rot";
        }

        private static Settlement NearestToPlayer()
        {
            return Settlement.All.Where(s => s.IsTown || s.IsCastle || s.IsVillage).OrderBy(s => s.GetPosition2D.DistanceSquared(MobileParty.MainParty.GetPosition2D)).First();
        }

        // Nothing is written down until Bastian has spoken.
        public override void Begin()
        {
            StartQuest();
        }

        // The sultan has found the player's trail.
        public void Appear()
        {
            if (!IsNew)
                return;
            Stage = Riding;
            Muster(MobileParty.MainParty.Position);
            AddLog(Line("log_start"));
        }

        // He waits close by while the player is in a town or at sea.
        protected override void Wander()
        {
            MobileParty player = MobileParty.MainParty;
            if (!player.IsCurrentlyAtSea && Home.GetPosition2D.Distance(player.GetPosition2D) > CampRange)
                _camp = NearestToPlayer();
        }

        // His riders step back for the duel.
        public void Challenge()
        {
            if (!IsHunting)
                return;
            Stage = Challenged;
            Army.SetMoveModeHold();
        }

        // Ends the duel. Nothing has changed if it never began.
        public void OnDuelEnded()
        {
            if (!IsChallenged)
                return;
            if (_outcome == ArenaFight.Victory)
            {
                OnVictory();
                return;
            }
            Stage = Riding;
            if (_outcome == ArenaFight.NotFought || !Army.IsActive)
                return;
            Army.Ai.SetDoNotAttackMainParty(RestHours);
            TakePrisonerAction.Apply(Army.Party, Hero.MainHero);
        }

        protected override void GiveReward()
        {
            GiveItem(CompanionLoadouts.IsRotActive ? Sword + "_rot" : Sword);
        }

        protected override void Thank(Hero companion)
        {
            ChangeRelationAction.ApplyPlayerRelation(companion, 40);
        }
    }

    // Runs Bastian's quests.
    internal class BastianQuestBehavior : StagedQuestBehavior
    {
        // How long Bastian needs to hear of something new, and the sultan to find out who robs him, in hours.
        private const int FirstWait = 24;
        private const int NextWait = 48;

        public BastianQuestBehavior() : base("ce_bastian", "ce_riches")
        {
        }

        private SultanQuest Sultan => Quest as SultanQuest;

        protected override QuestStep[] CreateSteps()
        {
            if (!SultanCaravanQuest.HasRoad || StorehouseQuest.FindTown() == null)
                return new QuestStep[0];
            List<QuestStep> steps = new List<QuestStep>
            {
                new QuestStep(SultanCaravanQuest.QuestKey, "", hero => new SultanCaravanQuest(hero)) { IsVolunteered = true, Wait = FirstWait }
            };
            if (TreasureShipQuest.Harbour != null)
                steps.Add(new QuestStep(TreasureShipQuest.QuestKey, "ship_", hero => new TreasureShipQuest(hero)) { IsVolunteered = true, Wait = NextWait });
            steps.Add(new QuestStep(StorehouseQuest.QuestKey, "store_", hero => new StorehouseQuest(hero)) { IsVolunteered = true, Wait = NextWait });
            // Nobody asks the player whether the sultan may come.
            steps.Add(new QuestStep(SultanQuest.QuestKey, "sultan_", hero => new SultanQuest(hero)) { IsOffered = false, Wait = NextWait });
            return steps.ToArray();
        }

        public override void RegisterEvents()
        {
            base.RegisterEvents();
            CampaignEvents.OnCollectLootsItemsEvent.AddNonSerializedListener(this, (winner, loot) => Try(() => KeepFromLoot(winner, loot)));
        }

        protected override void Fill(TextObject text)
        {
            SultanCaravanQuest.Describe(text, SultanCaravanQuest.FirstStop, SultanCaravanQuest.SecondStop);
            string next = Offered?.Key;
            Settlement town = next == TreasureShipQuest.QuestKey ? TreasureShipQuest.Harbour : next == StorehouseQuest.QuestKey ? StorehouseQuest.FindTown() : null;
            if (town != null)
                text.SetTextVariable("TOWN", town.EncyclopediaLinkWithName);
        }

        protected override void OnHour()
        {
            base.OnHour();
            if (Quest == null && IsHere && QuestMap.IsFree() && Offered?.Key == SultanQuest.QuestKey)
                new SultanQuest(Companion).Begin();
        }

        protected override void OnMap(StagedQuest quest)
        {
            if (quest is SultanCaravanQuest caravans)
                caravans.SendNext();
            else if (Sultan?.IsNew == true && !HasTalked && IsHere && !MobileParty.MainParty.IsCurrentlyAtSea)
                Speak(Companion.CharacterObject);
            else if (Sultan?.IsChallenged == true)
            {
                // Lets Bastian speak up if the duel is won.
                HasTalked = false;
                SultanDuel.Start(Sultan);
            }
        }

        protected override void AddLines(CampaignGameStarter starter, QuestDialogue lines)
        {
            new ArenaGate("ce_storehouse", () => CompanionQuest.Running<StorehouseQuest>()).AddMenus(starter);
            SultanDuel.AddMenu(starter);
            AddTalk(lines, "");
            AddTalk(lines, "ship_");

            lines.Npc("sultan_news", QuestDialogue.Start, "ce_sultan_news", () => lines.IsTalking && Sultan?.IsNew == true);
            lines.Player("sultan_ask", "ce_sultan_news", "ce_sultan_story");
            lines.Npc("sultan_story", "ce_sultan_story", "ce_sultan_ready");
            lines.Player("sultan_ready", "ce_sultan_ready", "ce_sultan_advice");
            lines.Npc("sultan_advice", "ce_sultan_advice", QuestDialogue.Close, null, () => Later.Run(() => Sultan?.Appear()));

            lines.Npc("sultan_leader", QuestDialogue.Start, "ce_sultan_choice", () => Sultan?.IsHunting == true && CharacterObject.OneToOneConversationCharacter?.StringId == SultanQuest.Sultan);
            lines.Player("sultan_duel", "ce_sultan_choice", "ce_sultan_duelling", null, null, () => Hero.MainHero.IsWounded ? "sultan_wounded" : null);
            lines.Player("sultan_fight", "ce_sultan_choice", QuestDialogue.Close);
            lines.Npc("sultan_duelling", "ce_sultan_duelling", QuestDialogue.Close, null, () =>
            {
                Sultan?.Challenge();
                PlayerEncounter.LeaveEncounter = true;
            });
        }

        // The player can rob them or let them pass for now.
        private void AddTalk(QuestDialogue lines, string prefix)
        {
            AddLeader(lines, prefix);
            lines.Player(prefix + "pass", "ce_" + prefix + "challenge", "ce_" + prefix + "passed");
            lines.Npc(prefix + "passed", "ce_" + prefix + "passed", QuestDialogue.Close, null, () => PlayerEncounter.LeaveEncounter = true);
        }

        // The sword is handed over once, when the quest ends.
        private void KeepFromLoot(PartyBase winner, ItemRoster loot)
        {
            if (winner != PartyBase.MainParty || Sultan == null)
                return;
            foreach (ItemRosterElement item in loot.Where(i => SultanQuest.IsSword(i.EquipmentElement.Item?.StringId)).ToList())
                loot.AddToCounts(item.EquipmentElement, -item.Amount);
        }
    }
}
