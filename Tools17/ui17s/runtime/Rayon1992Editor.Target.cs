using UnrealBuildTool;

public class Rayon1992EditorTarget : TargetRules
{
    public Rayon1992EditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("Rayon1992");
    }
}
