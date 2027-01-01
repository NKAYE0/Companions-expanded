using System;
using System.IO;
using System.Reflection;
using System.Runtime.CompilerServices;
using HarmonyLib;
using TaleWorlds.CampaignSystem.ViewModelCollection.Inventory;
using TaleWorlds.Engine.GauntletUI;
using TaleWorlds.GauntletUI;
using TaleWorlds.GauntletUI.BaseTypes;
using TaleWorlds.GauntletUI.Data;
using TaleWorlds.Library;
using TaleWorlds.ModuleManager;
using TaleWorlds.MountAndBlade.GauntletUI.Widgets;
using TaleWorlds.TwoDimension;

namespace CompanionsExpanded
{
    // Draws a special border around the picture of the weapon from Bulma's wish.
    internal static class WishBorder
    {
        private const string Picture = "ce_wish_border.png";

        // How far the border reaches past the picture, so it sits on the edge.
        private const float Overhang = 3f;

        // The item pictures that need the border.
        private static readonly ConditionalWeakTable<object, object> Wished = new ConditionalWeakTable<object, object>();

        // The border already placed on each picture on screen.
        private static readonly ConditionalWeakTable<Widget, Widget> Borders = new ConditionalWeakTable<Widget, Widget>();

        private static AccessTools.FieldRef<GauntletView, IViewModel> _shown;
        private static Sprite _sprite;
        private static bool _inUse;
        private static bool _failed;

        public static void Apply(Harmony harmony)
        {
            MethodInfo refresh = AccessTools.Method(typeof(SPItemVM), nameof(SPItemVM.RefreshWith));
            MethodInfo update = AccessTools.DeclaredMethod(typeof(TextureWidget), "OnUpdate");
            if (refresh == null || update == null)
            {
                SubModule.Log("wish border patch target not found");
                return;
            }
            _shown = AccessTools.FieldRefAccess<GauntletView, IViewModel>("_viewModel");

            HarmonyMethod mark = new HarmonyMethod(typeof(WishBorder), nameof(Mark));
            foreach (ConstructorInfo create in AccessTools.GetDeclaredConstructors(typeof(SPItemVM), false))
                harmony.Patch(create, postfix: mark);
            harmony.Patch(refresh, postfix: mark);
            harmony.Patch(update, postfix: new HarmonyMethod(typeof(WishBorder), nameof(Show)));
        }

        // Remembers the picture of a wished weapon when the inventory lists it.
        private static void Mark(SPItemVM __instance)
        {
            string id = __instance.ItemRosterElement.EquipmentElement.ItemModifier?.StringId;
            if (id == null || !id.StartsWith(Shenron.Prefix) || __instance.ImageIdentifier == null)
                return;
            Wished.GetOrCreateValue(__instance.ImageIdentifier);
            _inUse = true;
        }

        // Shows or hides the border as items move around the screen.
        private static void Show(TextureWidget __instance)
        {
            if (!_inUse || _failed || !(__instance is ImageIdentifierWidget))
                return;
            try
            {
                GauntletView view = __instance.GetComponent<GauntletView>();
                IViewModel shown = view == null ? null : _shown(view);
                bool isWished = shown != null && Wished.TryGetValue(shown, out _);
                if (!Borders.TryGetValue(__instance, out Widget border))
                {
                    if (!isWished)
                        return;
                    border = Create(__instance.Context);
                    Borders.Add(__instance, border);
                    __instance.AddChild(border);
                }
                border.IsVisible = isWished;
            }
            catch (Exception e)
            {
                _failed = true;
                SubModule.Log("wish border failed: " + e);
            }
        }

        private static Widget Create(UIContext context)
        {
            return new Widget(context)
            {
                WidthSizePolicy = SizePolicy.StretchToParent,
                HeightSizePolicy = SizePolicy.StretchToParent,
                MarginLeft = -Overhang,
                MarginRight = -Overhang,
                MarginTop = -Overhang,
                MarginBottom = -Overhang,
                DoNotAcceptEvents = true,
                Sprite = LoadSprite()
            };
        }

        private static Sprite LoadSprite()
        {
            if (_sprite?.Texture != null && _sprite.Texture.IsValid)
                return _sprite;
            string folder = Path.Combine(ModuleHelper.GetModuleFullPath("CompanionsExpanded"), "GUI", "Textures");
            TaleWorlds.Engine.Texture picture = TaleWorlds.Engine.Texture.LoadTextureFromPath(Picture, folder);
            if (picture == null || !picture.IsValid)
                throw new FileNotFoundException(Picture);
            _sprite = new PictureSprite(new Texture(new EngineTexture(picture)), 320, 160);
            return _sprite;
        }

        // A whole picture used as one sprite.
        private sealed class PictureSprite : Sprite
        {
            private readonly Texture _picture;

            public PictureSprite(Texture picture, int width, int height)
                : base("ce_wish_border", width, height, SpriteNinePatchParameters.Empty)
            {
                _picture = picture;
            }

            public override Texture Texture => _picture;

            public override Vec2 GetMinUvs() => Vec2.Zero;

            public override Vec2 GetMaxUvs() => Vec2.One;
        }
    }
}
