using UnrealBuildTool;

public class Rayon1992 : ModuleRules
{
    public Rayon1992(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[] {
            "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput", "Slate", "SlateCore",
            "UMG", "CommonUI", "MoviePlayer", "ApplicationCore", "AudioMixer", "RenderCore", "RHI"
        });
    }
}
