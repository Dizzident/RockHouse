#include "RockHouseGame.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/InputComponent.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerStart.h"
#include "HeadMountedDisplayFunctionLibrary.h"
#include "InputCoreTypes.h"

ARockHouseVisitor::ARockHouseVisitor()
{
	GetCapsuleComponent()->InitCapsuleSize(25.f, 88.f);		// 1.76 m tall; eye at 1.65 m
	UCameraComponent* Cam = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Cam->SetupAttachment(GetCapsuleComponent());
	Cam->SetRelativeLocation(FVector(0, 0, 77));
	Cam->bUsePawnControlRotation = true;
	Cam->SetFieldOfView(85.f);
	GetCharacterMovement()->MaxStepHeight = 25.f;			// stair risers are 17.8 cm
	Walk();
}

void ARockHouseVisitor::Walk() { GetCharacterMovement()->MaxWalkSpeed = 170.f; }
void ARockHouseVisitor::Hurry() { GetCharacterMovement()->MaxWalkSpeed = 500.f; }

void ARockHouseVisitor::SetupPlayerInputComponent(UInputComponent* Input)
{
	Super::SetupPlayerInputComponent(Input);
	Input->BindAxisKey(EKeys::W, this, &ARockHouseVisitor::Forward);
	Input->BindAxisKey(EKeys::S, this, &ARockHouseVisitor::Back);
	Input->BindAxisKey(EKeys::D, this, &ARockHouseVisitor::Right);
	Input->BindAxisKey(EKeys::A, this, &ARockHouseVisitor::Left);
	Input->BindAxisKey(EKeys::MouseX, this, &ARockHouseVisitor::Turn);
	Input->BindAxisKey(EKeys::MouseY, this, &ARockHouseVisitor::Look);
	Input->BindKey(EKeys::LeftShift, IE_Pressed, this, &ARockHouseVisitor::Hurry);
	Input->BindKey(EKeys::LeftShift, IE_Released, this, &ARockHouseVisitor::Walk);
	for (const FKey& K : { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight })
		Input->BindKey(K, IE_Pressed, this, &ARockHouseVisitor::JumpToRoom);
}

void ARockHouseVisitor::JumpToRoom(FKey Key)
{
	static const TArray<FKey> Keys = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight };
	const FName Tag(*FString::Printf(TEXT("Room%d"), Keys.IndexOfByKey(Key) + 1));
	for (TActorIterator<APlayerStart> It(GetWorld()); It; ++It)
		if (It->PlayerStartTag == Tag)
		{
			TeleportTo(It->GetActorLocation(), It->GetActorRotation());
			if (Controller) Controller->SetControlRotation(It->GetActorRotation());
			return;
		}
}

ARockHouseGameMode::ARockHouseGameMode() { DefaultPawnClass = ARockHouseVisitor::StaticClass(); }

UClass* ARockHouseGameMode::GetDefaultPawnClassForController_Implementation(AController* C)
{
	if (UHeadMountedDisplayFunctionLibrary::IsHeadMountedDisplayEnabled())
		if (UClass* VR = LoadClass<APawn>(nullptr, TEXT("/Game/VRTemplate/Blueprints/VRPawn.VRPawn_C"))) return VR;
	return Super::GetDefaultPawnClassForController_Implementation(C);
}

AActor* ARockHouseGameMode::ChoosePlayerStart_Implementation(AController* C)
{
	for (TActorIterator<APlayerStart> It(GetWorld()); It; ++It) if (It->PlayerStartTag == FName(TEXT("Room1"))) return *It;
	return Super::ChoosePlayerStart_Implementation(C);
}
