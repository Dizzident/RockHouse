#include "RHBuilder.h"
#include "RHEnvironment.h"
#include "RHVisitor.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Sound/SoundBase.h"

ARHBuilder::ARHBuilder() { PrimaryActorTick.bCanEverTick = true; RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root")); }
ARHBuilder* ARHBuilder::Get(const UObject* World) { TActorIterator<ARHBuilder> It(World->GetWorld()); return It ? *It : nullptr; }

void ARHBuilder::BeginPlay()
{
	Super::BeginPlay(); bRealSkin = ARHEnvironment::RayTracedMode();
	for (TActorIterator<AActor> It(GetWorld()); It; ++It) { if (It->ActorHasTag(TEXT("House"))) House.Add(*It); if (It->ActorHasTag(TEXT("Pieces"))) Pieces.Add(*It); }
	Apply();
}

void ARHBuilder::Toggle() { bPause = false; Target = Target > .5f ? 0 : 1; if (Target < .5f) StepBack(); }
void ARHBuilder::Jump(float To) { Build = Target = FMath::Clamp(To, 0.f, 1.f); Yard = Build < 1 ? 1 : 0; Apply(); }

/** Out of the house and the stone yards, to where the whole site can be seen. */
void ARHBuilder::StepBack()
{
	ARHVisitor* V = Cast<ARHVisitor>(UGameplayStatics::GetPlayerPawn(this, 0)); if (!V) return;
	const FVector P = V->GetActorLocation(); const float X = P.X / 30.48f, Y = -P.Y / 30.48f;
	if (X > -104 && X < 216 && Y > -88 && Y < 156) V->PutAt(FVector(56, -148, -1.6f) * 30.48f, 90, 6);			// plan 112 x 50 ft, piers to y -17 and 60
}

void ARHBuilder::Tick(float Dt)
{
	Super::Tick(Dt); const bool bMoving = Build != Target && !bPause;
	Yard = FMath::FInterpConstantTo(Yard, Build < 1 || Target < 1 ? 1.f : 0.f, Dt, .7f);
	if (bMoving)
	{
		Build = FMath::FInterpConstantTo(Build, Target, Dt, 1 / FMath::Max(Seconds, 5.f)); NextKnock -= Dt;
		if (NextKnock <= 0 && !StoneSounds.IsEmpty() && Build > .02f && Build < .985f)
		{
			const float A = FMath::FRandRange(0.f, 2 * PI); const FVector At = FVector(56 + 60 * FMath::Cos(A), -(25 + 31 * FMath::Sin(A)), 62 * Build) * 30.48f;		// round the house centre (56, 25), rising towards the ridge (about 64 ft)
			UGameplayStatics::PlaySoundAtLocation(this, StoneSounds[FMath::RandRange(0, StoneSounds.Num() - 1)], At, FMath::FRandRange(.25f, .7f), FMath::FRandRange(.8f, 1.2f)); NextKnock = FMath::FRandRange(.05f, .22f);
		}
	}
	if (bMoving || Shown < 0 || (Yard > 0 && Yard < 1) || (Build >= 1) != (Shown == 1)) Apply();
}

void ARHBuilder::Apply()
{
	if (Params) { UKismetMaterialLibrary::SetScalarParameterValue(this, Params, TEXT("Build"), Build); UKismetMaterialLibrary::SetScalarParameterValue(this, Params, TEXT("Yard"), FMath::InterpEaseInOut(0.f, 1.f, Yard, 2.f)); }
	const int32 Want = Build >= 1 ? 1 : 0; if (Want == Shown) return; Shown = Want;
	// On the monitor the finished outside is the interlocking blocks themselves. The headset shows the simpler stones, which carry the baked light.
	for (AActor* A : House) { A->SetActorHiddenInGame(!Want || (bRealSkin && A->ActorHasTag(TEXT("Twin")))); A->SetActorEnableCollision(Want == 1); }
	for (AActor* A : Pieces)
	{
		const bool bSkin = bRealSkin && A->ActorHasTag(TEXT("Skin")); A->SetActorHiddenInGame(Want == 1 && !bSkin);
		if (bSkin) if (UPrimitiveComponent* C = Cast<UPrimitiveComponent>(A->GetRootComponent())) C->SetVisibleInRayTracing(Want == 1);
	}
}
