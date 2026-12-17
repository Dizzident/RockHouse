#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "RHBuilder.generated.h"

class UMaterialParameterCollection; class USoundBase;

/** Takes the house apart into its 7,000 stones and steel members, and puts it back together.
 *  The finished house and the loose pieces are separate actors, told apart by tag. The pieces move in their material (M_Piece), driven by one number. */
UCLASS()
class ROCKHOUSE_API ARHBuilder : public AActor
{
	GENERATED_BODY()
public:
	ARHBuilder();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	static ARHBuilder* Get(const UObject* World);
	/** Build if apart, take apart if built. Pressing again part way turns round. */
	UFUNCTION(BlueprintCallable, Category = "RockHouse") void Toggle();
	void Jump(float To);
	bool IsWhole() const { return Build >= 1; }
	float Build = 1, Target = 1, Seconds = 90; bool bPause = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "RockHouse") TObjectPtr<UMaterialParameterCollection> Params;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "RockHouse") TArray<TObjectPtr<USoundBase>> StoneSounds;
private:
	void Apply(); void StepBack(); float Yard = 0, NextKnock = 0; int32 Shown = -1;
	UPROPERTY() TArray<TObjectPtr<AActor>> House; UPROPERTY() TArray<TObjectPtr<AActor>> Pieces; bool bRealSkin = false;
};
