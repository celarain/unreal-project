#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"
#include "StarterMode.generated.h"

class SStarterMenu;

UCLASS()
class A__NAME__StarterMode : public AGameModeBase
{
    GENERATED_BODY()

public:
    A__NAME__StarterMode();
};

UCLASS()
class A__NAME__StarterController : public APlayerController
{
    GENERATED_BODY()

protected:
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
    TSharedPtr<SStarterMenu> Screen;
    FTimerHandle Heartbeat;
    void Pulse();
    void SaveForSleep();
    void ActivationChanged(bool bActive);
};
