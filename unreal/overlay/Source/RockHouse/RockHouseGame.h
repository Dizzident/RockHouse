#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameModeBase.h"
#include "RockHouseGame.generated.h"

/** Desktop visitor: WASD and mouse, Shift to hurry, keys 1-8 to jump between rooms. Keys are bound directly, so no input assets are needed. */
UCLASS()
class ARockHouseVisitor : public ACharacter
{
	GENERATED_BODY()
public:
	ARockHouseVisitor();
protected:
	virtual void SetupPlayerInputComponent(UInputComponent* Input) override;
	void Forward(float V) { AddMovementInput(GetActorForwardVector(), V); }
	void Back(float V) { AddMovementInput(GetActorForwardVector(), -V); }
	void Right(float V) { AddMovementInput(GetActorRightVector(), V); }
	void Left(float V) { AddMovementInput(GetActorRightVector(), -V); }
	void Turn(float V) { AddControllerYawInput(V); }
	void Look(float V) { AddControllerPitchInput(V); }
	void Hurry();
	void Walk();
	void JumpToRoom(FKey Key);
};

/** Uses Epic's VR pawn when a headset is running, and the desktop visitor otherwise. */
UCLASS()
class ARockHouseGameMode : public AGameModeBase
{
	GENERATED_BODY()
public:
	ARockHouseGameMode();
	virtual UClass* GetDefaultPawnClassForController_Implementation(AController* C) override;
	virtual AActor* ChoosePlayerStart_Implementation(AController* C) override;
};
