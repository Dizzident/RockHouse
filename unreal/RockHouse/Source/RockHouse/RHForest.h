#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "RHForest.generated.h"
class UStaticMesh;

/** All the planting. One instanced component per kind of plant, filled by Scripts/build_world.py and saved in the level. */
UCLASS()
class ROCKHOUSE_API ARHForest : public AActor
{
	GENERATED_BODY()
public:
	ARHForest();
	/** Flat list of x, y, z (model feet), yaw in degrees and scale for each plant. */
	UFUNCTION(BlueprintCallable, Category = "RockHouse") void AddKind(UStaticMesh* Mesh, const TArray<float>& Flat, bool bFar);
};
