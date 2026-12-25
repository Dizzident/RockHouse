#include "RHVisitor.h"
#include "RHBuilder.h"
#include "RHEnvironment.h"
#include "RHMenu.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/WidgetComponent.h"
#include "Components/WidgetInteractionComponent.h"
#include "Dom/JsonObject.h"
#include "DynamicRHI.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HeadMountedDisplayFunctionLibrary.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "MotionControllerComponent.h"
#include "ProceduralMeshComponent.h"
#include "GameFramework/WorldSettings.h"
#include "Engine/Engine.h"
#include "Misc/ConfigCacheIni.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UObject/ConstructorHelpers.h"
#include "UnrealClient.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SOverlay.h"
#include "Framework/Application/SlateApplication.h"
#include "Widgets/Text/STextBlock.h"

static constexpr float FT = 30.48f, HALF = 86, WALK = 140;	// cm/s: a real person's strolling pace (owner, 2026-12-22; it was 260, which made the house feel small)
static FVector Ft(const FVector& P) { return FVector(P.X, -P.Y, P.Z) * FT; }

ARHVisitor::ARHVisitor()
{
	PrimaryActorTick.bCanEverTick = true;
	GetCapsuleComponent()->InitCapsuleSize(24, HALF); GetCapsuleComponent()->SetCollisionProfileName(TEXT("Pawn"));
	UCharacterMovementComponent* M = GetCharacterMovement(); M->MaxStepHeight = 40; M->SetWalkableFloorAngle(50); M->MaxWalkSpeed = WALK; M->BrakingDecelerationWalking = 1600; M->MaxAcceleration = 1600; M->bUseFlatBaseForFloorChecks = true; M->PerchRadiusThreshold = 12;
	bUseControllerRotationYaw = false;
	VROrigin = CreateDefaultSubobject<USceneComponent>(TEXT("VROrigin")); VROrigin->SetupAttachment(GetCapsuleComponent()); VROrigin->SetRelativeLocation(FVector(0, 0, -HALF));
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera")); Camera->SetupAttachment(VROrigin); Camera->SetFieldOfView(FOV0);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cyl(TEXT("/Engine/BasicShapes/Cylinder")); static ConstructorHelpers::FObjectFinder<UMaterialInterface> Glow(TEXT("/Game/World/M_Glow")); GlowMaterial = Glow.Object;
	for (int32 I = 0; I < 2; ++I)
	{
		Hand[I] = CreateDefaultSubobject<UMotionControllerComponent>(I ? TEXT("RightHand") : TEXT("LeftHand")); Hand[I]->SetupAttachment(VROrigin); Hand[I]->SetTrackingMotionSource(I ? TEXT("RightAim") : TEXT("LeftAim"));
		HandMesh[I] = CreateDefaultSubobject<UStaticMeshComponent>(I ? TEXT("RightMesh") : TEXT("LeftMesh")); HandMesh[I]->SetupAttachment(Hand[I]); HandMesh[I]->SetStaticMesh(Cyl.Object); HandMesh[I]->SetRelativeScale3D(FVector(.032f, .032f, .12f)); HandMesh[I]->SetRelativeRotation(FRotator(90, 0, 0)); HandMesh[I]->SetRelativeLocation(FVector(-6, 0, 0)); HandMesh[I]->SetCollisionEnabled(ECollisionEnabled::NoCollision); HandMesh[I]->SetVisibility(false);
	}
	Pointer = CreateDefaultSubobject<UWidgetInteractionComponent>(TEXT("Pointer")); Pointer->SetupAttachment(Hand[1]); Pointer->InteractionDistance = 600; Pointer->bShowDebug = false; Pointer->InteractionSource = EWidgetInteractionSource::World;
	Laser = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Laser")); Laser->SetupAttachment(Hand[1]); Laser->SetStaticMesh(Cyl.Object); Laser->SetRelativeScale3D(FVector(.003f, .003f, 1.2f)); Laser->SetRelativeRotation(FRotator(90, 0, 0)); Laser->SetRelativeLocation(FVector(60, 0, 0)); Laser->SetCollisionEnabled(ECollisionEnabled::NoCollision); Laser->SetCastShadow(false); Laser->SetVisibility(false); Laser->SetMaterial(0, GlowMaterial);
	Panel = CreateDefaultSubobject<UWidgetComponent>(TEXT("Panel")); Panel->SetupAttachment(GetCapsuleComponent()); Panel->SetUsingAbsoluteLocation(true); Panel->SetUsingAbsoluteRotation(true); Panel->SetDrawSize(FVector2D(1000, 910)); Panel->SetRelativeScale3D(FVector(.11f)); Panel->SetVisibility(false); Panel->SetCollisionEnabled(ECollisionEnabled::NoCollision); Panel->SetTwoSided(true); Panel->SetCastShadow(false);
	Torch = CreateDefaultSubobject<USpotLightComponent>(TEXT("Torch")); Torch->SetupAttachment(Camera); Torch->SetIntensityUnits(ELightUnits::Unitless); Torch->SetIntensity(9000); Torch->SetAttenuationRadius(2500); Torch->SetOuterConeAngle(28); Torch->SetInnerConeAngle(10); Torch->SetCastShadows(false); Torch->SetVisibility(false);
	Arc = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("Arc")); Arc->SetupAttachment(GetCapsuleComponent()); Arc->SetUsingAbsoluteLocation(true); Arc->SetUsingAbsoluteRotation(true); Arc->SetUsingAbsoluteScale(true); Arc->SetCollisionEnabled(ECollisionEnabled::NoCollision); Arc->SetCastShadow(false);
}

void ARHVisitor::BeginPlay()
{
	Super::BeginPlay();
	bVR = UHeadMountedDisplayFunctionLibrary::IsHeadMountedDisplayEnabled() && !FParse::Param(FCommandLine::Get(), TEXT("nohmd"));
	FString ShotFile; const bool bShots = FParse::Value(FCommandLine::Get(), TEXT("RHShots="), ShotFile);
	if (bVR)
	{
		UHeadMountedDisplayFunctionLibrary::SetTrackingOrigin(EHMDTrackingOrigin::LocalFloor); Camera->bLockToHmd = true; 
		for (UStaticMeshComponent* M : { HandMesh[0].Get(), HandMesh[1].Get() }) M->SetVisibility(true); Torch->AttachToComponent(Hand[1], FAttachmentTransformRules::SnapToTargetNotIncludingScale);
	}
	else { Camera->bLockToHmd = false; float D = FOV0; if (!bShots) GConfig->GetFloat(TEXT("RockHouse"), TEXT("FieldOfView"), D, GGameUserSettingsIni); SetFOV(D); }	// photographs always use the standard view and true size
	float Times = bShots ? 1 : Roomy0; if (!bShots) GConfig->GetFloat(TEXT("RockHouse"), TEXT("HouseScale"), Times, GGameUserSettingsIni); SetRoomy(Times); if (GEngine) GEngine->Exec(GetWorld(), TEXT("r.SetNearClipPlane 5"));	// a smaller body gets closer to the walls
	float Cap = 0; GConfig->GetFloat(TEXT("RockHouse"), TEXT("FrameRateCap"), Cap, GGameUserSettingsIni); if (GEngine && GEngine->GetMaxFPS() <= 0) GEngine->SetMaxFPS(Cap);	// Config/DefaultGameUserSettings.ini; a limit the player has set stays
	SAssignNew(Menu, SRHMenu, this); GoTo(0);
}

bool ARHVisitor::Down(std::initializer_list<FKey> Keys) const { const APlayerController* PC = Cast<APlayerController>(GetController()); if (PC) for (const FKey& K : Keys) if (PC->IsInputKeyDown(K)) return true; return false; }
bool ARHVisitor::Pressed(std::initializer_list<FKey> Keys, FName Id) { const bool D = Down(Keys); bool& H = Held.FindOrAdd(Id); const bool R = D && !H; H = D; return R; }
float ARHVisitor::Axis(std::initializer_list<FKey> Keys) const { const APlayerController* PC = Cast<APlayerController>(GetController()); float B = 0; if (PC) for (const FKey& K : Keys) { const float V = PC->GetInputAnalogKeyState(K); if (FMath::Abs(V) > FMath::Abs(B)) B = V; } return FMath::Abs(B) < .15f ? 0 : B; }

void ARHVisitor::PutAt(FVector Floor, float Yaw, float Pitch)
{
	GetCharacterMovement()->StopMovementImmediately();
	if (bVR) { const float Head = Camera->GetRelativeRotation().Yaw; SetActorRotation(FRotator(0, Yaw - Head, 0)); } else if (Controller) Controller->SetControlRotation(FRotator(Pitch, Yaw, 0));
	SetActorLocation(Floor + FVector(0, 0, HalfHeight() + 3), false, nullptr, ETeleportType::ResetPhysics);
}

void ARHVisitor::GoTo(int32 I) { if (const ARHBuilder* B = ARHBuilder::Get(this)) { const TArray<FRHPlace> P = B->Places(); if (P.IsValidIndex(I)) PutAt(Ft(P[I].Feet), -P[I].Yaw); } }

void ARHVisitor::ShowHouse(int32 Which)
{
	ARHBuilder::Show(this, Which); const TArray<ARHBuilder*> L = ARHBuilder::All(this); if (!L.IsValidIndex(Which)) return;
	const FVector4& Y = L[Which]->YardBox; const FVector P = GetActorLocation() / FT; if (P.X < Y.X || P.X > Y.Z || -P.Y < Y.Y || -P.Y > Y.W) GoTo(0);
}
void ARHVisitor::ToggleTorch() { Torch->SetVisibility(!Torch->IsVisible()); }
bool ARHVisitor::TorchOn() const { return Torch->IsVisible(); }
void ARHVisitor::SetRoomy(float Times, bool bSave)
{
	const float Was = HalfHeight(); Roomy = FMath::Clamp(Times, 1.f, 2.f);
	GetCapsuleComponent()->SetCapsuleSize(24 / Roomy, HalfHeight()); GetCharacterMovement()->PerchRadiusThreshold = 12 / Roomy; AddActorWorldOffset(FVector(0, 0, HalfHeight() - Was), false, nullptr, ETeleportType::TeleportPhysics);	// the feet stay where they are; stairs keep their 40 cm step
	VROrigin->SetRelativeLocation(FVector(VROrigin->GetRelativeLocation().X, VROrigin->GetRelativeLocation().Y, -HalfHeight()));
	if (bVR) { if (AWorldSettings* WS = GetWorldSettings()) WS->WorldToMeters = 100 / Roomy; Panel->SetRelativeScale3D(FVector(.11f / Roomy)); } else Camera->SetRelativeLocation(FVector(0, 0, EyeHeight()));
	if (bSave) { GConfig->SetFloat(TEXT("RockHouse"), TEXT("HouseScale"), Roomy, GGameUserSettingsIni); GConfig->Flush(false, GGameUserSettingsIni); }
}
float ARHVisitor::GetFOV() const { return Camera->FieldOfView; }
void ARHVisitor::SetFOV(float Degrees, bool bSave)
{
	Camera->SetFieldOfView(FMath::Clamp(FMath::RoundToFloat(Degrees), FOVMin, FOVMax));
	if (bSave) { GConfig->SetFloat(TEXT("RockHouse"), TEXT("FieldOfView"), Camera->FieldOfView, GGameUserSettingsIni); GConfig->Flush(false, GGameUserSettingsIni); }
}
void ARHVisitor::Quit() { UKismetSystemLibrary::QuitGame(this, Cast<APlayerController>(GetController()), EQuitPreference::Quit, false); }

void ARHVisitor::ShowMenu(bool bShow)
{
	bMenu = bShow; APlayerController* PC = Cast<APlayerController>(GetController()); if (!PC || !Menu) return;
	if (bVR)
	{
		if (bShow) { FVector F = Camera->GetForwardVector(); F.Z = 0; F.Normalize(); const FVector At = Camera->GetComponentLocation() + (F * 125 - FVector(0, 0, 12)) / Roomy; Panel->SetSlateWidget(Menu); Panel->SetWorldLocationAndRotation(At, (-F).Rotation()); }
		Panel->SetVisibility(bShow); Panel->SetCollisionEnabled(bShow ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision); Panel->SetCollisionResponseToAllChannels(ECR_Ignore); Panel->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block); Laser->SetVisibility(bShow); return;
	}
	UGameViewportClient* G = GetWorld()->GetGameViewport(); if (!G) return;
	if (bShow && !Overlay) { Overlay = SNew(SOverlay) + SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)[SNew(SBox).WidthOverride(1000)[Menu.ToSharedRef()]]; G->AddViewportWidgetContent(Overlay.ToSharedRef(), 10); }
	else if (!bShow && Overlay) { G->RemoveViewportWidgetContent(Overlay.ToSharedRef()); Overlay.Reset(); }
	PC->SetShowMouseCursor(bShow); if (bShow) PC->SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false)); else PC->SetInputMode(FInputModeGameOnly());
}

void ARHVisitor::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!GetController()) return;
	if (const ARHEnvironment* E = ARHEnvironment::Get(this)) { const float K = FMath::Pow(2.f, -E->Post->Settings.AutoExposureBias); Panel->SetTintColorAndOpacity(FLinearColor(K, K, K, 1)); }	// keep the menu equally bright by day and night
	if (GetActorLocation().Z < -45 * FT) GoTo(0);
	if (bVR) TickVR(Dt); else TickDesktop(Dt);
}

void ARHVisitor::TickDesktop(float Dt)
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (Pressed({ EKeys::Tab, EKeys::Gamepad_Special_Right }, "Menu")) ShowMenu(!bMenu);
	if (Pressed({ EKeys::F, EKeys::Gamepad_FaceButton_Top }, "Torch")) ToggleTorch();
	if (Pressed({ EKeys::B, EKeys::Gamepad_FaceButton_Right }, "Build")) if (ARHBuilder* B = ARHBuilder::Get(this)) B->Toggle();
	if (Pressed({ EKeys::G }, "Privacy")) if (ARHEnvironment* E = ARHEnvironment::Get(this)) E->bPrivate = !E->bPrivate;
	if (Pressed({ EKeys::L, EKeys::Gamepad_FaceButton_Left }, "Bolt")) if (ARHEnvironment* E = ARHEnvironment::Get(this)) E->Strike();
	const FKey Num[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine, EKeys::Zero };
	for (int32 I = 0; I < 10; ++I) if (Pressed({ Num[I] }, FName("Place", I + 1))) GoTo(I);
	if (!bMenu)
	{
		float X = 0, Y = 0; PC->GetInputMouseDelta(X, Y); X = X * 1.4f + Axis({ EKeys::Gamepad_RightX }) * 110 * Dt; Y = Y * 1.4f + Axis({ EKeys::Gamepad_RightY }) * 80 * Dt;
		FRotator R = PC->GetControlRotation(); R.Yaw += X; R.Pitch = FMath::Clamp(FRotator::NormalizeAxis(R.Pitch) + Y, -85.f, 85.f); PC->SetControlRotation(R);
		const FRotator Flat(0, R.Yaw, 0); const float Fwd = Down({ EKeys::W, EKeys::Up }) - Down({ EKeys::S, EKeys::Down }) + Axis({ EKeys::Gamepad_LeftY }), Side = Down({ EKeys::D, EKeys::Right }) - Down({ EKeys::A, EKeys::Left }) + Axis({ EKeys::Gamepad_LeftX });
		GetCharacterMovement()->MaxWalkSpeed = Down({ EKeys::LeftShift, EKeys::Gamepad_LeftShoulder }) ? 620 / Roomy : WALK / Roomy;
		AddMovementInput(Flat.Vector(), Fwd); AddMovementInput(FRotationMatrix(Flat).GetUnitAxis(EAxis::Y), Side);
	}
	Camera->SetWorldRotation(PC->GetControlRotation());
}

void ARHVisitor::TickVR(float Dt)
{
	// Real steps: bring the body under the head, then take the same step out of the tracking origin
	const FVector Body = GetActorLocation(), Head = Camera->GetComponentLocation(); const FVector Gap(Head.X - Body.X, Head.Y - Body.Y, 0);
	if (Gap.SizeSquared() > 4) { AddActorWorldOffset(Gap, true); const FVector Moved = GetActorLocation() - Body; VROrigin->AddWorldOffset(-FVector(Moved.X, Moved.Y, 0)); }

	if (Pressed({ EKeys::OculusTouch_Left_Menu_Click, EKeys::OculusTouch_Left_Y_Click, EKeys::OculusTouch_Right_B_Click, EKeys::ValveIndex_Left_B_Click, EKeys::ValveIndex_Right_B_Click }, "Menu")) ShowMenu(!bMenu);
	if (Pressed({ EKeys::OculusTouch_Left_X_Click, EKeys::ValveIndex_Left_A_Click }, "Torch")) ToggleTorch();
	if (Pressed({ EKeys::OculusTouch_Right_Thumbstick_Click, EKeys::ValveIndex_Right_Thumbstick_Click }, "Build")) if (ARHBuilder* B = ARHBuilder::Get(this)) B->Toggle();
	const bool bTrig = Down({ EKeys::OculusTouch_Right_Trigger_Click, EKeys::ValveIndex_Right_Trigger_Click, EKeys::OculusTouch_Right_A_Click, EKeys::ValveIndex_Right_A_Click }); bool& H = Held.FindOrAdd("Trig");
	if (bMenu && bTrig && !H) Pointer->PressPointerKey(EKeys::LeftMouseButton); if (!bTrig && H) Pointer->ReleasePointerKey(EKeys::LeftMouseButton); H = bTrig;

	const float X = Axis({ EKeys::OculusTouch_Left_Thumbstick_X, EKeys::ValveIndex_Left_Thumbstick_X }), Y = Axis({ EKeys::OculusTouch_Left_Thumbstick_Y, EKeys::ValveIndex_Left_Thumbstick_Y });
	const float TX = Axis({ EKeys::OculusTouch_Right_Thumbstick_X, EKeys::ValveIndex_Right_Thumbstick_X }), TY = Axis({ EKeys::OculusTouch_Right_Thumbstick_Y, EKeys::ValveIndex_Right_Thumbstick_Y });
	const FRotator Flat(0, Camera->GetComponentRotation().Yaw, 0);
	GetCharacterMovement()->MaxWalkSpeed = Down({ EKeys::OculusTouch_Left_Thumbstick_Click, EKeys::OculusTouch_Left_Grip_Click }) ? 380 / Roomy : WALK / Roomy;
	if (!bTeleport) { AddMovementInput(Flat.Vector(), Y); AddMovementInput(FRotationMatrix(Flat).GetUnitAxis(EAxis::Y), X); }
	if (bSnapTurn) { if (FMath::Abs(TX) > .65f) { if (!bTurned) AddActorWorldRotation(FRotator(0, TX > 0 ? 30 : -30, 0)); bTurned = true; } else if (FMath::Abs(TX) < .35f) bTurned = false; }
	else if (TX != 0) AddActorWorldRotation(FRotator(0, TX * 90 * Dt, 0));
	AimTeleport(FMath::Abs(TX) < .6f && (TY > .6f || (bTeleport && Y > .6f)));
}

void ARHVisitor::AimTeleport(bool bAiming)
{
	if (!bAiming) { if (bAim && bAimOK) SetActorLocation(AimAt + FVector(0, 0, HalfHeight() + 3), false, nullptr, ETeleportType::TeleportPhysics); bAim = bAimOK = false; Arc->SetVisibility(false); return; }
	bAim = true; FPredictProjectilePathParams P(4, Hand[1]->GetComponentLocation(), Hand[1]->GetForwardVector() * 800, 2.5f, ECC_Pawn, this); P.SimFrequency = 20; FPredictProjectilePathResult R;
	bAimOK = UGameplayStatics::PredictProjectilePath(this, P, R) && R.HitResult.ImpactNormal.Z > .7f;
	if (bAimOK) { AimAt = R.HitResult.ImpactPoint; FCollisionQueryParams Q; Q.AddIgnoredActor(this); bAimOK = !GetWorld()->OverlapBlockingTestByChannel(AimAt + FVector(0, 0, HalfHeight() + 12), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(22 / Roomy, HalfHeight() - 8), Q); }
	TArray<FVector> V, N; TArray<int32> T; TArray<FVector2D> U; TArray<FColor> C; TArray<FProcMeshTangent> G; const FVector Right = Hand[1]->GetRightVector();
	for (int32 I = 0; I < R.PathData.Num(); ++I) { V.Add(R.PathData[I].Location - Right * .8f); V.Add(R.PathData[I].Location + Right * .8f); if (I) { const int32 K = I * 2; T.Append({ K - 2, K - 1, K, K - 1, K + 1, K, K - 2, K, K - 1, K - 1, K, K + 1 }); } }
	if (bAimOK) for (int32 I = 0; I < 32; ++I) { const int32 K = V.Num(); for (int32 J : { I, I + 1 }) { const float A = J * UE_TWO_PI / 32; const FVector D(FMath::Cos(A), FMath::Sin(A), 0); V.Add(AimAt + D * 26 + FVector(0, 0, 2)); V.Add(AimAt + D * 30 + FVector(0, 0, 2)); } T.Append({ K, K + 1, K + 2, K + 1, K + 3, K + 2, K, K + 2, K + 1, K + 1, K + 2, K + 3 }); }
	Arc->SetWorldLocation(FVector::ZeroVector); Arc->CreateMeshSection(0, V, T, N, U, C, G, false); Arc->SetMaterial(0, GlowMaterial); Arc->SetVisibility(true);
}

static void FindLabels(const TSharedRef<SWidget>& W, const FString& Label, TArray<TSharedRef<SWidget>>& Out)
{
	if (!W->GetVisibility().IsVisible()) return;
	if (W->GetType() == TEXT("STextBlock") && StaticCastSharedRef<STextBlock>(W)->GetText().ToString() == Label) Out.Add(W);
	FChildren* C = W->GetChildren(); for (int32 I = 0; I < C->Num(); ++I) FindLabels(C->GetChildAt(I), Label, Out);
}

/** One step of a shot's "keys" at a time: down, held a few frames, up, a pause, then the state in the log. True once all are done. */
bool ARHGameMode::PressKeys(ARHVisitor* V, float Dt)
{
	const FShot& S = Shots[Shot]; APlayerController* PC = Cast<APlayerController>(V->GetController()); if (!PC) return false;
	KeyT -= Dt; if (KeyT > 0) return false;
	if (KeyI >= S.Keys.Num()) return true;
	if (KeyI < 0) { KeyI = 0; return false; }
	FString Name = S.Keys[KeyI]; const bool bSlate = Name.RemoveFromStart(TEXT("slate:"));
	const bool bClick = Name.RemoveFromStart(TEXT("click:")), bPause = Name.RemoveFromStart(TEXT("wait:"));
	if (!bKeyDown)
	{
		bKeyDown = true; KeyT = .2f;
		if (bPause) KeyT = FCString::Atof(*Name);
		else if (bClick)
		{
			FString Label = Name, Nth; int32 N = 1; if (Name.Split(TEXT("#"), &Label, &Nth)) N = FCString::Atoi(*Nth);
			TArray<TSharedRef<SWidget>> Found; if (V->Menu && V->bMenu) FindLabels(V->Menu.ToSharedRef(), Label, Found);
			if (!Found.IsValidIndex(N - 1)) { UE_LOG(LogTemp, Display, TEXT("RHKEY %s: no button %s"), *S.Name, *Name); return false; }
			const FGeometry& G = Found[N - 1]->GetTickSpaceGeometry(); const FVector2D At = FVector2D(G.GetAbsolutePosition()) + FVector2D(G.GetAbsoluteSize()) / 2;
			FSlateApplication& A = FSlateApplication::Get(); A.SetCursorPos(At);
			const FPointerEvent Move(0, At, At, TSet<FKey>(), EKeys::Invalid, 0, FModifierKeysState()); A.ProcessMouseMoveEvent(Move);
			const bool bDown = A.ProcessMouseButtonDownEvent(nullptr, FPointerEvent(0, At, At, TSet<FKey>({ EKeys::LeftMouseButton }), EKeys::LeftMouseButton, 0, FModifierKeysState()));
			const bool bUp = A.ProcessMouseButtonUpEvent(FPointerEvent(0, At, At, TSet<FKey>(), EKeys::LeftMouseButton, 0, FModifierKeysState()));
			UE_LOG(LogTemp, Display, TEXT("RHKEY %s: clicked %s at %.0f %.0f, handled %d %d"), *S.Name, *Name, At.X, At.Y, bDown, bUp);
		}
		else if (bSlate) FSlateApplication::Get().ProcessKeyDownEvent(FKeyEvent(FKey(*Name), FModifierKeysState(), 0, false, 0, 0));
		else PC->InputKey(FInputKeyEventArgs::CreateSimulated(FKey(*Name), IE_Pressed, 1.f));
		return false;
	}
	if (bSlate) FSlateApplication::Get().ProcessKeyUpEvent(FKeyEvent(FKey(*Name), FModifierKeysState(), 0, false, 0, 0));
	else if (!bClick && !bPause) PC->InputKey(FInputKeyEventArgs::CreateSimulated(FKey(*Name), IE_Released, 0.f));
	bKeyDown = false; KeyT = .6f; ++KeyI;
	// the state is logged as the next step starts, when this one has had time to act
	const ARHEnvironment* E = ARHEnvironment::Get(this); const ARHBuilder* B = ARHBuilder::Get(V); const FVector P = V->GetActorLocation();
	UE_LOG(LogTemp, Display, TEXT("RHKEY %s: after %s: shown %d, build %.2f, private %d, menu %d, torch %d, feet %.1f %.1f %.2f, yaw %.0f, on ground %d"), *S.Name, *S.Keys[KeyI - 1], ARHBuilder::Showing(V),
		B ? B->Build : -1.f, E ? E->bPrivate : -1, V->bMenu, V->TorchOn(), P.X / FT, -P.Y / FT, (P.Z - V->HalfHeight() - 3) / FT, -PC->GetControlRotation().Yaw, V->GetCharacterMovement()->IsMovingOnGround());
	return false;
}

ARHGameMode::ARHGameMode() { DefaultPawnClass = ARHVisitor::StaticClass(); PrimaryActorTick.bCanEverTick = true; }

void ARHGameMode::BeginPlay()
{
	Super::BeginPlay(); FString File, Text; if (!FParse::Value(FCommandLine::Get(), TEXT("RHShots="), File)) return;
	auto Fail = [&File](const TCHAR* Why) { UE_LOG(LogTemp, Error, TEXT("RHSHOT %s: %s"), Why, *File); FPlatformMisc::RequestExit(false); };          // an off-screen run must not idle
	if (!FFileHelper::LoadFileToString(Text, *File)) { Fail(TEXT("cannot read the shots file")); return; }
	if (!FParse::Value(FCommandLine::Get(), TEXT("RHOut="), OutDir)) OutDir = FPaths::ProjectSavedDir() / TEXT("Shots");
	TArray<TSharedPtr<FJsonValue>> L; if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), L)) { Fail(TEXT("the shots file is not a JSON list")); return; }
	auto Vec = [](const TSharedPtr<FJsonObject>& O, const TCHAR* K) { const TArray<TSharedPtr<FJsonValue>>& A = O->GetArrayField(K); return FVector(A[0]->AsNumber(), A[1]->AsNumber(), A[2]->AsNumber()); };
	for (const TSharedPtr<FJsonValue>& J : L) { const TSharedPtr<FJsonObject> O = J->AsObject(); FShot S; S.Name = O->GetStringField(TEXT("name")); S.Eye = Vec(O, TEXT("eye")); S.Target = Vec(O, TEXT("target")); O->TryGetStringArrayField(TEXT("keys"), S.Keys); O->TryGetNumberField(TEXT("seconds"), S.Seconds); O->TryGetNumberField(TEXT("season"), S.Season); O->TryGetNumberField(TEXT("weather"), S.Weather); O->TryGetNumberField(TEXT("hour"), S.Hour); O->TryGetNumberField(TEXT("lamps"), S.Lamps); O->TryGetNumberField(TEXT("flash"), S.Flash); O->TryGetNumberField(TEXT("build"), S.Build); O->TryGetNumberField(TEXT("toggle"), S.Toggle); O->TryGetNumberField(TEXT("menu"), S.Menu); O->TryGetNumberField(TEXT("fov"), S.Fov); O->TryGetNumberField(TEXT("scale"), S.Scale); O->TryGetNumberField(TEXT("house"), S.House); O->TryGetNumberField(TEXT("privacy"), S.Privacy); const TArray<TSharedPtr<FJsonValue>>* WK; if (O->TryGetArrayField(TEXT("walk"), WK)) for (const TSharedPtr<FJsonValue>& P : *WK) { const TArray<TSharedPtr<FJsonValue>>& A = P->AsArray(); S.Walk.Add(FVector(A[0]->AsNumber(), A[1]->AsNumber(), A[2]->AsNumber())); } Shots.Add(S); }
	Wait = 6;
}

void ARHGameMode::Tick(float Dt)
{
	Super::Tick(Dt); if (Shots.IsEmpty()) return;
	ARHEnvironment* E = ARHEnvironment::Get(this); ARHVisitor* V = Cast<ARHVisitor>(UGameplayStatics::GetPlayerPawn(this, 0)); if (!V) return;
	if (Shots.IsValidIndex(Shot))
	{
		const FShot& S = Shots[Shot];
		if (!S.Walk.IsEmpty())
		{
			UCharacterMovementComponent* CM = V->GetCharacterMovement(); const FVector P = V->GetActorLocation(); auto Feet = [](const FVector& C) { return FVector(C.X, -C.Y, C.Z) / FT; };
			if (WalkI < 0) { V->SetActorEnableCollision(true); CM->SetMovementMode(MOVE_Walking); const FVector D = Ft(S.Walk[FMath::Min(1, S.Walk.Num() - 1)]) - Ft(S.Walk[0]); V->PutAt(Ft(S.Walk[0]), D.Rotation().Yaw); WalkI = 1; WalkLast = P; WalkStill = WalkLog = 0; Frames = 0; FrameSum = 0; Wait = 1e6; return; }
			if (WalkI < S.Walk.Num())
			{
				FVector D = Ft(S.Walk[WalkI]) - P; D.Z = 0; ++Frames; FrameSum += Dt;
				if (D.Size() < 30) ++WalkI; else { V->AddMovementInput(D.GetSafeNormal(), 1); if (V->GetController()) V->GetController()->SetControlRotation(FRotator(-15, D.Rotation().Yaw, 0)); }
				WalkStill = FVector::Dist(P, WalkLast) < 20 / V->GetRoomy() * Dt ? WalkStill + Dt : 0; WalkLast = P; WalkLog += Dt;
				if (WalkLog > 1) { WalkLog = 0; const FVector F = Feet(P); UE_LOG(LogTemp, Display, TEXT("RHWALK %s at %.1f %.1f %.1f (feet, floor %.1f) heading for point %d"), *S.Name, F.X, F.Y, F.Z, F.Z - (V->HalfHeight() + 3) / FT, WalkI); }
				if (WalkStill > 2.5f) { const FVector F = Feet(P); { FHitResult H; FCollisionQueryParams Q; Q.AddIgnoredActor(V); const FVector Dir = (Ft(S.Walk[WalkI]) - P).GetSafeNormal2D();
					if (GetWorld()->SweepSingleByChannel(H, P, P + Dir * 60, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(24 / V->GetRoomy(), V->HalfHeight()), Q)) { const FVector I = Feet(H.ImpactPoint); UE_LOG(LogTemp, Display, TEXT("RHWALK %s blocked by %s / %s at %.2f %.2f %.2f"), *S.Name, *GetNameSafe(H.GetActor()), *GetNameSafe(H.GetComponent()), I.X, I.Y, I.Z); } } UE_LOG(LogTemp, Display, TEXT("RHWALK %s STUCK at %.1f %.1f, floor %.2f ft, heading for point %d (%.1f %.1f %.1f)"), *S.Name, F.X, F.Y, F.Z - (V->HalfHeight() + 3) / FT, WalkI, S.Walk[WalkI].X, S.Walk[WalkI].Y, S.Walk[WalkI].Z); WalkI = S.Walk.Num() + 1; Wait = .3f; }
				else if (WalkI >= S.Walk.Num()) { const FVector F = Feet(P); UE_LOG(LogTemp, Display, TEXT("RHWALK %s OK, ended at %.1f %.1f, floor %.2f ft, mean %.0f fps"), *S.Name, F.X, F.Y, F.Z - (V->HalfHeight() + 3) / FT, Frames / FMath::Max(FrameSum, .001)); Wait = .3f; }
			}
		}
		else if (!S.Keys.IsEmpty())
		{
			if (WalkI < 0)
			{
				const FVector A = Ft(S.Eye), B = Ft(S.Target); const FRotator R = (B - A).Rotation(); V->SetActorEnableCollision(true); V->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
				V->PutAt(A - FVector(0, 0, V->EyeHeight()), R.Yaw, R.Pitch); WalkI = 0; KeyI = -1; KeyT = 1.5f; bKeyDown = false; Wait = 1e6; return;
			}
			if (Wait > 1e5 && PressKeys(V, Dt)) Wait = .3f;
		}
		else {
		const FVector A = Ft(S.Eye), B = Ft(S.Target); V->SetActorEnableCollision(false); V->GetCharacterMovement()->DisableMovement(); V->SetActorLocation(A - FVector(0, 0, V->EyeHeight() - V->HalfHeight())); if (V->GetController()) V->GetController()->SetControlRotation((B - A).Rotation());
		if (Wait < 1 && Frames >= 0) { ++Frames; FrameSum += Dt * 1000; GpuSum += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()); }
		if (S.Flash > 0 && Wait < .15f && !bTaken) { if (E) E->Strike(S.Flash); bTaken = true; Wait = .10f; }
		}
	}
	Wait -= Dt; if (Wait > 0) return;
	if (Shots.IsValidIndex(Shot) && Frames >= 0) { UE_LOG(LogTemp, Display, TEXT("RHSHOT %s frame %.2f ms gpu %.2f ms"), *Shots[Shot].Name, FrameSum / FMath::Max(Frames, 1), GpuSum / FMath::Max(Frames, 1)); GEngine->Exec(GetWorld(), TEXT("DumpTextureStreamingStats")); FScreenshotRequest::RequestScreenshot(OutDir / Shots[Shot].Name + TEXT(".png"), Shots[Shot].Menu > 0 || V->bMenu, false); Frames = -1; Wait = .4f; return; }
	if (++Shot >= Shots.Num()) { UE_LOG(LogTemp, Display, TEXT("RHSHOT done")); FPlatformMisc::RequestExit(false); Shots.Empty(); return; }
	if (E) { const FShot& S = Shots[Shot]; E->SetSeason((ERHSeason)S.Season); E->SetWeather((ERHWeather)S.Weather); E->SetHour(S.Hour); E->SetLamps(S.Lamps != 0); E->bPrivate = S.Privacy != 0; E->Settle(); if (S.House != -2) ARHBuilder::Show(this, S.House); ARHBuilder* B = nullptr; float Near = MAX_flt; for (ARHBuilder* C : ARHBuilder::All(this)) { const float D = FVector::Dist2D(Ft(S.Eye), Ft(C->Origin + C->Size / 2)); if (C->IsShown() && D < Near) { Near = D; B = C; } } if (B && S.House != -2) { B->Jump(S.Build); B->Seconds = S.Seconds > 0 ? S.Seconds : 90; if (S.Toggle) { B->Seconds = S.Toggle; B->Toggle(); } } if (ARHVisitor* Who = Cast<ARHVisitor>(UGameplayStatics::GetPlayerPawn(this, 0))) { Who->SetFOV(S.Fov); Who->SetRoomy(S.Scale); if (Who->bMenu != (S.Menu > 0)) Who->ShowMenu(S.Menu > 0); } }
	Frames = 0; FrameSum = GpuSum = 0; bTaken = false; Wait = 2.5f; WalkI = -1;
}
