using UnrealBuildTool;

public class Rayon1992Target : TargetRules
{
    public Rayon1992Target(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("Rayon1992");
    }
}
