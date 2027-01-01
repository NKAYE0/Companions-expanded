using System;
using System.Collections.Generic;
using System.Linq;
using Helpers;
using SandBox.Missions.MissionLogics.Hideout;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.CampaignBehaviors;
using TaleWorlds.CampaignSystem.ComponentInterfaces;
using TaleWorlds.CampaignSystem.Conversation;
using TaleWorlds.CampaignSystem.Encounters;
using TaleWorlds.CampaignSystem.GameMenus;
using TaleWorlds.CampaignSystem.GameState;
using TaleWorlds.CampaignSystem.MapEvents;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Roster;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Library;
using TaleWorlds.Localization;
using TaleWorlds.MountAndBlade;
using TaleWorlds.ObjectSystem;

namespace CompanionsExpanded
{
    // Runs every quest that has a hidden camp: the dialogue, finding the camp and the fight.
    internal class CampQuestBehavior : CampaignBehaviorBase, IReplayable
    {
        public const string CampMenu = "ce_quest_camp";

        // How often the map is checked, in seconds.
        private const float CheckEvery = 0.2f;

        // The quests that are over, and the ones whose companion has already spoken up after the fight.
        private readonly HashSet<string> _done = new HashSet<string>();
        private readonly HashSet<string> _talked = new HashSet<string>();
        private bool _hasFailed;
        private bool _hasHired;
        private float _sinceCheck;

        private static CampQuestBehavior Instance => Campaign.Current?.GetCampaignBehavior<CampQuestBehavior>();

        public override void RegisterEvents()
        {
            CampaignEvents.OnSessionLaunchedEvent.AddNonSerializedListener(this, OnSessionLaunched);
            CampaignEvents.TickEvent.AddNonSerializedListener(this, OnTick);
            CampaignEvents.HourlyTickEvent.AddNonSerializedListener(this, OnHourlyTick);
            CampaignEvents.MapEventEnded.AddNonSerializedListener(this, OnBattleEnded);
            CampaignEvents.NewCompanionAdded.AddNonSerializedListener(this, _ => _hasHired = true);
            CampaignEvents.OnCollectLootsItemsEvent.AddNonSerializedListener(this, OnCollectLoot);
            CampaignEvents.OnHideoutBattleCompletedEvent.AddNonSerializedListener(this, OnHideoutBattleCompleted);
        }

        public override void SyncData(IDataStore dataStore)
        {
            foreach (CampHunt hunt in CampHunt.All)
            {
                bool isDone = _done.Contains(hunt.Key);
                dataStore.SyncData("ce_" + hunt.Key + "_quest_done", ref isDone);
                if (isDone)
                    _done.Add(hunt.Key);
                else
                    _done.Remove(hunt.Key);
            }
        }

        // Gives the quest whose crew is waiting at this camp to be fought, or null.
        public static CampHunt FindHunt(Settlement settlement)
        {
            return settlement == null || !settlement.IsHideout ? null : CampHunt.All.FirstOrDefault(h => h.Quest is CampQuest quest && quest.IsFound && quest.Camp == settlement);
        }

        // True when somebody can send the player to this quest's camp now.
        public static bool CanGive(string key)
        {
            return Instance != null && Instance.CanOffer(CampHunt.All.First(h => h.Key == key));
        }

        public static void Give(string key, Hero companion)
        {
            if (CanGive(key))
                CampHunt.All.First(h => h.Key == key).Begin(companion);
        }

        public IEnumerable<QuestReplay> Replays => CampHunt.All.Where(h => !h.IsGivenElsewhere && h.Camp != null)
            .Select(h => new QuestReplay(h.CompanionId, QuestText.Find(h.TextGroup, "title"), () => Reset(h.Key)));

        // Makes a quest ready to be given again, with its camp hidden and open to attack.
        public static void Reset(string key)
        {
            CampHunt hunt = CampHunt.All.First(h => h.Key == key);
            Settlement camp = hunt.Camp;
            if (Instance == null || camp == null)
                return;
            if (hunt.Quest is CampQuest quest)
            {
                quest.CompleteQuestWithCancel();
                Instance.EndHunt(hunt, camp, false);
            }
            camp.Hideout.SetNextPossibleAttackTime(CampaignTime.Zero);
            Instance._done.Remove(key);
            Instance._talked.Remove(key);
            Instance._hasFailed = false;
            // Starts the quests that need no conversation.
            Instance._hasHired = true;
        }

        // The quest camp the player is at now, or null.
        public static CampHunt CurrentHunt => FindHunt(Settlement.CurrentSettlement);

        // True for the hideouts that ordinary bandits must leave alone.
        public static bool IsReserved(Settlement settlement)
        {
            return CampHunt.All.Any(h => h.Camp == settlement && (h.Quest != null || Instance != null && !Instance._done.Contains(h.Key)));
        }

        // True when the base game or another mod has its own quest at the hideout.
        public static bool IsUsedByAnotherQuest(Settlement camp)
        {
            return camp.Parties.Any(p => p.IsCurrentlyUsedByAQuest) || Campaign.Current.QuestManager.TrackedObjects.ContainsKey(camp);
        }

        // Begins the quests that need no conversation.
        private void StartUnasked()
        {
            foreach (CampHunt hunt in CampHunt.All.Where(h => h.StartsItself && CanOffer(h)))
            {
                Hero companion = CompanionLoadouts.FindHero(hunt.CompanionId);
                if (companion != null && QuestDialogue.IsHere(companion, hunt.CompanionId))
                    hunt.Begin(companion);
            }
        }

        private void OnHourlyTick()
        {
            try
            {
                StartUnasked();
            }
            catch (Exception e)
            {
                SubModule.Log("could not begin a quest: " + e);
            }
            foreach (CampHunt hunt in CampHunt.All)
            {
                try
                {
                    CampQuest quest = hunt.Quest;
                    if (quest == null)
                        KeepCampEmpty(hunt, _done.Contains(hunt.Key) ? null : hunt.Camp);
                    else if (!quest.IsSettled)
                        WatchQuest(hunt, quest);
                }
                catch (Exception e)
                {
                    SubModule.Log("hourly check failed for quest " + hunt.Key + ": " + e);
                }
            }
        }

        // The camp stays empty and out of sight until it is found.
        private static void KeepCampEmpty(CampHunt hunt, Settlement camp)
        {
            if (camp == null || camp == Settlement.CurrentSettlement || camp.Party.MapEvent != null || IsUsedByAnotherQuest(camp))
                return;
            hunt.Crew.SendAwayOthers(camp);
            camp.IsVisible = false;
        }

        private void WatchQuest(CampHunt hunt, CampQuest quest)
        {
            if (PlayerEncounter.Current != null || quest.Camp.Party.MapEvent != null)
                return;

            if (!quest.HasCompanion)
            {
                Settlement camp = quest.Camp;
                bool wasWon = quest.IsWon;
                quest.LoseCompanion();
                EndHunt(hunt, camp, !hunt.IsGivenElsewhere || wasWon);
            }
            else if (quest.IsProving || quest.IsSearching)
            {
                KeepCampEmpty(hunt, quest.Camp);
            }
            else if (quest.IsFound)
            {
                if (!quest.Camp.IsVisible || !quest.Camp.Hideout.IsInfested)
                {
                    hunt.Crew.Assemble(quest.Camp);
                    quest.Camp.IsVisible = true;
                }
                hunt.Crew.ClaimCamp(quest.Camp);
            }
        }

        // "isOver" is false when the quest can still be given again.
        private void EndHunt(CampHunt hunt, Settlement camp, bool isOver = true)
        {
            if (isOver)
                _done.Add(hunt.Key);
            hunt.Crew.LeaveCamp(camp);
            hunt.Crew.Disband();
            hunt.Crew.RemoveLeader();
            camp.IsVisible = false;
        }

        private void OnTick(float dt)
        {
            _sinceCheck += dt;
            if (_hasFailed || _sinceCheck < CheckEvery)
                return;
            _sinceCheck = 0f;
            try
            {
                CheckMap();
            }
            catch (Exception e)
            {
                // Stops trying until the save is loaded again.
                _hasFailed = true;
                SubModule.Log("camp quest failed: " + e);
            }
        }

        private void CheckMap()
        {
            if (_hasHired && QuestMap.IsFree())
            {
                _hasHired = false;
                StartUnasked();
            }
            foreach (CampHunt hunt in CampHunt.All)
            {
                CampQuest quest = hunt.Quest;
                if (quest == null)
                    continue;
                if (!QuestMap.IsFree())
                    return;

                quest.ShowTrust();
                if (quest.IsWon)
                    quest.Return();
                if (quest.HasProven && !hunt.StartsItself && QuestDialogue.IsHere(quest.QuestGiver, hunt.CompanionId) && _talked.Add(hunt.Key))
                    QuestMap.Talk(quest.QuestGiver);
                else if (quest.IsSearching)
                    LookForCamp(hunt, quest);
                else if (quest.IsWon && QuestDialogue.IsHere(quest.QuestGiver, hunt.CompanionId) && _talked.Add(hunt.Key))
                    QuestMap.Talk(quest.QuestGiver);
                else if (quest.IsSettled)
                {
                    Settlement camp = quest.Camp;
                    quest.Finish();
                    EndHunt(hunt, camp);
                }
            }
        }

        // Unless the companion marked it, the camp has no marker and the player has to pass close by.
        private static void LookForCamp(CampHunt hunt, CampQuest quest)
        {
            Settlement camp = quest.Camp;
            float range = MathF.Clamp(Campaign.Current.Models.MapVisibilityModel.GetHideoutSpottingDistance() * 0.5f, 4f, 8f);
            if (!quest.IsPlaceKnown && MobileParty.MainParty.GetPosition2D.DistanceSquared(camp.GetPosition2D) > range * range)
                return;

            hunt.Crew.Assemble(camp);
            camp.IsVisible = true;
            quest.Discover();
            if (quest.IsPlaceKnown)
                return;
            CampaignEventDispatcher.Instance.OnHideoutSpotted(PartyBase.MainParty, camp.Party);
            MBInformationManager.AddQuickInformation(QuestText.Find(hunt.TextGroup, "spotted"), 0, quest.QuestGiver?.CharacterObject);
        }

        // Battles won together earn a companion's trust.
        private void OnBattleEnded(MapEvent battle)
        {
            if (!battle.IsPlayerMapEvent || !battle.HasWinner || battle.WinningSide != battle.PlayerSide)
                return;
            foreach (CampHunt hunt in CampHunt.All)
            {
                try
                {
                    CampQuest quest = hunt.Quest;
                    if (quest != null && !quest.IsWon && !quest.IsSettled && quest.HasCompanion && hunt.IsTeamHere)
                        quest.OnVictory(battle.IsNavalMapEvent);
                }
                catch (Exception e)
                {
                    SubModule.Log("could not count a victory for quest " + hunt.Key + ": " + e);
                }
            }
        }

        private static void OnCollectLoot(PartyBase winner, ItemRoster loot)
        {
            if (winner != PartyBase.MainParty)
                return;
            try
            {
                Settlement place = MobileParty.MainParty.MapEvent?.MapEventSettlement;
                CampQuest quest = place == null ? null : CampHunt.All.Select(h => h.Quest).FirstOrDefault(q => q != null && q.Camp == place && (q.IsFound || q.IsWon));
                quest?.AddLoot(loot);
            }
            catch (Exception e)
            {
                SubModule.Log("could not add the quest's loot: " + e);
            }
        }

        private void OnHideoutBattleCompleted(BattleSideEnum winner, HideoutEventComponent battle, HideoutEventComponent.HideoutBattleEndState state)
        {
            CampHunt hunt = FindHunt(battle.MapEvent.MapEventSettlement);
            if (hunt == null || !battle.MapEvent.IsPlayerMapEvent || winner != BattleSideEnum.Attacker)
                return;
            // Lets the companion speak up again.
            _talked.Remove(hunt.Key);
            hunt.Quest.Win();
        }

        private void OnSessionLaunched(CampaignGameStarter starter)
        {
            ArmCaptain();
            Shogun.Dress();
            WhiteWalkers.Dress();
            WarshipCaptain.Dress();
            Thunder.Dress();
            foreach (CampHunt hunt in CampHunt.All)
                AddDialogue(starter, hunt);
            AddCampMenu(starter);
        }

        // Ned Low carries a finer rapier with Realm of Thrones.
        private static void ArmCaptain()
        {
            ItemObject rapier = CompanionLoadouts.IsRotActive ? MBObjectManager.Instance.GetObject<ItemObject>("rapier") : null;
            Equipment gear = MBObjectManager.Instance.GetObject<CharacterObject>("ce_treasure_captain")?.FirstBattleEquipment;
            if (rapier != null && gear != null)
                gear[EquipmentIndex.Weapon0] = new EquipmentElement(rapier);
        }

        private void AddDialogue(CampaignGameStarter starter, CampHunt hunt)
        {
            QuestDialogue lines = new QuestDialogue(starter, hunt.TextGroup, hunt.CompanionId, text =>
            {
                Settlement camp = hunt.Camp;
                if (camp != null)
                {
                    QuestText.DescribePlace(text, camp);
                    text.SetTextVariable("REGION", QuestText.Region(hunt.TextGroup, camp));
                }
                text.SetTextVariable("COUNT", hunt.Quest?.TrustLeft ?? 0);
            });
            if (hunt.StartsItself)
                AddSecret(lines, hunt);
            else if (hunt.HasTrust)
                AddTrust(lines, hunt);
            else if (!hunt.IsGivenElsewhere)
                lines.AddOffer(() => CanOffer(hunt), () => hunt.Begin(Hero.OneToOneConversationHero));

            // The player can ask again while searching.
            lines.Player("remind", QuestDialogue.MainOptions, "ce_reminded", () => lines.IsTalking && hunt.Quest is CampQuest quest && (quest.IsSearching && !quest.IsPlaceKnown || quest.IsFound));
            lines.Npc("reminded_found", "ce_reminded", QuestDialogue.MainOptions, () => hunt.Quest?.IsFound == true);
            if (!hunt.MarksPlace)
            {
                lines.Npc("reminded_clue", "ce_reminded", QuestDialogue.MainOptions, () => hunt.Quest?.HasClue == true);
                lines.Npc("reminded", "ce_reminded", QuestDialogue.MainOptions, () => hunt.Quest is CampQuest quest && quest.IsSearching && !quest.HasClue);
            }

            // The enemy leader's words before the last fight. Jack's enemy gets the base game's own replies, and the shogun and the giant their own.
            // The warship's captain and the White Walker offer no duel. The White Walker only speaks if it could not attack at once.
            bool hasDuelWords = hunt.Key == CampHunt.Takeshi || hunt.Key == CampHunt.Thunder;
            bool isNoDuel = hunt.Key == CampHunt.Ghost || hunt.Key == CampHunt.Silver;
            if (hasDuelWords)
                AddDuelChoice(lines);
            Action attack = isNoDuel ? () => AfterTalk(HideoutMissionController.StartBossFightBattleMode) : (Action)null;
            lines.Npc("leader", QuestDialogue.Start, hasDuelWords ? "ce_challenge" : isNoDuel ? QuestDialogue.Close : "bandit_hideout_defender",
                () => CharacterObject.OneToOneConversationCharacter?.StringId == hunt.Crew.LeaderId && CurrentHunt == hunt, attack);

            if (hunt.Key == CampHunt.Jack)
                AddGoldChoice(lines, hunt);
            else
                lines.AddEnding(() => hunt.Quest?.IsWon == true, () => hunt.Quest?.Settle());
        }

        // The companion only hints at the secret, and tells the rest once the player has earned it.
        private void AddTrust(QuestDialogue lines, CampHunt hunt)
        {
            lines.Announce(() => hunt.IsTeamHere && CanOffer(hunt));
            lines.Player("ask", QuestDialogue.MainOptions, "ce_story", () => lines.IsTalking && hunt.IsTeamHere && CanOffer(hunt));
            lines.Npc("story", "ce_story", "ce_test");
            lines.Npc("test", "ce_test", "ce_answer");
            lines.Player("accept", "ce_answer", "ce_accepted");
            lines.Player("refuse", "ce_answer", "ce_refused");
            lines.Npc("accepted", "ce_accepted", QuestDialogue.MainOptions, null, () => hunt.Begin(Hero.OneToOneConversationHero));
            lines.Npc("refused", "ce_refused", QuestDialogue.MainOptions);

            lines.Player("remind_trust", QuestDialogue.MainOptions, "ce_reminded_trust", () => lines.IsTalking && hunt.Quest?.IsProving == true);
            lines.Npc("reminded_trust", "ce_reminded_trust", QuestDialogue.MainOptions);

            lines.Npc("trusted", QuestDialogue.Start, "ce_place", () => lines.IsTalking && hunt.Quest?.HasProven == true);
            lines.Npc("place", "ce_place", "ce_offer");
            lines.Npc("offer", "ce_offer", "ce_agree");
            lines.Player("agree", "ce_agree", "ce_agreed");
            lines.Npc("agreed", "ce_agreed", QuestDialogue.Close, null, () => hunt.Quest?.BeginSearch());
        }

        // The companion keeps quiet until the player has earned the secret, then tells where the place is.
        private static void AddSecret(QuestDialogue lines, CampHunt hunt)
        {
            lines.Player("ask", QuestDialogue.MainOptions, "ce_story", () => lines.IsTalking && hunt.Quest?.HasProven == true);
            lines.Npc("story", "ce_story", "ce_place");
            lines.Npc("place", "ce_place", "ce_offer");
            lines.Npc("offer", "ce_offer", "ce_answer");
            lines.Player("accept", "ce_answer", "ce_accepted");
            lines.Player("refuse", "ce_answer", "ce_refused");
            lines.Npc("accepted", "ce_accepted", QuestDialogue.Close, null, () => hunt.Quest?.BeginSearch());
            lines.Npc("refused", "ce_refused", QuestDialogue.MainOptions);
        }

        // The player faces the leader alone, or with everyone who is left.
        private static void AddDuelChoice(QuestDialogue lines)
        {
            lines.Player("duel", "ce_challenge", QuestDialogue.Close, null, () => AfterTalk(HideoutMissionController.StartBossFightDuelMode));
            lines.Player("together", "ce_challenge", QuestDialogue.Close, null, () => AfterTalk(HideoutMissionController.StartBossFightBattleMode), () => HasFighters() ? null : "no_fighters");
        }

        private static void AfterTalk(Action action)
        {
            Campaign.Current.ConversationManager.ConversationEndOneShot += action;
        }

        // True while somebody besides the player is still standing.
        private static bool HasFighters()
        {
            return Mission.Current?.PlayerTeam?.ActiveAgents.Any(a => a.IsHuman && a.Character != CharacterObject.PlayerCharacter) == true;
        }

        // Jack's gold is won and has to be shared, or not.
        private static void AddGoldChoice(QuestDialogue lines, CampHunt hunt)
        {
            lines.Npc("won", QuestDialogue.Start, "ce_split", () => lines.IsTalking && hunt.Quest?.IsWon == true);
            lines.Player("share", "ce_split", "ce_shared");
            lines.Player("betray", "ce_split", "ce_warning");
            lines.Npc("warning", "ce_warning", "ce_last_chance");
            lines.Player("betray_sure", "ce_last_chance", "ce_betrayed");
            lines.Player("share_after_all", "ce_last_chance", "ce_shared");
            lines.Npc("shared", "ce_shared", QuestDialogue.Close, null, () => hunt.Quest?.Settle());
            lines.Npc("betrayed", "ce_betrayed", QuestDialogue.Close, null, () => (hunt.Quest as UrcaGoldQuest)?.Betray());
        }

        private bool CanOffer(CampHunt hunt)
        {
            if (_done.Contains(hunt.Key) || hunt.Quest != null)
                return false;
            Settlement camp = hunt.Camp;
            return camp != null && !IsUsedByAnotherQuest(camp);
        }

        private static void AddCampMenu(CampaignGameStarter starter)
        {
            starter.AddGameMenu(CampMenu, "{=!}{CE_QUEST_CAMP}", OpenCampMenu);
            starter.AddGameMenuOption(CampMenu, "ce_quest_attack", "{=!}{CE_QUEST_ATTACK}", CanAttack, PickTroops);
            starter.AddGameMenuOption(CampMenu, "ce_quest_leave", QuestText.Find("leave").ToString(), args =>
            {
                args.optionLeaveType = GameMenuOption.LeaveType.Leave;
                return true;
            }, _ => Leave(), true);
        }

        private static void OpenCampMenu(MenuCallbackArgs args)
        {
            Settlement camp = Settlement.CurrentSettlement;
            if (camp == null || !camp.IsHideout)
                return;
            args.MenuContext.SetBackgroundMeshName(camp.Hideout.WaitMeshName);
            // Falls back on plain words if the quest has just ended.
            CampHunt hunt = CurrentHunt;
            if (hunt != null)
            {
                MBTextManager.SetTextVariable("CE_QUEST_CAMP", QuestText.Find(hunt.TextGroup, camp.Hideout.NextPossibleAttackTime.IsPast ? "camp" : "camp_alert"));
                MBTextManager.SetTextVariable("CE_QUEST_ATTACK", QuestText.Find(hunt.TextGroup, "attack"));
            }
            else
            {
                MBTextManager.SetTextVariable("CE_QUEST_CAMP", QuestText.Find("camp_empty"));
            }

            // The same steps as the base game's hideout menu.
            if (MobileParty.MainParty.CurrentSettlement == null)
                PlayerEncounter.EnterSettlement();
            if (PlayerEncounter.Battle != null)
                PlayerEncounter.Update();
        }

        private static bool CanAttack(MenuCallbackArgs args)
        {
            args.optionLeaveType = GameMenuOption.LeaveType.HostileAction;
            if (CurrentHunt == null || !Settlement.CurrentSettlement.Hideout.NextPossibleAttackTime.IsPast)
                return false;

            int needed = Campaign.Current.Models.BanditDensityModel.GetMinimumTroopCountForHideoutMission(MobileParty.MainParty, true);
            Hero missing = CurrentHunt.Team.FirstOrDefault(h => h.PartyBelongedTo != MobileParty.MainParty || h.IsWounded);
            if (Hero.MainHero.IsWounded)
                Disable(args, QuestText.Find("wounded"));
            else if (MobileParty.MainParty.MemberRoster.TotalHealthyCount < needed)
                Disable(args, QuestText.Find("too_few").SetTextVariable("COUNT", needed));
            else if (missing != null)
                Disable(args, QuestText.Find("missing").SetTextVariable("HERO", missing.Name));
            return true;
        }

        private static void Disable(MenuCallbackArgs args, TextObject reason)
        {
            args.IsEnabled = false;
            args.Tooltip = reason;
        }

        private static void PickTroops(MenuCallbackArgs args)
        {
            BanditDensityModel model = Campaign.Current.Models.BanditDensityModel;
            int most = model.GetMaximumTroopCountForHideoutMission(MobileParty.MainParty, true);
            // The player and the quest's companions always go. The strongest of the rest fill up the group.
            List<CharacterObject> team = CurrentHunt.Team.Select(h => h.CharacterObject).ToList();
            team.Insert(0, CharacterObject.PlayerCharacter);
            FlattenedTroopRoster others = MobileParty.MainParty.MemberRoster.ToFlattenedRoster();
            others.RemoveIf(t => t.IsWounded || team.Contains(t.Troop));
            TroopRoster picked = TroopRoster.CreateDummyTroopRoster();
            foreach (CharacterObject member in team)
                picked.AddToCounts(member, 1);
            picked.Add(MobilePartyHelper.GetStrongestAndPriorTroops(others, most - team.Count, false));
            args.MenuContext.OpenTroopSelection(MobileParty.MainParty.MemberRoster, picked, troop => !team.Contains(troop) && !troop.IsNotTransferableInHideouts,
                Attack, most, model.GetMinimumTroopCountForHideoutMission(MobileParty.MainParty, true));
        }

        // The same steps as the base game's hideout assault, with the full crew.
        private static void Attack(TroopRoster troops)
        {
            Settlement camp = Settlement.CurrentSettlement;
            CampHunt hunt = CurrentHunt;
            if (hunt == null)
                return;
            hunt.Crew.Assemble(camp);
            GameMenu.SwitchToMenu(CampMenu);
            camp.Hideout.SetNextPossibleAttackTime(Campaign.Current.Models.HideoutModel.HideoutHiddenDuration);

            if (PlayerEncounter.IsActive)
            {
                PlayerEncounter.LeaveEncounter = false;
            }
            else
            {
                PlayerEncounter.Start();
                PlayerEncounter.Current.SetupFields(PartyBase.MainParty, camp.Party);
            }
            if (PlayerEncounter.Battle == null)
            {
                PlayerEncounter.StartBattle();
                PlayerEncounter.Update();
            }
            CampaignMission.OpenHideoutBattleMission(QuestCamps.FindScene(hunt, camp), troops?.ToFlattenedRoster(), false);
        }

        private static void Leave()
        {
            if (MobileParty.MainParty.CurrentSettlement != null)
                PlayerEncounter.LeaveSettlement();
            PlayerEncounter.Finish();
            MobileParty.MainParty.SetMoveModeHold();
        }
    }
}
