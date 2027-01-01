using System;
using TaleWorlds.CampaignSystem;
using TaleWorlds.Core;
using TaleWorlds.Engine;
using TaleWorlds.Library;
using TaleWorlds.Localization;
using TaleWorlds.MountAndBlade.GauntletUI.BodyGenerator;
using TaleWorlds.MountAndBlade.View.Screens;
using TaleWorlds.ScreenSystem;

namespace CompanionsExpanded
{
    // Tells the game which companion the face editor is open for.
    public class CompanionLooksState : GameState
    {
        // Null when the face belongs to somebody from a quest.
        public Hero Companion { get; }

        public CharacterObject Person { get; }

        public override bool IsMenuState => true;

        public CompanionLooksState()
        {
        }

        // The game builds the screen as soon as the state exists, so the companion has to be given here.
        public CompanionLooksState(Hero companion)
        {
            Companion = companion;
            Person = companion.CharacterObject;
        }

        public CompanionLooksState(CharacterObject person)
        {
            Person = person;
        }
    }

    // The game's own face editor, opened for a companion instead of the player.
    [GameStateScreen(typeof(CompanionLooksState))]
    public class CompanionLooksScreen : ScreenBase, IGameStateListener
    {
        private readonly Hero _companion;
        private readonly CharacterObject _person;
        private readonly BodyGeneratorView _editor;

        public CompanionLooksScreen(CompanionLooksState state)
        {
            LoadingWindow.EnableGlobalLoadingWindow();
            _companion = state.Companion;
            _person = state.Person;
            HairColorPatch.Edited = _companion;
            // The game hides the age, weight and build sliders in a campaign unless this is on while the editor is built.
            bool shown = FaceGen.ShowDebugValues;
            FaceGen.ShowDebugValues = true;
            try
            {
                _editor = new BodyGeneratorView(SaveAndClose, GameTexts.FindText("str_done"), Close, GameTexts.FindText("str_cancel"),
                    _person, false, null, null, null, null, null, null, null);
                _editor.DataSource.CanChangeGender = false;
            }
            finally
            {
                FaceGen.ShowDebugValues = shown;
            }
        }

        // Puts the edited face and body on the companion.
        private void SaveAndClose()
        {
            BodyProperties edited = _editor.BodyGen.CurrentBodyProperties;
            if (_companion == null)
            {
                if (!QuestPeople.Save(_person, edited))
                    InformationManager.DisplayMessage(new InformationMessage(new TextObject("{=ce_tool_not_saved}The file could not be saved.").ToString(), Colors.Red));
            }
            else if (_editor.BodyGen.IsFemale == _companion.IsFemale)
            {
                _companion.StaticBodyProperties = edited.StaticProperties;
                _companion.Weight = edited.Weight;
                _companion.Build = edited.Build;
                // Companions are always adults.
                int age = Math.Max(18, (int)edited.Age);
                if (age != (int)_companion.Age)
                    _companion.SetBirthDay(CampaignTime.YearsFromNow(-(age + 0.1f)));
            }
            else
            {
                InformationManager.DisplayMessage(new InformationMessage(new TextObject("{=ce_tool_gender}Not saved. A companion cannot be changed between man and woman here.").ToString(), Colors.Red));
            }
            Close();
        }

        private void Close()
        {
            Game.Current.GameStateManager.PopState();
        }

        protected override void OnInitialize()
        {
            base.OnInitialize();
            Game.Current.GameStateManager.RegisterActiveStateDisableRequest(this);
            AddLayer(_editor.GauntletLayer);
            InformationManager.HideAllMessages();
        }

        protected override void OnFinalize()
        {
            base.OnFinalize();
            HairColorPatch.Edited = null;
            if (LoadingWindow.IsLoadingWindowActive)
                LoadingWindow.DisableGlobalLoadingWindow();
            Game.Current.GameStateManager.UnregisterActiveStateDisableRequest(this);
        }

        protected override void OnActivate()
        {
            base.OnActivate();
            AddLayer(_editor.SceneLayer);
        }

        protected override void OnDeactivate()
        {
            base.OnDeactivate();
            _editor.SceneLayer.SceneView.SetEnable(false);
            _editor.OnFinalize();
            LoadingWindow.EnableGlobalLoadingWindow();
            MBInformationManager.HideInformations();
        }

        protected override void OnFrameTick(float dt)
        {
            base.OnFrameTick(dt);
            _editor.OnTick(dt);
        }

        void IGameStateListener.OnActivate() { }
        void IGameStateListener.OnDeactivate() { }
        void IGameStateListener.OnInitialize() { }
        void IGameStateListener.OnFinalize() { }
    }
}
