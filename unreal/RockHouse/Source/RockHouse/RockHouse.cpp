#include "RockHouse.h"
#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Modules/ModuleManager.h"
#include "RHIGlobals.h"

static bool GHDR = false;
bool RHIsHDR() { return GHDR; }

void RHSetHDRPeak(int32 Nits)
{
	auto Set = [](const TCHAR* N, auto V) { if (IConsoleVariable* C = IConsoleManager::Get().FindConsoleVariable(N)) C->Set(V, ECVF_SetByCode); };
	Set(TEXT("r.HDR.Display.OutputDevice"), Nits > 1000 ? 4 : 3); Set(TEXT("r.HDR.Display.ColorGamut"), 2); Set(TEXT("r.HDR.Display.OverrideOSMaxLuminance"), 1); Set(TEXT("r.HDR.Display.MaxLuminance"), Nits); Set(TEXT("r.HDR.UI.CompositeMode"), 1); Set(TEXT("r.HDR.EnableHDROutput"), 1);
}

int32 RHGetHDRPeak() { const IConsoleVariable* C = IConsoleManager::Get().FindConsoleVariable(TEXT("r.HDR.Display.MaxLuminance")); return C ? C->GetInt() : 0; }

/** Unreal's Vulkan swap chain can present HDR10, but no code on Linux ever reports that HDR is supported. With -hdr this says so before the window is made. */
class FRockHouseModule : public FDefaultGameModuleImpl
{
	virtual void StartupModule() override
	{
#if PLATFORM_LINUX
		if (!FParse::Param(FCommandLine::Get(), TEXT("hdr")) || FParse::Param(FCommandLine::Get(), TEXT("nohdr")) || IsRunningCommandlet()) return;
		GRHISupportsHDROutput = true; GRHIHDRDisplayOutputFormat = PF_A2B10G10R10; GHDR = true; int32 Nits = 840; FParse::Value(FCommandLine::Get(), TEXT("HDRPeak="), Nits); RHSetHDRPeak(Nits);
#endif
	}
};
IMPLEMENT_PRIMARY_GAME_MODULE(FRockHouseModule, RockHouse, "RockHouse");
