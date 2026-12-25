#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameModeBase.h"
#include "RHVisitor.generated.h"

class SRHMenu; class UCameraComponent; class UMaterialInterface; class UMotionControllerComponent; class UProceduralMeshComponent; class USpotLightComponent; class UStaticMeshComponent; class UWidgetComponent; class UWidgetInteractionComponent;

/** The person walking round. Uses the headset when one is running, otherwise mouse and keyboard. */
UCLASS()
class ROCKHOUSE_API ARHVisitor : public ACharacter
{
	GENERATED_BODY()
public:
	ARHVisitor();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	/** Go to one of the places of the house in use (ARHBuilder::Get). */
	void GoTo(int32 Place);
	/** Show one house (index in ARHBuilder::All) or all (-1); going to the front door of a house shown alone, unless already at it. */
	void ShowHouse(int32 Which);
	void PutAt(FVector Floor, float Yaw, float Pitch = 0);
	void ShowMenu(bool bShow);
	void ToggleTorch(); bool TorchOn() const;
	void Quit();
	/** Width of the view on a monitor, degrees. Kept between runs; a headset sets its own. */
	static constexpr float FOV0 = 85, FOVMin = 60, FOVMax = 110;
	/** How much bigger than life the house feels (owner, 2026-12-22: 1.5). The model, its light and its build mode stay at true size: the visitor is
	 *  made smaller by the same factor (eyes, body, pace, headset scale), which looks and walks exactly like a bigger house. Kept between runs. */
	static constexpr float Roomy0 = 1.5f;
	float GetRoomy() const { return Roomy; } void SetRoomy(float Times, bool bSave = false);
	float HalfHeight() const { return 86 / Roomy; } float EyeHeight() const { return 171 / Roomy; }
	float GetFOV() const; void SetFOV(float Degrees, bool bSave = false); bool IsVR() const { return bVR; }
	bool bTeleport = false, bSnapTurn = true, bMenu = false;

	UPROPERTY() TObjectPtr<USceneComponent> VROrigin;
	UPROPERTY() TObjectPtr<UCameraComponent> Camera;
	UPROPERTY() TObjectPtr<UMotionControllerComponent> Hand[2];
	UPROPERTY() TObjectPtr<UStaticMeshComponent> HandMesh[2];
	UPROPERTY() TObjectPtr<UWidgetInteractionComponent> Pointer;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Laser;
	UPROPERTY() TObjectPtr<UWidgetComponent> Panel;
	UPROPERTY() TObjectPtr<USpotLightComponent> Torch;
	UPROPERTY() TObjectPtr<UProceduralMeshComponent> Arc;
	UPROPERTY() TObjectPtr<UMaterialInterface> GlowMaterial;

private:
	friend class ARHGameMode;	// the shot runner clicks the menu's buttons
	float Roomy = 1;
	void TickVR(float Dt); void TickDesktop(float Dt); void AimTeleport(bool bAiming);
	bool bVR = false, bTurned = false, bAim = false, bAimOK = false; FVector AimAt = FVector::ZeroVector; TMap<FName, bool> Held;
	bool Pressed(std::initializer_list<FKey> Keys, FName Id); bool Down(std::initializer_list<FKey> Keys) const; float Axis(std::initializer_list<FKey> Keys) const;
	TSharedPtr<SRHMenu> Menu; TSharedPtr<SWidget> Overlay;
};

UCLASS()
class ROCKHOUSE_API ARHGameMode : public AGameModeBase
{
	GENERATED_BODY()
public:
	ARHGameMode();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
private:
	/** -RHShots=file.json -RHOut=folder: photograph a list of views, report frame times and quit. */
	struct FShot { FString Name; FVector Eye, Target; TArray<FVector> Walk; TArray<FString> Keys; float Seconds = 0; int32 Season = 1, Weather = 0, House = -1; float Hour = 10.5f; int32 Lamps = 1; float Flash = 0, Privacy = 1, Build = 1, Toggle = 0, Menu = 0, Fov = 85, Scale = 1; };
	/** A shot with "walk" (points in feet) walks the visitor through them with collision, logs RHWALK ok or stuck, then photographs where it ended. */
	int32 WalkI = -1; float WalkStill = 0, WalkLog = 0; FVector WalkLast = FVector::ZeroVector;
	/** A shot with "keys" stands the visitor there, on the ground and free, and presses them one after another through the player's input: a key name
	 *  (G, B, Tab, One, ...), "slate:<key>" (through Slate and the focused widget, as from the keyboard), "click:<button label>[#n]" (the n-th
	 *  menu button so labelled) or "wait:<seconds>". It logs RHKEY with the state after each, then photographs ("house": -2 leaves the houses as they are, to look at what a press did). "seconds" sets how long build mode takes. */
	int32 KeyI = -1; float KeyT = 0; bool bKeyDown = false; bool PressKeys(class ARHVisitor* V, float Dt);
	TArray<FShot> Shots; int32 Shot = -1; float Wait = 0; FString OutDir; double FrameSum = 0, GpuSum = 0; int32 Frames = 0; bool bTaken = false;
};
