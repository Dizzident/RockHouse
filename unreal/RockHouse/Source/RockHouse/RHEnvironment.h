#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "RHEnvironment.generated.h"

class UAudioComponent; class UDirectionalLightComponent; class UExponentialHeightFogComponent; class UMaterialInstanceDynamic; class UMaterialInterface;
class UMaterialParameterCollection; class UPostProcessComponent; class UProceduralMeshComponent; class URectLightComponent; class USkyAtmosphereComponent; class USkyLightComponent; class USoundBase; class UStaticMeshComponent; class UTexture;

UENUM(BlueprintType) enum class ERHSeason : uint8 { Spring, Summer, Autumn, Winter };
UENUM(BlueprintType) enum class ERHWeather : uint8 { Clear, Cloudy, Rain, Storm, Fog, Snow };

/** Everything that changes outdoors. Each value eases towards its target, and materials read the result from one parameter collection. */
USTRUCT()
struct FRHState
{
	GENERATED_BODY()
	float Spring = 0, Autumn = 0, LeafDrop = 0, Snow = 0, TreeSnow = 0, Ice = 0;		// season
	float Cloud = .15f, Rain = 0, SnowFall = 0, Wet = 0, Fog = .1f, Wind = .3f, Storm = 0;	// weather
	float Hour = 10.5f, Lamps = 1;
};

UCLASS()
class ROCKHOUSE_API ARHEnvironment : public AActor
{
	GENERATED_BODY()
public:
	ARHEnvironment();
	/** True on the monitor with ray tracing; false in the headset and in fast mode. */
	static bool RayTracedMode();
	static ARHEnvironment* Get(const UObject* World);
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;

	UFUNCTION(BlueprintCallable, Category = "RockHouse") void SetSeason(ERHSeason S);
	UFUNCTION(BlueprintCallable, Category = "RockHouse") void SetWeather(ERHWeather W);
	UFUNCTION(BlueprintCallable, Category = "RockHouse") void SetHour(float H);
	UFUNCTION(BlueprintCallable, Category = "RockHouse") void SetLamps(bool bOn);
	UFUNCTION(BlueprintCallable, Category = "RockHouse") void Strike(float Distance = 0);
	/** Jump to the targets without easing. */
	void Settle();

	ERHSeason Season = ERHSeason::Summer;
	ERHWeather Weather = ERHWeather::Clear;
	FRHState Now, Want;
	bool bPassTime = false;

	UPROPERTY(EditAnywhere, Category = "RockHouse") TObjectPtr<UMaterialParameterCollection> Params;
	UPROPERTY(EditAnywhere, Category = "RockHouse") TObjectPtr<UMaterialInterface> RainMaterial;
	UPROPERTY(EditAnywhere, Category = "RockHouse") TObjectPtr<UMaterialInterface> SnowMaterial;
	UPROPERTY(EditAnywhere, Category = "RockHouse") TObjectPtr<UMaterialInterface> BoltMaterial;
	/** Windows and glass guards carry GlassFast (unlit, for the headset); with ray tracing BeginPlay swaps in GlassLit (thin translucent, Lumen reflections). */
	UPROPERTY(EditAnywhere, Category = "RockHouse") TObjectPtr<UMaterialInterface> GlassFast;
	UPROPERTY(EditAnywhere, Category = "RockHouse") TObjectPtr<UMaterialInterface> GlassLit;
	/** Other glass swapped the same way, pair by pair: v3's switchable and frosted panes (materials.privacy_glass). */
	UPROPERTY(EditAnywhere, Category = "RockHouse") TArray<TObjectPtr<UMaterialInterface>> MoreFast;
	UPROPERTY(EditAnywhere, Category = "RockHouse") TArray<TObjectPtr<UMaterialInterface>> MoreLit;
	/** v3's switchable glass: frosted (the state without power, so the default) or clear. */
	bool bPrivate = true;
	/** Blender's AgX view with the Medium High Contrast look, as a grading LUT on top of Unreal's tone curve (Scripts/look_lut.py). -RHNoLook leaves Unreal's own look. */
	UPROPERTY(EditAnywhere, Category = "RockHouse") TObjectPtr<UTexture> LookLUT;
	UPROPERTY(EditAnywhere, Category = "RockHouse") TObjectPtr<USoundBase> RainSound;
	UPROPERTY(EditAnywhere, Category = "RockHouse") TObjectPtr<USoundBase> WindSound;
	UPROPERTY(EditAnywhere, Category = "RockHouse") TObjectPtr<USoundBase> BirdSound;
	UPROPERTY(EditAnywhere, Category = "RockHouse") TObjectPtr<USoundBase> NightSound;
	UPROPERTY(EditAnywhere, Category = "RockHouse") TArray<TObjectPtr<USoundBase>> ThunderNear;
	UPROPERTY(EditAnywhere, Category = "RockHouse") TArray<TObjectPtr<USoundBase>> ThunderFar;

	/** Lamp positions in model feet; W = lamp size in metres. Power in watts of the Blender scene. Only used when light is ray traced live. */
	UPROPERTY(EditAnywhere, Category = "RockHouse") TArray<FVector4> LampSpots;
	UPROPERTY(EditAnywhere, Category = "RockHouse") TArray<float> LampWatts;
	UPROPERTY(EditAnywhere, Category = "RockHouse") float LampGain = 1;
	bool bRayTraced = false;

	UPROPERTY(VisibleAnywhere, Category = "RockHouse") TObjectPtr<UDirectionalLightComponent> Sun;
	UPROPERTY(VisibleAnywhere, Category = "RockHouse") TObjectPtr<USkyLightComponent> Sky;
	UPROPERTY(VisibleAnywhere, Category = "RockHouse") TObjectPtr<USkyAtmosphereComponent> Atmosphere;
	UPROPERTY(VisibleAnywhere, Category = "RockHouse") TObjectPtr<UExponentialHeightFogComponent> HeightFog;
	UPROPERTY(VisibleAnywhere, Category = "RockHouse") TObjectPtr<UPostProcessComponent> Post;
	UPROPERTY(VisibleAnywhere, Category = "RockHouse") TObjectPtr<UStaticMeshComponent> Dome;

private:
	UPROPERTY() TObjectPtr<UProceduralMeshComponent> RainMesh;
	UPROPERTY() TObjectPtr<UProceduralMeshComponent> SnowMesh;
	UPROPERTY() TObjectPtr<UProceduralMeshComponent> Bolt;
	UPROPERTY() TArray<TObjectPtr<URectLightComponent>> Lamps;
	void BuildLamps();
	UPROPERTY() TObjectPtr<UAudioComponent> RainAudio;
	UPROPERTY() TObjectPtr<UAudioComponent> WindAudio;
	UPROPERTY() TObjectPtr<UAudioComponent> BirdAudio;
	UPROPERTY() TObjectPtr<UAudioComponent> NightAudio;

	void BuildPrecipitation(UProceduralMeshComponent* M, int32 Count, int32 Seed);
	void BuildBolt(FVector From, FVector To);
	void UpdateTargets();
	void UpdateLight(FVector Eye);
	void UpdateSound(FVector Eye, float Dt);
	void Scalar(FName N, float V);
	void Color(FName N, FLinearColor V);

	float Privacy = 1;
	float Flash = 0, FlashAge = 100, NextStrike = 4, Indoors = 0, Cinema = 0, WindPhase = 0, RainPhase = 0; FVector FlashFrom = FVector::ZeroVector; FRandomStream Rand;
};
