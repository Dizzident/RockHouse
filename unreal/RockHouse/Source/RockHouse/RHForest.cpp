#include "RHForest.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"

ARHForest::ARHForest() { RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root")); RootComponent->SetMobility(EComponentMobility::Static); }

void ARHForest::AddKind(UStaticMesh* Mesh, const TArray<float>& F, bool bFar)
{
	if (!Mesh) return;
	const float High = Mesh->GetBoundingBox().GetSize().Z; const bool bTree = High > 250;
	UHierarchicalInstancedStaticMeshComponent* C = NewObject<UHierarchicalInstancedStaticMeshComponent>(this, MakeUniqueObjectName(this, UHierarchicalInstancedStaticMeshComponent::StaticClass(), *(Mesh->GetName() + (bFar ? TEXT("_far") : TEXT("")))));
	C->CreationMethod = EComponentCreationMethod::Instance; C->SetMobility(EComponentMobility::Static); C->SetStaticMesh(Mesh); C->SetupAttachment(RootComponent);
	C->SetCastShadow(!bFar && High > 45); C->SetCullDistances(bFar || bTree ? 0 : High < 60 ? 3500 : 6000, bFar || bTree ? 0 : High < 60 ? 4500 : 9000); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->bEnableDensityScaling = !bTree; C->SetReceivesDecals(false);
	C->bVisibleInRayTracing = false; C->bAffectDynamicIndirectLighting = false;   // ray tracing ignores the leaf cut-outs: every card would be a solid sheet and the woods would go black
	AddInstanceComponent(C); C->RegisterComponent();
	TArray<FTransform> T; T.Reserve(F.Num() / 5); for (int32 I = 0; I + 4 < F.Num(); I += 5) T.Emplace(FRotator(0, -F[I + 3], 0), FVector(F[I], -F[I + 1], F[I + 2]) * 30.48, FVector(F[I + 4]));
	C->AddInstances(T, false, false); C->BuildTreeIfOutdated(false, true);
}
