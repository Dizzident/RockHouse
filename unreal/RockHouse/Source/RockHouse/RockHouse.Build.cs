using UnrealBuildTool;

public class RockHouse : ModuleRules
{
	public RockHouse(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "InputCore", "HeadMountedDisplay", "XRBase", "UMG", "Slate", "SlateCore", "ProceduralMeshComponent", "Json", "RHI", "RenderCore" });
	}
}
