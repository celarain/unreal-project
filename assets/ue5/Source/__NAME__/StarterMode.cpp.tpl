#include "StarterMode.h"

#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "Misc/CoreDelegates.h"
#include "StarterMenu.h"

A__NAME__StarterMode::A__NAME__StarterMode()
{
    PlayerControllerClass = A__NAME__StarterController::StaticClass();
}

void A__NAME__StarterController::BeginPlay()
{
    Super::BeginPlay();
    if (!IsLocalController() || !GetWorld()->GetGameViewport())
    {
        return;
    }
    Screen = SNew(SStarterMenu).Controller(this);
    GetWorld()->GetGameViewport()->AddViewportWidgetContent(Screen.ToSharedRef(), 10);
    bShowMouseCursor = true;
    FInputModeUIOnly Mode;
    Mode.SetWidgetToFocus(Screen);
    Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
    SetInputMode(Mode);

    FSlateApplication::Get().OnApplicationActivationStateChanged().AddUObject(this, &A__NAME__StarterController::ActivationChanged);
    FCoreDelegates::ApplicationWillEnterBackgroundDelegate.AddUObject(this, &A__NAME__StarterController::SaveForSleep);
    FCoreDelegates::OnPreExit.AddUObject(this, &A__NAME__StarterController::SaveForSleep);
    GetWorldTimerManager().SetTimer(Heartbeat, this, &A__NAME__StarterController::Pulse, 1.0f, true);
}

void A__NAME__StarterController::Pulse()
{
    if (Screen)
    {
        Screen->Pulse();
    }
}

void A__NAME__StarterController::ActivationChanged(bool bActive)
{
    if (!bActive)
    {
        SaveForSleep();
    }
}

void A__NAME__StarterController::SaveForSleep()
{
    if (Screen)
    {
        Screen->SaveForSleep();
    }
}

void A__NAME__StarterController::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    GetWorldTimerManager().ClearTimer(Heartbeat);
    if (FSlateApplication::IsInitialized())
    {
        FSlateApplication::Get().OnApplicationActivationStateChanged().RemoveAll(this);
    }
    FCoreDelegates::ApplicationWillEnterBackgroundDelegate.RemoveAll(this);
    FCoreDelegates::OnPreExit.RemoveAll(this);
    SaveForSleep();
    if (Screen && GetWorld()->GetGameViewport())
    {
        GetWorld()->GetGameViewport()->RemoveViewportWidgetContent(Screen.ToSharedRef());
    }
    Screen.Reset();
    Super::EndPlay(EndPlayReason);
}
