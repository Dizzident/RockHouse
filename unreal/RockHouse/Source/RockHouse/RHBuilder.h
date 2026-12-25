#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "RHBuilder.generated.h"

class UMaterialParameterCollection; class USoundBase;

/** A named spot to stand, in world feet (x east, y north, floor z), and a yaw anticlockwise from east. */
struct FRHPlace { FString Name; FVector Feet; float Yaw; };

/** One house: shows or hides it, takes it apart into its stones and steel members, and puts it back together.
 *  The world can hold several, side by side (v2 at the origin, the frozen v1 to the east); each has its own builder, set up by Scripts/build_world.py.
 *  The finished house and the loose pieces are separate actors, told apart by tag (House<Suffix>, Pieces<Suffix>). The pieces move in their material (M_Piece), driven by one number (Build<Suffix>). */
UCLASS()
class ROCKHOUSE_API ARHBuilder : public AActor
{
	GENERATED_BODY()
public:
	ARHBuilder();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	/** Every house in the world, v2 first. */
	static TArray<ARHBuilder*> All(const UObject* World);
	/** The house in use: the one shown, or with several shown, the one nearest the player. */
	static ARHBuilder* Get(const UObject* World);
	/** Show one house (its index in All) or, with -1, all that can stand side by side. Hidden houses are put back together. */
	static void Show(const UObject* World, int32 Which);
	/** Which house is shown alone, or -1 when all are. */
	static int32 Showing(const UObject* World);
	/** Build if apart, take apart if built. Pressing again part way turns round. */
	UFUNCTION(BlueprintCallable, Category = "RockHouse") void Toggle();
	void Jump(float To);
	bool IsWhole() const { return Build >= 1; }
	bool IsShown() const { return bShown; }
	void SetShown(bool bOn);
	/** World position (cm) to the house's own plan in feet. */
	FVector Model(const FVector& World) const { return FVector(World.X / 30.48f, -World.Y / 30.48f, World.Z / 30.48f) - Origin; }
	/** Inside the walls of the finished house, and in its theater. */
	bool Inside(const FVector& World) const;
	bool InTheater(const FVector& World) const;
	TArray<FRHPlace> Places() const;
	float Build = 1, Target = 1, Seconds = 90; bool bPause = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "RockHouse") TObjectPtr<UMaterialParameterCollection> Params;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "RockHouse") TArray<TObjectPtr<USoundBase>> StoneSounds;
	/** "" for v2, "1" for v1: the tags of its actors and the names of its material parameters end with it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "RockHouse") FString Suffix;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "RockHouse") FString Label = TEXT("v2");
	/** Stands in another house's place (v4 in v3's), so it is never shown side by side, and starts hidden. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "RockHouse") bool bInstead = false;
	/** World feet of the house's plan origin (its south-west corner at the main floor). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "RockHouse") FVector Origin = FVector::ZeroVector;
	/** Length, depth and ridge height, feet. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "RockHouse") FVector Size = FVector(112, 50, 70);
	/** Theater floor plan in plan feet: x0, y0, x1, y1. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "RockHouse") FVector4 Theater = FVector4(0, 0, 36, 24.8);
	/** World feet the stones are spread over while apart (house and yards): x0, y0, x1, y1. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "RockHouse") FVector4 YardBox = FVector4(-140, -110, 250, 170);
	/** Places to go, in plan feet x, y, floor z and yaw. Keys 1..9, 0. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "RockHouse") TArray<FString> PlaceNames;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "RockHouse") TArray<FVector4> PlaceSpots;
private:
	void Apply(); void StepBack(); float Yard = 0, NextKnock = 0; int32 Shown = -1; bool bShown = true;
	UPROPERTY() TArray<TObjectPtr<AActor>> House; UPROPERTY() TArray<TObjectPtr<AActor>> Pieces; bool bRealSkin = false, bFound = false;
	void Find();
};
