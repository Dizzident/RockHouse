#include "RHEnvironment.h"
#include "RHBuilder.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/RectLightComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/Texture.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "ProceduralMeshComponent.h"
#include "Sound/SoundBase.h"
#include "TimerManager.h"
#include "UObject/UObjectIterator.h"
#include "HAL/IConsoleManager.h"

namespace
{
	constexpr float FT = 30.48f;
	/** Model feet (x east, y north, z up) to Unreal centimetres. Unreal is left-handed, so north is -Y. */
	FVector Ft(float X, float Y, float Z) { return FVector(X * FT, -Y * FT, Z * FT); }
	float Smooth(float A, float B, float X) { const float T = FMath::Clamp((X - A) / (B - A), 0.f, 1.f); return T * T * (3 - 2 * T); }
	void Ease(float& V, float T, float Dt, float Seconds) { V = FMath::FInterpConstantTo(V, T, Dt, 1.f / Seconds); }
}

ARHEnvironment::ARHEnvironment()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;			// after the camera has moved
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Sun = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("Sun")); Sun->SetupAttachment(RootComponent); Sun->SetMobility(EComponentMobility::Movable);
	Sun->SetAtmosphereSunLight(true); Sun->DynamicShadowDistanceMovableLight = 9000; Sun->DynamicShadowCascades = 3; Sun->CascadeDistributionExponent = 2.6f; Sun->LightSourceAngle = .6f;
	Sky = CreateDefaultSubobject<USkyLightComponent>(TEXT("Sky")); Sky->SetupAttachment(RootComponent); Sky->SetMobility(EComponentMobility::Movable); Sky->bRealTimeCapture = true; Sky->bLowerHemisphereIsBlack = false; Sky->LowerHemisphereColor = FLinearColor(.05f, .055f, .04f);
	Atmosphere = CreateDefaultSubobject<USkyAtmosphereComponent>(TEXT("Atmosphere")); Atmosphere->SetupAttachment(RootComponent);
	HeightFog = CreateDefaultSubobject<UExponentialHeightFogComponent>(TEXT("Fog")); HeightFog->SetupAttachment(RootComponent);
	Post = CreateDefaultSubobject<UPostProcessComponent>(TEXT("Post")); Post->SetupAttachment(RootComponent); Post->bUnbound = true;
	Dome = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Dome")); Dome->SetupAttachment(RootComponent); Dome->SetCollisionEnabled(ECollisionEnabled::NoCollision); Dome->SetCastShadow(false); Dome->bVisibleInRayTracing = false; Dome->bAffectDynamicIndirectLighting = false;	// or light rays would hit the dome instead of the sky
	RainMesh = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("RainMesh")); SnowMesh = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("SnowMesh")); Bolt = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("Bolt"));
	for (UProceduralMeshComponent* M : { RainMesh.Get(), SnowMesh.Get(), Bolt.Get() }) { M->SetupAttachment(RootComponent); M->SetUsingAbsoluteLocation(true); M->SetCollisionEnabled(ECollisionEnabled::NoCollision); M->SetCastShadow(false); M->bVisibleInRayTracing = false; M->bAffectDynamicIndirectLighting = false; }
	auto Sound = [this](const TCHAR* N) { UAudioComponent* A = CreateDefaultSubobject<UAudioComponent>(N); A->SetupAttachment(RootComponent); A->bAutoActivate = false; A->bAllowSpatialization = false; return A; };
	RainAudio = Sound(TEXT("RainAudio")); WindAudio = Sound(TEXT("WindAudio")); BirdAudio = Sound(TEXT("BirdAudio")); NightAudio = Sound(TEXT("NightAudio"));
}

ARHEnvironment* ARHEnvironment::Get(const UObject* World) { TActorIterator<ARHEnvironment> It(World->GetWorld()); return It ? *It : nullptr; }

bool ARHEnvironment::RayTracedMode()
{
	const IConsoleVariable* GI = IConsoleManager::Get().FindConsoleVariable(TEXT("r.DynamicGlobalIlluminationMethod")), * Fwd = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ForwardShading"));
	return GI && Fwd && GI->GetInt() == 1 && Fwd->GetInt() == 0;
}

void ARHEnvironment::BeginPlay()
{
	Super::BeginPlay();
	Rand.Initialize(7);
	BuildPrecipitation(RainMesh, 9000, 1); BuildPrecipitation(SnowMesh, 9000, 2);
	RainMesh->SetMaterial(0, RainMaterial); SnowMesh->SetMaterial(0, SnowMaterial);
	auto Play = [](UAudioComponent* A, USoundBase* S) { if (S) { A->SetSound(S); A->SetVolumeMultiplier(.001f); A->Play(); } };
	Play(RainAudio, RainSound); Play(WindAudio, WindSound); Play(BirdAudio, BirdSound); Play(NightAudio, NightSound);
	FPostProcessSettings& P = Post->Settings;
	P.bOverride_AutoExposureMethod = true; P.AutoExposureMethod = AEM_Manual; P.bOverride_AutoExposureApplyPhysicalCameraExposure = true; P.AutoExposureApplyPhysicalCameraExposure = false; P.bOverride_AutoExposureBias = true;
	P.bOverride_VignetteIntensity = true; P.VignetteIntensity = 0;
	if (LookLUT && !FParse::Param(FCommandLine::Get(), TEXT("RHNoLook")))		// the LUT was made for the plain tone curve: no blue correction, no gamut expansion
	{
		P.bOverride_ColorGradingLUT = P.bOverride_ColorGradingIntensity = P.bOverride_BlueCorrection = P.bOverride_ExpandGamut = true; P.ColorGradingLUT = LookLUT; P.ColorGradingIntensity = 1; P.BlueCorrection = 0; P.ExpandGamut = 0;
		// Blender's stills have no bloom; Unreal's default (.675) veils the whole frame and lifts the shadows by about .05. A trace of it stays for the lamp discs.
		float Bloom = .1f; FParse::Value(FCommandLine::Get(), TEXT("RHBloom="), Bloom); P.bOverride_BloomIntensity = true; P.BloomIntensity = Bloom;
	}
	bRayTraced = RayTracedMode(); Scalar("RayTraced", bRayTraced ? 1 : 0);
	TMap<UMaterialInterface*, UMaterialInterface*> Swap; if (GlassFast && GlassLit) Swap.Add(GlassFast, GlassLit);
	for (int32 I = 0; I < FMath::Min(MoreFast.Num(), MoreLit.Num()); ++I) if (MoreFast[I] && MoreLit[I]) Swap.Add(MoreFast[I], MoreLit[I]);
	if (bRayTraced) for (TObjectIterator<UStaticMeshComponent> It; It; ++It) if (It->GetWorld() == GetWorld()) for (int32 I = 0; I < It->GetNumMaterials(); ++I) if (UMaterialInterface** To = Swap.Find(It->GetMaterial(I))) It->SetMaterial(I, *To);
	// Room light stays the path-traced bake, which is cleaner than anything live; rays add the reflections. -RHLiveLamps lights the rooms live instead.
	const bool bLive = bRayTraced && FParse::Param(FCommandLine::Get(), TEXT("RHLiveLamps")); Scalar("Baked", bLive ? 0 : 1); if (bLive) BuildLamps();
	UpdateTargets(); Settle();
}

void ARHEnvironment::BuildLamps()
{
	for (int32 I = 0; I < LampSpots.Num(); ++I)
	{
		const FVector4& P = LampSpots[I]; URectLightComponent* L = NewObject<URectLightComponent>(this); L->SetMobility(EComponentMobility::Movable); L->SetupAttachment(RootComponent); L->SetWorldLocationAndRotation(Ft(P.X, P.Y, P.Z), FRotator(-90, 0, 0));
		L->SetIntensityUnits(ELightUnits::Lumens); L->SetSourceWidth(P.W * 100); L->SetSourceHeight(P.W * 100); L->SetBarnDoorAngle(88); L->SetLightColor(FLinearColor(1, .80f, .60f)); L->SetAttenuationRadius(1100); L->SetCastShadows(true); L->bAllowMegaLights = true; L->RegisterComponent(); Lamps.Add(L);
	}
}

void ARHEnvironment::SetSeason(ERHSeason S) { Season = S; if (S == ERHSeason::Winter && Weather == ERHWeather::Rain) Weather = ERHWeather::Snow; if (S != ERHSeason::Winter && Weather == ERHWeather::Snow && S == ERHSeason::Summer) Weather = ERHWeather::Clear; UpdateTargets(); }
void ARHEnvironment::SetWeather(ERHWeather W) { Weather = W; if (W == ERHWeather::Storm) NextStrike = 2; UpdateTargets(); }
void ARHEnvironment::SetHour(float H) { Want.Hour = Now.Hour = FMath::Fmod(H + 24, 24); }
void ARHEnvironment::SetLamps(bool bOn) { Want.Lamps = bOn ? 1 : 0; }
void ARHEnvironment::Settle() { const float H = Now.Hour; Now = Want; Now.Hour = Want.Hour = H; Privacy = bPrivate ? 1 : 0; }

void ARHEnvironment::UpdateTargets()
{
	const bool bSnowing = Weather == ERHWeather::Snow;
	Want.Spring = Season == ERHSeason::Spring; Want.Autumn = Season == ERHSeason::Autumn; Want.LeafDrop = Season == ERHSeason::Winter ? 1 : Season == ERHSeason::Autumn ? .25f : 0;
	Want.Snow = Season == ERHSeason::Winter ? 1 : bSnowing ? .55f : 0; Want.TreeSnow = bSnowing ? 1 : Season == ERHSeason::Winter ? .45f : 0; Want.Ice = Season == ERHSeason::Winter;
	struct FW { float Cloud, Rain, SnowFall, Wet, Fog, Wind, Storm; };
	static const FW T[] = { { .18f, 0, 0, 0, .10f, .25f, 0 }, { .80f, 0, 0, 0, .18f, .40f, 0 }, { .95f, .65f, 0, 1, .40f, .50f, 0 }, { 1, 1, 0, 1, .50f, 1, 1 }, { .85f, 0, 0, .35f, 1, .08f, 0 }, { .95f, 0, 1, 0, .55f, .35f, 0 } };
	const FW& W = T[(int32)Weather]; Want.Cloud = W.Cloud; Want.Rain = W.Rain; Want.SnowFall = W.SnowFall; Want.Wet = W.Wet; Want.Fog = W.Fog; Want.Wind = W.Wind; Want.Storm = W.Storm;
}

void ARHEnvironment::Scalar(FName N, float V) { if (Params) if (UMaterialParameterCollectionInstance* I = GetWorld()->GetParameterCollectionInstance(Params)) I->SetScalarParameterValue(N, V); }
void ARHEnvironment::Color(FName N, FLinearColor V) { if (Params) if (UMaterialParameterCollectionInstance* I = GetWorld()->GetParameterCollectionInstance(Params)) I->SetVectorParameterValue(N, V); }

void ARHEnvironment::Tick(float Dt)
{
	Super::Tick(Dt);
	for (auto& P : { TTuple<float*, float, float>{ &Now.Spring, Want.Spring, 5 }, { &Now.Autumn, Want.Autumn, 6 }, { &Now.LeafDrop, Want.LeafDrop, 7 }, { &Now.Snow, Want.Snow, 9 }, { &Now.TreeSnow, Want.TreeSnow, 8 }, { &Now.Ice, Want.Ice, 8 },
		{ &Now.Cloud, Want.Cloud, 6 }, { &Now.Rain, Want.Rain, 5 }, { &Now.SnowFall, Want.SnowFall, 5 }, { &Now.Wet, Want.Wet, Want.Wet > Now.Wet ? 6.f : 20.f }, { &Now.Fog, Want.Fog, 7 }, { &Now.Wind, Want.Wind, 5 }, { &Now.Storm, Want.Storm, 5 }, { &Now.Lamps, Want.Lamps, .6f } })
		Ease(*P.Get<0>(), P.Get<1>(), Dt, P.Get<2>());
	Ease(Privacy, bPrivate ? 1.f : 0.f, Dt, .25f); Scalar("Privacy", Privacy);		// the film switches in a fraction of a second
	if (bPassTime) Now.Hour = Want.Hour = FMath::Fmod(Now.Hour + Dt / 60.f, 24.f);		// one hour a minute

	FVector Eye = Ft(56, 60, 4);
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) if (PC->PlayerCameraManager) Eye = PC->PlayerCameraManager->GetCameraLocation();
	bool bIn = false, bFilm = false; for (const ARHBuilder* B : ARHBuilder::All(this)) if (B->IsShown() && B->IsWhole() && B->Inside(Eye)) { bIn = true; bFilm = B->InTheater(Eye); }
	Indoors = FMath::FInterpTo(Indoors, bIn ? 1.f : 0.f, Dt, 2.f); Cinema = FMath::FInterpTo(Cinema, bFilm ? 1.f : 0.f, Dt, 1.2f);

	// lightning
	FlashAge += Dt; NextStrike -= Dt;
	if (Now.Storm > .5f && NextStrike <= 0) { Strike(); NextStrike = Rand.FRandRange(4, 13); }
	Flash = FlashAge > .9f ? 0 : FMath::Exp(-FlashAge * 7) * (.55f + .45f * FMath::Sin(FlashAge * 75)) + (FlashAge > .22f && FlashAge < .5f ? .7f * FMath::Exp(-(FlashAge - .22f) * 12) : 0);
	Bolt->SetVisibility(FlashAge < .5f && Flash > .08f);

	WindPhase += Dt * (.4f + Now.Wind * 1.6f); RainPhase += Dt;
	UpdateLight(Eye); UpdateSound(Eye, Dt);
	RainMesh->SetWorldLocation(Eye); SnowMesh->SetWorldLocation(Eye); RainMesh->SetVisibility(Now.Rain > .01f); SnowMesh->SetVisibility(Now.SnowFall > .01f); Dome->SetWorldLocation(FVector(Eye.X, Eye.Y, 0));
	Scalar("Spring", Now.Spring); Scalar("Autumn", Now.Autumn); Scalar("LeafDrop", Now.LeafDrop); Scalar("Snow", Now.Snow); Scalar("TreeSnow", Now.TreeSnow); Scalar("Ice", Now.Ice); Scalar("Cloud", Now.Cloud); Scalar("Rain", Now.Rain);
	Scalar("SnowFall", Now.SnowFall); Scalar("Wet", Now.Wet); Scalar("Wind", Now.Wind); Scalar("WindPhase", WindPhase); Scalar("RainPhase", RainPhase); Scalar("Storm", Now.Storm); Scalar("Flash", Flash); Scalar("Lamps", Now.Lamps);
	Color("Eye", FLinearColor(Eye.X, Eye.Y, Eye.Z));
}

void ARHEnvironment::UpdateLight(FVector Eye)
{
	// Sun path for 45 degrees north: declination by season, noon to the south
	const float Dec = Season == ERHSeason::Winter ? -21 : Season == ERHSeason::Summer ? 22 : Season == ERHSeason::Autumn ? -6 : 8;
	const float H = FMath::DegreesToRadians((Now.Hour - 12.4f) * 15), D = FMath::DegreesToRadians(Dec), L = FMath::DegreesToRadians(45.f);
	const float E = -FMath::Cos(D) * FMath::Sin(H), N = FMath::Cos(L) * FMath::Sin(D) - FMath::Sin(L) * FMath::Cos(D) * FMath::Cos(H), U = FMath::Sin(L) * FMath::Sin(D) + FMath::Cos(L) * FMath::Cos(D) * FMath::Cos(H);
	const FVector ToSun(E, -N, U);											// towards the sun, Unreal axes
	const float Day = Smooth(-.10f, .22f, U), Up = Smooth(-.02f, .10f, U), Overcast = Smooth(.35f, .95f, Now.Cloud);
	const FLinearColor Warm = FMath::Lerp(FLinearColor(1, .52f, .24f), FLinearColor(1, .95f, .88f), Smooth(.02f, .45f, U));
	const bool bMoon = U < -.03f; const FVector ToMoon = FVector(-.35f, .62f, .70f).GetSafeNormal();
	float Power = bMoon ? .16f * (1 - .9f * Overcast) : 7.5f * Up * (1 - .97f * Overcast); FVector Dir = bMoon ? ToMoon : ToSun; FLinearColor C = bMoon ? FLinearColor(.62f, .75f, 1) : Warm;
	if (Flash > .05f && Overcast > .8f) { Power = 9 * Flash; Dir = (FlashFrom - Eye).GetSafeNormal(); C = FLinearColor(.75f, .83f, 1); }	// the overcast sun is nearly off, so lightning borrows it, shadows included
	Sun->SetWorldRotation((-Dir).Rotation()); Sun->SetIntensity(Power); Sun->SetLightColor(C);
	const float SkyLevel = FMath::Lerp(.035f, 1.f, Day) * (1 + 1.1f * Flash) + .45f * Flash * (1 - Day);
	Sky->SetIntensity(FMath::Lerp(1.f, 1.25f, Overcast) * (1 + 1.2f * Flash * Day));
	// Colour that multiplies the baked sky light inside and on the stone
	FLinearColor SkyCol = FMath::Lerp(FLinearColor(.50f, .68f, 1.0f), FLinearColor(.62f, .66f, .72f), Overcast); SkyCol = FMath::Lerp(SkyCol, FLinearColor(.95f, .62f, .48f), .45f * (1 - Smooth(.05f, .35f, U)) * Day * (1 - Overcast)); SkyCol = FMath::Lerp(FLinearColor(.30f, .42f, .85f), SkyCol, Day);
	const float SkyPower = FMath::Lerp(1.15f, .85f, Overcast) * FMath::Lerp(1.f, .40f, Now.Storm);
	Color("SkyColor", SkyCol * (SkyPower * SkyLevel)); Scalar("SunUp", Up * (1 - Overcast)); Scalar("Day", Day); Color("ToSun", FLinearColor(ToSun.X, ToSun.Y, ToSun.Z)); Color("ToMoon", FLinearColor(ToMoon.X, ToMoon.Y, ToMoon.Z)); Color("SunColor", C * Power); Color("LampColor", FLinearColor(.94f, 1, 1.10f) * Now.Lamps);
	for (int32 I = 0; I < Lamps.Num(); ++I) { Lamps[I]->SetIntensity(LampWatts[I] * LampGain * Now.Lamps); Lamps[I]->SetVisibility(Now.Lamps > .01f); }
	// fog
	HeightFog->SetFogDensity(.0015f + .05f * FMath::Pow(Now.Fog, 2.6f)); HeightFog->SetFogHeightFalloff(FMath::Lerp(.12f, .03f, Now.Fog)); HeightFog->SetFogInscatteringColor(SkyCol * (.62f * SkyPower * SkyLevel)); HeightFog->SetFogMaxOpacity(.97f);
	HeightFog->SetStartDistance(0); HeightFog->SetRelativeLocation(FVector(0, 0, -500));
	// eyes adapt between indoors and out, day and night. Manual exposure multiplies scene light by 2^bias, like Blender's exposure setting: its stills use 0 outside and
	// .6 to 1.1 in lamp-lit rooms, and the game's baked rooms come out .3 EV brighter than Blender's, hence .55 in lamp-lit rooms.
	const float Out = FMath::Lerp(2.4f, 0.f, Day) + .25f * Overcast * Day, In = FMath::Lerp(FMath::Lerp(3.2f, .55f, Now.Lamps), FMath::Lerp(1.6f, .55f, Now.Lamps), Day);
	Post->Settings.AutoExposureBias = FMath::Lerp(Out, In, Indoors) + 1.1f * Cinema;
}

void ARHEnvironment::UpdateSound(FVector Eye, float Dt)
{
	const float In = FMath::Lerp(1.f, .22f, Indoors), Out = 1 - Now.Snow; const float Birds = Smooth(5, 6.5f, Now.Hour) * (1 - Smooth(19, 20.5f, Now.Hour));
	auto Vol = [](UAudioComponent* A, float V) { A->SetVolumeMultiplier(FMath::Max(V, .001f)); };
	Vol(RainAudio, Now.Rain * .9f * In); Vol(WindAudio, FMath::Square(Now.Wind) * .8f * In + .03f); Vol(BirdAudio, Birds * Out * (1 - Now.Rain) * (1 - .6f * Now.Cloud) * .35f * In); Vol(NightAudio, (1 - Birds) * Out * (1 - Now.Rain) * (Season == ERHSeason::Summer ? .35f : .08f) * In);
	for (UAudioComponent* A : { RainAudio.Get(), WindAudio.Get() }) { A->SetLowPassFilterEnabled(true); A->SetLowPassFilterFrequency(FMath::Lerp(18000.f, 900.f, Indoors)); }
}

void ARHEnvironment::BuildPrecipitation(UProceduralMeshComponent* M, int32 Count, int32 Seed)
{
	// One quad per drop. All four corners sit at the same random point of a unit cube; the material wraps the cube around the viewer and spreads the corners.
	FRandomStream R(Seed); TArray<FVector> V, N; TArray<int32> T; TArray<FVector2D> U0, U1, None; TArray<FColor> C; TArray<FProcMeshTangent> G; V.Reserve(Count * 4);
	for (int32 I = 0; I < Count; ++I)
	{
		const FVector P(R.FRand(), R.FRand(), R.FRand()); const float S = R.FRand(), B = V.Num();
		for (const FVector2D& K : { FVector2D(0, 0), FVector2D(1, 0), FVector2D(1, 1), FVector2D(0, 1) }) { V.Add(P); N.Add(FVector::UpVector); U0.Add(K); U1.Add(FVector2D(S, (float)I / Count)); }
		for (int32 K : { 0, 1, 2, 0, 2, 3 }) T.Add(B + K);
	}
	M->CreateMeshSection(0, V, T, N, U0, U1, None, None, C, G, false); M->SetBoundsScale(4000);
}

void ARHEnvironment::Strike(float Distance)
{
	FVector Eye = Ft(56, 60, 4); FRotator Look = FRotator::ZeroRotator;
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) if (PC->PlayerCameraManager) { Eye = PC->PlayerCameraManager->GetCameraLocation(); Look = PC->PlayerCameraManager->GetCameraRotation(); }
	const float Metres = Distance > 0 ? Distance : (Rand.FRand() < .3f ? Rand.FRandRange(260, 600) : Rand.FRandRange(700, 2600));
	const float Yaw = FMath::DegreesToRadians(Look.Yaw + (Distance > 0 ? 12.f : Rand.FRandRange(-60, 60)));			// mostly where the visitor is looking
	const FVector Foot = FVector(Eye.X, Eye.Y, -600) + FVector(FMath::Cos(Yaw), FMath::Sin(Yaw), 0) * Metres * 100, Top = Foot + FVector(Rand.FRandRange(-200, 200), Rand.FRandRange(-200, 200), FMath::Clamp(Metres * .75f, 350.f, 1300.f)) * 100;
	BuildBolt(Top, Foot); FlashFrom = FMath::Lerp(Foot, Top, .6f); FlashAge = 0;
	const TArray<TObjectPtr<USoundBase>>& Set = Metres < 800 ? ThunderNear : ThunderFar; if (Set.IsEmpty()) return;
	USoundBase* S = Set[Rand.RandRange(0, Set.Num() - 1)]; const float Vol = FMath::Clamp(900.f / Metres, .35f, 1.3f) * FMath::Lerp(1.f, .6f, Indoors); FTimerHandle H;
	GetWorldTimerManager().SetTimer(H, [this, S, Vol]() { UGameplayStatics::PlaySound2D(this, S, Vol, Rand.FRandRange(.9f, 1.08f)); }, FMath::Max(.05f, Metres / 343.f), false);	// sound travels 343 m/s
}

void ARHEnvironment::BuildBolt(FVector A, FVector B)
{
	TArray<FVector> V, N; TArray<int32> T; TArray<FVector2D> U, None; TArray<FColor> C; TArray<FProcMeshTangent> G; const FVector Centre = (A + B) / 2;
	FVector Eye = Ft(56, 60, 4); if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) if (PC->PlayerCameraManager) Eye = PC->PlayerCameraManager->GetCameraLocation();
	TFunction<void(FVector, FVector, float, int32)> Branch = [&](FVector P, FVector Q, float W, int32 Depth)
	{
		const int32 Steps = Depth == 0 ? 42 : 16; const float Len = (Q - P).Size(); FVector Last = P;
		for (int32 I = 1; I <= Steps; ++I)
		{
			const float F = (float)I / Steps; FVector X = FMath::Lerp(P, Q, F) + Rand.VRand() * Len * .022f * (I < Steps);
			const FVector Side = FVector::CrossProduct(X - Last, Eye - X).GetSafeNormal() * W * (1 - .6f * F * (Depth > 0)); const int32 K = V.Num();
			for (const FVector& Z : { Last - Side, Last + Side, X + Side, X - Side }) { V.Add(Z - Centre); N.Add(FVector::UpVector); } U.Append({ FVector2D(0, 0), FVector2D(1, 0), FVector2D(1, 1), FVector2D(0, 1) });
			for (int32 J : { 0, 1, 2, 0, 2, 3 }) T.Add(K + J);
			if (Depth < 2 && Rand.FRand() < .17f) Branch(X, X + ((Q - P).GetSafeNormal() + Rand.VRand() * .75f).GetSafeNormal() * Len * Rand.FRandRange(.12f, .34f), W * .45f, Depth + 1);
			Last = X;
		}
	};
	Branch(A, B, FMath::Max(45.f, (Centre - Eye).Size() * .0022f), 0);
	Bolt->ClearAllMeshSections(); Bolt->CreateMeshSection(0, V, T, N, U, None, None, None, C, G, false); Bolt->SetMaterial(0, BoltMaterial); Bolt->SetWorldLocation(Centre);
}
