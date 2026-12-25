#include "RHBuilder.h"
#include "RHEnvironment.h"
#include "RHVisitor.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Sound/SoundBase.h"

static constexpr float FT = 30.48f;
static FVector Cm(const FVector& Feet) { return FVector(Feet.X, -Feet.Y, Feet.Z) * FT; }

ARHBuilder::ARHBuilder() { PrimaryActorTick.bCanEverTick = true; RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root")); }

TArray<ARHBuilder*> ARHBuilder::All(const UObject* World)
{
	TArray<ARHBuilder*> R; if (!World || !World->GetWorld()) return R;
	for (TActorIterator<ARHBuilder> It(World->GetWorld()); It; ++It) R.Add(*It);
	R.Sort([](const ARHBuilder& A, const ARHBuilder& B) { return A.Suffix < B.Suffix; }); return R;
}

ARHBuilder* ARHBuilder::Get(const UObject* World)
{
	const TArray<ARHBuilder*> L = All(World); ARHBuilder* Best = nullptr; float Near = MAX_flt;
	const APawn* P = World ? UGameplayStatics::GetPlayerPawn(World, 0) : nullptr;
	for (ARHBuilder* B : L)
	{
		if (!B->bShown) continue; if (!P) return B;
		const float D = FVector::Dist2D(P->GetActorLocation(), Cm(B->Origin + FVector(B->Size.X / 2, B->Size.Y / 2, 0))); if (D < Near) { Near = D; Best = B; }
	}
	return Best ? Best : (L.IsEmpty() ? nullptr : L[0]);
}

void ARHBuilder::Show(const UObject* World, int32 Which) { const TArray<ARHBuilder*> L = All(World); for (int32 I = 0; I < L.Num(); ++I) L[I]->SetShown(Which < 0 ? !L[I]->bInstead : I == Which); }

int32 ARHBuilder::Showing(const UObject* World)
{
	const TArray<ARHBuilder*> L = All(World); int32 N = 0, First = -1;
	for (int32 I = 0; I < L.Num(); ++I) if (L[I]->bShown) { ++N; if (First < 0) First = I; }
	return N == 1 ? First : -1;
}

void ARHBuilder::SetShown(bool bOn) { if (bOn == bShown) return; bShown = bOn; if (!bOn) Jump(1); Shown = -1; Apply(); }

bool ARHBuilder::Inside(const FVector& World) const { const FVector M = Model(World); return M.X > -1 && M.X < Size.X + 1 && M.Y > -.5f && M.Y < Size.Y + .5f && M.Z < Size.Z; }
bool ARHBuilder::InTheater(const FVector& World) const { const FVector M = Model(World); return Inside(World) && M.X > Theater.X - 1 && M.X < Theater.Z + .7f && M.Y > Theater.Y - 1 && M.Y < Theater.W + .05f && M.Z < -2; }

TArray<FRHPlace> ARHBuilder::Places() const
{
	TArray<FRHPlace> R;
	for (int32 I = 0; I < FMath::Min(PlaceNames.Num(), PlaceSpots.Num()); ++I) R.Add({ PlaceNames[I], Origin + FVector(PlaceSpots[I].X, PlaceSpots[I].Y, PlaceSpots[I].Z), (float)PlaceSpots[I].W });
	return R;
}

void ARHBuilder::Find()
{
	if (bFound) return; bFound = true; const FName H(TEXT("House") + Suffix), P(TEXT("Pieces") + Suffix);
	for (TActorIterator<AActor> It(GetWorld()); It; ++It) { if (It->ActorHasTag(H)) House.Add(*It); if (It->ActorHasTag(P)) Pieces.Add(*It); }
}

void ARHBuilder::BeginPlay() { Super::BeginPlay(); bRealSkin = ARHEnvironment::RayTracedMode(); bShown = !bInstead; Find(); Apply(); }

void ARHBuilder::Toggle() { bPause = false; Target = Target > .5f ? 0 : 1; if (Target < .5f) StepBack(); }
void ARHBuilder::Jump(float To) { Build = Target = FMath::Clamp(To, 0.f, 1.f); Yard = Build < 1 ? 1 : 0; Apply(); }

/** Out of the house and the stone yards, to where the whole site can be seen: on the ground south of the house, facing it. */
void ARHBuilder::StepBack()
{
	ARHVisitor* V = Cast<ARHVisitor>(UGameplayStatics::GetPlayerPawn(this, 0)); if (!V) return;
	const FVector P = V->GetActorLocation(); const float X = P.X / FT, Y = -P.Y / FT;
	if (X < YardBox.X || X > YardBox.Z || Y < YardBox.Y || Y > YardBox.W) return;
	FVector At = Cm(Origin + FVector(Size.X / 2, -FMath::Min(148.f, 1.32f * Size.X), -1.6f));       /* nearer for a short house: at 148 ft a hemlock stood in front of v3 */ FHitResult Hit; FCollisionQueryParams Q; Q.AddIgnoredActor(V);
	if (GetWorld()->LineTraceSingleByChannel(Hit, At + FVector(0, 0, 300 * FT), At - FVector(0, 0, 100 * FT), ECC_Visibility, Q)) At = Hit.ImpactPoint;
	V->PutAt(At, -90, 6);      // north, to the house (Unreal yaw: -Y is north)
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
			// round the middle of the plan, rising towards the ridge
			const float A = FMath::FRandRange(0.f, 2 * PI); const FVector At = Cm(Origin + FVector(Size.X / 2 + Size.X * .54f * FMath::Cos(A), Size.Y / 2 + Size.Y * .62f * FMath::Sin(A), (Size.Z - 8) * Build));
			UGameplayStatics::PlaySoundAtLocation(this, StoneSounds[FMath::RandRange(0, StoneSounds.Num() - 1)], At, FMath::FRandRange(.25f, .7f), FMath::FRandRange(.8f, 1.2f)); NextKnock = FMath::FRandRange(.05f, .22f);
		}
	}
	if (bMoving || Shown < 0 || (Yard > 0 && Yard < 1) || (bShown && (Build >= 1) != (Shown == 1))) Apply();
}

void ARHBuilder::Apply()
{
	Find();
	if (Params) { UKismetMaterialLibrary::SetScalarParameterValue(this, Params, FName(TEXT("Build") + Suffix), Build); UKismetMaterialLibrary::SetScalarParameterValue(this, Params, FName(TEXT("Yard") + Suffix), FMath::InterpEaseInOut(0.f, 1.f, Yard, 2.f)); }
	const int32 Want = !bShown ? 2 : Build >= 1 ? 1 : 0; if (Want == Shown) return; Shown = Want;
	// On the monitor the finished outside is the interlocking blocks themselves. The headset shows the simpler stones, which carry the baked light.
	// A hidden house leaves its apron and walk (tag Site), so the ground is whole; what its apron leaves open (basement, areaway) is closed by a cover (tag Cover)
	for (AActor* A : House) { const bool bOn = A->ActorHasTag(TEXT("Cover")) ? Want == 2 : Want == 1 || (Want == 2 && A->ActorHasTag(TEXT("Site"))); A->SetActorHiddenInGame(!bOn || (bRealSkin && A->ActorHasTag(TEXT("Twin")))); A->SetActorEnableCollision(bOn); }
	for (AActor* A : Pieces)
	{
		const bool bSkin = bRealSkin && A->ActorHasTag(TEXT("Skin")); A->SetActorHiddenInGame(Want == 2 || (Want == 1 && !bSkin));
		if (bSkin) if (UPrimitiveComponent* C = Cast<UPrimitiveComponent>(A->GetRootComponent())) C->SetVisibleInRayTracing(Want == 1);
	}
}
