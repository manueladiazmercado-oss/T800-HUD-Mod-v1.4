from pathlib import Path
import json, sys

root = Path(sys.argv[1])
# Build environment uses Gradle 8.6 for Fabric Loom 1.6.12 compatibility.

def edit(rel, pairs):
    path = root / rel
    source = path.read_text()
    for old, new in pairs:
        if old not in source:
            raise SystemExit(f"Expected source fragment missing in {rel}: {old[:80]!r}")
        source = source.replace(old, new)
    path.write_text(source)

edit("build.gradle", [
    ("fabric-loom' version '1.14-SNAPSHOT", "fabric-loom' version '1.6.12"),
    ("options.release = 21", "options.release = 17"),
    ("JavaVersion.VERSION_21", "JavaVersion.VERSION_17"),
])
edit("gradle.properties", [
    ("minecraft_version=1.21.11", "minecraft_version=1.20.1"),
    ("loader_version=0.18.4", "loader_version=0.15.11"),
    ("fabric_version=0.141.4+1.21.11", "fabric_version=0.92.2+1.20.1"),
])

metadata = root / "src/main/resources/fabric.mod.json"
data = json.loads(metadata.read_text())
data["depends"].update({
    "fabricloader": ">=0.14.21",
    "minecraft": "~1.20.1",
    "java": ">=17"
})
data["mixins"] = ["t800hud.mixins.json"]
metadata.write_text(json.dumps(data, indent=2) + "\n")

# Legacy Fabric APIs, ResourceLocation, and key categories for 1.20.1.
path = root / "src/main/java/dev/t800/hud/T800HudClient.java"
s = path.read_text()
for line in [
    "import net.fabricmc.fabric.api.client.rendering.v1.hud.HudElementRegistry;\n",
    "import net.fabricmc.fabric.api.client.rendering.v1.hud.VanillaHudElements;\n",
    "import net.fabricmc.fabric.api.resource.v1.ResourceLoader;\n",
    "import net.fabricmc.fabric.api.resource.v1.pack.PackActivationType;\n",
]:
    s = s.replace(line, "")
s = s.replace(
    "import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;\n",
    "import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;\n"
    "import net.fabricmc.fabric.api.client.rendering.v1.HudRenderCallback;\n"
    "import net.fabricmc.fabric.api.resource.ResourceManagerHelper;\n"
    "import net.fabricmc.fabric.api.resource.ResourcePackActivationType;\n"
)
s = s.replace("import net.minecraft.resources.Identifier;", "import net.minecraft.resources.ResourceLocation;")
s = s.replace(
    "    public static final TargetTracker TRACKER = new TargetTracker();",
    "    public static final TargetTracker TRACKER = new TargetTracker();\n"
    "    private static final HudRenderer HUD_RENDERER = new HudRenderer();"
)
packs = {
    "t800_gui": "DEFAULT_ENABLED",
    "t800_food_color": "DEFAULT_ENABLED",
    "t800_food_chrome": "NORMAL",
    "t800_weapons": "DEFAULT_ENABLED",
    "t800_jetpack": "DEFAULT_ENABLED",
    "t800_optics": "DEFAULT_ENABLED",
}
for pack, activation in packs.items():
    import re
    pattern = rf'ResourceLoader\.registerBuiltinPack\(Identifier\.fromNamespaceAndPath\(MOD_ID, "{pack}"\), self,\s*Component\.literal\("[^"]*"\), PackActivationType\.{activation}\);'
    replacement = f'ResourceManagerHelper.registerBuiltinResourcePack(new ResourceLocation(MOD_ID, "{pack}"), self, ResourcePackActivationType.{activation});'
    s, count = re.subn(pattern, replacement, s)
    if count != 1:
        raise SystemExit(f"Could not migrate built-in resource pack registration: {pack}")
s = s.replace(
    'KeyMapping.Category category =\n                KeyMapping.Category.register(Identifier.fromNamespaceAndPath(MOD_ID, "main"));',
    'String category = "key.category.t800hud.main";'
)
old = '''        HudElementRegistry.addLast(Identifier.fromNamespaceAndPath(MOD_ID, "hud"), new HudRenderer());

        // hide the vanilla bars while our custom bars are active
        HudElementRegistry.replaceElement(VanillaHudElements.HEALTH_BAR,
                orig -> (g, dt) -> { if (!hideVanillaBars()) orig.render(g, dt); });
        HudElementRegistry.replaceElement(VanillaHudElements.FOOD_BAR,
                orig -> (g, dt) -> { if (!hideVanillaBars()) orig.render(g, dt); });
        HudElementRegistry.replaceElement(VanillaHudElements.ARMOR_BAR,
                orig -> (g, dt) -> { if (!hideVanillaBars()) orig.render(g, dt); });'''
if old not in s:
    raise SystemExit("Could not locate old HUD registration block")
s = s.replace(old, "        HudRenderCallback.EVENT.register((graphics, tickDelta) -> HUD_RENDERER.render(graphics, tickDelta));")
s = s.replace(
    "private static KeyMapping reg(String name, int key, KeyMapping.Category cat)",
    "private static KeyMapping reg(String name, int key, String cat)"
)
path.write_text(s)

edit("src/main/java/dev/t800/hud/HudRenderer.java", [
    ("import net.fabricmc.fabric.api.client.rendering.v1.hud.HudElement;\n", ""),
    ("import net.minecraft.client.DeltaTracker;\n", ""),
    ("import net.minecraft.client.renderer.RenderPipelines;\n", ""),
    ("import net.minecraft.core.component.DataComponents;\n", ""),
    ("import net.minecraft.resources.Identifier;", "import net.minecraft.resources.ResourceLocation;"),
    ("public class HudRenderer implements HudElement {", "public class HudRenderer {"),
    ('private static final Identifier SKULL = Identifier.fromNamespaceAndPath(T800HudClient.MOD_ID, "textures/gui/skull.png");',
     'private static final ResourceLocation SKULL = new ResourceLocation(T800HudClient.MOD_ID, "textures/gui/skull.png");'),
    ("    @Override\n    public void render(GuiGraphics g, DeltaTracker dt)", "    public void render(GuiGraphics g, float tickDelta)"),
    ("float pt = dt.getGameTimeDeltaPartialTick(true);", "float pt = tickDelta;"),
    ("pushMatrix()", "pushPose()"),
    ("popMatrix()", "popPose()"),
    ("g.pose().translate((float) x, (float) y);", "g.pose().translate(x, y, 0);"),
    ("g.pose().translate((float) dx, (float) dy);", "g.pose().translate(dx, dy, 0);"),
    ("g.pose().scale(0.5f, 0.5f);", "g.pose().scale(0.5f, 0.5f, 1.0f);"),
    ("g.pose().scale(scale, scale);", "g.pose().scale(scale, scale, 1.0f);"),
    ("g.pose().scale(sc, sc);", "g.pose().scale(sc, sc, 1.0f);"),
    ("g.blit(RenderPipelines.GUI_TEXTURED, SKULL, 0, 0, 0f, 0f, 16, 16, 16, 16);",
     "g.blit(SKULL, 0, 0, 0f, 0f, 16, 16, 16, 16);"),
    ("st.get(DataComponents.FOOD)", "st.getItem().getFoodProperties()"),
    ("    static boolean survival(Minecraft mc)", "    public static boolean survival(Minecraft mc)"),
    ("e.getEffect().value()", "e.getEffect()"),
    ("fp.nutrition()", "fp.getNutrition()"),
    ("fp.saturation()", "fp.getSaturationModifier()"),

])


# The 1.21 inventory preview helper had a wider rectangle/scale signature.
# In 1.20.1 it takes center X, bottom Y, size, mouse X/Y and the entity.
hud = root / "src/main/java/dev/t800/hud/HudRenderer.java"
hud_source = hud.read_text()
pattern = r'InventoryScreen\\.renderEntityInInventoryFollowsMouse\\(g,\\s*\\(int\\) x \\+ 2,\\s*\\(int\\) y \\+ 10,\\s*\\(int\\) \\(x \\+ pw - 2\\),\\s*\\(int\\) \\(y \\+ 92\\),.*?,\\s*([A-Za-z_][A-Za-z0-9_]*)\\s*\\);'
hud_source, count = re.subn(
    pattern,
    r'InventoryScreen.renderEntityInInventoryFollowsMouse(g, (int) (x + pw / 2), (int) (y + 92), (int) (pw / 2), 0.0f, 0.0f, \\1);',
    hud_source,
    count=1,
    flags=re.S
)
if count != 1:
    raise SystemExit("Could not migrate HudRenderer inventory entity preview call to the 1.20.1 signature")
hud.write_text(hud_source)

edit("src/main/java/dev/t800/hud/ArmorScreen.java", [
    ("import net.minecraft.core.Holder;", "import net.minecraft.world.item.enchantment.EnchantmentHelper;"),
    ("Object2IntMap.Entry<Holder<Enchantment>>", "java.util.Map.Entry<Enchantment, Integer>"),
    ("st.getEnchantments().entrySet()", "EnchantmentHelper.getEnchantments(st).entrySet()"),
    ("Holder<Enchantment> hd = en.getKey();", "Enchantment hd = en.getKey();"),
    ("Enchantment.getFullname(en.getKey(), en.getIntValue())",
     "en.getKey().getFullname(en.getValue())"),
    ("en.getIntValue()", "en.getValue()"),
    ("hd.is(Enchantments.PROTECTION)", "hd == Enchantments.ALL_DAMAGE_PROTECTION"),
    ("hd.is(Enchantments.FIRE_PROTECTION)", "hd == Enchantments.FIRE_PROTECTION"),
    ("hd.is(Enchantments.BLAST_PROTECTION)", "hd == Enchantments.BLAST_PROTECTION"),
    ("hd.is(Enchantments.PROJECTILE_PROTECTION)", "hd == Enchantments.PROJECTILE_PROTECTION"),
    ("hd.is(Enchantments.FEATHER_FALLING)", "hd == Enchantments.FALL_PROTECTION"),
    ("InventoryScreen.renderEntityInInventoryFollowsMouse(g, mx1, my1, mx2, my2, size, 0.0625f, lookX, lookY, p);",
     "InventoryScreen.renderEntityInInventoryFollowsMouse(g, mx1, my1, mx2, size, lookY, p);"),
])

edit("src/main/java/dev/t800/hud/CombatAI.java", [
    ("Items.MACE", "Items.NETHERITE_AXE"),
])

edit("src/main/java/dev/t800/hud/Sounds.java", [
    ("import net.minecraft.resources.Identifier;", "import net.minecraft.resources.ResourceLocation;"),
    ("Identifier.fromNamespaceAndPath(T800HudClient.MOD_ID, n)",
     "new ResourceLocation(T800HudClient.MOD_ID, n)"),
])

mixin_dir = root / "src/main/java/dev/t800/hud/mixin"
mixin_dir.mkdir(parents=True, exist_ok=True)
(mixin_dir / "InGameHudMixin.java").write_text('''package dev.t800.hud.mixin;

import dev.t800.hud.Config;
import dev.t800.hud.HudRenderer;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Gui;
import net.minecraft.client.gui.GuiGraphics;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(Gui.class)
public abstract class InGameHudMixin {
    @Inject(method = "renderStatusBars", at = @At("HEAD"), cancellable = true)
    private void t800hud$hideVanillaStatusBars(GuiGraphics graphics, CallbackInfo ci) {
        Minecraft mc = Minecraft.getInstance();
        if (Config.hud && Config.customBars && HudRenderer.survival(mc)) ci.cancel();
    }
}
''')
(root / "src/main/resources/t800hud.mixins.json").write_text('''{
  "required": true,
  "package": "dev.t800.hud.mixin",
  "compatibilityLevel": "JAVA_17",
  "client": ["InGameHudMixin"],
  "injectors": { "defaultRequire": 1 }
}
''')
print("Port applied: Minecraft 1.20.1 / Fabric / Java 17")
