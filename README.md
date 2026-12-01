# T-800 HUD Mod v1.4

Fabric client-side HUD mod for Minecraft 1.21.11.

## Build

Upload the original source archive as `T800_HUD_Mod_v1.4.zip` to the repository root. The GitHub Actions workflow extracts it, builds the mod with Java 21, and publishes the JAR as the `t800hud-jar` workflow artifact.

The original `assets-pack.zip` must remain beside `build.gradle` inside the extracted project because Gradle reads it during resource processing.
