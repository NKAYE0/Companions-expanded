using System;
using System.Collections.Generic;
using System.Linq;
using Helpers;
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

namespace CompanionsExpanded
{
    // Runs every quest that has a hidden camp: the dialogue, finding the camp and the fight.
    internal class CampQuestBehavior : CampaignBehaviorBase
    {
        public const string CampMenu = "ce_quest_camp";

        // How often the map is checked, in seconds.
        private const float CheckEvery = 0.2f;

        // The quests that are over, and the ones whose companion has already spoken up after the fight.
        private readonly HashSet<string> _done = new HashSet<string>();
        private readonly HashSet<string> _talked = new HashSet<string>();
        private bool _hasFailed;
        private float _sinceCheck;

        private static CampQuestBehavior Instance => Campaign.Current?.GetCampaignBehavior<CampQuestBehavior>();

        public override void RegisterEvents()
        {
            CampaignEvents.OnSessionLaunchedEvent.AddNonSerializedListener(this, OnSessionLaunched);
            CampaignEvents.TickEvent.AddNonSerializedListener(this, OnTick);
            CampaignEvents.HourlyTickEvent.AddNonSerializedListener(this, OnHourlyTick);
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

        // The quest camp the player is at now, or null.
        public static CampHunt CurrentHunt => FindHunt(Settlement.CurrentSettlement);

        // True for the hideouts that ordinary bandits must leave alone.
        public static bool IsReserved(Settlement settlement)
        {
            return CampHunt.All.Any(h => h.Camp == settlement && (h.Quest != null || Instance != null && !Instance._done.Contains(h.Key)));
        }

        // True when the base game or another mod has its own quest at the hideout.
        private static bool IsUsedByAnotherQuest(Settlement camp)
        {
            return camp.Parties.Any(p => p.IsCurrentlyUsedByAQuest) || Campaign.Current.QuestManager.TrackedObjects.ContainsKey(camp);
        }

        private void OnHourlyTick()
        {
            foreach (CampHunt hunt in CampHunt.All)
            {
                try
                {
                    CampQuest quest = hunt.Quest;
                    if (quest == null)
                        KeepCampEmpty(hunt);
                    else if (!quest.IsSettled)
                        WatchQuest(hunt, quest);
                }
                catch (Exception e)
                {
                    SubModule.Log("hourly check failed for quest " + hunt.Key + ": " + e);
                }
            }
        }

        // Before the quest the camp stays empty and out of sight.
        private void KeepCampEmpty(CampHunt hunt)
        {
            Settlement camp = _done.Contains(hunt.Key) ? null : QuestCamps.Find(hunt);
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
                quest.LoseCompanion();
                EndHunt(hunt, camp);
            }
            else if (quest.IsFound && (!quest.Camp.IsVisible || !quest.Camp.Hideout.IsInfested))
            {
                hunt.Crew.Assemble(quest.Camp);
                quest.Camp.IsVisible = true;
            }
        }

        private void EndHunt(CampHunt hunt, Settlement camp)
        {
            _done.Add(hunt.Key);
            hunt.Crew.Disband();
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
            foreach (CampHunt hunt in CampHunt.All)
            {
                CampQuest quest = hunt.Quest;
                if (quest == null)
                    continue;
                if (!QuestMap.IsFree())
                    return;

                if (quest.IsSearching)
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

        // The camp has no marker, so the player has to pass close by.
        private static void LookForCamp(CampHunt hunt, CampQuest quest)
        {
            Settlement camp = quest.Camp;
            float range = MathF.Clamp(Campaign.Current.Models.MapVisibilityModel.GetHideoutSpottingDistance() * 0.5f, 4f, 8f);
            if (MobileParty.MainParty.GetPosition2D.DistanceSquared(camp.GetPosition2D) > range * range)
                return;

            hunt.Crew.Assemble(camp);
            camp.IsVisible = true;
            quest.Discover();
            CampaignEventDispatcher.Instance.OnHideoutSpotted(PartyBase.MainParty, camp.Party);
            MBInformationManager.AddQuickInformation(QuestText.Find(hunt.TextGroup, "spotted"), 0, quest.QuestGiver?.CharacterObject);
        }

        private void OnHideoutBattleCompleted(BattleSideEnum winner, HideoutEventComponent battle, HideoutEventComponent.HideoutBattleEndState state)
        {
            CampHunt hunt = FindHunt(battle.MapEvent.MapEventSettlement);
            if (hunt == null || !battle.MapEvent.IsPlayerMapEvent || winner != BattleSideEnum.Attacker)
                return;
            _talked.Remove(hunt.Key);
            hunt.Quest.Win();
        }

        private void OnSessionLaunched(CampaignGameStarter starter)
        {
            foreach (CampHunt hunt in CampHunt.All)
                AddDialogue(starter, hunt);
            AddCampMenu(starter);
        }

        private void AddDialogue(CampaignGameStarter starter, CampHunt hunt)
        {
            QuestDialogue lines = new QuestDialogue(starter, hunt.TextGroup, hunt.CompanionId, text =>
            {
                Settlement camp = hunt.Camp;
                if (camp != null)
                    text.SetTextVariable("REGION", QuestText.Region(hunt.TextGroup, camp)).SetTextVariable("LANDMARK", QuestText.Landmark(camp));
            });
            lines.AddOffer(() => CanOffer(hunt), () => hunt.Begin(Hero.OneToOneConversationHero));

            // The player can ask again while searching.
            lines.Player("remind", QuestDialogue.MainOptions, "ce_reminded", () => lines.IsTalking && hunt.Quest is CampQuest quest && (quest.IsSearching || quest.IsFound));
            lines.Npc("reminded_found", "ce_reminded", QuestDialogue.MainOptions, () => hunt.Quest?.IsFound == true);
            lines.Npc("reminded_clue", "ce_reminded", QuestDialogue.MainOptions, () => hunt.Quest?.HasClue == true);
            lines.Npc("reminded", "ce_reminded", QuestDialogue.MainOptions, () => hunt.Quest is CampQuest quest && quest.IsSearching && !quest.HasClue);

            // The enemy leader's words before the last fight. The base game's own replies follow.
            lines.Npc("leader", QuestDialogue.Start, "bandit_hideout_defender", () => CharacterObject.OneToOneConversationCharacter?.StringId == hunt.Crew.LeaderId && CurrentHunt == hunt);

            if (hunt.Key == CampHunt.Jack)
                AddGoldChoice(lines, hunt);
            else
                lines.AddEnding(() => hunt.Quest?.IsWon == true, () => hunt.Quest?.Settle());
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
            Settlement camp = QuestCamps.Find(hunt);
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
            if (Hero.MainHero.IsWounded)
                Disable(args, QuestText.Find("wounded"));
            else if (MobileParty.MainParty.MemberRoster.TotalHealthyCount < needed)
                Disable(args, QuestText.Find("too_few").SetTextVariable("COUNT", needed));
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
            TroopRoster picked = TroopRoster.CreateDummyTroopRoster();
            picked.Add(MobilePartyHelper.GetStrongestAndPriorTroops(MobileParty.MainParty, most, true));
            args.MenuContext.OpenTroopSelection(MobileParty.MainParty.MemberRoster, picked, troop => !troop.IsPlayerCharacter && !troop.IsNotTransferableInHideouts,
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
